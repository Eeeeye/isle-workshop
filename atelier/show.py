"""Deterministic mini sites. No DNS, outbound links, trackers or publishing service."""

from functools import lru_cache
from html import escape
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, Response

from .core import ROOT, conf, digest, encode, found
from .desks import LANGS, SETTINGS, copy, profile
from .objects import art

api = APIRouter(tags=["三语独立站与目录包"])
LABELS = conf("site")
STATIC = ROOT / "assets" / "exhibit"
HTML_LANG = {"zh": "zh-Hans", "en": "en", "ja": "ja"}


def domain(key):
    profile(key)
    return f"https://{key}.isle.example/"


def url(key, lang):
    return domain(key) + lang + "/"


@lru_cache(maxsize=12)
def edition(key):
    p = profile(key)
    return digest(
        [
            SETTINGS["edition"],
            p,
            LABELS,
            SETTINGS["services"],
            SETTINGS["topics"],
            art(p),
            *(f.read_text(encoding="utf-8") for f in sorted(STATIC.glob("*")) if f.is_file()),
        ]
    )[:16]


def metadata(key, lang):
    p = profile(key)
    found(HTML_LANG.get(lang))
    label = LABELS[lang]
    name = p["product"][lang]
    title = f"{name} · {label['edition']} | {SETTINGS['title'][lang]}"
    description = p["scene"][lang]
    obj = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": name,
        "sku": p["sku"],
        "description": description,
        "image": domain(key) + "poster.svg",
        "url": url(key, lang),
    }
    return {
        "title": title,
        "description": description,
        "canonical": url(key, lang),
        "structured": obj,
        "alternates": {
            **{HTML_LANG[k]: url(key, k) for k in LANGS},
            "x-default": url(key, SETTINGS["primary"]),
        },
        "path": f"/show/{key}/{lang}/",
        "htmlLang": HTML_LANG[lang],
        "indexing": "noindex,follow",
    }


@api.get("/api/desks/{key}/site")
def manifest(key: str):
    p = profile(key)
    return {
        "sku": p["sku"],
        "version": edition(key),
        "languages": {locale: metadata(key, locale) for locale in LANGS},
        "image": f"/show/{key}/poster.svg",
        "archive": f"/api/desks/{key}/catalog.zip",
    }


