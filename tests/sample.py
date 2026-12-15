"""Temporary SQLite stores are independent of the demonstration volume."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from atelier import core
from atelier.pattern import Idea
from atelier.standards import PRODUCTS
from atelier.workbench import Draft, Review, review, save


class StoreCase(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        replacement = patch.object(core, "STORE", Path(work.name))
        replacement.start()
        self.addCleanup(replacement.stop)
        core.init()

    def make(
        self, kind="pendant", actor="designer", shop=None, prompt="八瓣莲花", dims=None, asset=None
    ):
        prod = PRODUCTS[kind]
        return save(
            Draft(
                idea=Idea(kind=kind, prompt=prompt),
                measures=prod["defaults"] if dims is None else dims,
                workshop=shop or prod["workshop"],
                source_asset=asset,
            ),
            actor,
        )

    def approve(self, d):
        return review(
            d["id"],
            Review(
                decision="approved",
                stamp=d["style"]["stamp"],
                note="核对版型与工位参数，允许模拟打样",
            ),
            "reviewer",
        )

    def approved(self, *args, **kwargs):
        return self.approve(self.make(*args, **kwargs))
