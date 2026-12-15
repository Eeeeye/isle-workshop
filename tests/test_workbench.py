import json
import math
import unittest
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

from pydantic import ValidationError

from atelier import core, workbench
from atelier.core import Problem, unit
from atelier.layout import gap, spacing
from atelier.pattern import FINISH, MOTIFS, Idea, Reference, geometry, select_style, vector
from atelier.standards import CASES, EQUIPMENT, PRODUCTS, assess, proof, validate_caps
from atelier.workbench import (
    Draft,
    Review,
    Setup,
    one,
    preview,
    require_approved,
    review,
    shop,
    update,
)
from tools.openapi import schema

from .sample import StoreCase


class Patterns(unittest.TestCase):
    def test_both_inputs_trigger_changes(self):
        examples = {
            "靛蓝色的浪花，几何折线": ("current", "cobalt"),
            "白色的海鸥": ("wing", "opal"),
            "紫色云雾": ("cloud", "lilac"),
            "金色星芒": ("star", "amber"),
            "翠绿竹叶": ("bud", "lagoon"),
            "红色莲花": ("lotus", "ruby"),
        }
        for text, expected in examples.items():
            result = select_style(Idea(prompt=text))
            self.assertEqual((result["motif"], result["palette"]), expected)
        for motif, entry in MOTIFS.items():
            ref = Reference(
                rgb=[200, 52, 63], profile=entry["profile"], permission=True, source="原创草图"
            )
            result = select_style(Idea(reference=ref))
            self.assertEqual((result["motif"], result["palette"]), (motif, "ruby"))
        self.assertEqual(select_style(Idea(prompt="十一瓣荷花"))["petals"], 11)

    def test_reference_rights_and_privacy(self):
        good = {
            "rgb": [15, 80, 98],
            "profile": [0.9, 0.4, 0.2],
            "permission": True,
            "source": "自绘海面",
        }
        for mod in (
            {"permission": False},
            {"profile": [0.5, -1, 0.2]},
            {"source": "name@invalid.example"},
            {"rgb": [256, 0, 0]},
        ):
            with self.assertRaises(Problem):
                select_style(Idea(reference=Reference(**{**good, **mod})))
        with self.assertRaises(ValidationError):
            Reference(**good, pixels="unsupported")
        for text in ("<bad>", "不留 12345678", "", "https://invalid.example"):
            with self.assertRaises(Problem):
                select_style(Idea(prompt=text))

    def test_paths_have_cyclic_separation_and_safe_export(self):
        for m in MOTIFS:
            for finish in FINISH:
                for v in (0, 2):
                    style = select_style(Idea(motif=m, finish=finish, variant=v, prompt="原创"))
                    svg = vector(style)
                    self.assertNotIn("原创", svg)
                    self.assertEqual(ET.fromstring(svg).attrib["viewBox"], "-100 -100 200 200")
                    paths = geometry(style)
                    self.assertEqual(len(paths), style["petals"])
                    self.assertTrue(
                        all(math.hypot(x, y) < 91 for part in paths for x, y in part["vertices"])
                    )
                    bound = spacing("pendant", style, 34)
                    self.assertGreater(bound, 0)
                    for a, b in zip(paths, paths[1:] + paths[:1], strict=True):
                        # Vertex samples furnish an independent upper bound on contour clearance.
                        d = min(math.dist(p, q) for p in a["vertices"] for q in b["vertices"])
                        self.assertLessEqual(bound, d * 34 / 200)

    def test_crossing_edges_and_segment_interior(self):
        self.assertEqual(gap([(0, 0), (2, 2), (3, 1)], [(1, 0), (0, 1), (1, 3)]), 0)
        self.assertEqual(gap([(0, -1), (4, 0), (0, 0)], [(1, 1), (2, 2), (4, 4)]), 1)
        self.assertEqual(gap([(0, 1), (0, 0), (1, 0)], [(0, 1), (0, 0), (-1, 0)]), 0)

    def test_reproducible_design_migration(self):
        base = Idea(prompt="青绿竹叶")
        first = select_style(base)
        self.assertEqual(select_style(base), first)
        changed = select_style(base.model_copy(update={"finish": "facet", "palette": "ruby"}))
        self.assertEqual(changed["motif"], first["motif"])
        self.assertNotEqual(vector(changed), vector(first))