def render(key, lang):
    p = profile(key)
    meta = metadata(key, lang)
    title = escape(meta["title"])
    name = escape(p["product"][lang])
    if lang == "ja" and "の" in name:
        noun, modifier = name.split("の", 1)
        name = f"<span>{noun}の</span><wbr/><span>{modifier}</span>"
    description = escape(meta["description"])
    label = LABELS[lang]
    nav = "".join(
        f'<a class="language" href="../{locale}/index.html" hreflang="{HTML_LANG[locale]}"'
        + (' aria-current="page"' if locale == lang else "")
        + f">{escape(text)}</a>"
        for locale, text in LANGS.items()
    )
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{locale}" href="{link}"/>'
        for locale, link in meta["alternates"].items()
    )
    cards = "".join(
        f'<article id="{r["topic"]}"><b>0{i}</b><h3>{escape(r["title"])}</h3><p>{escape(r["content"])}</p></article>'
        for i, r in enumerate(copy(key, lang), 1)
    )
    offers = "".join(
        f'<option value="{v}">{escape(d[lang])}</option>' for v, d in SETTINGS["services"].items()
    )
    markets = "".join(
        f'<option value="{v}">{escape(label[v])}</option>' for v in SETTINGS["markets"]
    )
    text = {k: escape(v) for k, v in label.items()}
    data = encode(meta["structured"]).replace("<", "\\u003c").replace(">", "\\u003e")
    return f"""<!doctype html>
<html lang="{meta["htmlLang"]}">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<meta name="robots" content="{meta["indexing"]}"/>
<title>{title}</title>
<meta name="description" content="{description}"/>
<meta property="og:title" content="{title}"/>
<meta property="og:description" content="{description}"/>
<meta property="og:image" content="{domain(key)}poster.svg"/>
<meta property="og:url" content="{meta["canonical"]}"/>
<link rel="canonical" href="{meta["canonical"]}"/>
{alternates}
<link rel="icon" href="data:,"/>
<link rel="stylesheet" href="../site.css"/>
<script type="application/ld+json">{data}</script>
<script src="../intake.js" defer></script>
</head>
<body>
<div class="wrap">
<header><a href="#product" class="word">{escape(SETTINGS["title"][lang])}</a><nav>{nav}</nav></header>
<main>
<section class="hero" id="product">
  <div><div class="eyebrow">{text["edition"]} &nbsp; / &nbsp; {p["sku"]}</div>
    <h1>{name}</h1><p>{description}</p>
    <div class="bar">
      <a class="cta" href="#ask">{text["contact"]} <span aria-hidden="true">↘</span></a>
      <a href="#details">{text["visit"]}</a>
    </div>
    <div class="metrics">
       <div><small>{text["minimum"]}</small><strong class="number">{p["minimum"]} <small>{text["units"]}</small></strong></div>
       <div><small>{text["lead"]}</small><strong class="number">{p["sample_days"]} <small>{text["days"]}</small></strong></div>
    </div>
  </div>
  <img src="../poster.svg" width="720" height="600" alt="{escape(p["product"][lang])}"/>
</section>
<section id="details"><h2>{text["details"]}</h2><div class="cards">{cards}</div></section>
<section class="note">
  <div><h2 id="intro">{text["form"]}</h2><p>{text["note"]}</p></div>
  <form id="ask" aria-labelledby="intro" method="post" data-industry="{key}" data-lang="{lang}" data-version="{edition(key)}"
     data-offline="{text["localonly"]}" data-success="{text["saved"]}" data-failure="{text["failure"]}">
    <fieldset>
    <label class="full">{text["service"]}<select name="service">{offers}</select></label>
    <label>{text["quantity"]}<input type="number" required name="quantity" min="1" max="9999" value="1"/></label>
    <label>{text["region"]}<select name="market">{markets}</select></label>
    <label class="full">{text["question"]}<textarea name="question" required minlength="2" maxlength="180" placeholder="{text["placeholder"]}"></textarea></label>
    <label class="full check"><input type="checkbox" required name="consent" value="yes"/>{text["consent"]}</label>
    </fieldset>
    <button type="submit" disabled>{text["button"]}</button>
    <output id="response" tabindex="-1" aria-live="polite"></output>
  </form>
</section>
</main>
<footer><small>{text["claims"]}</small><small>{p["sku"]} &nbsp; / &nbsp; {escape(p["version"])}</small></footer>
</div>
</body>
</html>"""


def site_files(key):
    p = profile(key)
    xml = "".join(f"<url><loc>{url(key, locale)}</loc></url>" for locale in LANGS)
    doc = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml}</urlset>'
    return {
        "site.css": (STATIC / "site.css").read_bytes(),
        "intake.js": (STATIC / "intake.js").read_bytes(),
        "poster.svg": art(p).encode(),
        "sitemap.xml": doc.encode(),
        "robots.txt": b"User-agent: *\nDisallow: /\n",
        "catalog.json": encode(manifest(key)).encode(),
        **{f"{lang}/index.html": render(key, lang).encode() for lang in LANGS},
    }


@api.get("/api/desks/{key}/catalog.zip", response_class=Response)
def download(key: str):
    """下载三语目录。离线只读，入口为 zh/index.html。"""
    out = BytesIO()
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as z:
        for path, b in sorted(site_files(key).items()):
            rec = ZipInfo(path, (2026, 1, 1, 0, 0, 0))
            rec.external_attr = 0o100644 << 16
            z.writestr(rec, b, compress_type=ZIP_DEFLATED)
    return Response(
        out.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{key}-catalog.zip"'},
    )


@api.get("/show/{key}/poster.svg", response_class=Response)
def poster(key: str):
    return Response(art(profile(key)), media_type="image/svg+xml")


@api.get("/show/{key}/site.css", response_class=Response)
def sheets(key: str):
    profile(key)
    return Response((STATIC / "site.css").read_bytes(), media_type="text/css")


@api.get("/show/{key}/intake.js", response_class=Response)
def intake_script(key: str):
    profile(key)
    return Response((STATIC / "intake.js").read_bytes(), media_type="text/javascript")


@api.get("/show/{key}/{lang}/", response_class=HTMLResponse)
@api.get("/show/{key}/{lang}/index.html", response_class=HTMLResponse, include_in_schema=False)
def showcase(key: str, lang: str):
    """打开本机预览。所有可售名称、规格与场景均为虚构。"""
    return HTMLResponse(render(key, lang))
