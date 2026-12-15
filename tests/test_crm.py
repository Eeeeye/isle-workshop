"""Exercise private review and synthetic inquiry retention without an external sender."""

from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from pydantic import ValidationError

from atelier.core import Problem, code, unit
from atelier.crm import Inquiry, Update, capture, deadline, inbox, metrics, one, update
from atelier.show import edition

from .sample import StoreCase


def request(key="jewel", **fields):
    return Inquiry(
        **(
            {
                "token": code("R"),
                "lang": "en",
                "service": "sample",
                "market": "west",
                "channel": "partner",
                "quantity": 40,
                "question": "What is needed for a sample?",
                "consent": True,
                "version": edition(key),
            }
            | fields
        )
    )


def action(row, step="approve", **options):
    data = {
        "token": code("U"),
        "revision": row["rev"],
        "step": step,
        "checked": True,
        "memo": "演练记录已核准",
    }
    if step == "approve":
        data["reply"] = row["advice"]["draft"]
    return Update(**(data | options))


def apply(row, step, **more):
    return update(row["industry"], row["id"], action(row, step, **more), "sales")


def record(key="jewel", **fields):
    return one(key, capture(key, request(key, **fields))["id"], "sales")


class CRMTest(StoreCase):
    def rejected(self, key, fn, *args, **kwargs):
        with self.assertRaises(Problem) as caught:
            fn(*args, **kwargs)
        self.assertEqual(caught.exception.key, key)

    def test_refuse_to_capture_without_opt_in_or_current_version(self):
        self.rejected("consent", record, consent=False)
        self.rejected("version", record, version=edition("wood"))
        self.rejected("privacy", record, question="mailbox@invalid.example")
        self.rejected("privacy", record, question="Call 000-000-00")
        self.rejected("privacy", record, question="visit https://invalid.example")
        for bad in [
            {"contact": "test"},
            {"quantity": True},
            {"quantity": 0},
            {"consent": "true"},
            {"channel": "untrusted"},
            {"service": "bad"},
        ]:
            with self.assertRaises(ValidationError):
                request(**bad)
        self.assertEqual(inbox("jewel", "sales"), [])

    def test_industry_separation_and_private_review(self):
        row = record()
        uid = row["id"]
        self.rejected("role", inbox, "jewel", "designer")
        self.rejected("role", one, "jewel", uid, "buyer")
        self.rejected("role", metrics, "jewel", "factory")
        self.rejected("role", update, "jewel", uid, action(row), "manager")
        self.rejected("missing", one, "wood", uid, "manager")
        self.rejected("missing", update, "wood", uid, action(row), "sales")
        self.assertEqual(one("jewel", uid, "manager"), row)
        self.assertNotIn("prompt", inbox("jewel", "sales")[0])
        self.assertEqual(metrics("wood", "manager")["total"], 0)

    def test_record_once_when_retried_in_parallel(self):
        req = request()
        with ThreadPoolExecutor(max_workers=6) as pool:
            responses = list(pool.map(lambda _: capture("jewel", req), range(12)))
        self.assertEqual(len({r["id"] for r in responses}), 1)
        self.assertEqual(set(responses[0]), {"id", "recorded"})
        self.assertEqual(len(inbox("jewel", "manager")), 1)
        self.rejected("duplicate", record, token=req.token, quantity=10)
        self.rejected("duplicate", record, "wood", token=req.token)

    def test_team_and_deadline_are_computed_from_policy(self):
        with patch("atelier.crm.now", return_value="2026-12-01T00:00:00.000+08:00"):
            rows = [
                (record("wood", quantity=80), "priority", "木作试制组", 4),
                (record("wood", quantity=79, service="catalog"), "sample", "木作试制组", 12),
                (
                    record("wood", quantity=35, service="catalog", question="Packaging?"),
                    "regular",
                    "木作试制组",
                    24,
                ),
                (
                    record("wood", quantity=90, question="What is the price?"),
                    "manual",
                    "业务复核岗",
                    8,
                ),
                (record("jewel", quantity=80), "sample", "首饰打样组", 12),
            ]
            for row, priority, owner, hours in rows:
                self.assertEqual(
                    (row["priority"], row["team"], row["due"]),
                    (priority, owner, deadline(row["opened"], hours)),
                )
        with patch("atelier.crm.now", return_value="2026-12-01T08:30:00.000+08:00"):
            self.assertEqual(metrics("wood", "manager")["overdue"], 2)
            self.assertEqual(
                [r["priority"] for r in inbox("wood", "sales") if r["past_due"]],
                ["priority", "manual"],
            )

    def test_only_approved_escalation_for_unknown_requests(self):
        for lang, q in [
            ("zh", "样品可以治疗疾病吗？"),
            ("en", "Treatment?"),
            ("ja", "この品の価格？"),
        ]:
            row = record("care", lang=lang, question=q)
            self.assertEqual(row["advice"]["evidence"], [])
            self.rejected("boundary", apply, row, "approve", reply="替换草稿内容")
            self.assertEqual(apply(row, "approve")["reply"], row["advice"]["draft"])

    def test_workflow_conflicts_and_retries(self):
        row = record()
        self.rejected("state", apply, row, "won")
        self.rejected("review", apply, row, "approve", checked=False)
        self.rejected("reply", apply, row, "approve", reply=None)
        self.rejected("privacy", apply, row, "approve", memo="Call 0000 000000")
        with patch("atelier.crm.edition", return_value="0" * 16):
            self.rejected("version", apply, row, "approve")
        approve = action(row)
        ready = update("jewel", row["id"], approve, "sales")
        self.assertEqual(ready, update("jewel", row["id"], approve, "sales"))
        self.assertEqual(len(ready["history"]), 2)
        self.rejected("version", apply, row, "lost")
        self.rejected("days", apply, ready, "follow")
        self.rejected("days", apply, ready, "lost", days=3)
        self.rejected("reply", apply, ready, "lost", reply="附加未核对的文字")
        self.rejected("state", apply, ready, "sample", days=3)
        self.rejected("state", apply, apply(ready, "lost"), "won")

    def test_first_contact_and_conversion(self):
        t = "2026-12-01T00:00:00.000+08:00"
        with patch("atelier.crm.now", return_value=t):
            a = apply(record(), "approve")
            b = apply(record(lang="ja", channel="show", question="ロットは何個ですか？"), "lost")
            self.assertEqual(b["stage"], "lost")
            self.assertIsNone(metrics("jewel", "sales")["avg_reply_hours"])
        with patch("atelier.crm.now", return_value=deadline(t, 2.5)):
            a = apply(a, "follow", days=3)
            self.assertEqual(a["due"], deadline(t, 74.5))
        with patch("atelier.crm.now", return_value=deadline(t, 52)):
            sample = apply(a, "sample", days=2)
            self.assertEqual(sample["due"], deadline(t, 100))
            closed = apply(sample, "won")
            self.assertEqual(closed["stage"], "won")
            self.assertIsNone(closed["due"])
            self.assertEqual(
                [r["step"] for r in closed["touches"]],
                ["模拟成交", "确认打样", "登记跟进", "审核答复"],
            )
            v = metrics("jewel", "manager")
            self.assertEqual(
                (v["total"], v["in_flight"], v["reviewed"], v["contacted"], v["won"], v["rate"]),
                (2, 0, 1, 1, 1, 50),
            )
            self.assertEqual(v["avg_reply_hours"], 2.5)
            self.assertEqual(v["language"]["ja"], 1)
            self.assertEqual(v["channel"]["partner"], 1)

    def test_withdrawal_clears_text_and_cannot_be_replayed(self):
        req = request()
        uid = capture("jewel", req)["id"]
        row = one("jewel", uid, "sales")
        a = action(row, memo="撤回测试专用文字")
        ready = update("jewel", uid, a, "sales")
        archived = apply(apply(ready, "follow", days=2), "won")
        self.rejected("review", apply, archived, "erase", checked=False)
        out = apply(archived, "erase")
        self.assertEqual(
            (
                out["prompt"],
                out["reply"],
                out["advice"],
                out["touches"],
                out["actions"],
                out["consent"],
            ),
            ("", "", {}, [], {}, False),
        )
        self.assertNotIn("撤回测试专用文字", str(out))
        self.assertEqual(len(out["history"]), 5)
        self.assertEqual(inbox("jewel", "sales"), [])
        self.assertIsNone(metrics("jewel", "sales")["rate"])
        self.rejected("erased", capture, "jewel", req)
        self.assertEqual(update("jewel", uid, a, "sales"), out)
        with unit() as db:
            for row in db.iterdump():
                self.assertNotIn(req.question, row)
                self.assertNotIn("撤回测试专用文字", row)
