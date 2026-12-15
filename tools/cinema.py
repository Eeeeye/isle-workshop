"""Exercise real HTTP ranges and a full editorial round trip on disposable data."""

import hashlib
import urllib.request

from .http_client import CLIENT, ORIGIN, call


def inspect():
    route = "/api/cinema"
    data = call(route)
    assert data["verified"]
    report = data["report"]
    movie = "/assets/tide/inlet.mp4"
    read = urllib.request.Request(ORIGIN + movie, headers={"Range": "bytes=0-1023"})
    with CLIENT.open(read, timeout=12) as result:
        assert result.status == 206
        assert result.headers["Content-Range"] == "bytes 0-1023/" + str(report["size"])
        assert result.headers.get_content_type() == "video/mp4"
        lead = result.read()
        assert len(lead) == 1024 and lead[4:8] == b"ftyp"
    full = call(movie, raw=True)
    assert len(full) == report["size"] and hashlib.sha256(full).hexdigest() == report["sha256"]
    for name, stamp in report["assets"].items():
        assert hashlib.sha256(call("/assets/tide/" + name, raw=True)).hexdigest() == stamp
    base = {"stamp": data["stamp"], "note": "演练 · 已核对本机样片与虚构素材清单"}
    form = {**base, "declaration": data["book"]["label"], "verified": True}
    url = route + "/screenings"
    call(url, form, "publisher", status=403)
    call(url, {**form, "declaration": "删除标识"}, "editor", status=422)
    call(url, {**form, "stamp": "0" * 64}, "editor", status=409)
    sent = call(url, form, "editor", status=201)
    assert sent["state"] == "submitted"
    call(url, form, "editor", status=409)
    review = url + "/" + sent["id"] + "/review"
    proof = url + "/" + sent["id"] + "/proofs"
    decision = {**base, "result": "approved", "checks": list(range(len(data["book"]["review"])))}
    sample = {
        **base,
        "kind": "wear",
        "batch": "S-W01",
        "checks": [0, 1, 2],
        "internal": True,
        "passed": True,
    }
    call(proof, sample, "qc", status=409)
    call(review, decision, "editor", status=403)
    call(review, {**decision, "checks": [0]}, "publisher", status=422)
    accepted = call(review, decision, "publisher")
    assert accepted["criteria"] == data["book"]["review"] and accepted["state"] == "approved"
    call(proof, {**sample, "internal": False}, "qc", status=422)
    call(proof, sample, "publisher", status=403)
    for key, item in data["guide"]["goods"].items():
        saved = call(proof, {**sample, "kind": key}, "qc", status=201)
        assert saved["proofs"][0]["criteria"] == item["checks"]
    call(proof, sample, "qc", status=409)
    call(review, {**base, "result": "withdrawn", "checks": []}, "publisher")
    call(proof, {**sample, "batch": "S-W02"}, "qc", status=409)
    row = call(route)["reviews"][0]
    assert row["state"] == "withdrawn"
    assert len(row["history"]) == 7 and len(row["proofs"]) == 4
    print("M4 HTTP · 206, film SHA256, 22 assets, 4 mockups, review and withdrawal OK")
