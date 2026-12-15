"""Transparent bounds, exact decimal comparisons and repair suggestions."""

from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

from .core import conf, digest, require
from .layout import ANALOGS, PROJECTION, neighbors, spacing
from .pattern import MOTIFS, PALETTES, Idea, select_style

PRODUCTS = conf("products")
EQUIPMENT = {r["id"]: r for r in conf("workshops")}
RULES = conf("standards")
CASES = conf("concepts")


def D(value):
    require(type(value) in {int, float, Decimal}, "参数应为数值")
    n = Decimal(str(value))
    require(n.is_finite() and abs(n) < 1000000, "参数应为有限数值")
    return n


def specs(kind):
    require(kind in PRODUCTS, "请选择金饰吊坠或硬木香盒")
    return {v["key"]: v for v in PRODUCTS[kind]["specs"]}


def validate_measures(kind, values):
    fields = specs(kind)
    require(values.keys() == fields.keys(), "请按品类完整填写六项尺寸")
    for k, f in fields.items():
        val = D(values[k])
        require(D(f["min"]) <= val <= D(f["max"]), f"{f['label']}超出演练区间")
        require(val.as_tuple().exponent >= -3, "尺寸最多保留三位小数")


def validate_caps(workshop, new):
    fields = specs(workshop["kind"])
    require(new.keys() == workshop["caps"].keys(), "缺少工位参数")
    for r in RULES:
        if r["kind"] != workshop["kind"]:
            continue
        v = D(new[r["cap"]])
        f = fields[r["field"]]
        low, high = (D(0.05), D(0.9)) if r.get("scale") else (D(f["min"]), D(f["max"]))
        require(low <= v <= high, f"{r['stage']}的设备参数超出可编辑范围")
        require(v.as_tuple().exponent >= -3, "参数最多保留三位小数")
    if workshop["kind"] == "case":
        require(D(new["lowRatio"]) < D(new["highRatio"]), "榫宽最小比例需要低于最大比例")


def formula(kind, workshop, revision):
    return digest(
        [RULES, PRODUCTS[kind], PROJECTION, ANALOGS, MOTIFS, PALETTES, workshop, revision]
    )


def assess(kind, values, workshop, revision=1, style=None):
    validate_measures(kind, values)
    require(workshop["kind"] == kind, "所选工位与产品不兼容")
    meta = specs(kind)
    checks = []
    for r in RULES:
        if r["kind"] != kind:
            continue
        key = r["field"]
        lower = r["op"] == "min"
        spec = meta[key]
        exact = D(values[key])
        target = D(workshop["caps"][r["cap"]])
        if scale := r.get("scale"):
            target *= D(values[scale])
        ok = (exact >= target) if lower else (exact <= target)
        op = "≥" if lower else "≤"
        # Keep the recommendation on the safe side of the exact bound.
        fix = target.quantize(Decimal("0.001"), rounding=ROUND_CEILING if lower else ROUND_FLOOR)
        within = D(spec["min"]) <= fix <= D(spec["max"])
        checks.append(
            dict(
                id=r["id"],
                stage=r["stage"],
                field=key,
                label=spec["label"],
                value=float(exact),
                bound=float(target),
                symbol=op,
                limitKey=r["cap"],
                ok=ok,
                reason=None if ok else r["reason"],
                change=None if ok else f"{r['advice']}，{spec['label']}需 {op} {float(fix):g} mm",
                proposal=float(fix) if not ok and within else None,
            )
        )
    if style is None:
        style = select_style(Idea(prompt="八瓣莲花", kind=kind))
    measured = spacing(kind, style, values["span"])
    need = D(values["line"]) + D(workshop["caps"]["minTool"])
    ok = D(measured) >= need
    checks.append(
        dict(
            id="motif_gap",
            stage=PROJECTION[kind]["stage"],
            field="pattern",
            label="相邻纹距",
            value=measured,
            bound=float(need),
            symbol="≥",
            limitKey="minTool",
            ok=ok,
            reason=None if ok else "相邻两瓣容不下刻线和刀路",
            change=None
            if ok
            else f"改用较疏纹样或放大图案，相邻轮廓中心线间距至少 {float(need):g} mm",
            proposal=None,
        )
    )
    bad = [x["id"] for x in checks if not x["ok"]]
    return dict(
        workshop=workshop["id"],
        revision=revision,
        checks=checks,
        failed=bad,
        feasible=not bad,
        status="blocked" if bad else "pending",
        verdict="当前工位不可制作" if bad else "初判可做，待工艺师复核",
        standard=formula(kind, workshop, revision),
        analogy=neighbors(checks, style, values),
    )


def proof():
    result = []
    for row in CASES:
        w = EQUIPMENT[row["workshop"]]
        style = select_style(Idea(kind=row["kind"], prompt=row["prompt"]))
        tested = assess(row["kind"], row["measure"], w, style=style)
        result.append(
            dict(
                id=row["id"],
                title=row["title"],
                expected=row["expected"],
                observed=tested["failed"],
                analogy=tested["analogy"],
                consistent=tested["failed"] == row["expected"],
                kind=row["kind"],
                workshop=w["id"],
            )
        )
    return result