class Standards(unittest.TestCase):
    def test_annotated_cases(self):
        states = proof()
        self.assertGreaterEqual(len(states), 18)
        self.assertEqual(len({r["id"] for r in states}), len(states))
        self.assertGreaterEqual(sum(bool(r["expected"]) for r in states), 10)
        for row in states:
            self.assertEqual(row["observed"], row["expected"], row["id"])
            self.assertEqual(len(row["analogy"]["neighbors"]), 3)

    def test_same_dimensions_different_ornament(self):
        for kind in PRODUCTS:
            a, b = [r for r in CASES if r["kind"] == kind and r["id"][-1] in "89"]
            self.assertEqual(a["measure"], b["measure"])
            gaps = []
            for row in (a, b):
                hit = assess(
                    kind,
                    row["measure"],
                    EQUIPMENT[row["workshop"]],
                    style=select_style(Idea(kind=kind, prompt=row["prompt"])),
                )
                self.assertEqual(hit["failed"], row["expected"])
                gaps.append(hit["analogy"]["spacing"])
            self.assertGreater(gaps[1], gaps[0])

    def test_changed_machine_and_exact_boundary(self):
        dims = {**PRODUCTS["pendant"]["defaults"], "line": 0.14}
        self.assertEqual(assess("pendant", dims, EQUIPMENT["J1"])["failed"], ["chase_line"])
        self.assertTrue(assess("pendant", dims, EQUIPMENT["J2"])["feasible"])
        dims = {**PRODUCTS["case"]["defaults"], "tenon": 3.36}
        self.assertTrue(assess("case", dims, EQUIPMENT["W1"])["feasible"])
        bad = assess("case", {**dims, "tenon": 3.359}, EQUIPMENT["W1"])
        self.assertEqual(bad["failed"], ["joint_min"])
        self.assertEqual(bad["checks"][1]["proposal"], 3.36)

    def test_repair_keeps_decimal_on_safe_side(self):
        dims = {**PRODUCTS["case"]["defaults"], "stock": 15.778, "depth": 8, "tenon": 1}
        report = assess("case", dims, EQUIPMENT["W1"])
        self.assertEqual(report["failed"], ["joint_min", "carve_depth"])
        for row in report["checks"]:
            if not row["ok"]:
                self.assertTrue(row["reason"] and row["change"])
                dims[row["field"]] = row["proposal"]
        self.assertTrue(assess("case", dims, EQUIPMENT["W1"])["feasible"])

    def test_cross_kind_missing_and_impossible_caps(self):
        w = EQUIPMENT["W1"]
        vals = PRODUCTS["case"]["defaults"]
        for v in (
            {},
            {**vals, "depth": math.nan},
            {**vals, "line": -1},
            {**vals, "stock": 17.2501},
        ):
            with self.assertRaises(Problem):
                assess("case", v, w)
        with self.assertRaises(Problem):
            assess("case", vals, EQUIPMENT["J1"])
        for patch in ({"lowRatio": 0.42}, {"maxCarveRatio": 1}, {"travel": 0}):
            with self.assertRaises(Problem):
                validate_caps(w, {**w["caps"], **patch})

    def test_api_schema_is_exported(self):
        self.assertEqual(json.loads(schema()), json.loads((core.ROOT / "openapi.json").read_text()))


class ReviewFlow(StoreCase):
    def test_three_variants_and_saved_shape(self):
        form = Draft(
            idea=Idea(prompt="归羽", variant=9999),
            workshop="J2",
            measures=PRODUCTS["pendant"]["defaults"],
        )
        data = preview(form)
        self.assertEqual([t["variant"] for t in data["variants"]], [9999, 0, 1])
        self.assertEqual(len({t["svg"] for t in data["variants"]}), 3)
        row = workbench.save(form, "buyer")
        self.assertEqual(row["style"]["stamp"], data["visual"]["stamp"])
        self.assertEqual(workbench.download(row["id"]).body.decode(), data["visual"]["svg"])

    def test_roles_and_rereview(self):
        with self.assertRaises(Problem):
            self.make(actor="reviewer")
        row = self.make()
        item = Review(decision="approved", stamp=row["style"]["stamp"], note="复核通过")
        with self.assertRaises(Problem):
            review(row["id"], item, "designer")
        with self.assertRaises(Problem):
            review(row["id"], item.model_copy(update={"stamp": "0" * 12}), "reviewer")
        with unit() as conn, self.assertRaises(Problem):
            require_approved(conn, row["id"])
        self.approve(row)
        with self.assertRaises(Problem):
            self.approve(row)
        self.assertEqual([r["event"] for r in one(row["id"])["history"]], ["初判完成", "复核通过"])

    def test_blocked_and_returned_remain_locked(self):
        row = self.make(dims={**PRODUCTS["pendant"]["defaults"], "wall": 0.2})
        with self.assertRaises(Problem):
            self.approve(row)
        pending = self.make()
        review(
            pending["id"],
            Review(decision="revise", stamp=pending["style"]["stamp"], note="建议减少刀路"),
            "reviewer",
        )
        with unit() as c:
            for uid in (row["id"], pending["id"]):
                with self.assertRaises(Problem):
                    require_approved(c, uid)

    def test_version_change_cannot_authorize_prior_work(self):
        accepted = self.approved()
        pending = self.make()
        with unit() as c:
            w = shop(c, "J1")
        setup = Setup(revision=w["revision"], caps={**w["caps"], "minTool": 0.33}, note="更换刀具")
        update("J1", setup, "manager")
        with self.assertRaises(Problem):
            update("J1", setup, "manager")
        self.assertEqual(self.make()["status"], "blocked")
        self.assertTrue(one(accepted["id"])["outdated"])
        with unit() as conn, self.assertRaises(Problem):
            require_approved(conn, accepted["id"])
        with self.assertRaises(Problem):
            self.approve(pending)
        self.assertEqual(workbench.revisions("J1")[0]["data"]["changed"], {"minTool": [0.2, 0.33]})

    def test_two_people_try_to_review_same_record(self):
        record = self.make()

        def attempt(i):
            try:
                return self.approve(record)["status"]
            except Problem as ex:
                return ex.key

        with ThreadPoolExecutor(4) as ex:
            self.assertEqual(
                sorted(ex.map(attempt, range(4))), ["approved", "state", "state", "state"]
            )
