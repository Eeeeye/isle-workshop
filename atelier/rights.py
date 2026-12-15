"""Small provenance register for procedural artwork. Every grant is explicit."""

import datetime as dt
import json
import unicodedata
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
from .pattern import MOTIFS, PALETTES, Idea, Reference, grams, infer, select_style, vector

POLICY = conf("rights")
api = APIRouter(prefix="/api/library", tags=["纹样与使用权"])


class Grant(Form):
    source: str = Field(min_length=2, max_length=90)
    holder: str = Field(min_length=2, max_length=50)
    certificate: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9-]{3,39}$")
    start: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    end: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    territory: str = Field(min_length=2, max_length=12)
    uses: list[str] = Field(min_length=1, max_length=10)
    kinds: list[str] = Field(min_length=1, max_length=6)
    trial: str | None = Field(default=None, pattern=r"^F-[A-F0-9]{12}$")
    limit: int | None = Field(default=None, ge=1, le=2000)


class Register(Form):
    title: str = Field(min_length=2, max_length=35)
    summary: str = Field(min_length=3, max_length=120)
    design: str = Field(min_length=2, max_length=26)
    permit: Grant


class Moderation(Form):
    decision: Literal["valid", "rejected", "revoked"]
    checked: bool
    note: str = Field(min_length=3, max_length=130)
    version: str = Field(min_length=16, max_length=16)


class Query(Form):
    text: str = Field(default="", max_length=70)
    reference: Reference | None = None
    use: str = "display"
    kind: str | None = None
    market: Literal["local", "overseas"] = "local"
    limit: int = Field(default=24, ge=1, le=60)


def iso(text):
    try:
        out = dt.date.fromisoformat(text)
    except ValueError:
        out = None
    require(out and out.isoformat() == text, "请核对日期")
    return out


def clean(grant, *, as_of=None):
    first, last = iso(grant.start), iso(grant.end)
    require(first <= last and last >= (as_of or day()), "许可期限无效或已过期", "license_date")
    for values, allowed in ((grant.kinds, POLICY["products"]), (grant.uses, POLICY["uses"])):
        require(
            values and len(set(values)) == len(values) and set(values) <= set(allowed),
            "使用范围为空、重复或未在许可表中",
            "scope",
        )
    require("display" in grant.uses, "入库必须有陈列许可", "scope")
    require(grant.territory in POLICY["territories"], "缺少有效许可地域", "territory")
    return {
        **grant.model_dump(exclude_none=True),
        "source": plain(grant.source, 90, 2),
        "holder": plain(grant.holder, 50, 2),
        "certificate": grant.certificate.upper(),
    }


def active(state, grant, as_of):
    if state != "valid":
        return state
    if as_of.isoformat() < grant["start"]:
        return "scheduled"
    if as_of.isoformat() > grant["end"]:
        return "expired"
    return state


def allowed(record, use, kind=None, market="local", as_of=None, through=None):
    grant = record["permit"]
    return (
        active(record["state"], grant, as_of or day()) == "valid"
        and use in grant["uses"]
        and (kind is None or kind in grant["kinds"])
        and grant["territory"] in ("world", market)
        and (through is None or through.isoformat() <= grant["end"])
    )


def unpack(row):
    r = dict(row)
    for k in ("style", "permit"):
        r[k] = json.loads(r[k])
    r["effective"] = active(r["state"], r["permit"], day())
    r["version"] = digest([r["id"], r["state"], r["permit"], r["style"]["stamp"]])[:16]
    return r


def fetch(c, uid):
    return unpack(found(c.execute("SELECT * FROM motif_licenses WHERE id=?", (uid,)).fetchone()))


def add(c, uid, title, summary, style, design, grant, editor):
    exists = c.execute(
        "SELECT 1 FROM motif_licenses WHERE design=? OR certificate=?",
        (design, grant["certificate"]),
    ).fetchone()
    require(not exists, "该稿件或许可凭证已登记", "duplicate", 409)
    c.execute(
        """INSERT INTO motif_licenses(id,title,summary,style,design,permit,certificate,state,editor,created)
        VALUES (?,?,?,?,?,?,?,'pending',?,?)""",
        (
            uid,
            plain(title, 35, 2),
            plain(summary, 120, 3),
            encode(style),
            design,
            encode(grant),
            grant["certificate"],
            editor,
            now(),
        ),
    )
    log(c, uid, "入库待审", editor, {"certificate": grant["certificate"], "design": design})
    return fetch(c, uid)


