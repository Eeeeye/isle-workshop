"""Rehearse the optional shortlist handoff, only through the workshop's normal API."""

import csv
import datetime as dt
from io import BytesIO, StringIO
from uuid import uuid4
from zipfile import ZipFile

from .commerce import approved, release, reserve
from .festival import SAMPLE, rank, read_sheet
from .http_client import call


def inspect():
    rows = rank(read_sheet(SAMPLE))
    payload = call("/api/festival/materials.zip", raw=True)
    with ZipFile(BytesIO(payload)) as kit:
        assert kit.testzip() is None and len(kit.namelist()) == 11
        assert "Coastal Design Call" in kit.read("brief.html").decode()
        exported = list(csv.DictReader(StringIO(kit.read("jury-example.csv").decode())))
        assert rank(exported) == rows
        print("Optional · 11 files, bilingual call and public ballot replay OK")
    ready = [x["entry"] for x in rows if x["next_step"] == "试样候选"]
    assert ready == ["C-01", "C-03"]
    # C-01's fictional source, review and later permission are independent of its score.
    sample = approved("designer")
    board = call("/api/festival")
    assert [x["entry"] for x in board["entries"] if x["next_step"] == "试样候选"] == ready
    t = "/api/festival/C-01/trials"
    base = {"stamp": board["stamp"], "note": "模拟复核限量打样范围与工位"}
    plan = {**base, "design": sample["id"], "permission": True}
    call("/api/festival/C-02/trials", plan, "manager", status=409)
    call(t, plan, "designer", status=403)
    claim = call(t, plan, "manager", status=201)
    call(t, plan, "manager", status=409)
    t += "/" + claim["id"]
    check = {**base, "revision": 1, "checks": [0, 2], "batch": "P-A01", "step": "pass"}
    call(t, check, "qc", status=422)
    repair = call(t, {**check, "step": "rework"}, "qc")
    assert repair["state"] == "rework"
    call(t, {**check, "checks": [0, 1, 2]}, "qc", status=409)
    done = call(t, {**check, "revision": 2, "batch": "P-A02", "checks": [0, 1, 2]}, "qc")
    assert done["state"] == "passed" and len(done["samples"]) == 2
    final = {**base, "step": "winner", "revision": 3, "checks": [0, 1, 2]}
    call(t, final, "qc", status=403)
    award = call(t, final, "publisher")
    assert award["state"] == "winner" and award["design"] == sample["id"]
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
    permit = {
        "source": ready[0] + " · 合成赛稿与另行联名确认单",
        "holder": "演练独立工作室",
        "certificate": "STUDY-" + uuid4().hex,
        "start": today.isoformat(),
        "end": (today + dt.timedelta(days=100)).isoformat(),
        "territory": "local",
        "uses": ["display", "limited"],
        "kinds": ["pendant"],
    }
    body = {
        "design": sample["id"],
        "title": "来潮小样",
        "summary": "海浪纹试制演练",
        "permit": permit,
    }
    call("/api/library", body, "editor", status=409)
    permit["trial"] = award["id"]
    permit["limit"] = 4
    call("/api/library", body, "editor", status=409)
    permit["limit"] = 3
    record = call("/api/library", body, "editor", status=201)
    note = {
        "decision": "valid",
        "checked": True,
        "note": "核对独立的样件确认与限量许可",
        "version": record["version"],
    }
    path = "/api/library/" + record["id"] + "/moderate"
    call(path, note, "editor", status=403)
    call(path, note, "publisher")
    item = release(sample, "limited", "designer")
    assert item["license"]["asset"] == record["id"]
    reserve(item, status=409)
    item = call(
        "/api/editions/" + item["id"] + "/confirm",
        {"approved": True, "note": "核对样件、许可凭证及联名数量", "version": item["ver"]},
        "factory",
    )
    order = reserve(item)
    archive = call("/api/collections/" + item["id"] + "/1")
    assert (
        archive["archive"] == order["snapshot"] and archive["serial"] == 1 and not archive["voided"]
    )
    print(
        "Optional · 4 entries, two candidates, rework, final, distinct grant, factory approval and serial 1 OK"
    )
