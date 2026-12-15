"""A local language-to-shape model and a parametric rosette grammar.

The small multinomial model is fitted from inspectable synthetic examples at startup.
It never uses uploaded image bytes. Reference features are computed by the browser.
"""

import colorsys
import hashlib
import math
import re
import unicodedata
from collections import Counter
from math import cos, pi, sin

from pydantic import Field

from .core import Form, conf, digest, plain, require

MOTIFS = {x["id"]: x for x in conf("motifs")}
PALETTES = {x["id"]: x for x in conf("palettes")}
FINISH = {"lace": "细金丝", "soft": "圆弧", "facet": "折线"}
TAU = 2 * pi


class Reference(Form):
    rgb: list[int] = Field(min_length=3, max_length=3)
    profile: list[float] = Field(min_length=3, max_length=3)
    source: str = Field(min_length=2, max_length=90)
    permission: bool

    def validate_use(self):
        require(self.permission, "请先确认参考图为自有素材，或许可包含设计参考", "rights")
        plain(self.source, 90, 2)
        require(
            all(0 <= v <= 255 for v in self.rgb) and all(0 <= v <= 1 for v in self.profile),
            "参考特征越界",
        )


class Idea(Form):
    prompt: str = Field(default="", max_length=130)
    kind: str = "pendant"
    finish: str = "auto"
    motif: str = "auto"
    palette: str = "auto"
    variant: int = Field(default=0, ge=0, le=9999)
    reference: Reference | None = None


def grams(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    for part in re.findall(r"[a-z]{2,}|[\u4e00-\u9fff]+", text):
        if part.isascii():
            yield part
            continue
        for n in (1, 2, 3):
            for i in range(len(part) - n + 1):
                yield part[i : i + n]


class Vocabulary:
    def __init__(self, records):
        counts = {
            k: Counter(t for example in x["examples"] for t in grams(example))
            for k, x in records.items()
        }
        self.terms = set().union(*(set(c) for c in counts.values()))
        # Laplace smoothing keeps rare words and very small classes well behaved.
        self.tables = {}
        alpha = 0.35
        for k, c in counts.items():
            norm = sum(c.values()) + len(self.terms) * alpha
            self.tables[k] = {t: math.log((c[t] + alpha) / norm) for t in self.terms}

    def scores(self, text):
        terms = set(grams(text)) & self.terms
        if not terms:
            return {k: 0.0 for k in self.tables}, 0
        unnorm = {k: sum(table[t] for t in sorted(terms)) for k, table in self.tables.items()}
        high = max(unnorm.values())
        votes = {
            k: math.exp((val - high) / max(1.0, math.sqrt(len(terms)))) for k, val in unnorm.items()
        }
        total = sum(votes.values())
        return {k: n / total for k, n in votes.items()}, len(terms)


SHAPES = Vocabulary(MOTIFS)
COLORS = Vocabulary(PALETTES)


def rgb(code):
    return [int(code[i : i + 2], 16) for i in (1, 3, 5)]


def distance(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b, strict=True)))


def hsv(v):
    return colorsys.rgb_to_hsv(*(x / 255 for x in v))


def chroma(a, b):
    ah, asat, av = hsv(a)
    bh, bsat, bv = hsv(b)
    dh = min(abs(ah - bh), 1 - abs(ah - bh))
    return 1 - min(1, dh * 1.4 + (abs(asat - bsat) * 0.48) + (abs(av - bv) * 0.32))


def infer(text, reference=None):
    # Separate finish words so they do not eclipse an explicit subject.
    subject = re.sub(
        r"几何(?:切面|折线)?|折线|圆弧|柔和|细金丝|angular|geometric|soft", " ", text, flags=re.I
    )
    shape, matched = SHAPES.scores(subject)
    if not matched:
        shape, matched = SHAPES.scores(text)
    color, found = COLORS.scores(text)
    if reference:
        reference.validate_use()
        for key, entry in MOTIFS.items():
            sim = 1 - distance(reference.profile, entry["profile"]) / math.sqrt(3)
            shape[key] = shape[key] * 0.58 + sim * 0.42
        for key, entry in PALETTES.items():
            sim = chroma(reference.rgb, rgb(entry["tone"]))
            color[key] = color[key] * 0.54 + sim * 0.46
    return shape, color, matched, found


