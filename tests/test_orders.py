import datetime as dt
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from atelier.core import Problem, code, day, unit
from atelier.editions import MODES, Agreement, Offer, confirm, publish
from atelier.editions import detail as edition
from atelier.ledger import apportion, post
from atelier.orders import ACTIONS, Buy, Change, Close, buy, change, close, detail, orders, record
from atelier.rights import detail as art
from atelier.rights import seed
from atelier.workbench import Setup, shop, update

from .sample import StoreCase
from .test_rights import accept


class Money(unittest.TestCase):
    def test_all_small_totals_and_fractional_cents(self):
        for m in MODES.values():
            for n in (*range(1, 1201), 12239, 865685, 100000000):
                options = m["shares"]
                parts = apportion(n, options)
                self.assertEqual(sum(parts.values()), n)
                self.assertEqual(parts, apportion(n, dict(reversed(list(options.items())))))
                for key, amount in parts.items():
                    self.assertLess(abs(10000 * amount - n * options[key]), 10000)
        self.assertEqual(apportion(1, {"a": 5000, "b": 5000}), {"a": 1, "b": 0})

    def test_invalid_rates(self):
        for v in ({}, {"a": 9999}, {"a": 0, "b": 10000}, {"a": 10001, "b": -1}):
            with self.assertRaises(Problem):
                apportion(9, v)
        for v in (True, 1.2, -77, 0):
            with self.assertRaises(Problem):
                apportion(v, {"a": 10000})


