"""Export the studio's local models plus an independent Python portrait of each comparison case."""

from atelier.layout import gap_in_viewbox
from atelier.pattern import (
    COLORS,
    CONTROL_POINTS,
    FINISH,
    MOTIFS,
    PALETTES,
    SHAPES,
    Idea,
    Reference,
    geometry,
    select_style,
)
from atelier.standards import CASES, EQUIPMENT, PRODUCTS, assess


def model():
    def lexicon(records, vocabulary):
        return {
            k: {
                **{f: v for f, v in e.items() if f != "examples"},
                "words": dict(sorted(vocabulary.tables[k].items())),
            }
            for k, e in records.items()
        }

    return dict(
        shapes=lexicon(MOTIFS, SHAPES),
        colors=lexicon(PALETTES, COLORS),
        controls=CONTROL_POINTS,
        finish=FINISH,
    )


def ideas():
    for row in CASES:
        yield Idea(prompt=row["prompt"], kind=row["kind"])
    for term in (
        "十一瓣荷花",
        "银白色海鸥，留白",
        "朱红云纹，细密",
        "  细金丝   兰花  ",
        "金色星芒，疏朗",
        "蓝色海潮，简洁",
        "碧绿竹叶，八瓣",
        "GEOMETRIC SKY",
        "六片雨后莲花",
        "微风",
        "佩饰",
        "９片靛色羽毛",
    ):
        for i in range(3):
            yield Idea(kind=("case" if i % 2 else "pendant"), prompt=term, variant=i)
    for j, m in enumerate(MOTIFS.values()):
        for c in PALETTES.values():
            rgb = [int(c["tone"][n : n + 2], 16) for n in (1, 3, 5)]
            for i in range(3):
                yield Idea(
                    kind=("case" if j % 2 else "pendant"),
                    prompt=("" if i == 0 else "八瓣海潮" if i == 1 else "海松青"),
                    reference=Reference(
                        profile=m["profile"], rgb=rgb, source="本机试样", permission=True
                    ),
                    variant=i,
                )
    for k, motif in enumerate(MOTIFS):
        for f in FINISH:
            for n in (4, 7, 11, 14):
                yield Idea(
                    kind="pendant" if k % 2 == 0 else "case", motif=motif, prompt=f"{n}瓣", finish=f
                )
    for profile in ([0.55, 0.0, 0.1], [0.5, 0.4, 0.8], [0.2, 0.6, 0.7], [0, 1, 0.5]):
        yield Idea(
            reference=Reference(
                profile=profile, rgb=[122, 98, 64], source="印记练习", permission=True
            )
        )


def results():
    for q in ideas():
        style = select_style(q)
        args = [style[k] for k in ("motif", "finish", "phase", "variant", "petals")]
        first = geometry(style)[0]
        v = PRODUCTS[q.kind]["defaults"]
        reports = []
        for sid, shop in EQUIPMENT.items():
            if shop["kind"] == q.kind:
                sheet = assess(q.kind, v, shop, style=style)
                reports.append([sid, sheet["failed"], sheet["checks"][-1]["value"]])
        yield dict(
            request=q.model_dump(),
            style={
                k: style[k]
                for k in ("motif", "finish", "phase", "variant", "petals", "palette", "name")
            },
            first=first,
            distance=gap_in_viewbox(*args),
            values=v,
            reports=reports,
        )
