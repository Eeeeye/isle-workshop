"""Publication of a reviewed design, stock rules and frozen manufacturing terms."""

import datetime as dt
import json
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import Field

from .core import (
    Form,
    code,
    conf,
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
from .pattern import vector
from .rights import iso, production_right
from .standards import PRODUCTS
from .workbench import fetch_design, require_approved, shop

CONFIG = conf("production")
MODES = CONFIG["modes"]
api = APIRouter(prefix="/api", tags=["共创款式"])


class Once(Form):
    token: str = Field(pattern=r"^[A-Za-z0-9_-]{12,60}$")


class Offer(Once):
    design: str = Field(min_length=2, max_length=26)
    mode: Literal["presale", "limited", "custom"]
    title: str = Field(min_length=2, max_length=38)
    unit_price: int = Field(ge=100, le=5000000)
    goal: int = Field(ge=1, le=2000)
    capacity: int = Field(ge=1, le=2000)
    market: Literal["local", "overseas"] = "local"
    lead: int = Field(ge=1, le=90)
    close_date: str | None = None
    agreed: bool


class Agreement(Form):
    note: str = Field(min_length=3, max_length=110)
    approved: bool
    version: str = Field(min_length=16, max_length=16)


def last_request(c, actor, action, payload):
    hashed = digest([action, payload.model_dump()])
    row = c.execute(
        "SELECT * FROM receipts WHERE actor=? AND token=?", (actor, payload.token)
    ).fetchone()
    if row:
        require(hashed == row["content_hash"], "同一个请求号不能用于不同操作", "duplicate", 409)
        return row["record_id"]
    return None


def receipt(c, actor, action, payload, uid):
    c.execute(
        "INSERT INTO receipts(actor,token,content_hash,record_id) VALUES(?,?,?,?)",
        (actor, payload.token, digest([action, payload.model_dump()]), uid),
    )


def target_day(edition):
    start = day()
    if edition["mode"] == "presale" and not edition.get("released"):
        start = max(start, iso(edition["close_date"]))
    return start + dt.timedelta(days=edition["lead"])


def offer_row(c, uid):
    row = dict(found(c.execute("SELECT * FROM editions WHERE id=?", (uid,)).fetchone()))
    for key in ("license", "agreed"):
        row[key] = json.loads(row[key])
    return row


def check(c, edition, *, due=None):
    design = require_approved(c, edition["design"])
    grant = production_right(
        c, design, edition["mode"], edition["market"], due or target_day(edition)
    )
    require(grant == edition["license"], "许可变更，请重新核对来源与范围", "scope", 409)
    return design


def inspect(c, uid, detail=False):
    from .core import Problem

    item = offer_row(c, uid)
    d = fetch_design(c, item["design"])
    item["kind"] = d["kind"]
    item["image"] = None
    item["balance"] = item["capacity"] - item["allocated"]
    tally = c.execute(
        """SELECT coalesce(sum(quantity),0) FROM orders
        WHERE edition=? AND status NOT IN ('refunded','disputed')""",
        (uid,),
    ).fetchone()[0]
    item["active_count"] = tally
    item["reason"] = None
    # Keep the archived order intact, but never advertise an invalidated design.
    if item["stage"] in ("live", "awaiting"):
        try:
            check(c, item)
        except Problem as e:
            item["reason"] = e.detail
        else:
            item["image"] = vector(d["style"])
    if item["close_date"] and day() > iso(item["close_date"]) and item["stage"] == "live":
        item["reason"] = "预售已截止"
    if item["balance"] <= 0:
        item["reason"] = "无可用名额"
    if item["stage"] != "live":
        item["reason"] = {
            "expired": "预售已结束",
            "awaiting": "等待工厂确认联名",
            "stopped": "联名未获确认",
        }[item["stage"]]
    if detail:
        item["history"] = trail(c, uid)
    return item


def create(c, form, actor):
    info = MODES[form.mode]
    role(actor, info["owner"])
    require(form.agreed, "请核对原创来源、使用许可和制作条件")
    design = require_approved(c, form.design)
    require(design["owner"] == actor, "只能发起本人角色送审的作品", "owner", 403)
    product = PRODUCTS[design["kind"]]
    require(form.lead >= product["lead"], "交期短于本品类演练工期", "lead")
    require(form.capacity >= form.goal, "总量不能低于预售门槛")
    if form.mode == "presale":
        require(form.goal >= 2 and form.close_date, "预售需要至少两件的门槛和截止日")
        require(
            day() <= iso(form.close_date) <= day() + dt.timedelta(days=60), "截止日须在未来六十天内"
        )
    else:
        require(
            form.goal == 1 and form.close_date is None, "无预售期的款式不能设置成团目标或截止日"
        )
        if form.mode == "custom":
            require(form.capacity == 1, "参与式定制仅限本稿一件")
    grant = production_right(c, design, form.mode, form.market, target_day(form.model_dump()))
    permit = grant.get("permit", {})
    if permit.get("trial"):
        require(
            form.mode == "limited" and form.capacity <= permit["limit"],
            "联名数量超过赛稿许可",
            "scope",
            409,
        )
        prior = c.execute("SELECT 1 FROM editions WHERE design=?", (form.design,)).fetchone()
        require(not prior, "该赛稿已登记限量款，不得拆单扩大数量", "scope", 409)
    uid = code("E")
    phase = "awaiting" if form.mode == "limited" else "live"
    terms = {
        "type": info["label"],
        "shares": info["shares"],
        "refund": CONFIG["terms"],
        "quality": product["grade"],
        "qc": CONFIG["quality"],
        "workshop": shop(c, design["shop"]),
        "steps": product["steps"],
        "inspection": CONFIG["inspection"][design["kind"]],
        "design_stamp": design["style"]["stamp"],
        "standard": design["report"]["standard"],
        "lead": form.lead,
        "market": form.market,
    }
    version = digest([form.model_dump(), terms, grant])[:16]
    c.execute(
        """INSERT INTO editions(id,design,mode,title,creator,market,unit_price,goal,capacity,lead,close_date,
        stage,opened,license,agreed,ver) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            uid,
            form.design,
            form.mode,
            plain(form.title, 38, 2),
            actor,
            form.market,
            form.unit_price,
            form.goal,
            form.capacity,
            form.lead,
            form.close_date,
            phase,
            now(),
            encode(grant),
            encode(terms),
            version,
        ),
    )
    log(
        c,
        uid,
        "登记款式",
        actor,
        {"mode": form.mode, "version": version, "design": form.design, "terms": digest(terms)},
    )
    return uid


@api.get("/production")
def catalog():
    return CONFIG


@api.post("/editions", status_code=201)
def publish(form: Offer, actor: str = Depends(identity)):
    """只有复核通过的稿件可以发布。联名还须另一方确认。"""
    with unit(True) as c:
        uid = last_request(c, actor, "publish", form)
        if not uid:
            uid = create(c, form, actor)
            receipt(c, actor, "publish", form, uid)
        return inspect(c, uid, True)


@api.get("/editions")
def offers():
    with unit() as c:
        return [
            inspect(c, r[0])
            for r in c.execute("SELECT id FROM editions ORDER BY rowid DESC LIMIT 60")
        ]


@api.get("/editions/{uid}")
def detail(uid: str):
    with unit() as c:
        return inspect(c, uid, True)


@api.post("/editions/{uid}/confirm")
def confirm(uid: str, form: Agreement, actor: str = Depends(identity)):
    role(actor, "factory")
    note = plain(form.note, 110, 3)
    with unit(True) as c:
        row = offer_row(c, uid)
        require(
            row["mode"] == "limited" and row["stage"] == "awaiting" and row["ver"] == form.version,
            "联名版本已变化或已处理",
            "state",
            409,
        )
        if form.approved:
            check(c, row)
        c.execute(
            "UPDATE editions SET stage=?,factory_note=? WHERE id=?",
            ("live" if form.approved else "stopped", note, uid),
        )
        log(
            c,
            uid,
            "工厂确认联名" if form.approved else "工厂未确认联名",
            actor,
            {"note": note, "version": form.version},
        )
        return inspect(c, uid, True)