def select_style(idea):
    require(idea.kind in {"pendant", "case"}, "缺少品类")
    require(idea.motif == "auto" or idea.motif in MOTIFS, "未知纹样")
    require(idea.palette == "auto" or idea.palette in PALETTES, "未知配色")
    require(idea.finish == "auto" or idea.finish in FINISH, "未知风格")
    require(
        idea.prompt or idea.reference is not None or idea.motif in MOTIFS,
        "请描述想法、上传自有参考图或选择纹样",
    )
    text = plain(idea.prompt, 130, 0)
    shape, color, n, colors = infer(text, idea.reference)
    chosen = idea.motif if idea.motif != "auto" else max(shape, key=shape.get)
    tone = idea.palette if idea.palette != "auto" else max(color, key=color.get)
    finish = idea.finish
    if finish == "auto":
        if re.search("棱角|锋利|切面|折线|几何|几何感|尖锐|方正|geo|angular", text, re.I):
            finish = "facet"
        elif re.search("圆|柔|简洁|温和|简约|朴素|smooth|minimal|soft", text, re.I):
            finish = "soft"
        elif idea.reference:
            finish = (
                "facet"
                if idea.reference.profile[2] > 0.68
                else ("soft" if idea.reference.profile[2] < 0.33 else "lace")
            )
        else:
            finish = "lace"
    count = MOTIFS[chosen]["petals"]
    if m := re.search(
        r"(?<![0-9一二三四五六七八九十])([四五六七八九]|十[一二三四]?|1[0-4]|[4-9])(?:片|瓣|角|枚|重|道|条)",
        text,
    ):
        count = (
            int(m[1])
            if m[1].isdigit()
            else ("四", "五", "六", "七", "八", "九", "十", "十一", "十二", "十三", "十四").index(
                m[1]
            )
            + 4
        )
    elif idea.reference:
        count += round((idea.reference.profile[1] - 0.5) * 5)
    if not m and re.search(r"(极简|留白|疏朗|少些|simple)", text, re.I):
        count -= 2
    if not m and re.search(r"(细密|繁复|密集|复杂|detailed)", text, re.I):
        count += 2
    count = min(14, max(4, count + [0, 2, -1, 1, -2, 0][idea.variant % 6]))
    phase = (
        int(hashlib.sha256((text + "|" + str(idea.variant)).encode()).hexdigest()[:8], 16) / 2**32
    )
    trace = []
    if n and idea.motif == "auto":
        trace.append(f"识别 {n} 个纹样特征")
    if colors and idea.palette == "auto":
        trace.append(f"识别 {colors} 个配色特征")
    if idea.reference:
        trace.append("参考图色彩与结构")
    if any(v != "auto" for v in (idea.palette, idea.finish, idea.motif)):
        trace.append("使用指定选项")
    if not trace:
        trace.append("无明确偏好，采用默认方案")
    result = {
        "kind": idea.kind,
        "prompt": text,
        "name": MOTIFS[chosen]["name"] + " · " + PALETTES[tone]["name"],
        "motif": chosen,
        "palette": tone,
        "finish": finish,
        "petals": count,
        "phase": round(phase, 5),
        "variant": idea.variant,
        "trace": trace,
        "reference": idea.reference.model_dump() if idea.reference else None,
    }
    result["stamp"] = digest(result)[:12]
    return result


def rotate(pt, a):
    x, y = pt
    return round(x * cos(a) - y * sin(a), 3), round(x * sin(a) + y * cos(a), 3)


def polar(angle, r):
    return [r * math.sin(angle), -r * math.cos(angle)]


def smooth(points, levels=2):
    for _ in range(levels):
        points = [
            [(1 - t) * a[i] + t * b[i] for i in (0, 1)]
            for a, b in zip(points, points[1:] + points[:1], strict=True)
            for t in (0.22, 0.78)
        ]
    return points


