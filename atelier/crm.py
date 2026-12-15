"""Local inquiry workflow. No customer credentials, contact fields or outbound transport."""

import datetime as dt
import json
from collections import Counter
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import Field

from .core import code, encode, found, identity, log, now, plain, require, role, trail, unit
from .desks import LANGS, SETTINGS, assist, profile
from .editions import Once, last_request, receipt
from .show import edition

api = APIRouter(prefix="/api/desks", tags=["询盘分流、复核与跟进"])
STAGES = {
    "inbox": "待复核",
    "ready": "已核稿",
    "followed": "已跟进",
    "sample": "已打样",
    "won": "模拟成交",
    "lost": "已关闭",
    "erased": "已撤回",
}
STEPS = {
    "approve": ("审核答复", ("inbox",), "ready"),
    "follow": ("登记跟进", ("ready",), "followed"),
    "sample": ("确认打样", ("followed",), "sample"),
    "won": ("模拟成交", ("followed", "sample"), "won"),
    "lost": ("关闭询盘", ("inbox", "ready", "followed", "sample"), "lost"),
    "erase": ("撤回并清空记录", ("inbox", "ready", "followed", "sample", "won", "lost"), "erased"),
}
ARCHIVED = {"won", "lost", "erased"}


class Inquiry(Once):
    lang: Literal["en", "zh", "ja"]
    service: Literal["catalog", "sample", "batch"]
    market: Literal["local", "east", "west", "other"]
    channel: Literal["direct", "partner", "show", "search"] = "direct"
    quantity: int = Field(ge=1, le=9999)
    question: str = Field(min_length=2, max_length=180)
    consent: bool
    version: str = Field(pattern="^[0-9a-f]{16}$")


class Update(Once):
    step: Literal["approve", "follow", "sample", "won", "lost", "erase"]
    revision: int = Field(ge=1)
    memo: str = Field(min_length=3, max_length=132)
    checked: bool
    reply: str | None = Field(default=None, max_length=650)
    days: int | None = Field(default=None, ge=1, le=60)


def deadline(start, hours):
    return (dt.datetime.fromisoformat(start) + dt.timedelta(hours=hours)).isoformat(
        timespec="milliseconds"
    )


def load(c, key, uid):
    o = dict(
        found(c.execute("SELECT * FROM inquiries WHERE id=? AND industry=?", (uid, key)).fetchone())
    )
    o["consent"] = bool(o["consent"])
    o["advice"] = json.loads(o["advice"])
    return o


def describe(c, key, uid):
    row = load(c, key, uid)
    row["label"] = STAGES[row["stage"]]
    row["past_due"] = bool(row["due"] and row["due"] < now())
    row["actions"] = {k: v[0] for k, v in STEPS.items() if row["stage"] in v[1]}
    row["history"] = trail(c, uid)
    row["touches"] = [
        dict(r)
        for r in c.execute(
            "SELECT step,note,changed_at FROM interactions WHERE lead=? ORDER BY seq DESC", (uid,)
        )
    ]
    return row


def route(p, form, advice):
    if advice["route"] == "manual":
        return "manual", "业务复核岗"
    if form.quantity >= p["activation"]:
        return "priority", p["owner"]
    if form.service == "sample" or any(
        h["document"]["topic"] == "proof" for h in advice["evidence"]
    ):
        return "sample", p["owner"]
    return "regular", p["owner"]


@api.post("/{key}/inquiries", status_code=201)
def capture(key: str, form: Inquiry):
    """演练站点只接收虚构需求，响应仅含回执，不返回内部客户资料。"""
    p = profile(key)
    require(form.consent, "请确认本机演练用途", "consent")
    require(form.version == edition(key), "目录已更新，请刷新重新核对", "version", 409)
    require(
        form.channel in SETTINGS["channels"]
        and form.service in SETTINGS["services"]
        and form.market in SETTINGS["markets"],
        "目录选项无效",
    )
    question = plain(form.question, 180, 2)
    marker = f"ask/{key}"
    with unit(True) as c:
        existing = last_request(c, "visitor", marker, form)
        if existing:
            old = load(c, key, existing)
            require(old["consent"], "此询盘已撤回", "erased", 409)
            return {"id": existing, "recorded": True}
        advice = assist(key, form.lang, question)
        priority, team = route(p, form, advice)
        uid = code("I")
        created = now()
        due = deadline(created, SETTINGS["routing"]["hours"][priority])
        c.execute(
            """INSERT INTO inquiries(id,industry,sku,edition,lang,service,channel,market,quantity,
              prompt,advice,consent,team,priority,opened,due,updated,stage)
              VALUES (?,?,?,?,?,?,?,?,?,?,?,1,?,?,?,?,?,'inbox')""",
            (
                uid,
                key,
                p["sku"],
                form.version,
                form.lang,
                form.service,
                form.channel,
                form.market,
                form.quantity,
                question,
                encode(advice),
                team,
                priority,
                created,
                due,
                created,
            ),
        )
        log(c, uid, "询盘入库与派发", "system", {"queue": priority, "sku": p["sku"], "due": due})
        receipt(c, "visitor", marker, form, uid)
        return {"id": uid, "recorded": True}