def seed(c):
    for entry in POLICY["samples"]:
        uid = entry["id"]
        if c.execute("SELECT 1 FROM motif_licenses WHERE id=?", (uid,)).fetchone():
            continue
        grant = clean(Grant(**entry["license"]), as_of=dt.date(2025, 1, 1))
        add(
            c,
            uid,
            entry["title"],
            entry["summary"],
            select_style(Idea(**entry["style"])),
            None,
            grant,
            "fixture",
        )
        c.execute(
            """UPDATE motif_licenses SET state='valid',checked_by='fixture',decided_at=?,note=? WHERE id=?""",
            (now(), "配置内置的合成样例", uid),
        )
        log(c, uid, "载入内置样本", "fixture", {"number": entry["id"]})


def adapt(c, form):
    if not form.source_asset:
        return select_style(form.idea)
    grant = fetch(c, form.source_asset)
    require(
        allowed(grant, "adapt", form.idea.kind),
        "授权未生效，或当前地域和品类没有改编许可",
        "scope",
        409,
    )
    require(form.idea.reference is None, "改编稿只能绑定一个纹样来源", "scope")
    origin = grant["style"]
    fallback = {
        k: origin[k] for k in ("motif", "palette", "finish") if getattr(form.idea, k) == "auto"
    }
    style = select_style(form.idea.model_copy(update=fallback))
    style["trace"].append("取自授权稿 " + grant["id"])
    style["provenance"] = grant["id"]
    style["stamp"] = digest([grant["version"], style["stamp"]])[:12]
    return style


def production_right(c, design, mode, market, through=None):
    """Bind the grant to this exact approved design, never to a free-form client ID."""
    contest = c.execute("SELECT * FROM festival_trials WHERE design=?", (design["id"],)).fetchone()
    if contest:
        require(
            contest["state"] == "winner" and mode == "limited",
            "赛稿须完成终评且仅可限量联名",
            "scope",
            409,
        )
    if design["source_asset"]:
        row = fetch(c, design["source_asset"])
        require(
            row["id"] == design["style"].get("provenance")
            and allowed(row, "adapt", design["kind"], market, through=through),
            "原图改编许可或地域不符",
            "scope",
            409,
        )
    else:
        match = c.execute("SELECT * FROM motif_licenses WHERE design=?", (design["id"],)).fetchone()
        if contest:
            require(
                match and json.loads(match["permit"]).get("trial") == contest["id"],
                "须另行登记限量许可",
                "scope",
                409,
            )
        if not match:
            require(
                not design["style"].get("reference"),
                "参考图只许可构思，生产前请先将此稿登记并核对商业许可",
                "scope",
                409,
            )
            return {"origin": "本地自制", "stamp": design["style"]["stamp"], "asset": None}
        row = unpack(match)
    require(
        allowed(row, mode, design["kind"], market, through=through),
        "许可限制了用途、品类、销售地域或预计交付日",
        "scope",
        409,
    )
    return {
        "origin": row["permit"]["source"],
        "asset": row["id"],
        "permit": row["permit"],
        "version": row["version"],
        "stamp": design["style"]["stamp"],
    }


@api.get("/rules")
def rules():
    """入库字段、允许用途与地域。"""
    return {k: v for k, v in POLICY.items() if k != "samples"}


@api.post("", status_code=201)
def register(form: Register, actor: str = Depends(identity)):
    """将已复核的原创方案登记为可审查纹样。"""
    role(actor, "editor")
    permit = clean(form.permit)
    with unit(True) as c:
        row = found(c.execute("SELECT * FROM designs WHERE id=?", (form.design,)).fetchone())
        require(
            row["status"] == "approved" and row["reviewer"] == "reviewer",
            "只登记已复核稿",
            "review",
            409,
        )
        require(
            row["source_asset"] is None, "改编稿沿用上游许可，不可转登记为独立来源", "scope", 409
        )
        require(row["kind"] in permit["kinds"], "许可须覆盖原方案对应的品类", "scope")
        trial = c.execute("SELECT * FROM festival_trials WHERE design=?", (form.design,)).fetchone()
        if trial:
            require(
                trial["state"] == "winner" and trial["id"] == permit.get("trial"),
                "赛稿须终评入选并核对试样编号",
                "scope",
                409,
            )
            require(
                permit.get("limit")
                and permit["limit"] <= trial["cap"]
                and set(permit["uses"]) == {"display", "limited"}
                and permit["kinds"] == [row["kind"]],
                "须明确联名数量上限，按赛道限于陈列与限量联名",
                "scope",
                409,
            )
        else:
            require(
                "trial" not in permit and "limit" not in permit,
                "普通稿不可绑定赛稿许可",
                "scope",
                409,
            )
        return add(
            c,
            code("A"),
            form.title,
            form.summary,
            json.loads(row["style"]),
            form.design,
            permit,
            actor,
        )


