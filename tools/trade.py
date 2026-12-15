"""Check the actual generated files, pages, forms and review queue via loopback."""

import io
import json
import re
import secrets
from html import escape
from zipfile import ZipFile

from .http_client import call

DESKS = "/api/desks"


def token():
    return secrets.token_hex(12)


def sites():
    desks = call(DESKS)
    assert len(desks["profiles"]) == 6
    for p in desks["profiles"]:
        key = p["key"]
        url = f"{DESKS}/{key}"
        info = call(url + "/site")
        assert info["sku"] == p["sku"] and set(info["languages"]) == {"zh", "en", "ja"}
        poster = call(info["image"], raw=True)
        with ZipFile(io.BytesIO(call(info["archive"], raw=True))) as z:
            assert z.testzip() is None and len(z.namelist()) == 9
            assert z.read("poster.svg") == poster
            assert json.loads(z.read("catalog.json")) == info
            assert b"Disallow: /" in z.read("robots.txt")
            for asset in ("site.css", "intake.js"):
                assert call(f"/show/{key}/{asset}", raw=True) == z.read(asset)
            for lang, m in info["languages"].items():
                html = call(m["path"], raw=True).decode()
                assert html == z.read(lang + "/index.html").decode()
                assert html == call(m["path"] + "index.html", raw=True).decode()
                assert f'<html lang="{m["htmlLang"]}">' in html
                assert f"<title>{escape(m['title'])}</title>" in html
                assert f'<meta name="description" content="{escape(p["scene"][lang])}"/>' in html
                assert m["canonical"] == f"https://{key}.isle.example/{lang}/"
                assert f'rel="canonical" href="{m["canonical"]}"' in html
                assert m["canonical"].encode() in z.read("sitemap.xml")
                for other, full in m["alternates"].items():
                    assert f'rel="alternate" hreflang="{other}" href="{full}"' in html
                raw = re.search(
                    r'<script type="application/ld\+json">(.*?)</script>', html, re.S
                ).group(1)
                entity = json.loads(raw)
                assert entity == m["structured"] and entity["name"] == p["product"][lang]
                assert entity["@type"] == "Product" and entity["sku"] == p["sku"]
                assert f'data-version="{info["version"]}"' in html
                assert 'name="consent"' in html and 'name="question"' in html
                docs = call(url + "/notes?lang=" + lang)
                assert len(docs) == 4 and all(escape(d["content"]) in html for d in docs)
    call("/show/unknown/zh/", status=404, raw=True)
    call("/show/wood/de/", status=404, raw=True)
    print("M3 HTTP · 6 catalog archives, 18 pages, 72 cards, language links, JSON-LD and opt-in OK")


def sample(key, lang, question, quantity, team, queue):
    url = f"{DESKS}/{key}"
    entry = url + "/inquiries"
    before = call(url + "/metrics", actor="manager")
    version = call(url + "/site")["version"]
    data = {
        "lang": lang,
        "service": "sample",
        "market": "east",
        "channel": "partner",
        "question": question,
        "quantity": quantity,
        "version": version,
        "token": token(),
        "consent": True,
    }
    assert call(entry, data | {"consent": False}, status=422)["code"] == "consent"
    assert call(entry, data | {"version": "0" * 16}, status=409)["code"] == "version"
    answer = call(url + "/answer", {"lang": lang, "text": question})
    assert answer["review_required"] and answer["route"] == "review"
    saved = call(entry, data, status=201)
    assert sorted(saved) == ["id", "recorded"] and call(entry, data, status=201) == saved
    path = entry + "/" + saved["id"]
    call(path, actor="buyer", status=403)
    row = call(path, actor="sales")
    assert row["advice"] == answer
    assert row["team"] == team and row["priority"] == queue
    assert any(r["id"] == row["id"] for r in call(entry, actor="manager"))
    assert call(url + "/metrics", actor="manager")["total"] == before["total"] + 1
    for step, stage, extra in [
        ("approve", "ready", {"reply": answer["draft"]}),
        ("follow", "followed", {"days": 3}),
        ("sample", "sample", {"days": 5}),
        ("won", "won", {}),
        ("erase", "erased", {}),
    ]:
        act = {
            "token": token(),
            "revision": row["rev"],
            "step": step,
            "memo": "演练已核对",
            "checked": True,
            **extra,
        }
        link = path + "/actions"
        call(link, act, "manager", status=403)
        call(link, act | {"checked": False}, "sales", status=422)
        row = call(link, act, "sales")
        assert row["stage"] == stage and row["rev"] == act["revision"] + 1
        assert call(link, act, "sales") == row
        if step == "won":
            current = call(url + "/metrics", actor="sales")
            for name in ("contacted", "reviewed", "won"):
                assert current[name] == before[name] + 1
            assert current["channel"]["partner"] == before["channel"]["partner"] + 1
            assert current["language"][lang] == before["language"][lang] + 1
    assert not row["prompt"] and not row["advice"] and not row["touches"] and not row["reply"]
    assert call(entry, data, status=409)["code"] == "erased"
    final = call(url + "/metrics", actor="manager")
    assert before["total"] == final["total"] and before["won"] == final["won"]


def inspect():
    sites()
    sample("jewel", "zh", "打样需要准备什么？", 200, "首饰打样组", "priority")
    sample("wood", "en", "What should we prepare for a sample?", 12, "木作试制组", "sample")
    print(
        "M3 HTTP · 2 sectors from submission to review, follow-up, sample, simulated win and withdrawal OK"
    )
