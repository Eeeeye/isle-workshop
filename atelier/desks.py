"""One small retrieval index per industry. Answers are bounded by published notes."""

import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache
from typing import Literal

from fastapi import APIRouter
from pydantic import Field

from .core import Form, conf, digest, found, plain, require

SETTINGS = conf("desks")
LANGS = SETTINGS["languages"]
TOPICS = SETTINGS["topics"]
PROFILES = {p["key"]: p for p in SETTINGS["profiles"]}
api = APIRouter(prefix="/api/desks", tags=["企业知识与询盘助手"])


def validate(cfg):
    profiles = cfg["profiles"]
    languages = set(cfg["languages"])
    require(languages == {"zh", "en", "ja"} and cfg["primary"] in languages, "需要三语界面")
    require(set(cfg["topics"]) == {"proof", "craft", "pack", "batch"}, "目录缺少资料类型")
    require(
        len({x["key"] for x in profiles}) == len({x["sku"] for x in profiles}) == len(profiles),
        "行业代号或款号重复",
    )
    for d in profiles:
        require(
            re.fullmatch("[a-z]{3,12}", d["key"]) and re.fullmatch("[A-Z]{2}-[0-9]{2}", d["sku"]),
            "代号格式无效",
        )
        require(
            all(
                type(d[k]) is int and 0 < d[k] < 10000
                for k in ("minimum", "sample_days", "activation")
            )
            and d["activation"] >= d["minimum"],
            "批量和样期无效",
        )
        for k in ("product", "scene", "craft", "proof", "pack"):
            require(
                set(d[k]) == languages and all(plain(x, 300, 2) for x in d[k].values()),
                "请补齐三语文案",
            )
        require(d["features"] and d["owner"] and d["version"], "行业资料不完整")
    for topic in cfg["topics"].values():
        require(set(topic["name"]) == languages and topic["phrases"], "主题缺少示例语句")
    require(
        all(type(n) is int and 0 < n <= 168 for n in cfg["routing"]["hours"].values()),
        "跟进窗口无效",
    )


validate(SETTINGS)


def profile(key):
    return found(PROFILES.get(key))


def copy(key, lang):
    """Build four localised evidence cards from the same product record."""
    p = profile(key)
    require(lang in LANGS, "请选择已配置的语言")
    days, qty = p["sample_days"], p["minimum"]
    sample = {
        "zh": f"样期参考为资料确认后 {days} 个自然日。",
        "en": f"Allow about {days} calendar days for a sample after specification review.",
        "ja": f"試作は仕様確認から約{days}日が目安です。",
    }
    lot = {
        "zh": f"演练起订量为 {qty} 个销售单位。确认样稿后，由工位按数量和产能复核排期。",
        "en": f"The pilot minimum is {qty} sale units. Once the sample is approved, the workshop checks quantity against capacity before confirming a schedule.",
        "ja": f"試験ロットは{qty}販売単位からです。見本の承認後、数量と生産能力を照合して日程を確認します。",
    }
    body = {
        "craft": p["craft"][lang],
        "proof": sample[lang] + " " + p["proof"][lang],
        "batch": lot[lang],
        "pack": p["pack"][lang],
    }
    return [
        {
            "id": f"{p['sku']}/{topic}/{lang}",
            "version": p["version"],
            "topic": topic,
            "title": desc["name"][lang],
            "content": body[topic],
            "fingerprint": digest([p["sku"], p["version"], topic, lang, body[topic]])[:12],
        }
        for topic, desc in TOPICS.items()
    ]


def normalized(s):
    return unicodedata.normalize("NFKC", s).casefold()


def terms(s):
    for part in re.findall(r"[a-z0-9]+|[\u3040-\u30ff\u3400-\u9fff]+", normalized(s)):
        if part.isascii() or len(part) == 1:
            yield part
        else:
            for n in (2, 3):
                for j in range(len(part) - n + 1):
                    yield part[j : j + n]


def mentions(s, phrase):
    # Avoid 'pack' in 'backpack' or 'lot' in 'pilot'.
    term = normalized(phrase)
    if term.isascii():
        return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", s) is not None
    return term in s


@lru_cache(maxsize=48)
def index(key, lang):
    p = profile(key)
    docs = copy(key, lang)
    corpus = {}
    df = Counter()
    for d in docs:
        t = d["topic"]
        weighted = TOPICS[t]["phrases"] + (p["features"] if t == "craft" else [])
        freq = Counter(terms(" ".join([d["content"], d["title"], *weighted])))
        corpus[t] = (d, freq, weighted)
        df.update(freq.keys())
    n = len(docs)
    lengths = [f.total() for _, f, _ in corpus.values()]
    return (
        corpus,
        {w: math.log(1 + (n - v + 0.5) / (v + 0.5)) for w, v in df.items()},
        sum(lengths) / n,
    )


def match(key, lang, s):
    corpus, idf, avg = index(key, lang)
    q = set(terms(s))
    ranked = []
    for d, f, phrases in corpus.values():
        hints = sorted({w for w in phrases if mentions(s, w)}, key=lambda w: (-len(w), w))
        if not hints:
            continue
        length = 1.2 * (0.25 + 0.75 * f.total() / avg)
        score = sum(idf[t] * f[t] * 2.2 / (f[t] + length) for t in sorted(q & f.keys()))
        ranked.append(
            {"document": d, "matches": hints[:4], "score": round(score + 2 * min(2, len(hints)), 4)}
        )
    return sorted(ranked, key=lambda row: (-row["score"], row["document"]["id"]))


def assist(key, lang, question):
    p = profile(key)
    require(lang in LANGS, "未配置此语种")
    text = normalized(plain(question, 180, 2))
    reason = None
    if any(mentions(text, w) for w in SETTINGS["escalation"]):
        reason = "超出资料可答范围，请由指定人员核对"
    elif any(
        k != key
        and (
            normalized(o["sku"]) in text
            or any(
                mentions(text, w) for w in o["features"] if len(w) > 1 and w not in p["features"]
            )
        )
        for k, o in PROFILES.items()
    ):
        reason = "提到其他行业或款号，请核对档案"
    hits = [] if reason else match(key, lang, text)
    if not hits and not reason:
        reason = "没有匹配到已核对的知识卡"
    if len(hits) > 2:
        reason = "涉及三个以上主题，请拆分核实"
        hits = []
    fallback = {
        "zh": "请补充款号和想核对的规格，由业务专员复核后答复。",
        "en": "Please confirm the product code and the detail to check. A specialist will need to review this request.",
        "ja": "品番と確認したい仕様をお知らせください。担当者の確認が必要です。",
    }
    draft = " ".join(h["document"]["content"] for h in hits) if hits else fallback[lang]
    return {
        "sku": p["sku"],
        "lang": lang,
        "route": "review" if hits else "manual",
        "reason": reason,
        "draft": draft,
        "evidence": hits,
        "review_required": True,
    }


class Question(Form):
    lang: Literal["zh", "en", "ja"] = "zh"
    text: str = Field(min_length=2, max_length=180)


@api.get("")
def list_desks():
    return {
        k: SETTINGS[k]
        for k in ("languages", "profiles", "topics", "services", "channels", "routing", "markets")
    }


@api.get("/{key}/notes")
def notes(key: str, lang: str = "zh"):
    return copy(key, lang)


@api.post("/{key}/answer")
def answer(key: str, form: Question):
    """只返回对应款号、语种和有效资料内的原句。所有草稿须复核。"""
    return assist(key, form.lang, form.text)
