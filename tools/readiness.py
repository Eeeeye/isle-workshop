"""Read-only checks for a running workshop. Never create or transition a record."""

import csv
import hashlib
import json
from io import BytesIO, StringIO
from zipfile import ZipFile

from atelier.core import ROOT
from atelier.jury import rank

from . import trade
from .http_client import call


def main():
    if not __debug__:
        raise RuntimeError("请在标准解释器下执行")
    spec = call("/openapi.json")
    health = call("/api/health")
    assert health["ready"] and health["stage"] == spec["info"]["version"]
    assert spec == json.loads((ROOT / "openapi.json").read_text(encoding="utf8"))
    print("API", health["stage"], len(spec["paths"]), "paths · running schema equals file")
    rows = call("/api/proof")
    matched = sum(r["consistent"] and r["expected"] == r["observed"] for r in rows)
    negative = sum(bool(r["expected"]) for r in rows)
    assert len(rows) == matched == 18 and negative == 10
    print("工艺基准", matched, "/", len(rows), "· 反例", negative)
    for r in sorted(rows, key=lambda r: r["id"]):
        print(
            r["id"],
            r["workshop"],
            "纹距",
            format(r["analogy"]["spacing"], ".3f"),
            "mm",
            "·",
            ", ".join(r["observed"]) or "待工艺师复核",
        )
    trade.sites()
    movie = call("/api/cinema")
    report = movie["report"]
    assert movie["verified"] and report["frames"] == 864 and len(report["assets"]) == 22
    fingerprint = hashlib.sha256(call("/assets/tide/inlet.mp4", raw=True)).hexdigest()
    assert fingerprint == report["sha256"]
    print(
        "样片 ·", report["frames"], "帧", len(report["assets"]), "项配套文件", "SHA256", fingerprint
    )
    packaged = call("/api/festival/materials.zip", raw=True)
    with ZipFile(BytesIO(packaged)) as files:
        assert not files.testzip() and len(files.namelist()) == 11
        scored = rank(list(csv.DictReader(StringIO(files.read("jury-example.csv").decode()))))
    assert [r["points"] for r in scored] == [88.55, None, 87.15, None]
    print(
        "双语赛务包 · 11 份文件",
        " / ".join(f"{r['entry']} {r['points'] or '暂缓'}" for r in scored),
    )
    print("Read-only checks complete")


if __name__ == "__main__":
    main()
