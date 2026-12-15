"""Local HTTP checks. Run only on an isolated review volume."""

import os

from . import cinema, commerce, festival_handoff, trade
from .http_client import call


def inspect():
    catalog = call("/api/catalog")
    assert len(catalog["fixtures"]) >= 18
    assert len(catalog["workshops"]) == 4
    assert len(catalog["rules"]) == 12
    expected = call("/api/proof")
    assert all(x["consistent"] for x in expected)
    for row in catalog["fixtures"]:
        payload = {
            "idea": {"kind": row["kind"], "prompt": row["prompt"]},
            "workshop": row["workshop"],
            "measures": row["measure"],
        }
        page = call("/api/preview", payload)
        assert page["report"]["failed"] == row["expected"], row["id"]
        assert len(page["variants"]) == 3
        assert all(r["change"] and r["reason"] for r in page["report"]["checks"] if not r["ok"])
    blank = {
        "idea": {"kind": "pendant", "prompt": "海浪"},
        "measures": catalog["products"]["pendant"]["defaults"],
        "workshop": "J1",
    }
    assert call("/api/preview", {**blank, "raw_picture": "omitted"}, status=422)["code"] == "shape"
    assert (
        call("/api/preview", {**blank, "idea": {"prompt": "demo@invalid.example"}}, status=422)[
            "code"
        ]
        == "privacy"
    )
    assert (
        call("/api/preview", {**blank, "idea": {"prompt": "x" * 66000}}, status=413)["code"]
        == "size"
    )
    call("/api/designs", blank, "reviewer", status=403)
    bad = call(
        "/api/designs", {**blank, "measures": {**blank["measures"], "wall": 0.32}}, status=201
    )
    assert bad["status"] == "blocked"
    note = {"decision": "approved", "note": "细节与工位检查完成", "stamp": bad["style"]["stamp"]}
    call("/api/designs/" + bad["id"] + "/review", note, "reviewer", status=409)
    draft = call("/api/designs", blank, "buyer", status=201)
    link = "/api/designs/" + draft["id"]
    note["stamp"] = draft["style"]["stamp"]
    call(link + "/review", note, "buyer", status=403)
    call(link + "/review", {**note, "stamp": "0" * 12}, "reviewer", status=409)
    reviewed = call(link + "/review", note, "reviewer")
    assert reviewed["status"] == "approved"
    assert call(link + "/vector", raw=True) == reviewed["visual"]["svg"].encode()
    assert len(call(link)["history"]) == 2
    call(link + "/review", note, "reviewer", status=409)
    print("M1 HTTP · 18 concepts, privacy, bounds, roles, review, vector and log OK")


if __name__ == "__main__":
    if os.getenv("ISLE_DISPOSABLE") != "1":
        raise SystemExit("Use ./verify.sh to create an isolated review volume.")
    inspect()
    commerce.inspect()
    trade.inspect()
    cinema.inspect()
    festival_handoff.inspect()
