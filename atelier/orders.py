"""Local order state machine. Capture artwork, grant, SLA, checks and split on reservation."""

import json
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import Field

from .core import (
    Form,
    code,
    day,
    digest,
    encode,
    found,
    identity,
    log,
    now,
    plain,
    require,
    role,
    trail,
    unit,
)
from .editions import CONFIG, Once, check, inspect, last_request, offer_row, receipt, target_day
from .ledger import balances, entries, post
from .pattern import vector
from .rights import iso

api = APIRouter(prefix="/api", tags=["制造订单与模拟台账"])
ACTIONS = CONFIG["actions"]
STATES = CONFIG["states"]


class Buy(Once):
    edition: str = Field(min_length=2, max_length=25)
    version: str = Field(min_length=16, max_length=16)
    quantity: int = Field(ge=1, le=20)
    agreed: bool


class Change(Once):
    action: Literal[
        "ticket",
        "assign",
        "inspect",
        "pass",
        "fail",
        "ship",
        "accept",
        "dispute",
        "refund",
        "resume",
        "settle",
    ]
    revision: int = Field(ge=1)
    note: str = Field(min_length=3, max_length=128)
    workcell: str | None = None
    passed: list[str] | None = None
    tracking: str | None = Field(None, pattern=r"^SIM-[A-Z]{4,12}$")


class Close(Form):
    note: str = Field(min_length=3, max_length=100)


def order_row(c, uid):
    row = dict(found(c.execute("SELECT * FROM orders WHERE id=?", (uid,)).fetchone()))
    for key in ("frozen", "ticket", "checks"):
        row[key] = json.loads(row[key]) if row[key] else None
    return row


def numbers(c, uid):
    return [
        dict(s) for s in c.execute("SELECT * FROM serials WHERE order_id=? ORDER BY serial", (uid,))
    ]


def describe(c, uid):
    row = order_row(c, uid)
    record = row["frozen"]
    history = trail(c, uid)
    posts = entries(c, uid)
    return {
        **row,
        "numbers": numbers(c, uid),
        "history": history,
        "ledger": posts,
        "balances": balances(posts),
        "available": [key for key, (_, _, start, _) in ACTIONS.items() if row["status"] in start],
        "image": vector(record["design"]["style"]),
        "snapshot": digest(record)[:16],
        "late": row["status"] not in ("received", "shipped", "refunded", "settled")
        and day() > iso(row["due"]),
    }


def group(c, eid):
    """Lock the production promise once the quantity threshold is reached."""
    e = offer_row(c, eid)
    if e["mode"] != "presale" or e["released"]:
        return
    active = c.execute(
        """SELECT coalesce(sum(quantity),0) FROM orders
        WHERE edition=? AND status='gathering'""",
        (eid,),
    ).fetchone()[0]
    if active < e["goal"]:
        return
    released = now()
    c.execute("UPDATE editions SET released=? WHERE id=?", (released, eid))
    log(c, eid, "预售已成团", "system", {"goal": e["goal"], "count": active})
    for row in c.execute(
        "SELECT id FROM orders WHERE edition=? AND status='gathering'", (eid,)
    ).fetchall():
        c.execute("UPDATE orders SET status='reserved',rev=rev+1 WHERE id=?", (row["id"],))
        log(
            c,
            row["id"],
            "已达预售门槛",
            "system",
            {"count": active, "goal": e["goal"], "to": "reserved"},
        )


def reserve(c, form, actor):
    role(actor, "buyer")
    require(form.agreed, "请先确认交期、验收和退款约定")
    edition = offer_row(c, form.edition)
    require(
        edition["ver"] == form.version and edition["stage"] == "live",
        "款式不可用或版本已变化",
        "version",
        409,
    )
    require(
        not edition["close_date"] or day() <= iso(edition["close_date"]),
        "预售已截止",
        "deadline",
        409,
    )
    require(edition["allocated"] + form.quantity <= edition["capacity"], "名额不足", "stock", 409)
    due = target_day(edition)
    d = check(c, edition, due=due)
    uid = code("O")
    total = edition["unit_price"] * form.quantity
    state = "gathering" if edition["mode"] == "presale" and not edition["released"] else "reserved"
    frozen = {
        k: edition[k]
        for k in (
            "id",
            "title",
            "mode",
            "unit_price",
            "lead",
            "close_date",
            "market",
            "goal",
            "capacity",
            "license",
            "agreed",
            "ver",
            "factory_note",
        )
    }
    frozen["design"] = d
    frozen["quantity"] = form.quantity
    frozen["total"] = total
    frozen["due"] = due.isoformat()
    c.execute(
        """INSERT INTO orders(id,edition,placed,quantity,total,due,buyer,status,frozen)
        VALUES(?,?,?,?,?,?,?,?,?)""",
        (
            uid,
            edition["id"],
            now(),
            form.quantity,
            total,
            due.isoformat(),
            actor,
            state,
            encode(frozen),
        ),
    )
    if edition["mode"] == "limited":
        first = edition["allocated"] + 1
        c.executemany(
            "INSERT INTO serials(edition,serial,order_id) VALUES(?,?,?)",
            [(edition["id"], i, uid) for i in range(first, first + form.quantity)],
        )
    c.execute(
        "UPDATE editions SET allocated=allocated+? WHERE id=?", (form.quantity, edition["id"])
    )
    post(c, uid, "collect", total)
    log(
        c,
        uid,
        "模拟下单",
        actor,
        {"edition": form.edition, "charge": total, "to": state, "snapshot": digest(frozen)[:16]},
    )
    log(c, edition["id"], "新增订单", actor, {"order": uid, "quantity": form.quantity})
    group(c, form.edition)
    return uid


