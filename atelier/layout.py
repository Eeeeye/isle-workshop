"""A scale-aware lower bound on clearance between neighbouring ornament contours."""

from functools import lru_cache
from math import floor, hypot, log

from .core import conf
from .pattern import geometry

PROJECTION = conf("projection")
ANALOGS = conf("analogs")


def point_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    sx, sy = p[0] - a[0], p[1] - a[1]
    t = (sx * dx + sy * dy) / (dx * dx + dy * dy) if dx or dy else 0
    t = max(0.0, min(t, 1.0))
    return hypot(sx - dx * t, sy - dy * t)


def cross(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (p[0] - a[0]) * (b[1] - a[1])


def gap(polygon, other):
    """Exact closed polygon edge separation for the two disjoint radial sectors."""
    best = 200.0
    for i, a in enumerate(polygon):
        b = polygon[i - 1]
        lo, hi = sorted((a[0], b[0]))
        for j, c in enumerate(other):
            d = other[j - 1]
            if max(c[0], d[0]) < lo - best or min(c[0], d[0]) > hi + best:
                continue
            # Endpoints also cover collinear contacts.
            if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
                return 0
            best = min(
                best,
                point_segment(a, c, d),
                point_segment(b, c, d),
                point_segment(c, a, b),
                point_segment(d, a, b),
            )
    return best


@lru_cache(256)
def gap_in_viewbox(motif, finish, phase, variant, petals):
    pieces = geometry(dict(motif=motif, finish=finish, phase=phase, variant=variant, petals=petals))
    # Other pairs are rotations. Deduct more than the two endpoint rounding errors.
    return max(0, gap(pieces[0]["vertices"], pieces[1]["vertices"]) - 0.0004)


def spacing(kind, style, span):
    factor = PROJECTION[kind]["diameter_to_span"]
    gap_units = gap_in_viewbox(
        *(style[key] for key in ("motif", "finish", "phase", "variant", "petals"))
    )
    return floor(gap_units * factor * span * 1000 / 200) / 1000


def neighbors(checks, style, values):
    """Explainable k-NN on dimensionless margins. Labels can never lift a hard stop."""
    margins = [
        item["value"] / item["bound"] if item["symbol"] == "≥" else item["bound"] / item["value"]
        for item in checks
    ]
    critical = min(margins)
    relative = checks[-1]["value"] / values["line"]

    def distance(row):
        clipped = max(0.001, critical)
        return (
            log(clipped / row[1]) ** 2
            + 0.00039 * (log(max(relative, 0.001) / row[2])) ** 2
            + 0.000009 * (style["petals"] - row[3]) ** 2
        )

    near = sorted(ANALOGS["observations"], key=distance)[: ANALOGS["neighbors"]]
    yes = sum(r[4] for r in near)
    return {
        "lean": "可送审" if yes * 2 > len(near) else "先调整",
        "neighbors": [r[0] for r in near],
        "votes": yes,
        "critical": checks[margins.index(critical)]["label"],
        "margin": round(critical, 4),
        "petals": style["petals"],
        "spacing": checks[-1]["value"],
    }