@api.get("")
def inventory(actor: str = Depends(identity)):
    role(actor, "publisher", "editor")
    with unit() as c:
        rows = [unpack(r) for r in c.execute("SELECT * FROM motif_licenses ORDER BY rowid DESC")]
        return [
            {k: v for k, v in r.items() if k != "style"} | {"stamp": r["style"]["stamp"]}
            for r in rows
        ]


@api.get("/{uid}")
def detail(uid: str, actor: str = Depends(identity)):
    role(actor, "publisher", "editor")
    with unit() as c:
        row = fetch(c, uid)
        return {
            **row,
            "history": trail(c, uid),
            "svg": vector(row["style"]) if row["effective"] in ("valid", "pending") else None,
        }


@api.post("/{uid}/moderate")
def moderate(uid: str, form: Moderation, actor: str = Depends(identity)):
    role(actor, "publisher")
    require(form.checked, "请核验来源、许可凭证、范围与期限")
    note = plain(form.note, 130, 3)
    with unit(True) as c:
        row = fetch(c, uid)
        require(row["version"] == form.version, "许可版本已变化", "version", 409)
        previous = "valid" if form.decision == "revoked" else "pending"
        require(row["state"] == previous, "当前状态不能执行此操作", "state", 409)
        if form.decision == "valid":
            clean(Grant(**row["permit"]))
        c.execute(
            "UPDATE motif_licenses SET state=?,checked_by=?,decided_at=?,note=? WHERE id=?",
            (form.decision, actor, now(), note, uid),
        )
        log(
            c,
            uid,
            {"valid": "许可通过", "rejected": "拒绝登记", "revoked": "撤回许可"}[form.decision],
            actor,
            {"note": note, "prior": form.version},
        )
        return fetch(c, uid)


def rank(row, text, reference):
    style = row["style"]
    if not text and reference is None:
        return 0, []
    shapes, colors, _, _ = infer(text, reference)
    target = style["motif"]
    scheme = style["palette"]
    a = MOTIFS[target]
    b = PALETTES[scheme]
    parts = set(grams(text))
    words = set(
        grams(" ".join([row["title"], row["summary"], a["name"], a["description"], b["name"]]))
    )
    scores = [len(parts & words) / max(1, len(parts)), shapes[target], colors[scheme]]
    evidence = []
    if scores[0] > 0:
        evidence.append("文字相关")
    if scores[1] > 0 and target == max(shapes, key=shapes.get):
        evidence.append(a["name"])
    if scores[2] > 0 and scheme == max(colors, key=colors.get):
        evidence.append(b["name"])
    if reference:
        evidence.append("色彩与结构相似度")
    # Ranking score, not a probability.
    score = scores[0] * 0.56 + scores[1] * 0.24 + scores[2] * 0.20
    return round(score, 6), evidence


@api.post("/search")
def search(form: Query):
    """先按用途、品类与地域过滤，再按文字、色彩和结构相关度排序。"""
    text = plain(unicodedata.normalize("NFKC", form.text), 70, 0)
    if form.reference:
        form.reference.validate_use()
    require(form.use in POLICY["uses"], "请选择允许的用途")
    require(not form.kind or form.kind in POLICY["products"], "请选择支持的品类")
    output = []
    with unit() as c:
        for r in c.execute("SELECT * FROM motif_licenses WHERE state='valid'"):
            row = unpack(r)
            if not allowed(row, form.use, form.kind, form.market):
                continue
            style = row["style"]
            score, evidence = rank(row, text, form.reference)
            output.append(
                {
                    **{k: row[k] for k in ("id", "title", "summary", "permit", "version")},
                    "style": {
                        k: style[k]
                        for k in (
                            "kind",
                            "motif",
                            "palette",
                            "finish",
                            "variant",
                            "name",
                            "stamp",
                            "prompt",
                        )
                    },
                    "score": score,
                    "matched": evidence,
                    "svg": vector(style),
                }
            )
    return sorted(output, key=lambda r: (-r["score"], r["id"]))[: form.limit]
