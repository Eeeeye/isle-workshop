"""Export only the public teaching cases and generate a cross-language check set."""

import json
import shutil
from decimal import Decimal

from atelier.call_kit import archive
from atelier.core import ROOT
from atelier.layout import gap_in_viewbox
from atelier.pattern import Idea, presentation, select_style
from atelier.standards import CASES, EQUIPMENT, PRODUCTS, PROJECTION, RULES, assess

from .records import prepare_records
from .sampler import model
from .sampler import results as design_results

STAGE = ROOT / "work"
PAGES = ROOT / "docs" / "reader"


def write(name, data):
    (STAGE / name).write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf8"
    )


def trials(row, style):
    kind = row["kind"]
    for site, shop in EQUIPMENT.items():
        if shop["kind"] != kind:
            continue
        values = row["measure"]
        probes = [values]
        for field in PRODUCTS[kind]["specs"]:
            lo, hi = field["min"], field["max"]
            mid = (Decimal(str(lo)) + Decimal(str(hi))) / 2
            for value in (lo, float(mid), hi):
                probes.append({**values, field["key"]: value})
        for sample in probes:
            report = assess(kind, sample, shop, style=style)
            yield dict(
                id=row["id"],
                workshop=site,
                measures=sample,
                checks=[
                    [x["id"], x["value"], x["bound"], x["ok"], x["proposal"]]
                    for x in report["checks"]
                ],
            )


def prepare():
    STAGE.mkdir(exist_ok=True)
    PAGES.mkdir(exist_ok=True)
    for f in ("inlet.webp", "isle-inscriptions.woff2", "OFL.txt", "seal.svg"):
        shutil.copyfile(ROOT / "assets" / "studio" / f, PAGES / f)
    for f in ("cover.webp", "accessible.vtt"):
        shutil.copyfile(ROOT / "assets" / "tide" / f, PAGES / f)
    (PAGES / "coastal-call.zip").write_bytes(archive())
    prepare_records()
    write("studio-model.json", model())
    write("studio-probes.json", list(design_results()))
    specimens = {}
    results = []
    for row in sorted(CASES, key=lambda r: r["id"]):
        style = select_style(Idea(kind=row["kind"], prompt=row["prompt"]))
        clearance = gap_in_viewbox(
            *(style[k] for k in ("motif", "finish", "phase", "variant", "petals"))
        )
        specimens[row["id"]] = dict(**row, visual=presentation(style), distance=clearance)
        results.extend(trials(row, style))
    write(
        "reader.json",
        dict(
            samples=specimens,
            products=PRODUCTS,
            shops=EQUIPMENT,
            rules=RULES,
            projection=PROJECTION,
        ),
    )
    write("probes.json", results)
    print(len(specimens), "designs", len(results), "probes")


if __name__ == "__main__":
    prepare()
