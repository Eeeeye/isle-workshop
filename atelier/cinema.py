"""Versioned review of an original, synthetic short. No distribution or rights transfer."""

import json
import re
from hashlib import file_digest
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import Field

from .core import (
    ROOT,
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

api = APIRouter(prefix="/api/cinema", tags=["样片、内容复核与衍生试样"])
FILM = ROOT / "assets" / "tide"
LABEL = "虚构故事 · 合成音画"


class Note(Form):
    stamp: str = Field(pattern=r"^[a-f0-9]{64}$")
    note: str = Field(min_length=5, max_length=160)


class Submit(Note):
    declaration: str = Field(max_length=46)
    verified: bool


class Decision(Note):
    result: Literal["approved", "revise", "withdrawn"]
    checks: list[int] = Field(max_length=18)


class Proof(Note):
    kind: str = Field(pattern=r"^[a-z]{3,16}$")
    batch: str = Field(pattern=r"^S-[A-Z0-9]{2,10}$")
    passed: bool
    checks: list[int] = Field(max_length=15)
    internal: bool


def coherent(book):
    """Shots partition the film and lines stay within the declared range."""
    if book["label"] != LABEL or set(book["cast"]) != {"sound", "sight"}:
        return False
    if not (
        book["fps"] == 24
        and book["duration"] == 36
        and book["width"] == 1600
        and book["height"] == 900
    ):
        return False
    cursor = 0
    seen = set()
    for row in book["shots"]:
        key = row["key"]
        if (
            row["frame"] != cursor
            or row["until"] <= cursor
            or key in seen
            or not re.fullmatch("[a-z]{2,14}", key)
        ):
            return False
        seen.add(key)
        cursor = row["until"]
    if cursor != book["fps"] * book["duration"] or len(seen) != 11:
        return False
    prev = 0
    for line in book["lines"]:
        if not prev <= line["frame"] < line["until"] <= cursor or line["who"] not in book["cast"]:
            return False
        if not line["text"].strip() or not line["zh"].strip():
            return False
        prev = line["until"]
    return len(book["lines"]) == 7 and len(book["review"]) >= 6 and all(book["review"])


def fingerprint(path):
    with path.open("rb") as src:
        return file_digest(src, "sha256").hexdigest()


def inspect_assets(book, report):
    movie = FILM / "inlet.mp4"
    keys = ("fps", "duration", "width", "height")
    if (
        not coherent(book)
        or any(book[k] != report["seconds" if k == "duration" else k] for k in keys)
        or report["frames"] != book["duration"] * book["fps"]
        or len(report["motion_rgb"]) != len(book["shots"])
        or not all(v > 0.32 for v in report["motion_rgb"])
        or movie.stat().st_size != report["size"]
        or fingerprint(movie) != report["sha256"]
    ):
        return False
    with movie.open("rb") as source:
        header = source.read(262144)
    if not (
        header[4:8] == b"ftyp"
        and b"moov" in header
        and LABEL.encode() in header
        and b"avc1" in header
        and b"mp4a" in header
    ):
        return False
    files = {"episode.json", "cover.webp", "letter.webp", "cast/pair.webp", "accessible.vtt"}
    files.update("shots/" + s["key"] + ".webp" for s in book["shots"])
    files.update(
        "cast/" + key + "-" + view + ".webp"
        for key in book["cast"]
        for view in ("front", "profile", "back")
    )
    if set(report["assets"]) != files:
        return False
    for name in files:
        p = FILM / name
        if p.is_symlink() or fingerprint(p) != report["assets"][name]:
            return False
    track = (FILM / "accessible.vtt").read_text(encoding="utf-8")
    return (
        track.startswith("WEBVTT\n")
        and LABEL in track
        and all(line["text"] in track and line["zh"] in track for line in book["lines"])
    )


def catalog():
    book = json.loads((FILM / "episode.json").read_text(encoding="utf-8"))
    rules = conf("cinema")
    report = {}
    good = False
    try:
        report = json.loads((FILM / "episode.verify.json").read_text(encoding="utf-8"))
        good = (
            rules["credit"] == LABEL
            and rules["id"] == book["id"]
            and all(r["source"] and r["limit"] and r["record"] for r in rules["materials"])
            and len(rules["materials"]) >= 4
            and len(rules["goods"]) == 4
            and all(len(r["checks"]) >= 3 and all(r["checks"]) for r in rules["goods"].values())
            and inspect_assets(book, report)
        )
    except (OSError, ValueError, KeyError, TypeError):
        # Missing, corrupt or replaced material can be inspected but never cleared.
        good = False
    return {
        "book": book,
        "guide": rules,
        "verified": bool(good),
        "report": report if good else None,
        "stamp": digest([book, rules, report]),
    }


def checked(form):
    data = catalog()
    require(data["verified"], "资料不完整或指纹不符，请先复验样片", "media", 409)
    require(form.stamp == data["stamp"], "样片或说明已变更，请刷新后重新核对", "stale", 409)
    return data, plain(form.note, 160, 5)


def summary(c, row):
    return {
        **dict(row),
        "criteria": json.loads(row["criteria"]),
        "history": trail(c, row["id"]),
        "proofs": [
            {**dict(k), "passed": bool(k["passed"]), "criteria": json.loads(k["criteria"])}
            for k in c.execute(
                "SELECT * FROM mockups WHERE screening=? ORDER BY rowid DESC", (row["id"],)
            )
        ],
    }


def read(c, uid, stamp):
    row = found(c.execute("SELECT * FROM screenings WHERE id=?", (uid,)).fetchone())
    require(row["stamp"] == stamp, "该记录绑定的是旧版样片，请重新送审", "stale", 409)
    return row


def validate(checks, items, must_complete):
    require(
        len(checks) == len(set(checks)) and set(checks) <= set(range(len(items))),
        "核对项重复或超出范围",
    )
    require(not must_complete or len(checks) == len(items), "通过前请逐条确认全部核对项")
    return encode([items[i] for i in sorted(checks)])


@api.get("")
def index():
    data = catalog()
    with unit() as c:
        rows = c.execute(
            "SELECT * FROM screenings WHERE work=? ORDER BY rowid DESC LIMIT 32",
            (data["book"]["id"],),
        ).fetchall()
        data["reviews"] = [summary(c, row) for row in rows]
    return data


@api.post("/screenings", status_code=201)
def submit(form: Submit, actor: str = Depends(identity)):
    role(actor, "editor")
    data, note = checked(form)
    require(form.declaration == LABEL and form.verified, "须确认素材清单和片内真实标识")
    uid = code("V")
    with unit(True) as c:
        exists = c.execute(
            "SELECT 1 FROM screenings WHERE stamp=? AND state IN ('submitted','approved')",
            (form.stamp,),
        ).fetchone()
        require(not exists, "该版本已送审或已通过，请刷新查看", "duplicate", 409)
        c.execute(
            """INSERT INTO screenings(id,work,stamp,state,submitted,declaration)
            VALUES(?,?,?,'submitted',?,?)""",
            (uid, data["book"]["id"], form.stamp, now(), form.declaration),
        )
        log(
            c,
            uid,
            "送交内容复核",
            actor,
            {"note": note, "stamp": form.stamp, "label": form.declaration},
        )
        return summary(c, read(c, uid, form.stamp))


@api.post("/screenings/{uid}/review")
def review(uid: str, form: Decision, actor: str = Depends(identity)):
    role(actor, "publisher")
    data, note = checked(form)
    outcome = form.result
    items = validate(form.checks, data["book"]["review"], outcome == "approved")
    with unit(True) as c:
        row = read(c, uid, form.stamp)
        current = "approved" if outcome == "withdrawn" else "submitted"
        require(row["state"] == current, "当前环节不允许这项操作", "state", 409)
        c.execute(
            "UPDATE screenings SET state=?, decided=?,response=?,criteria=? WHERE id=?",
            (outcome, now(), note, items, uid),
        )
        names = {"approved": "通过内部样片复核", "revise": "退回修改", "withdrawn": "撤回内部复核"}
        log(c, uid, names[outcome], actor, {"note": note, "checks": json.loads(items)})
        return summary(c, read(c, uid, form.stamp))


@api.post("/screenings/{uid}/proofs", status_code=201)
def proof(uid: str, form: Proof, actor: str = Depends(identity)):
    role(actor, "qc")
    data, note = checked(form)
    require(form.internal, "只允许内部试样演练")
    row = found(data["guide"]["goods"].get(form.kind))
    items = validate(form.checks, row["checks"], form.passed)
    key = code("P")
    with unit(True) as c:
        edition = read(c, uid, form.stamp)
        require(edition["state"] == "approved", "请先核实当前版本的复核状态", "state", 409)
        exists = c.execute(
            "SELECT 1 FROM mockups WHERE screening=? AND kind=? AND batch=?",
            (uid, form.kind, form.batch),
        ).fetchone()
        require(not exists, "该批次已登记，请复查记录或为改版另编批次", "duplicate", 409)
        c.execute(
            """INSERT INTO mockups(id,screening,kind,batch,opinion,criteria,checked_at,passed)
             VALUES(?,?,?,?,?,?,?,?)""",
            (key, uid, form.kind, form.batch, note, items, now(), int(form.passed)),
        )
        event = row["name"] + ("样品演练通过" if form.passed else "样品退修")
        log(c, uid, event, actor, {"note": form.batch + " · " + note, "id": key})
        return summary(c, edition)
