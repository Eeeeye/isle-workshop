"""All lettering and accessibility text is generated from the episode sheet."""

from hashlib import file_digest
from pathlib import Path

FONTS = {
    "NotoSansCJKsc-Medium.otf": "ca094f6b0001fb048ca39ddd797a0cdb0179e1e55c6561e111c49c3e6a61d7b7",
    "NotoSerifCJKsc-Bold.otf": "8af07d4b6c2e82bcc72a30e066eaf295f11b9424f4aad2eaa9fe0e9c3b38fc73",
}
SERIF = "Noto Serif CJK SC"
SANS = "Noto Sans CJK SC Medium"


def verify_fonts(folder):
    for name, want in FONTS.items():
        with (folder / name).open("rb") as src:
            if file_digest(src, "sha256").hexdigest() != want:
                raise ValueError("Check the chosen lettering typeface")


def clock(seconds, vtt=False):
    unit = 1000 if vtt else 100
    mins, remainder = divmod(round(seconds * unit), 60 * unit)
    sec, ms = divmod(remainder, unit)
    return f"00:{mins:02}:{sec:02}.{ms:03}" if vtt else f"0:{mins:02}:{sec:02}.{ms:02}"


def watch(book):
    rows = [
        "WEBVTT",
        "",
        "NOTE " + book["series"] + " · " + book["title"] + " / " + book["label"],
        "",
    ]
    fps = book["fps"]
    items = [
        (
            0,
            69,
            "[潮声与拨弦] " + book["series"] + " · " + book["title"],
            "[Surf and plucked strings] " + book["english"],
        ),
        (174, 221, "[两声短促的叩响]", "[Two quick taps]"),
        (519, 592, "[低沉的钟声在海面回荡]", "[A bell rings across the water]"),
        (625, 644, "[纸帆展开]", "[Paper rustles]"),
        (774, 862, "[更多船灯传来回响]", "[More taps answer from the bay]"),
    ]
    for line in book["lines"]:
        who = book["cast"][line["who"]]
        items.append(
            (
                line["frame"],
                line["until"],
                who["name"] + "　" + line["zh"],
                who["en"] + "   " + line["text"],
            )
        )
    for a, b, c, d in sorted(items):
        rows.extend([clock(a / fps, True) + " --> " + clock(b / fps, True), c, d, ""])
    return "\n".join(rows).rstrip() + "\n"


def style(key, font, sz, color, bold, spacing, outline, shadow, align):
    return (
        f"Style: {key},{font},{sz},&H00{color},&H00FFFFFF,&H77271C10,&H87261509,"
        f"{-1 if bold else 0},0,0,0,100,100,{spacing},0,1,{outline},{shadow},{align},0,0,0,1"
    )


def safe(text):
    if any(c in text for c in "{}\\\r\n"):
        raise ValueError("Only plain text is supported")
    return text


def typeset(book, root: Path):
    verify_fonts(root / "fonts")
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1600
PlayResY: 900
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"""
    text = [
        header,
        style("Notice", SANS, 26, "E9F6FF", False, 1, 0, 0, 5),
        style("Coda", SERIF, 42, "D5E9FF", True, 7, 2.5, 1.66, 5),
        style("Series", SANS, 35, "422619", False, 7, 0, 0, 5),
        style("Episode", SERIF, 111, "3D2319", True, 8, 0, 0, 5),
        style("Second", SERIF, 28, "442822", True, 3, 0, 0, 5),
        style("Speech", SANS, 55, "F5FBFF", False, 2, 3.4, 2, 5),
        style("Subtitle", SANS, 37, "C7E7FF", False, 0.45, 2.5, 1.7, 5),
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    def draw(layer, name, a, b, spec, words):
        text.append(f"Dialogue: {layer},{clock(a)},{clock(b)},{name},,0,0,0,,{{{spec}}}{words}")

    def box(a, b, x, y, w, h, color, alpha, fade=""):
        draw(
            0,
            "Notice",
            a,
            b,
            rf"\an7\pos({x},{y})\p1\bord0\shad0\1c&H{color}&\alpha&H{alpha}&" + fade,
            f"m 0 0 l {w} 0 {w} {h} 0 {h} 0 0",
        )

    duration = book["duration"]
    box(0, duration, 1332, 34, 222, 39, "241D13", "5D")
    box(0, duration, 1346, 48, 3, 12, "A8D7F3", "08")
    draw(3, "Notice", 0, duration, r"\pos(1449,53)", safe(book["label"]))
    begin = 0.07
    end = 2.93
    fade = r"\fad(390,372)"
    draw(2, "Series", begin, end, r"\pos(223,223)\blur0.34" + fade, safe(book["series"]))
    box(begin, end, 159, 264, 124, 2, "432421", "27", fade)
    draw(2, "Episode", begin, end, r"\pos(224,329)\blur0.29" + fade, safe(book["title"]))
    draw(2, "Second", begin, end, r"\pos(223,403)\blur0.26" + fade, safe(book["english"].upper()))
    draw(2, "Coda", 33.94, 36, r"\pos(800,802)\fad(264,250)", "待 续")
    for line in book["lines"]:
        a, b = [line[k] / book["fps"] for k in ("frame", "until")]
        draw(2, "Speech", a, b, r"\pos(800,763)\blur0.53\fad(60,88)", safe(line["zh"]))
        draw(2, "Subtitle", a, b, r"\pos(800,822)\blur0.47\fad(60,88)", safe(line["text"]))
    (root / "scene.ass").write_text("\n".join(text) + "\n", encoding="utf-8")
    (root / "accessible.vtt").write_text(watch(book), encoding="utf-8")
