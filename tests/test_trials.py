"""Design-to-license checks for the optional open call."""

from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from atelier.core import Problem, code
from atelier.editions import Offer, publish
from atelier.festival import GUIDE, Move, Start, advance, board, start
from atelier.rights import Register, register

from .sample import StoreCase
from .test_rights import accept, permit


class Handoff(StoreCase):
    def setUp(self):
        super().setUp()
        self.info = board()
        self.stamp = self.info["stamp"]
        self.form = dict(stamp=self.stamp, note="核对舟形演练试样的全部留样记录")
        self.design = self.approved("pendant", "designer", prompt="海浪，青蓝")
        self.d = self.design["id"]

    def send(self, key="C-01", **kwargs):
        values = {**self.form, "design": self.d, "permission": True}
        return start(key, Start(**(values | kwargs)), "manager")

    def move(self, trial, step="pass", **updates):
        sample = step in ("pass", "rework")
        actor = "qc" if sample else "publisher"
        data = {
            **self.form,
            "revision": trial["revision"],
            "step": step,
            "batch": "P-L01" if sample else None,
            "checks": [1, 0, 2],
        }
        return advance("C-01", trial["id"], Move(**(data | updates)), actor)

    def launch(self, n=3):
        return publish(
            Offer(
                design=self.d,
                mode="limited",
                title="来潮三枚",
                unit_price=38907,
                goal=1,
                capacity=n,
                lead=15,
                token=code("K"),
                agreed=True,
            ),
            "designer",
        )

    def register(self, row, **kwargs):
        data = dict(trial=row["id"], limit=3, kinds=["pendant"], uses=["limited", "display"])
        record = Register(
            title="洄流试作",
            summary="一枚虚构的舟形演练吊饰",
            design=self.d,
            permit=permit(**(data | kwargs)),
        )
        return register(record, "editor")

    def test_seat_requires_matching_original_and_consent(self):
        self.assertEqual(board()["entries"][0]["designs"][0]["id"], self.d)
        for entry in ("C-02", "C-03", "C-04"):
            with self.assertRaises(Problem):
                self.send(entry)
        with self.assertRaises(Problem):
            self.send(permission=False)
        with self.assertRaisesRegex(Problem, "review"):
            self.send(design=self.make(prompt="海浪，青蓝")["id"])
        with self.assertRaisesRegex(Problem, "drawing"):
            self.send(design=self.approved(actor="buyer", prompt="海浪，青蓝")["id"])
        with self.assertRaisesRegex(Problem, "drawing"):
            self.send(design=self.approved(prompt="红色莲花")["id"])
        self.launch()
        with self.assertRaisesRegex(Problem, "scope"):
            self.send()

    def test_two_failed_samples_end_the_trial(self):
        item = self.send()
        with self.assertRaisesRegex(Problem, "scope"):
            self.register(item)
        with self.assertRaisesRegex(Problem, "state"):
            self.move(item, "winner")
        fix = self.move(item, "rework", checks=[0])
        self.assertEqual(fix["state"], "rework")
        with self.assertRaisesRegex(Problem, "stale"):
            self.move(item)
        with self.assertRaisesRegex(Problem, "duplicate"):
            self.move(fix)
        end = self.move(fix, "rework", batch="P-L02", checks=[0, 1])
        self.assertEqual(end["state"], "closed")
        self.assertEqual(len(end["samples"]), 2)
        with self.assertRaisesRegex(Problem, "state"):
            self.move(end, batch="P-L03")

    def test_separate_final_review(self):
        trial = self.send()
        with patch.dict(GUIDE, {"release_limit": 4}), self.assertRaisesRegex(Problem, "stale"):
            self.move(trial)
        passed = self.move(trial)
        with self.assertRaises(Problem):
            self.move(passed, "winner", checks=[0, 1])
        close = self.move(passed, "close", checks=[1])
        self.assertEqual(close["state"], "closed")
        with self.assertRaises(Problem):
            self.launch()

    def test_an_award_alone_never_opens_sales(self):
        award = self.move(self.move(self.send()), "winner")
        self.assertEqual(award["state"], "winner")
        with self.assertRaisesRegex(Problem, "scope"):
            self.launch()
        for changes in (
            dict(trial=None),
            dict(limit=4),
            dict(limit=None),
            dict(kinds=["pendant", "case"]),
            dict(uses=["display", "adapt", "limited"]),
            dict(uses=["display", "presale"]),
        ):
            with self.assertRaises(Problem):
                self.register(award, **changes)
        grant = self.register(award, limit=2)
        with self.assertRaisesRegex(Problem, "scope"):
            self.launch(2)
        accept(grant)
        with self.assertRaisesRegex(Problem, "scope"):
            self.launch(3)

        def request(_):
            try:
                return self.launch(2)["stage"]
            except Problem as exc:
                return exc.key

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(request, range(4)))
        self.assertEqual(sorted(results), ["awaiting", "scope", "scope", "scope"])
        trial = board()["entries"][0]["trial"]
        self.assertEqual(trial["permit"]["state"], "valid")
        self.assertEqual(trial["edition"]["capacity"], 2)