def refund(c, row):
    uid = row["id"]
    post(c, uid, "refund", row["total"])
    if row["frozen"]["mode"] == "limited":
        c.execute("UPDATE serials SET voided=1 WHERE order_id=?", (uid,))
    else:
        c.execute(
            "UPDATE editions SET allocated=allocated-? WHERE id=?",
            (row["quantity"], row["edition"]),
        )


def make_ticket(row):
    cargo = row["frozen"]
    artwork = cargo["design"]
    return {
        "id": code("T"),
        "issued": now(),
        "order": row["id"],
        "quantity": row["quantity"],
        "kind": artwork["kind"],
        "drawing": artwork["id"],
        "stamp": artwork["style"]["stamp"],
        "measurement_mm": artwork["measures"],
        "shop": artwork["shop"],
        "revision": artwork["revision"],
        "operations": cargo["agreed"]["steps"],
        "grade": cargo["agreed"]["quality"],
        "checklist": cargo["agreed"]["inspection"],
        "due": row["due"],
        "snapshot": digest(cargo)[:16],
    }


def validate_extras(form):
    a = form.action
    for key, allowed in (
        ("workcell", ("assign",)),
        ("passed", ("pass", "fail")),
        ("tracking", ("ship",)),
    ):
        require(
            (getattr(form, key) is not None) == (a in allowed),
            "请只填写该步骤要求的工位、检查项或模拟运单",
        )


def transact(c, row, form, actor):
    uid = row["id"]
    a = form.action
    label, who, starts, end = ACTIONS[a]
    role(actor, who)
    require(form.revision == row["rev"], "订单版本已变化，请刷新重试", "version", 409)
    require(row["status"] in starts, "当前状态不允许此操作", "state", 409)
    validate_extras(form)
    note = plain(form.note, 128, 3)
    frozen = row["frozen"]
    eid = row["edition"]
    if a in ("ticket", "assign", "inspect", "pass", "ship"):
        current = offer_row(c, eid)
        require(
            current["ver"] == frozen["ver"] and current["agreed"] == frozen["agreed"],
            "工艺约定已变化",
            "version",
            409,
        )
        check(c, current, due=iso(row["due"]))
    event = {"from": row["status"], "note": note}
    if a == "ticket":
        row["ticket"] = make_ticket(row)
        event["ticket"] = row["ticket"]["id"]
    elif a == "assign":
        require(form.workcell == row["ticket"]["shop"], "仅能派到已复核的工位", "dispatch", 409)
        row["assigned_to"] = form.workcell
        event["workcell"] = form.workcell
    elif a in ("pass", "fail"):
        criteria = {k for k, _ in row["ticket"]["checklist"]}
        passed = set(form.passed)
        require(passed <= criteria and len(passed) == len(form.passed), "检查清单项无效或重复")
        require(
            (passed == criteria) == (a == "pass"),
            "所有检查项通过才能放行，返工须指出未通过项",
            "quality",
            409,
        )
        failed = sorted(criteria - passed)
        inspection = {
            "passed": sorted(passed),
            "failed": failed,
            "note": note,
            "reviewer": actor,
            "recorded": now(),
        }
        row["checks"].append(inspection)
        event["inspection"] = inspection
    elif a == "ship":
        require(
            row["checks"] and not row["checks"][-1]["failed"], "缺少最新合格结论", "quality", 409
        )
        row["tracking"] = form.tracking
        event["tracking"] = form.tracking
    elif a == "dispute":
        row["prior"] = row["status"]
        row["problem"] = note
    elif a == "refund":
        refund(c, row)
        row["finalized"] = now()
        event["returned"] = row["total"]
        log(c, eid, "争议订单退款", actor, {"order": uid, "quantity": row["quantity"]})
    elif a == "resume":
        end = row["prior"]
        if end == "gathering" and offer_row(c, eid)["released"]:
            end = "reserved"
        require(end in ACTIONS["dispute"][2], "缺少可恢复的阶段", "state", 409)
        row["prior"] = None
        row["problem"] = None
    elif a == "settle":
        event["shares"] = post(c, uid, "share", row["total"], frozen["agreed"]["shares"])
        row["finalized"] = now()
    event["to"] = end
    c.execute(
        """UPDATE orders SET status=?,prior=?,rev=rev+1,problem=?,ticket=?,assigned_to=?,checks=?,tracking=?,
        finalized=? WHERE id=?""",
        (
            end,
            row["prior"],
            row["problem"],
            encode(row["ticket"]) if row["ticket"] else None,
            row["assigned_to"],
            encode(row["checks"]),
            row["tracking"],
            row["finalized"],
            uid,
        ),
    )
    log(c, uid, label, actor, event)
    if end == "gathering":
        # An overdue campaign must be closed and refunded, never revived.
        if iso(offer_row(c, eid)["close_date"]) >= day():
            group(c, eid)


