"""Local design call. Shortlists, workshop checks, final review and commercial licenses are distinct."""

import json
from typing import Literal

from fastapi import APIRouter, Depends, Response
from pydantic import Field

from .call_kit import archive
from .core import (
    Form,
    code,
    conf,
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
from .jury import RULES, SAMPLE, rank, read_sheet
from .pattern import Idea, select_style, vector
from .workbench import fetch_design, require_approved

api = APIRouter(prefix="/api/festival", tags=["匿名评审与试样"])
GUIDE = conf("festival")


@api.get(
    "/materials.zip",
    response_class=Response,
    responses={
        200: {"content": {"application/zip": {"schema": {"type": "string", "format": "binary"}}}}
    },
)
def call_materials():
    """下载离线演练资料。只取独立的公开样表和简章，不读取工位、评审或试制记录。"""
    return Response(
        archive(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="coastal-call.zip"'},
    )


class Note(Form):
    stamp: str = Field(pattern=r"^[0-9a-f]{64}$")
    note: str = Field(min_length=5, max_length=130)


class Start(Note):
    design: str = Field(max_length=26)
    permission: bool


class Move(Note):
    revision: int = Field(ge=1)
    step: Literal["pass", "rework", "winner", "close"]
    checks: list[int] = Field(max_length=10)
    batch: str | None = Field(default=None, pattern=r"^P-[A-Z0-9]{2,10}$")


def lineup():
    marks = read_sheet(SAMPLE)
    records = rank(marks)
    stamp = digest([RULES, GUIDE, marks])
    require(set(GUIDE["works"]) == {r["entry"] for r in records}, "参赛表与稿号不一致", "jury", 409)
    for item in records:
        work = GUIDE["works"][item["entry"]]
        idea = Idea(kind=item["track"], prompt=work["prompt"])
        style = select_style(idea)
        item.update(work, idea=idea.model_dump(), drawing=vector(style), drawing_key=style["stamp"])
    return stamp, records


def details(c, item):
    data = dict(item)
    data["scores"] = json.loads(data["scores"])
    data["history"] = trail(c, data["id"])
    data["samples"] = [
        {**dict(row), "criteria": json.loads(row["criteria"]), "passed": bool(row["passed"])}
        for row in c.execute(
            "SELECT * FROM festival_samples WHERE trial=? ORDER BY rowid", (data["id"],)
        )
    ]
    permit = c.execute(
        "SELECT id,state FROM motif_licenses WHERE design=?", (data["design"],)
    ).fetchone()
    edition = c.execute(
        "SELECT id,stage,capacity,allocated FROM editions WHERE design=?", (data["design"],)
    ).fetchone()
    data.update(
        permit=dict(permit) if permit else None,
        edition=dict(edition) if edition else None,
        outdated=fetch_design(c, data["design"])["outdated"],
    )
    return data


@api.get("")
def board():
    stamp, items = lineup()
    with unit() as c:
        designs = c.execute("""SELECT id FROM designs d WHERE owner='designer' AND status='approved'
            AND source_asset IS NULL AND NOT EXISTS(SELECT 1 FROM motif_licenses WHERE design=d.id)
            AND NOT EXISTS(SELECT 1 FROM editions WHERE design=d.id)
            AND NOT EXISTS(SELECT 1 FROM festival_trials WHERE design=d.id) ORDER BY rowid DESC LIMIT 80""")
        candidates = [fetch_design(c, r["id"]) for r in designs]
        for x in items:
            r = c.execute(
                "SELECT * FROM festival_trials WHERE season=? AND entry=?",
                (GUIDE["season"], x["entry"]),
            ).fetchone()
            x["trial"] = details(c, r) if r else None
            x["designs"] = (
                [
                    {
                        "id": d["id"],
                        "shop": d["shop"],
                        "revision": d["revision"],
                        "measures": d["measures"],
                    }
                    for d in candidates
                    if not d["outdated"] and d["style"]["stamp"] == x["drawing_key"]
                ]
                if not r and x["next_step"] == "试样候选"
                else []
            )
        return dict(stamp=stamp, guide=GUIDE, rules=RULES, entries=items)


def current(entry, form):
    stamp, items = lineup()
    require(form.stamp == stamp, "评审底表已变更，请刷新", "stale", 409)
    item = found(next((x for x in items if x["entry"] == entry), None))
    require(item["next_step"] == "试样候选", "尚未取得试样候选资格", "jury", 409)
    return item, plain(form.note, 130, 5)


@api.post("/{entry}/trials", status_code=201)
def start(entry: str, form: Start, actor: str = Depends(identity)):
    role(actor, "manager")
    item, note = current(entry, form)
    require(form.permission, "请核对试制范围、样件成本与材料约定")
    with unit(True) as c:
        d = require_approved(c, form.design)
        require(
            d["owner"] == "designer"
            and not d["source_asset"]
            and d["style"]["stamp"] == item["drawing_key"]
            and d["kind"] == item["track"],
            "请选择对应赛道已复核的原稿",
            "drawing",
            409,
        )
        exists = c.execute(
            "SELECT 1 FROM festival_trials WHERE design=? OR (entry=? AND season=?)",
            (form.design, entry, GUIDE["season"]),
        ).fetchone()
        require(not exists, "同届该席位或图样已进入试制", "duplicate", 409)
        prior = c.execute(
            "SELECT 1 FROM motif_licenses WHERE design=? UNION SELECT 1 FROM editions WHERE design=?",
            (form.design, form.design),
        ).fetchone()
        require(not prior, "请使用未入库、未发售的复核稿", "scope", 409)
        uid = code("F")
        tally = {
            k: item[k] for k in ("points", "median", "valid", "recused", "drawing_key", "track")
        }
        c.execute(
            """INSERT INTO festival_trials(id,season,entry,stamp,design,cap,scores,created,state)
            VALUES(?,?,?,?,?,?,?,?,'testing')""",
            (
                uid,
                GUIDE["season"],
                entry,
                form.stamp,
                form.design,
                GUIDE["release_limit"],
                encode(tally),
                now(),
            ),
        )
        log(
            c,
            uid,
            "送交试样",
            actor,
            {"note": note, "score": item["points"], "design": form.design, "stamp": form.stamp},
        )
        return details(c, c.execute("SELECT * FROM festival_trials WHERE id=?", (uid,)).fetchone())


@api.post("/{entry}/trials/{uid}")
def advance(entry: str, uid: str, form: Move, actor: str = Depends(identity)):
    inspection = form.step in ("pass", "rework")
    role(actor, "qc" if inspection else "publisher")
    _, note = current(entry, form)
    checks = GUIDE["checks" if inspection else "decision"]
    keys = set(form.checks)
    require(
        len(keys) == len(form.checks) and keys <= set(range(len(checks))), "核对项重复或超出范围"
    )
    require(
        (len(keys) == len(checks))
        if form.step in ("pass", "winner")
        else form.step == "close" or len(keys) < len(checks),
        "核对结论与检查结果不符",
    )
    criteria = [checks[k] for k in sorted(keys)]
    with unit(True) as c:
        q = "SELECT * FROM festival_trials WHERE id=? AND entry=? AND season=?"
        params = (uid, entry, GUIDE["season"])
        r = found(c.execute(q, params).fetchone())
        require(
            r["stamp"] == form.stamp and r["revision"] == form.revision,
            "评审记录有变化，请刷新",
            "stale",
            409,
        )
        require_approved(c, r["design"])
        if inspection:
            require(r["state"] in ("testing", "rework"), "当前阶段不能登记试样", "state", 409)
            require(form.batch, "请填写试样批次")
            require(
                not c.execute(
                    "SELECT 1 FROM festival_samples WHERE trial=? AND batch=?", (uid, form.batch)
                ).fetchone(),
                "试样批次已登记，请使用新批次",
                "duplicate",
                409,
            )
            ok = form.step == "pass"
            state = "passed" if ok else "closed" if r["state"] == "rework" else "rework"
            c.execute(
                """INSERT INTO festival_samples(id,trial,batch,checked_at,criteria,passed,note) VALUES(?,?,?,?,?,?,?)""",
                (code("S"), uid, form.batch, now(), encode(criteria), ok, note),
            )
        else:
            require(
                r["state"] == "passed" and form.batch is None,
                "仅可对通过试制的稿件终评",
                "state",
                409,
            )
            state = "winner" if form.step == "winner" else "closed"
        c.execute("UPDATE festival_trials SET state=?,revision=revision+1 WHERE id=?", (state, uid))
        event = {
            "passed": "试样复核通过",
            "closed": "本轮结束，未入选",
            "winner": "终评入选",
            "rework": "试样退修",
        }[state]
        log(c, uid, event, actor, {"note": note, "criteria": criteria, "batch": form.batch})
        return details(c, c.execute(q, params).fetchone())
