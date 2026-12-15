"""Black-box acceptance cases for one isolated workshop. No network payment."""

import datetime as dt
from uuid import uuid4

from .http_client import call


def approved(owner):
    design = call(
        "/api/designs",
        {
            "idea": {"kind": "pendant", "prompt": "海浪，青蓝"},
            "workshop": "J1",
            "measures": call("/api/catalog")["products"]["pendant"]["defaults"],
        },
        owner,
        status=201,
    )
    return call(
        "/api/designs/" + design["id"] + "/review",
        {
            "decision": "approved",
            "stamp": design["style"]["stamp"],
            "note": "确认演练稿的材料、尺寸与纹样",
        },
        "reviewer",
    )


def release(design, mode, owner, until=None):
    return call(
        "/api/editions",
        {
            "design": design["id"],
            "title": "潮线试作 · " + mode,
            "mode": mode,
            "unit_price": 38907,
            "goal": 2 if until else 1,
            "capacity": 1 if mode == "custom" else 3,
            "close_date": until,
            "lead": 15,
            "token": uuid4().hex,
            "agreed": True,
        },
        owner,
        status=201,
    )


def reserve(item, quantity=1, status=201):
    body = {
        "edition": item["id"],
        "version": item["ver"],
        "quantity": quantity,
        "token": uuid4().hex,
        "agreed": True,
    }
    row = call("/api/orders", body, "buyer", status=status)
    if status == 201:
        retry = call("/api/orders", body, "buyer", status=201)
        assert retry["id"] == row["id"] and len(retry["ledger"]) == 1
    return row


def event(row, op, role, status=200, **kwargs):
    return call(
        "/api/orders/" + row["id"] + "/events",
        {
            "token": uuid4().hex,
            "revision": row["rev"],
            "action": op,
            "note": "核验工艺样本并记录处置",
            **kwargs,
        },
        role,
        status=status,
    )


def inspect():
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
    custom = approved("buyer")
    permit = {
        "source": "演练工作室自绘底稿",
        "holder": "海潮工位",
        "certificate": "DEMO-" + uuid4().hex,
        "start": today.isoformat(),
        "end": (today + dt.timedelta(days=180)).isoformat(),
        "territory": "local",
        "uses": ["display", "adapt", "custom"],
        "kinds": ["pendant"],
    }
    entry = {
        "title": "潮线蓝纹",
        "summary": "自制的演练挂件",
        "design": custom["id"],
        "permit": permit,
    }
    for key in ("source", "uses", "kinds", "territory"):
        bad = {k: v for k, v in permit.items() if k != key}
        assert (
            call("/api/library", {**entry, "permit": bad}, "editor", status=422)["code"] == "shape"
        )
    asset = call("/api/library", entry, "editor", status=201)
    uid = asset["id"]

    def visible(use):
        results = call("/api/library/search", {"text": "潮线蓝纹", "use": use, "kind": "pendant"})
        return uid in {r["id"] for r in results}

    assert not visible("custom")
    note = {
        "decision": "valid",
        "checked": True,
        "note": "复核自有来源与授权地域",
        "version": asset["version"],
    }
    moderation = f"/api/library/{uid}/moderate"
    call(moderation, note, "editor", status=403)
    asset = call(moderation, note, "publisher")
    assert visible("custom") and not visible("limited")
    one = release(custom, "custom", "buyer")
    assert one["image"] and one["license"]["asset"] == uid
    first = reserve(one)
    assert reserve(one, status=409)["code"] == "stock"
    event(first, "ticket", "factory", 403)
    ticket = event(first, "ticket", "manager")
    assert event(first, "ticket", "manager", 409)["code"] == "version"
    work = event(ticket, "assign", "manager", workcell="J1")
    paused = event(work, "dispute", "buyer")
    assert event(paused, "inspect", "factory", 409)["code"] == "state"
    work = event(paused, "resume", "support")
    assert work["status"] == "assigned"
    qc = event(work, "inspect", "factory")
    assert event(qc, "pass", "qc", 409, passed=["stone"])["code"] == "quality"
    redo = event(qc, "fail", "qc", passed=["stone", "edge"])
    assert redo["checks"][-1]["failed"] == ["image"]
    passed = event(
        event(redo, "inspect", "factory"), "pass", "qc", passed=["stone", "edge", "image"]
    )
    event(passed, "ship", "factory", 422, tracking="SIM-BAY")
    sent = event(passed, "ship", "factory", tracking="SIM-ISLE")
    event(sent, "settle", "bookkeeper", 409)
    final = event(event(sent, "accept", "buyer"), "settle", "bookkeeper")
    assert final["status"] == "settled" and final["snapshot"] == first["snapshot"]
    assert final["balances"] == {
        "buyer": -38907,
        "held": 0,
        "maker": 30736,
        "studio": 4280,
        "service": 3891,
    }
    assert len(final["ledger"]) == 4 and sum(final["balances"].values()) == 0
    call(moderation, {**note, "decision": "revoked", "version": asset["version"]}, "publisher")
    assert not visible("custom")
    assert call("/api/editions/" + one["id"])["image"] is None
    assert call("/api/orders/" + first["id"])["snapshot"] == first["snapshot"]
    print(
        "M2 HTTP · rights, revocation, retry, production, dispute, rework and balanced 38907 cents OK"
    )

    pair = release(
        approved("designer"), "presale", "designer", (today + dt.timedelta(days=2)).isoformat()
    )
    a = reserve(pair)
    assert a["status"] == "gathering"
    assert reserve(pair)["status"] == "reserved"
    assert call("/api/orders/" + a["id"])["status"] == "reserved"
    limited = release(approved("designer"), "limited", "designer")
    assert limited["stage"] == "awaiting"
    assert reserve(limited, status=409)["code"] == "version"
    eid = limited["id"]
    limited = call(
        f"/api/editions/{eid}/confirm",
        {"note": "核对联名数量和样张", "approved": True, "version": limited["ver"]},
        "factory",
    )
    two = reserve(limited, 2)
    assert [row["serial"] for row in two["numbers"]] == [1, 2]
    refunded = event(event(two, "dispute", "buyer"), "refund", "support")
    assert refunded["status"] == "refunded" and refunded["balances"] == {"buyer": 0, "held": 0}
    for serial in (1, 2):
        record = call(f"/api/collections/{eid}/{serial}")
        assert record["voided"] and record["archive"] == two["snapshot"]
    assert reserve(limited)["numbers"][0]["serial"] == 3
    assert reserve(limited, status=409)["code"] == "stock"
    print("M2 HTTP · threshold 2, partner confirmation, serials 1–3, full refund and voiding OK")