@api.post("/orders", status_code=201)
def buy(form: Buy, actor: str = Depends(identity)):
    """用请求号幂等预留。仅记账，不收取真实款项。"""
    with unit(True) as c:
        uid = last_request(c, actor, "order", form)
        if not uid:
            uid = reserve(c, form, actor)
            receipt(c, actor, "order", form, uid)
        return describe(c, uid)


@api.get("/orders")
def orders():
    with unit() as c:
        query = """SELECT o.id,o.placed,o.status,o.quantity,o.due,o.total,o.rev,
                 e.mode,e.title FROM orders o JOIN editions e ON e.id=o.edition
                 ORDER BY o.rowid DESC LIMIT 80"""
        return [dict(r) for r in c.execute(query)]


@api.get("/orders/{uid}")
def detail(uid: str):
    with unit() as c:
        return describe(c, uid)


@api.post("/orders/{uid}/events")
def change(uid: str, form: Change, actor: str = Depends(identity)):
    """根据动作、角色和订单版本串行推进制造、品控、发货、退款或分成。"""
    action = "event:" + uid
    with unit(True) as c:
        old = last_request(c, actor, action, form)
        if not old:
            transact(c, order_row(c, uid), form, actor)
            receipt(c, actor, action, form, uid)
        return describe(c, uid)


@api.post("/editions/{eid}/close")
def close(eid: str, form: Close, actor: str = Depends(identity)):
    """主管核对到期预售。未达门槛的订单一次性原路退回。"""
    role(actor, "manager")
    note = plain(form.note, 100, 3)
    with unit(True) as c:
        e = offer_row(c, eid)
        require(e["mode"] == "presale" and e["stage"] == "live", "不是开放的预售", "state", 409)
        require(iso(e["close_date"]) < day(), "预售尚未结束", "deadline", 409)
        ids = []
        if not e["released"]:
            rows = c.execute(
                """SELECT id FROM orders WHERE edition=? AND
                (status='gathering' OR (status='disputed' AND prior='gathering'))""",
                (eid,),
            ).fetchall()
            for r in rows:
                uid = r["id"]
                row = order_row(c, uid)
                refund(c, row)
                c.execute(
                    "UPDATE orders SET status='refunded',rev=rev+1,finalized=? WHERE id=?",
                    (now(), uid),
                )
                log(
                    c,
                    uid,
                    "未成团退款",
                    actor,
                    {"note": note, "to": "refunded", "returned": row["total"]},
                )
                ids.append(uid)
        c.execute("UPDATE editions SET stage='expired' WHERE id=?", (eid,))
        log(c, eid, "结束预售", actor, {"note": note, "refunds": ids})
        return inspect(c, eid, True)


@api.get("/collections/{eid}/{serial}")
def record(eid: str, serial: int):
    """核验联名编号、原稿、制作进度与作废标记。"""
    with unit() as c:
        r = found(
            c.execute(
                """SELECT * FROM serials WHERE edition=? AND serial=?""", (eid, serial)
            ).fetchone()
        )
        o = order_row(c, r["order_id"])
        frozen = o["frozen"]
        saved = frozen["design"]
        return {
            "edition": eid,
            "title": frozen["title"],
            "serial": serial,
            "limit": frozen["capacity"],
            "voided": bool(r["voided"]),
            "status": o["status"],
            "design": saved["id"],
            "creator": saved["owner"],
            "stamp": saved["style"]["stamp"],
            "permit": frozen["license"]["asset"],
            "workshop": frozen["agreed"]["workshop"]["name"],
            "confirmation": frozen["factory_note"],
            "ticket": o["ticket"]["id"] if o["ticket"] else None,
            "archive": digest(frozen)[:16],
            "recorded": o["placed"],
        }