@api.get("/{key}/inquiries")
def inbox(key: str, actor: str = Depends(identity)):
    role(actor, "sales", "manager")
    profile(key)
    with unit() as c:
        rows = c.execute(
            """SELECT id,sku,lang,service,channel,quantity,priority,team,stage,due,updated,rev
              FROM inquiries WHERE industry=? AND consent=1
              ORDER BY due IS NULL,due ASC,updated DESC,id LIMIT 100""",
            (key,),
        )
        return [
            dict(r) | {"label": STAGES[r["stage"]], "past_due": bool(r["due"] and r["due"] < now())}
            for r in rows
        ]


@api.get("/{key}/inquiries/{uid}")
def one(key: str, uid: str, actor: str = Depends(identity)):
    role(actor, "sales", "manager")
    with unit() as c:
        return describe(c, key, uid)


def advance(c, key, row, change, actor):
    uid = row["id"]
    require(change.checked, "请先核对处理内容", "review")
    label, allowed, target = STEPS[change.step]
    require(change.revision == row["rev"], "询盘已变化，请刷新", "version", 409)
    require(row["consent"] and row["stage"] in allowed, "当前进度不支持此操作", "state", 409)
    note = plain(change.memo, 132, 3)
    require((change.reply is not None) == (target == "ready"), "仅审核答复时提交确认稿", "reply")
    require(
        (change.days is not None) == (target in ("followed", "sample")), "请核对跟进天数", "days"
    )
    at = now()
    if target == "ready":
        require(
            row["edition"] == edition(key), "资料已变动，请关闭旧单并对照新版目录", "version", 409
        )
        row["reply"] = plain(change.reply, 650, 2)
        if row["priority"] == "manual":
            approved = row["advice"]["draft"]
            require(
                row["reply"] == plain(approved, 650, 2),
                "超出范围时只能使用核准的转交说明",
                "boundary",
                409,
            )
            row["reply"] = approved
    if target == "followed":
        row["first_reply"] = at
    if change.days:
        row["due"] = deadline(at, 24 * change.days)
    if target in ARCHIVED:
        row["due"] = None
    if target == "erased":
        c.execute("DELETE FROM interactions WHERE lead=?", (uid,))
        row.update(prompt="", advice={}, reply="", consent=False)
    else:
        c.execute(
            "INSERT INTO interactions(lead,note,changed_at,step,revision) VALUES(?,?,?,?,?)",
            (uid, note, at, label, change.revision + 1),
        )
    c.execute(
        """UPDATE inquiries SET stage=?,rev=rev+1,updated=?,first_reply=?,due=?,reply=?,
        prompt=?,advice=?,consent=? WHERE id=? AND rev=?""",
        (
            target,
            at,
            row["first_reply"],
            row["due"],
            row["reply"],
            row["prompt"],
            encode(row["advice"]),
            row["consent"],
            uid,
            row["rev"],
        ),
    )
    log(c, uid, label, actor, {"from": row["stage"], "to": target, "due": row["due"]})


@api.post("/{key}/inquiries/{uid}/actions")
def update(key: str, uid: str, form: Update, actor: str = Depends(identity)):
    """记录演练动作。确认回复只更新本地台账。"""
    role(actor, "sales")
    action = f"case/{key}/{uid}"
    with unit(True) as c:
        if not last_request(c, actor, action, form):
            advance(c, key, load(c, key, uid), form, actor)
            receipt(c, actor, action, form, uid)
        return describe(c, key, uid)


@api.get("/{key}/metrics")
def metrics(key: str, actor: str = Depends(identity)):
    role(actor, "sales", "manager")
    profile(key)
    with unit() as c:
        rows = c.execute(
            """SELECT stage,lang,channel,service,priority,due,first_reply,opened,reply<>'' AS approved
          FROM inquiries WHERE industry=? AND consent=1""",
            (key,),
        ).fetchall()
    by = Counter(r["stage"] for r in rows)
    first = [
        (
            dt.datetime.fromisoformat(r["first_reply"]) - dt.datetime.fromisoformat(r["opened"])
        ).total_seconds()
        / 3600
        for r in rows
        if r["first_reply"]
    ]

    def counts(field, keys):
        values = Counter(r[field] for r in rows)
        return {k: values[k] for k in keys}

    return {
        "total": len(rows),
        "reviewed": sum(r["approved"] for r in rows),
        "won": by["won"],
        "in_flight": sum(1 for r in rows if r["stage"] not in ARCHIVED),
        "contacted": len(first),
        "avg_reply_hours": round(sum(first) / len(first), 2) if first else None,
        "overdue": sum(1 for r in rows if r["due"] and r["due"] < now()),
        "rate": round(by["won"] * 100 / len(rows), 1) if rows else None,
        "stage": {s: {"name": v, "count": by[s]} for s, v in STAGES.items() if s != "erased"},
        "channel": counts("channel", SETTINGS["channels"]),
        "language": counts("lang", LANGS),
        "category": counts("priority", SETTINGS["routing"]["priorities"]),
        "interest": counts("service", SETTINGS["services"]),
    }
