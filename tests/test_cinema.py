"""Check the shipped edition and its review history in disposable local stores."""

import tempfile
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from atelier import cinema as cin
from atelier import core
from tests.sample import StoreCase


class Screening(StoreCase):
    def setUp(self):
        super().setUp()
        self.data = cin.catalog()
        self.stamp = self.data["stamp"]
        self.points = list(range(len(self.data["book"]["review"])))

    def send(self, actor="editor", **changes):
        params = dict(
            stamp=self.stamp, note="核对片内提示及音画清单", declaration=cin.LABEL, verified=True
        )
        return cin.submit(cin.Submit(**(params | changes)), actor)

    def decide(self, row, result="approved", actor="publisher", **changes):
        options = dict(
            stamp=self.stamp, note="按分镜逐项核对本版资料", result=result, checks=self.points
        )
        return cin.review(row["id"], cin.Decision(**(options | changes)), actor)

    def sample(self, row, actor="qc", **changes):
        fields = dict(
            stamp=self.stamp,
            note="核对内审样图及虚构留样单",
            kind="pendant",
            batch="S-A07",
            internal=True,
            passed=True,
            checks=[1, 2, 0],
        )
        return cin.proof(row["id"], cin.Proof(**(fields | changes)), actor)

    def test_released_episode_is_complete(self):
        data = self.data
        self.assertTrue(data["verified"])
        self.assertEqual(len(data["report"]["assets"]), 22)
        self.assertEqual(data["report"]["frames"], 864)
        self.assertTrue(all(x > 0.32 for x in data["report"]["motion_rgb"]))
        self.assertEqual(len(data["guide"]["goods"]), 4)
        self.assertEqual(len(data["guide"]["pipeline"]), 7)
        self.assertEqual(data["book"]["label"], cin.LABEL)
        self.assertEqual(data["report"]["sha256"], cin.fingerprint(cin.FILM / "inlet.mp4"))

    def test_continuity_and_truth_label(self):
        b = deepcopy(self.data["book"])
        self.assertTrue(cin.coherent(b))
        b["shots"][1]["frame"] += 1
        self.assertFalse(cin.coherent(b))
        b["shots"][1]["frame"] -= 1
        b["lines"][2]["until"] = b["lines"][3]["frame"] + 1
        self.assertFalse(cin.coherent(b))
        self.assertFalse(cin.coherent(self.data["book"] | {"label": "真实记录"}))

    def test_missing_or_truncated_film_can_never_enter_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("episode.json", "episode.verify.json"):
                (root / name).write_bytes((cin.FILM / name).read_bytes())
            with patch.object(cin, "FILM", root):
                self.assertFalse(cin.catalog()["verified"])
                (root / "inlet.mp4").write_bytes(b"abridged")
                with self.assertRaisesRegex(core.Problem, "media"):
                    self.send()
                (root / "episode.verify.json").write_text("{", encoding="utf-8")
                self.assertIsNone(cin.catalog()["report"])
        self.assertFalse(cin.index()["reviews"])

    def test_silent_changes_in_the_film_or_the_cast_are_rejected(self):
        report = deepcopy(self.data["report"])
        self.assertFalse(cin.inspect_assets(self.data["book"], report | {"sha256": "0" * 64}))
        report["assets"]["cast/sight-back.webp"] = "0" * 64
        self.assertFalse(cin.inspect_assets(self.data["book"], report))
        report["assets"].pop("cast/sight-back.webp")
        self.assertFalse(cin.inspect_assets(self.data["book"], report))

    def test_cannot_approve_fewer_steps_after_editing_rules(self):
        sent = self.send()
        guide = deepcopy(self.data["guide"])
        guide["goods"]["wear"]["checks"][0] = "改版后核对样衣方向"
        with patch.object(cin, "conf", return_value=guide):
            changed = cin.index()
            self.assertTrue(changed["verified"])
            self.assertNotEqual(self.stamp, changed["stamp"])
            with self.assertRaisesRegex(core.Problem, "stale"):
                self.decide(sent)
            with self.assertRaisesRegex(core.Problem, "stale"):
                self.decide(sent, stamp=changed["stamp"])
            self.send(stamp=changed["stamp"])
            self.assertEqual(len(cin.index()["reviews"]), 2)
            guide["materials"][0]["limit"] = ""
            self.assertFalse(cin.catalog()["verified"])

    def test_real_data_role_and_declaration_guards(self):
        with self.assertRaisesRegex(core.Problem, "role"):
            self.send("designer")
        for change in (
            dict(verified=False),
            dict(declaration="省略片内标识"),
            dict(note="test@invalid.example"),
        ):
            with self.assertRaises(core.Problem):
                self.send(**change)
        with self.assertRaises(ValidationError):
            self.send(verified="yes")
        sent = self.send()
        with self.assertRaisesRegex(core.Problem, "role"):
            self.decide(sent, actor="editor")
        with self.assertRaisesRegex(core.Problem, "state"):
            self.sample(sent)
        self.assertEqual(cin.index()["reviews"][0]["state"], "submitted")

    def test_return_resubmit_and_withdraw(self):
        sent = self.send()
        with self.assertRaisesRegex(core.Problem, "duplicate"):
            self.send()
        with self.assertRaises(ValidationError):
            self.decide(sent, checks=[False])
        for chosen in (self.points[1:], self.points + [0], [-1], self.points + [18]):
            with self.assertRaisesRegex(core.Problem, "invalid"):
                self.decide(sent, checks=chosen)
        revised = self.decide(sent, "revise", checks=[0])
        self.assertEqual(revised["state"], "revise")
        with self.assertRaisesRegex(core.Problem, "state"):
            self.decide(revised)
        approved = self.decide(self.send())
        self.assertNotEqual(sent["id"], approved["id"])
        self.assertEqual(approved["criteria"], self.data["book"]["review"])
        self.sample(approved)
        withdrawn = self.decide(approved, "withdrawn", checks=[])
        with self.assertRaisesRegex(core.Problem, "state"):
            self.sample(withdrawn, batch="S-A08")
        self.assertEqual(len(withdrawn["history"]), 4)
        self.assertEqual(len(withdrawn["proofs"]), 1)
        self.assertEqual([r["state"] for r in cin.index()["reviews"]], ["withdrawn", "revise"])

    def test_four_mockups_with_distinct_controls(self):
        ok = self.decide(self.send())
        with self.assertRaisesRegex(core.Problem, "role"):
            self.sample(ok, "publisher")
        for change in (dict(internal=False), dict(checks=[0, 1]), dict(kind="unsupported")):
            with self.assertRaises(core.Problem):
                self.sample(ok, **change)
        for kind, item in self.data["guide"]["goods"].items():
            record = self.sample(ok, kind=kind)
            self.assertEqual(record["proofs"][0]["criteria"], item["checks"])
            self.assertTrue(record["proofs"][0]["passed"])
        with self.assertRaisesRegex(core.Problem, "duplicate"):
            self.sample(ok)
        fix = self.sample(ok, batch="S-C01", passed=False, checks=[], note="挂环需要返工，重新送检")
        self.assertFalse(fix["proofs"][0]["passed"])
        self.assertEqual(len(fix["proofs"]), 5)
        self.assertEqual(len(fix["history"]), 7)

    def test_one_submission_per_edition_under_contention(self):
        def race(_):
            try:
                return self.send()["state"]
            except core.Problem as e:
                return e.key

        with ThreadPoolExecutor(max_workers=4) as pool:
            events = list(pool.map(race, range(4)))
        self.assertEqual(sorted(events), ["duplicate"] * 3 + ["submitted"])
        self.assertEqual(len(cin.index()["reviews"]), 1)
