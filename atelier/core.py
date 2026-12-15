"""Small, isolated sample store. All actor records describe fictional workshop roles."""

import datetime as dt
import hashlib
import json
import os
import re
import secrets
import sqlite3
import unicodedata
from contextlib import contextmanager
from pathlib import Path

from fastapi import Header
from pydantic import BaseModel, ConfigDict

ROOT = Path(__file__).resolve().parents[1]
ZONE = dt.timezone(dt.timedelta(hours=8))
STORE = Path(os.getenv("ISLE_STORE", ROOT / "work"))
CONFIG = ROOT / "config"
PEOPLE = {
    "designer": "设计师",
    "buyer": "定制顾客",
    "reviewer": "工艺师",
    "manager": "生产主管",
    "factory": "工厂",
    "qc": "质检员",
    "bookkeeper": "结算员",
    "support": "客服",
    "editor": "策展编辑",
    "publisher": "内容复核",
    "sales": "业务专员",
}
SAMPLE_END = "2099-12-31"


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class Problem(Exception):
    def __init__(self, key, detail, status):
        self.key, self.detail, self.status = key, detail, status
        super().__init__(str(key))


def require(good, detail, key="invalid", status=422):
    if not good:
        raise Problem(key, detail, status)


def found(obj):
    require(obj is not None, "未找到这项演练资料", "missing", 404)
    return obj


def role(actor, *allowed):
    require(
        actor in allowed,
        "请切换到" + "或".join(PEOPLE[i] for i in allowed) + "身份进行演练",
        "role",
        403,
    )


def identity(name: str = Header("designer", alias="X-Studio-Role")):
    # A visible simulator selector, intentionally not represented as production auth.
    require(name in PEOPLE, "演练身份无效", "role", 403)
    return name


def now():
    return dt.datetime.now(ZONE).isoformat(timespec="milliseconds")


def day():
    return dt.datetime.now(ZONE).date()


def code(prefix):
    return prefix + "-" + secrets.token_hex(6).upper()


def encode(obj):
    return json.dumps(
        obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )


def digest(obj):
    return hashlib.sha256(encode(obj).encode()).hexdigest()


def conf(name):
    return json.loads((CONFIG / f"{name}.json").read_text(encoding="utf-8"))


def plain(text, maxlength=130, minimum=1):
    clean = " ".join(unicodedata.normalize("NFKC", text).split())
    require(minimum <= len(clean) <= maxlength, "文本长度超出范围")
    require(
        not re.search(r"[<>@]|[\u0000-\u001F\u007F]|www\.|https?://|(?:\d[\s.-]*){7}", clean, re.I),
        "仅限合成内容，请移除联系方式、链接和个人资料",
        "privacy",
    )
    return clean


def open_db():
    STORE.mkdir(exist_ok=True, parents=True)
    c = sqlite3.connect(STORE / "studio.sqlite", timeout=15, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA busy_timeout=15000")
    return c


@contextmanager
def unit(write=False):
    c = open_db()
    try:
        c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield c
        c.commit()
    except BaseException:
        c.rollback()
        raise
    finally:
        c.close()


def init():
    c = open_db()
    try:
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript((ROOT / "atelier/schema.sql").read_text())
    finally:
        c.close()
    with unit(True) as c:
        for workshop in conf("workshops"):
            c.execute(
                "INSERT OR IGNORE INTO equipment(id,kind,revision,content) VALUES(?,?,1,?)",
                (workshop["id"], workshop["kind"], encode(workshop)),
            )


def log(c, topic, event, actor, data):
    c.execute(
        "INSERT INTO trail(topic,event,actor,at,data) VALUES(?,?,?,?,?)",
        (topic, event, actor, now(), encode(data)),
    )


def trail(c, topic):
    return [
        {**dict(r), "data": json.loads(r["data"]), "role": PEOPLE.get(r["actor"], "本地规则")}
        for r in c.execute("SELECT * FROM trail WHERE topic=? ORDER BY seq", (topic,))
    ]
