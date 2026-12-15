import datetime as dt

from pydantic import ValidationError

from atelier.core import Problem, day, unit
from atelier.pattern import MOTIFS, Idea, Reference
from atelier.rights import (
    POLICY,
    Grant,
    Moderation,
    Query,
    Register,
    allowed,
    clean,
    detail,
    inventory,
    moderate,
    production_right,
    register,
    search,
    seed,
)
from atelier.standards import PRODUCTS
from atelier.workbench import Draft, preview, save

from .sample import StoreCase


def permit(**changes):
    return Grant(**{**POLICY["samples"][0]["license"], "certificate": "DOC-TEST-ALPHA", **changes})


def accept(row, decision="valid"):
    return moderate(
        row["id"],
        Moderation(
            decision=decision,
            checked=True,
            note="对照演练图册与依据，核对主体用途和期限",
            version=row["version"],
        ),
        "publisher",
    )


class ArtRegister(StoreCase):
    def setUp(self):
        super().setUp()
        with unit(True) as c:
            seed(c)

    def register(self, row, **kwargs):
        return register(
            Register(
                design=row["id"],
                title="码头的浪花",
                summary="自绘港口设计图",
                permit=permit(**kwargs),
            ),
            "editor",
        )

    def test_missing_fields_are_rejected(self):
        full = permit().model_dump()
        for field in POLICY["registry"]:
            with self.subTest(field=field), self.assertRaises(ValidationError):
                Grant(**{k: v for k, v in full.items() if k != field})
        for changes in (
            {"source": " "},
            {"uses": []},
            {"holder": " "},
            {"certificate": "...--"},
            {"kinds": []},
        ):
            with self.assertRaises(ValidationError):
                permit(**changes)
        for changes in (
            {"uses": ["unknown", "display"]},
            {"kinds": ["toy"]},
            {"uses": ["display", "display"]},
            {"uses": ["custom"]},
            {"territory": "unknown"},
            {"start": "2026-02-31"},
            {"end": "2024-01-01"},
        ):
            with self.assertRaises(Problem):
                clean(permit(**changes))

    def test_modal_ranking_and_usage_filter(self):
        self.assertEqual(search(Query(text="莲花"))[0]["id"], "A-BASE-02")
        cloud = Reference(
            rgb=[147, 91, 177],
            profile=MOTIFS["cloud"]["profile"],
            source="自绘样稿",
            permission=True,
        )
        self.assertEqual(search(Query(reference=cloud))[0]["id"], "A-BASE-06")
        self.assertNotIn(
            "A-BASE-06", {r["id"] for r in search(Query(use="adapt", reference=cloud))}
        )
        self.assertEqual(len(search(Query(use="limited"))), 4)
        self.assertNotIn("A-BASE-03", {r["id"] for r in search(Query(market="overseas"))})
        with self.assertRaises(Problem):
            search(Query(reference=cloud.model_copy(update={"permission": False})))

    def test_effective_dates_and_territory(self):
        g = clean(permit(territory="local"), as_of=dt.date(2026, 1, 1))
        row = {"state": "valid", "permit": g}
        start = dt.date(2025, 1, 1)
        end = dt.date(2099, 12, 31)
        for a in (start, end):
            self.assertTrue(allowed(row, "display", as_of=a))
        self.assertFalse(allowed(row, "display", market="overseas"))
        self.assertFalse(allowed(row, "display", as_of=start - dt.timedelta(days=1)))
        self.assertFalse(allowed(row, "display", as_of=end + dt.timedelta(days=1)))
        self.assertFalse(allowed(row, "display", through=end + dt.timedelta(days=1)))

    def test_approval_and_revocation(self):
        draft = self.make()
        with self.assertRaises(Problem):
            self.register(draft)
        r = self.register(self.approve(draft))
        self.assertEqual(r["state"], "pending")
        with self.assertRaises(Problem):
            self.register(draft)
        self.assertEqual(len(search(Query())), 6)
        valid = accept(r)
        self.assertEqual(len(search(Query())), 7)
        with self.assertRaises(Problem):
            accept(r)
        accept(valid, "revoked")
        self.assertEqual(len(search(Query())), 6)
        with unit(True) as c:
            seed(c)
        self.assertEqual(len(inventory("editor")), 7)
        self.assertIsNone(detail(r["id"], "publisher")["svg"])
        with self.assertRaises(Problem):
            inventory("buyer")

    def test_display_only_and_indirect_resale(self):
        d = Draft(
            idea=Idea(prompt="海浪"),
            measures=PRODUCTS["pendant"]["defaults"],
            workshop="J1",
            source_asset="A-BASE-06",
        )
        with self.assertRaises(Problem):
            preview(d)
        record = self.approved(asset="A-BASE-05")
        self.assertEqual(record["style"]["provenance"], "A-BASE-05")
        with unit() as c:
            self.assertTrue(production_right(c, record, "custom", "local")["asset"])
            with self.assertRaises(Problem):
                production_right(c, record, "limited", "local")
        with self.assertRaises(Problem):
            self.register(record)

    def test_upload_reference_alone_never_implies_manufacturing(self):
        ref = Reference(
            rgb=[80, 164, 199], profile=[0.52, 0.8, 0.72], permission=True, source="自绘参考图冊"
        )
        d = Draft(
            idea=Idea(prompt="莲花", reference=ref),
            measures=PRODUCTS["pendant"]["defaults"],
            workshop="J1",
        )
        row = self.approve(save(d, "buyer"))
        with unit() as c, self.assertRaises(Problem):
            production_right(c, row, "custom", "local")
        proposal = self.register(row, end=(day() + dt.timedelta(days=5)).isoformat())
        with unit() as c, self.assertRaises(Problem):
            production_right(c, row, "custom", "local")
        accepted = accept(proposal)
        with unit() as c:
            self.assertEqual(production_right(c, row, "custom", "local")["asset"], accepted["id"])
            with self.assertRaises(Problem):
                production_right(c, row, "custom", "local", day() + dt.timedelta(days=6))
