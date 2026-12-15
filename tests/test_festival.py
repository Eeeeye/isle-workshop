import unittest
from unittest.mock import patch

from atelier.jury import RULES, SAMPLE, rank, read_sheet


class Jury(unittest.TestCase):
    def setUp(self):
        self.rows = read_sheet(SAMPLE)
        self.first = [r for r in self.rows if r["entry"] == "C-01"]

    def test_fair_shortlist_with_two_workshop_gates(self):
        records = rank(self.rows)
        self.assertEqual(records, rank(list(reversed(self.rows))))
        a, b, c, d = records
        self.assertEqual((a["valid"], a["recused"], a["points"], c["points"]), (3, 1, 88.55, 87.15))
        self.assertEqual(
            [x["next_step"] for x in records], ["试样候选", "暂缓", "试样候选", "暂缓"]
        )
        self.assertIsNone(b["points"])
        self.assertIsNone(d["points"])
        self.assertEqual(d["hold"], [RULES["flags"]["prototype"]])

    def test_eligibility_and_anonymity(self):
        one = self.first[0]
        for change in (
            dict(entry="实名信息"),
            dict(judge="anonymous"),
            dict(story="101"),
            dict(use="-1"),
            dict(craft=""),
            dict(recused="1"),
            dict(display="y"),
        ):
            with self.assertRaises(ValueError):
                rank([one | change])
        for added in (
            one,
            one | dict(judge="R7", track="case"),
            one | dict(judge="R5", prototype="0"),
        ):
            with self.assertRaises(ValueError):
                rank(self.first + [added])

    def test_judge_count_and_ties(self):
        self.assertEqual(rank(self.first[1:])[0]["next_step"], "暂缓")
        blocked = [r | dict(display="0") for r in self.first]
        self.assertIsNone(rank(blocked)[0]["points"])
        peers = [r | dict(entry="C-09") for r in self.first]
        self.assertEqual([v["next_step"] for v in rank(self.first + peers)], ["同分复议"] * 2)
        lower = [r | dict(story="81") for r in peers if r["recused"] == "0"]
        self.assertEqual(rank(self.first + lower)[1]["next_step"], "候补")

    def test_no_qualified_entry_and_bad_settings(self):
        low = [r | dict.fromkeys(RULES["weights"], "50") for r in self.first[:3]]
        self.assertEqual(rank(low)[0]["next_step"], "暂缓")
        with patch.dict(RULES["weights"], {"craft": 0}), self.assertRaises(ValueError):
            rank(low)
