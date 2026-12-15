"""Rehearse the publication package without consulting the operational database."""

import csv
import json
from io import BytesIO, StringIO
from unittest import TestCase
from zipfile import ZipFile

from atelier.call_kit import DOCUMENTS, archive
from atelier.festival import call_materials
from atelier.jury import RULES, rank


class OfflineKit(TestCase):
    def setUp(self):
        self.delivery = call_materials()
        self.z = ZipFile(BytesIO(self.delivery.body))
        self.addCleanup(self.z.close)

    def test_download_is_repeatable_and_offline(self):
        self.assertEqual(self.delivery.media_type, "application/zip")
        self.assertEqual(
            self.delivery.headers["content-disposition"], 'attachment; filename="coastal-call.zip"'
        )
        self.assertEqual(self.delivery.body, archive())
        self.assertIsNone(self.z.testzip())
        self.assertEqual(self.z.namelist(), sorted((*DOCUMENTS, "ballot.csv")))
        self.assertEqual(len(self.z.namelist()), 11)
        text = self.z.read("brief.html").decode()
        for token in (
            'lang="en"',
            'lang="zh-CN"',
            "掌心与波纹",
            "The space in the grain",
            "报名尚未开放",
            "@page",
        ):
            self.assertIn(token, text)
        self.assertNotRegex(text, r"(?i)<(?:script|form|iframe)|(?:src|href)=[\"'](?!#)")
        for name in self.z.namelist():
            self.assertNotRegex(
                self.z.read(name).decode(), r"(?i)屿造|sponsor|赞助|@[^\s]{1,90}\.(com|cn)"
            )

    def test_public_sheet_and_blank_records(self):
        self.assertEqual(json.loads(self.z.read("rules.json")), RULES)
        rows = list(csv.DictReader(StringIO(self.z.read("jury-example.csv").decode())))
        self.assertEqual([r["points"] for r in rank(rows)], [88.55, None, 87.15, None])
        for n in ["production", "publicity", "permissions", "ballot", "appeals"]:
            blank = list(csv.reader(StringIO(self.z.read(n + ".csv").decode())))
            self.assertEqual(len(blank), 1)
            self.assertEqual(len(blank[0]), len(set(blank[0])))
            self.assertIn("entry", blank[0])
            self.assertGreaterEqual(len(blank[0]), 10)
            if n == "ballot":
                self.assertEqual(blank[0], list(rows[0]))
