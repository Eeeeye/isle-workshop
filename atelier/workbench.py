"""M1 · drafts, rule checks, workshop revisions and independent craft sign-off."""

import json
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import Field

from .core import (
    PEOPLE,
    Form,
    code,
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
from .pattern import FINISH, MOTIFS, PALETTES, Idea, presentation, vector
from .rights import adapt
from .standards import CASES, PRODUCTS, RULES, assess, formula, proof, validate_caps

api = APIRouter(prefix="/api", tags=["设计与复核"])


class Draft(Form):
    idea: Idea
    measures: dict[str, float]
    workshop: str
    source_asset: str | None = None


class Review(Form):
    decision: Literal["approved", "revise"]
    note: str = Field(min_length=3, max_length=120)
    stamp: str = Field(min_length=12, max_length=12)


class Setup(Form):
    revision: int = Field(gt=0)
    caps: dict[str, float]
    note: str = Field(min_length=3, max_length=110)


def equipment(row):
    return {**json.loads(row["content"]), "revision": row["revision"]}


def shop(c, sid):
    return equipment(found(c.execute("SELECT * FROM equipment WHERE id=?", (sid,)).fetchone()))


def evaluate(kind, values, workshop, style):
    revision = workshop["revision"]
    bare = {k: v for k, v in workshop.items() if k != "revision"}
    return assess(kind, values, bare, revision, style)


def describe(c, row, detail=False):
    result = dict(row)
    for field in ("style", "measures", "report"):
        result[field] = json.loads(result[field])
    current = shop(c, row["shop"])
    revision = current.pop("revision")
    result["outdated"] = formula(row["kind"], current, revision) != result["report"]["standard"]
    entry = c.execute(
        """SELECT t.id,t.entry,t.state,t.cap,m.permit,m.state AS review FROM festival_trials t
       LEFT JOIN motif_licenses m ON m.design=t.design WHERE t.design=?""",
        (row["id"],),
    ).fetchone()
    if entry:
        result["festival"] = {k: entry[k] for k in ("id", "entry", "state", "cap", "review")}
        if entry["permit"]:
            result["festival"]["limit"] = json.loads(entry["permit"])["limit"]
    if detail:
        result["visual"] = presentation(result["style"])
        result["history"] = trail(c, row["id"])
    return result


def fetch_design(c, uid, detail=False):
    row = found(c.execute("SELECT * FROM designs WHERE id=?", (uid,)).fetchone())
    return describe(c, row, detail)


def require_approved(c, uid):
    d = fetch_design(c, uid)
    require(
        d["status"] == "approved" and d["report"]["feasible"] and d["reviewer"] == "reviewer",
        "请先通过工艺师复核",
        "review",
        409,
    )
    require(not d["outdated"], "工位参数已变化，请重新评估", "revision", 409)
    return d


def style_for(c, form):
    return adapt(c, form)


@api.get("/catalog")
def catalog():
    """工位、规则、系列标签、案例与演练角色。"""
    with unit() as c:
        machines = [equipment(r) for r in c.execute("SELECT * FROM equipment ORDER BY id")]
    return dict(
        products=PRODUCTS,
        workshops=machines,
        rules=RULES,
        fixtures=CASES,
        people=PEOPLE,
        finishes=FINISH,
        motifs=[{k: v for k, v in e.items() if k != "examples"} for e in MOTIFS.values()],
        palettes=[{k: v for k, v in e.items() if k != "examples"} for e in PALETTES.values()],
    )


@api.get("/proof")
def check_baseline():
    """只对比仓库中的原始工艺约束与人工预设值。"""
    return proof()


@api.post("/preview")
def preview(form: Draft):
    """在内存里拟合文字与参考特征，返回三款图样和当前工位评估。"""
    with unit() as c:
        selected = style_for(c, form)
        family = [selected]
        for delta in (1, 2):
            other = form.model_copy(
                update={
                    "idea": form.idea.model_copy(
                        update={"variant": (form.idea.variant + delta) % 10000}
                    )
                }
            )
            family.append(style_for(c, other))
        variants = [
            {"stamp": s["stamp"], "variant": s["variant"], "petals": s["petals"], "svg": vector(s)}
            for s in family
        ]
        return dict(
            visual=presentation(selected),
            variants=variants,
            report=evaluate(form.idea.kind, form.measures, shop(c, form.workshop), selected),
        )


@api.post("/designs", status_code=201)
def save(form: Draft, actor: str = Depends(identity)):
    """保存一个不可覆盖的概念快照。工艺师只能复核，不能修改尺寸。"""
    role(actor, "designer", "buyer")
    with unit(True) as c:
        style = style_for(c, form)
        current = shop(c, form.workshop)
        decision = evaluate(form.idea.kind, form.measures, current, style)
        uid = code("D")
        c.execute(
            """INSERT INTO designs(id,owner,created,kind,shop,revision,style,measures,report,status,source_asset)
          VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                uid,
                actor,
                now(),
                form.idea.kind,
                form.workshop,
                current["revision"],
                encode(style),
                encode(form.measures),
                encode(decision),
                decision["status"],
                form.source_asset,
            ),
        )
        log(
            c,
            uid,
            "初判完成",
            actor,
            dict(style=style["stamp"], revision=current["revision"], failed=decision["failed"]),
        )
        return fetch_design(c, uid, True)


@api.get("/designs")
def recent(limit: int = Query(28, ge=1, le=80)):
    with unit() as c:
        return [
            describe(c, r)
            for r in c.execute("SELECT * FROM designs ORDER BY rowid DESC LIMIT ?", (limit,))
        ]


@api.get("/designs/{uid}")
def one(uid: str):
    with unit() as c:
        return fetch_design(c, uid, True)


@api.get("/designs/{uid}/vector")
def download(uid: str):
    with unit() as c:
        row = fetch_design(c, uid)
    return Response(
        content=vector(row["style"]),
        media_type="image/svg+xml",
        headers={"Content-Disposition": f'attachment; filename="{row["id"]}.svg"'},
    )


@api.post("/designs/{uid}/review")
def review(uid: str, form: Review, actor: str = Depends(identity)):
    """复核人须提交意见和确认稿指纹。硬性失败不能越过。"""
    role(actor, "reviewer")
    note = plain(form.note, 120, 3)
    with unit(True) as c:
        d = fetch_design(c, uid)
        require(
            d["status"] == "pending" and d["report"]["feasible"],
            "只能复核待审的可制造方案",
            "state",
            409,
        )
        require(
            form.stamp == d["style"]["stamp"] and not d["outdated"],
            "工位或稿件已变化，请重新送审",
            "revision",
            409,
        )
        c.execute(
            "UPDATE designs SET reviewer=?,reviewed_at=?,status=?,note=? WHERE id=?",
            (actor, now(), form.decision, note, uid),
        )
        log(
            c,
            uid,
            "复核通过" if form.decision == "approved" else "退回修改",
            actor,
            dict(note=note, stamp=form.stamp),
        )
        return fetch_design(c, uid, True)


@api.put("/equipment/{sid}")
def update(sid: str, form: Setup, actor: str = Depends(identity)):
    """更新设备能力。保留旧值、理由与版本号。"""
    role(actor, "manager")
    note = plain(form.note, 110, 3)
    with unit(True) as c:
        current = shop(c, sid)
        require(
            form.revision == current["revision"], "工位已有新版本，请刷新后再改", "revision", 409
        )
        validate_caps(current, form.caps)
        require(current["caps"] != form.caps, "请至少更新一项工位能力")
        data = {**current, "caps": form.caps}
        del data["revision"]
        c.execute(
            "UPDATE equipment SET content=?,revision=revision+1 WHERE id=?", (encode(data), sid)
        )
        changes = {
            k: [current["caps"][k], v] for k, v in form.caps.items() if current["caps"][k] != v
        }
        log(
            c,
            sid,
            "更新工位",
            actor,
            dict(previous=current["revision"], changed=changes, note=note),
        )
        return shop(c, sid)


@api.get("/equipment/{sid}/history")
def revisions(sid: str):
    with unit() as c:
        shop(c, sid)
        return trail(c, sid)