class Production(StoreCase):
    def setUp(self):
        super().setUp()
        with unit(True) as c:
            seed(c)

    def offer(self, mode="custom", kind="pendant", asset=None, **params):
        who = MODES[mode]["owner"]
        d = self.approved(kind, who, asset=asset)
        values = {
            "design": d["id"],
            "mode": mode,
            "title": "海岛系列",
            "unit_price": 38907,
            "goal": 2 if mode == "presale" else 1,
            "capacity": 1 if mode == "custom" else 4,
            "lead": 15,
            "token": code("K"),
            "agreed": True,
            "close_date": day().isoformat() if mode == "presale" else None,
        }
        return publish(Offer(**{**values, **params}), who)

    def limited(self, n=4):
        e = self.offer("limited", capacity=n)
        note = Agreement(note="工厂核实联名数量和样稿", approved=True, version=e["ver"])
        return confirm(e["id"], note, "factory")

    def request(self, e, qty=1):
        return Buy(edition=e["id"], version=e["ver"], quantity=qty, token=code("K"), agreed=True)

    def order(self, e, qty=1):
        return buy(self.request(e, qty), "buyer")

    def action(self, row, op, actor=None, **kwargs):
        body = Change(
            action=op, revision=row["rev"], note="工艺演练核验记录", token=code("K"), **kwargs
        )
        return change(row["id"], body, actor or ACTIONS[op][1])

    def attempt(self, fn):
        try:
            return fn()
        except Problem as exc:
            return exc.key

    def test_custom_lifecycle_rework_and_balance(self):
        e = self.offer(kind="case")
        row = self.order(e)
        self.assertEqual(row["balances"], {"buyer": -38907, "held": 38907})
        self.assertEqual(row["due"], (day() + dt.timedelta(days=15)).isoformat())
        with self.assertRaises(Problem):
            self.action(row, "ticket", actor="factory")
        r = self.action(row, "ticket")
        self.assertEqual(r["ticket"]["snapshot"], row["snapshot"])
        self.assertEqual(r["ticket"]["operations"], ["榫卯", "雕刻", "表面处理"])
        with self.assertRaises(Problem):
            self.action(r, "assign", workcell="J1")
        r = self.action(r, "assign", workcell="W1")
        r = self.action(r, "inspect")
        with self.assertRaises(Problem):
            self.action(r, "pass", passed=["fit", "relief"])
        r = self.action(r, "fail", passed=["fit", "relief"])
        self.assertEqual(r["checks"][0]["failed"], ["surface"])
        with self.assertRaises(Problem):
            self.action(r, "ship", tracking="SIM-ISLE")
        r = self.action(r, "inspect")
        r = self.action(r, "pass", passed=["surface", "fit", "relief"])
        self.assertEqual(len(r["checks"]), 2)
        r = self.action(r, "ship", tracking="SIM-ISLE")
        with self.assertRaises(Problem):
            self.action(r, "settle")
        r = self.action(r, "accept")
        r = self.action(r, "settle")
        self.assertEqual(r["status"], "settled")
        self.assertEqual(r["snapshot"], row["snapshot"])
        self.assertEqual(r["ledger"][0]["cents"], sum(p["cents"] for p in r["ledger"][1:]))
        self.assertEqual(sum(r["balances"].values()), 0)
        self.assertEqual(r["balances"]["held"], 0)
        self.assertEqual(r["available"], [])
        with self.assertRaises(Problem):
            self.action(r, "dispute")
        with unit(True) as c, self.assertRaises(Problem):
            post(c, r["id"], "refund", 38907)
        with unit(True) as c, self.assertRaises(sqlite3.IntegrityError):
            c.execute("UPDATE entries SET cents=5")
        with unit(True) as c, self.assertRaises(sqlite3.IntegrityError):
            c.execute("DELETE FROM entries")

    def test_duplicate_request_and_conflict_on_reuse(self):
        e = self.offer()
        msg = self.request(e)
        order = buy(msg, "buyer")
        self.assertEqual(buy(msg, "buyer")["id"], order["id"])
        self.assertEqual(len(orders()), 1)
        self.assertEqual(len(detail(order["id"])["ledger"]), 1)
        with self.assertRaises(Problem):
            buy(msg.model_copy(update={"quantity": 2}), "buyer")
        event = Change(token=code("K"), action="ticket", revision=1, note="规格与工艺复核通过")
        r = change(order["id"], event, "manager")
        again = change(order["id"], event, "manager")
        self.assertEqual(r["ticket"], again["ticket"])
        self.assertEqual(len(again["history"]), 2)
        with self.assertRaises(Problem):
            change(order["id"], event.model_copy(update={"note": "不同描述"}), "manager")

    def test_funded_threshold_and_cancelled_order(self):
        e = self.offer("presale")
        x = self.order(e)
        self.assertEqual(x["status"], "gathering")
        with self.assertRaises(Problem):
            self.action(x, "ticket")
        x = self.action(x, "dispute")
        y = self.order(e)
        self.assertEqual(y["status"], "gathering")
        x = self.action(x, "refund")
        self.assertEqual(edition(e["id"])["allocated"], 1)
        self.assertEqual(x["balances"], {"buyer": 0, "held": 0})
        z = self.order(e)
        self.assertEqual(z["status"], "reserved")
        self.assertEqual(detail(y["id"])["status"], "reserved")
        self.assertTrue(edition(e["id"])["released"])

    def test_deadline_refunds_unfilled_and_disputed(self):
        e = self.offer("presale", goal=4)
        a = self.order(e)
        b = self.action(self.order(e), "dispute")
        form = Close(note="识别到未达起订量")
        with self.assertRaises(Problem):
            close(e["id"], form, "manager")
        with patch("atelier.orders.day", return_value=day() + dt.timedelta(days=1)):
            with self.assertRaises(Problem):
                self.order(e)
            self.assertEqual(close(e["id"], form, "manager")["stage"], "expired")
            with self.assertRaises(Problem):
                close(e["id"], form, "manager")
        for row in (a, b):
            got = detail(row["id"])
            self.assertEqual(got["status"], "refunded")
            self.assertEqual(got["balances"]["held"], 0)
            self.assertEqual(len(got["ledger"]), 2)

    def test_dispute_holds_until_resolution(self):
        e = self.offer()
        row = self.action(self.order(e), "ticket")
        hold = self.action(row, "dispute")
        self.assertEqual(hold["prior"], "ticketed")
        with self.assertRaises(Problem):
            self.action(hold, "assign", workcell="J1")
        resumed = self.action(hold, "resume")
        self.assertEqual(resumed["ticket"], row["ticket"])
        used = self.action(resumed, "assign", workcell="J1")
        stopped = self.action(used, "dispute")
        refunded = self.action(stopped, "refund")
        self.assertEqual(refunded["status"], "refunded")
        self.assertEqual(sum(refunded["balances"].values()), 0)
        with self.assertRaises(Problem):
            self.action(refunded, "settle")

    def test_limited_requires_partner_and_void_never_reissued(self):
        e = self.offer("limited")
        with self.assertRaises(Problem):
            self.order(e)
        msg = Agreement(approved=True, version=e["ver"], note="工位已确认")
        with self.assertRaises(Problem):
            confirm(e["id"], msg, "designer")
        e = confirm(e["id"], msg, "factory")
        first = self.order(e, 2)
        self.assertEqual([n["serial"] for n in first["numbers"]], [1, 2])
        self.assertEqual(record(e["id"], 1)["archive"], first["snapshot"])
        self.action(self.action(first, "dispute"), "refund")
        self.assertTrue(record(e["id"], 1)["voided"])
        self.assertEqual(self.order(e)["numbers"][0]["serial"], 3)
        with self.assertRaises(Problem):
            self.order(e, 2)

    def test_serial_concurrency(self):
        e = self.limited(3)

        def book(_):
            return self.attempt(lambda: self.order(e)["numbers"][0]["serial"])

        with ThreadPoolExecutor(max_workers=8) as ex:
            results = list(ex.map(book, range(12)))
        self.assertEqual(results.count("stock"), 9)
        self.assertEqual(sorted(x for x in results if type(x) is int), [1, 2, 3])
        self.assertEqual(len(orders()), 3)
        self.assertEqual(edition(e["id"])["allocated"], 3)

    def test_stale_revision_and_illegal_transition(self):
        row = self.order(self.offer())
        for op in ("ship", "settle", "assign", "inspect", "pass", "refund", "accept"):
            with self.assertRaises(Problem):
                self.action(row, op)
        newer = self.action(row, "ticket")
        with self.assertRaises(Problem):
            self.action(row, "dispute")
        self.assertEqual(detail(row["id"])["rev"], newer["rev"])

    def test_revoked_license_halts_order_and_keeps_refund_path(self):
        e = self.offer(asset="A-BASE-02")
        row = self.order(e)
        self.assertEqual(row["frozen"]["license"]["asset"], "A-BASE-02")
        self.assertTrue(edition(e["id"])["image"])
        accept(art("A-BASE-02", "publisher"), "revoked")
        self.assertIsNone(edition(e["id"])["image"])
        self.assertEqual(detail(row["id"])["snapshot"], row["snapshot"])
        with self.assertRaises(Problem):
            self.action(row, "ticket")
        self.assertEqual(self.action(self.action(row, "dispute"), "refund")["status"], "refunded")
        with self.assertRaises(Problem):
            self.order(e)

    def test_machine_change_blocks_dispatch(self):
        e = self.offer()
        row = self.action(self.order(e), "ticket")
        with unit() as c:
            w = shop(c, "J1")
        update(
            "J1",
            Setup(caps={**w["caps"], "maxGem": 5.8}, revision=w["revision"], note="工位重新校准"),
            "manager",
        )
        with self.assertRaises(Problem):
            self.action(row, "assign", workcell="J1")
        self.assertEqual(detail(row["id"])["ticket"]["revision"], w["revision"])