def geometry(style):
    """Geometry shared by SVG export and the raised three-dimensional preview."""
    family = style["motif"]
    n = style["petals"]
    angular = style["finish"] == "facet"
    soft = style["finish"] == "soft"
    phase = style["phase"]
    base = TAU / (2 * n)
    bend = (phase - 0.5) * 0.24
    templates = {
        "lotus": [
            (0, 21),
            (-0.52, 32),
            (-0.82, 58),
            (-0.59, 74),
            (0, 90),
            (0.59, 74),
            (0.82, 58),
            (0.52, 32),
        ],
        "wing": [
            (-0.12, 20),
            (-0.73, 42),
            (-0.71, 65),
            (-0.46, 78),
            (0.92, 90),
            (0.32, 75),
            (0.63, 56),
            (0.45, 39),
        ],
        "star": [(0, 19), (-0.83, 43), (-0.35, 55), (0, 90), (0.35, 55), (0.83, 43)],
        "bud": [(0, 21), (-0.56, 31), (-0.77, 60), (-0.28, 76), (0.38, 89), (0.75, 66), (0.67, 48)],
        "current": [
            (-0.51, 23),
            (-0.88, 54),
            (-0.71, 78),
            (-0.05, 86),
            (0.76, 74),
            (0.86, 58),
            (0.51, 43),
            (-0.14, 41),
            (-0.42, 53),
            (-0.05, 67),
            (0.28, 56),
            (0.25, 68),
            (-0.26, 71),
            (-0.52, 56),
            (-0.30, 35),
        ],
        "cloud": [
            (0, 23),
            (-0.75, 38),
            (-0.89, 55),
            (-0.66, 66),
            (-0.39, 63),
            (-0.49, 78),
            (0, 88),
            (0.54, 78),
            (0.41, 64),
            (0.8, 63),
            (0.91, 51),
            (0.75, 40),
        ],
    }
    controls = templates[family]
    points = [polar((a + bend * ((r - 25) / 65)) * base, r) for a, r in controls]
    if not angular:
        points = smooth(points, 1 if family == "star" else (3 if soft else 2))
    output = []
    for i in range(n):
        angle = i * TAU / n + style["variant"] * 0.057
        verts = [rotate(p, angle) for p in points]
        pearl = rotate(polar(base, 76 + phase * 3), angle)
        accent = rotate(polar(base, 48 + phase * 7), angle)
        needle = [
            rotate(polar(base * x, rad), angle)
            for x, rad in ((0.02, 29), (-0.12, 46), (0.08, 65), (0, 76))
        ]
        output.append(dict(vertices=verts, pearl=pearl, accent=accent, needle=needle))
    return output


def path(points):
    return "M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in points)


def vector(style):
    # Only numeric geometry and trusted palette values enter this vector.
    palette = PALETTES[style["palette"]]
    metal = palette["metal"]
    tone = palette["tone"]
    light = palette["light"]
    dark = palette["base"]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-100 -100 200 200" width="800" height="800" role="img" aria-label="纹样正视图">',
        f'<circle r="96" fill="{dark}" stroke="{metal}" stroke-width="5"/>',
        f'<circle r="90" fill="none" stroke="{metal}" stroke-width="1.3"/>',
    ]
    for i, g in enumerate(geometry(style)):
        c = tone if i % 2 == 0 else light
        points = path(g["vertices"])
        parts.append(
            f'<path d="{points}Z" stroke="{metal}" stroke-width="1.9" fill="{c}" fill-opacity="{0.88 if i % 2 == 0 else 0.53}" stroke-linejoin="round"/>'
        )
        if style["finish"] == "lace" and style["motif"] != "current":
            needle = path(g["needle"])
            parts.append(
                f'<path d="{needle}" stroke="{metal}" fill="none" stroke-width="1.8" stroke-linecap="round"/>'
            )
        for (x, y), r in ((g["pearl"], 3.9), (g["accent"], 2.25)):
            parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{metal}"/>')
    parts.extend(
        [
            f'<circle r="19" fill="{dark}" stroke="{metal}" stroke-width="2"/>',
            f'<circle r="13.5" fill="{light}" stroke="{metal}" stroke-width="3.3"/>',
            "</svg>",
        ]
    )
    return "".join(parts)


def presentation(style):
    return {
        **style,
        "path": geometry(style),
        "colors": PALETTES[style["palette"]],
        "svg": vector(style),
    }
