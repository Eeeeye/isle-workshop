"""A paper ferry, hinged accordion letter and waves bound to the live surface."""

from math import cos, exp, pi, sin
from types import SimpleNamespace

import numpy as np

from .forms import Z, ball, block, cord, drop, ease, enamel, group, hoop, light, mesh, plate
from .harbour import series, wave
from .keepers import mark


def fold(parent, pts, paint):
    panel = mesh(parent, pts, [tuple(range(len(pts)))], paint, name="Paper fold", smooth=False)
    stock = panel.modifiers.new("Stock", "SOLIDIFY")
    stock.thickness = 0.009
    edge = panel.modifiers.new("Edge", "BEVEL")
    edge.width = 0.004
    edge.segments = 2
    return panel


def lines(g, s, ink, reverse=False):
    y = 0.022 if reverse else -0.022
    for j in range(4):
        seq = []
        for k in range(21):
            u = k / 20
            seq.append(
                (
                    s * (0.049 + 0.362 * u),
                    y,
                    0.268 + 0.074 * j + 0.034 * sin(5.93 * u + j * 0.43),
                    0.22 + 0.8 * sin(pi * u),
                )
            )
        cord(g, seq, 0.011, ink, bezier=False)
    cord(
        g,
        [(s * 0.039, y, 0.662, 0.31), (s * 0.202, y, 0.679), (s * 0.367, y, 0.662, 0.21)],
        0.009,
        ink,
    )


def letter(v, m):
    root = group("Unfold the message", (0, 0.019, 0.226), v.root)
    sheet = enamel("ffdda0", 0.01, 0.712, 0.156, 0.27)
    foldout = enamel("ffeab4", 0.0, 0.698, 0.138, 0.21)
    v.panels = []
    v.letter = root
    r = 0.47
    block(root, (0, 0, 0.403), (r * 2, 0.016, 0.799), sheet, 0.005)
    for s in (-1, 1):
        ink = m.ember if s < 0 else m.aqua
        mark(root, (s * 0.224, -0.018, 0.413), 0.198, s < 0, m, stroke=ink)
        corner = group("Return leaf", (s * r, -0.017, 0), root)
        block(corner, (s * r * 0.5, 0, 0.403), (r - 0.009, 0.023, 0.8), foldout, 0.006)
        for h in (0.079, 0.729):
            block(corner, (s * 0.224, -0.013, h), (0.448, 0.007, 0.012), m.ochre, 0.003)
            block(root, (s * 0.224, -0.013, h), (0.477, 0.007, 0.012), m.ochre, 0.003)
        block(corner, (s * 0.427, -0.013, 0.403), (0.012, 0.008, 0.651), m.ochre, 0.003)
        lines(corner, s, ink)
        fold(
            corner,
            [(s * 0.028, 0.012, 0.075), (s * 0.449, 0.012, 0.075), (s * 0.448, 0.012, 0.536)],
            m.sand,
        )
        cord(corner, [(s * 0.026, 0.02, 0.059), (s * 0.45, 0.021, 0.545)], 0.011, m.tea)
        cord(corner, [(s * 0.011, 0.018, 0.736), (s * 0.458, 0.018, 0.736)], 0.014, m.ochre)
        drop(
            corner,
            (s * 0.23, 0.018, 0.612),
            (0.044, 0.008, 0.085),
            m.red if s < 0 else m.teal,
            (0, -s * 0.589, 0),
        )
        v.panels.append((s, corner))
    for h in (0.155, 0.653):
        plate(
            root,
            (0, -0.017, h),
            [(-0.041, 0), (0, 0.021), (0.041, 0), (0, -0.021)],
            0.008,
            m.red,
            r=0.003,
        )
    spindle = block(root, (0, 0.032, 0.591), (0.031, 0.027, 1.17), m.ochre, 0.01)
    ball(root, (0, 0.021, 1.202), 0.13, v.wick)
    hoop(root, (0, 0.022, 1.204), 0.154, 0.018, m.ochre)
    drop(root, (0, 0.022, 1.39), (0.041, 0.041, 0.088), m.gold)
    v.lamp = light("ffb341", 3.58, (0, -0.102, 1.148), size=0.192, parent=root)
    return spindle


def ferry(parent, m, full=True, size=1):
    g = group("Folded ferry", Z, parent)
    g.scale = (size,) * 3
    cream = enamel("ffe2ac", 0.07, 0.689, 0.105, 0.31)
    fire = enamel("fd833b", 0.03, 0.549, 0.118)
    lightpaper = enamel("ffb55f", 0.01, 0.67, 0.11)
    v = SimpleNamespace(root=g, wick=enamel("ffb32f", 0.16, 0.346, 0.05).copy(), size=size)
    for side in (-1, 1):
        endL, endR = (-1.129, 0, 0.517), (1.129, 0, 0.517)
        top = (0, side * 0.366, 0.27)
        fore = (0.659, side * 0.187, -0.126)
        aft = (-0.659, side * 0.187, -0.126)
        pts = [endL, aft, top]
        fold(g, pts, cream)
        fold(g, [endR, fore, top], lightpaper)
        fold(g, [aft, top, fore], fire)
        cord(g, [endL, top, endR], 0.018, m.ochre, bezier=False)
        cord(g, [aft, top, fore], 0.008, m.tea, bezier=False)
        for sign in (-1, 1):
            fold(
                g,
                [
                    (sign * 0.78, side * 0.097, 0.439),
                    (sign * 0.514, side * 0.168, 0.323),
                    (sign * 0.535, 0.0, 0.553),
                ],
                fire if side * sign > 0 else cream,
            )
        fold(g, [(-0.659, 0, -0.128), (0.659, 0, -0.128), fore, aft], lightpaper)
        for end in (endL, endR):
            fold(
                g,
                [end, (0.659 if end[0] > 0 else -0.659, 0, -0.127), fore if end[0] > 0 else aft],
                lightpaper,
            )
    for s in (-1, 1):
        cord(
            g,
            [
                (s * 0.37, -0.235, 0.091, 0.33),
                (s * 0.701, -0.148, 0.26),
                (s * 1.121, -0.011, 0.501, 0.08),
            ],
            0.016,
            m.ember,
            bezier=False,
        )
    if full:
        plate(
            g,
            (0, 0, 0.111),
            [
                (-0.782, 0),
                (-0.514, -0.172),
                (0, -0.243),
                (0.521, -0.17),
                (0.79, 0),
                (0.52, 0.17),
                (0, 0.239),
                (-0.53, 0.171),
            ],
            0.019,
            lightpaper,
            rot=(pi / 2, 0, 0),
            r=0.003,
        )
        letter(v, m)
    else:
        shape = [(-0.414, 0.198), (0.434, 0.198), (0.341, 0.932), (-0.321, 0.856)]
        plate(g, (0, 0.051, 0), shape, 0.018, cream, r=0.006)
        hoop(g, (0, 0, 0.627), 0.124, 0.019, m.ember, n=24)
        block(g, (0, 0.072, 0.684), (0.046, 0.057, 0.997), m.bark)
        ball(g, (0, 0, 1.174), 0.185, v.wick)
        v.lamp = light("ffaf38", 0, (0, -0.18, 1.02), size=0.194, parent=g)
    return v


def sail(v, x, y, heading, t, lit, approach=0):
    # A buoyant hull leans with the slopes along the beam and keel.
    c, s = cos(heading), sin(heading)
    h = 0.528 * v.size
    w = 0.27 * v.size
    bow = wave(x + h * c, y + h * s, t)
    aft = wave(x - h * c, y - h * s, t)
    port = wave(x - w * s, y + w * c, t)
    starboard = wave(x + w * s, y - w * c, t)
    pitch = (aft - bow) / (2 * h)
    roll = (starboard - port) / (2 * w)
    v.root.location = (x, y, 0.035 * v.size + 0.33 * (bow + aft) + 0.17 * (starboard + port))
    v.root.rotation_euler = (0.57 * roll, 0.7 * pitch, heading)
    bs = v.wick.node_tree.nodes["Principled BSDF"]
    bs.inputs["Emission Strength"].default_value = 0.07 + 10.8 * lit
    v.lamp.data.energy = 9.36 * lit * v.size**2
    if hasattr(v, "letter"):
        v.letter.rotation_euler.x = -0.108 - 0.505 * approach + 0.038 * sin(2.1 * t)
        for side, wing in v.panels:
            k = ease(approach, 0.01 if side < 0 else 0.13, 0.91 if side < 0 else 1.0)
            wing.rotation_euler.z = -side * (3.054 * (1 - k) + 0.14 * k - 0.24 * sin(k * pi))


def wave_ring(parent, material, thickness, turn=2 * pi):
    angles = np.linspace(0, turn, 181)
    node = cord(
        parent,
        [(0.13 * cos(a), 0.13 * sin(a), 0.056, 1) for a in angles],
        thickness,
        material,
        cyclic=turn == 2 * pi,
        bezier=False,
    )
    pts = node.data.splines[0].points
    return SimpleNamespace(node=node, base=thickness, angles=angles, points=pts)


def trace(tr, x, y, r, t, scale, angle=0):
    tr.node.hide_render = scale < 0.01
    if tr.node.hide_render:
        return
    tr.node.data.bevel_depth = tr.base * scale
    u = tr.angles + angle
    a = x + r * np.cos(u)
    b = y + r * np.sin(u)
    z = series(a, b, t) + 0.011
    xyzw = np.column_stack((a, b, z, np.ones_like(z))).astype("float32")
    tr.points.foreach_set("co", xyzw.ravel())
    falloff = (
        np.ones_like(u)
        if tr.angles[-1] >= 2 * pi
        else np.sqrt(np.clip(np.sin(pi * tr.angles / tr.angles[-1]), 0.0, 1.0))
    )
    tr.points.foreach_set(
        "radius", ((0.74 + 0.26 * np.sin(u * 15 + t * 1.86)) * falloff).astype("float32")
    )
    tr.node.data.update_tag()


POSITIONS = (
    (-3.32, -5.63, 0.31, 0.745),
    (2.71, -5.55, -0.431, 0.72),
    (-5.89, -3.03, 0.146, 0.65),
    (5.37, -2.518, -0.219, 0.69),
    (-6.57, 1.13, 0.235, 0.547),
    (6.28, 1.814, -0.059, 0.59),
)


def rig(s):
    s.boat = ferry(s.root, s.m, True, 0.86)
    s.fleet = [ferry(s.root, s.m, False, row[3]) for row in POSITIONS]
    for v in s.fleet:
        v.parts = tuple(v.root.children_recursive)
    ridges = enamel("69e7e8", 0.31, 0.32, 1.188)
    warm = enamel("ffca57", 0.36, 0.28, 3.79)
    s.foams = [
        wave_ring(s.root, ridges, 0.008, pi * (2 if i > 1 else 0.82 + 0.18 * i)) for i in range(4)
    ]
    s.pulses = [wave_ring(s.root, warm, 0.013) for i in range(4)]


def eddy(frame):
    q = max(0, min(1, (frame - 156) / 72))
    a = -1.107 + 2.22 * q
    x = 0.21 + 1.327 * sin(a)
    y = -6.314 - 1.326 * cos(a)
    return x, y, a


def sea(s, book, f, t):
    s.water.update(t)
    x, y, a = eddy(f)
    # From the eddy to a mooring in front of the pier.
    k = ease(f, 542, 632)
    x = x * (1 - k) + 0.55 * k - 0.477 * sin(pi * k)
    y = y * (1 - k) - 4.163 * k - 4.6 * (1 - ease(f, 72, 140))
    heading = a * (1 - k) - 0.048 * k + 0.12 * sin(t * 2) + 0.34 * sin(pi * k)
    pulses = book["beats"]
    glint = sum(exp(-(((f - ff) / 3.58) ** 2)) for ff in pulses["calls"])
    sail(
        s.boat,
        x,
        y,
        heading,
        t,
        0.19 + 0.095 * sin(t * 2.74) + glint + 0.306 * k,
        ease(f, 631, 677),
    )
    s.turn = (x, y, heading)
    for i, foamy in enumerate(s.foams[:2]):
        trace(foamy, 0.21, -6.314, 1.68 + 0.24 * i, t, 0.76 * (1 - k), t * 1.17 + i * pi)
    for foamy, ff in zip(s.foams[2:], pulses["calls"], strict=True):
        age = (f - ff) / 30
        xx, yy, _ = eddy(ff)
        trace(foamy, xx, yy, 1.69 * age + 0.29, t, (1 - ease(age, 0.3, 1)) * ease(age, 0, 0.13))
    for i, tr in enumerate(s.pulses):
        age = (f - pulses["chime"] - i * 6) / 71
        trace(tr, 0, 0, 2.91 + age * 6.61, t, ease(age, 0.014, 0.16) * (1 - ease(age, 0.788, 1.28)))
    for i, (v, (xx, yy, angle, _), ff) in enumerate(
        zip(s.fleet, POSITIONS, pulses["lights"], strict=True)
    ):
        invisible = f < 786
        for ob in v.parts:
            if ob.hide_render != invisible:
                ob.hide_render = invisible
        if invisible:
            continue
        val = ease(f, ff - 2, ff + 4) * (1.31 + 0.093 * sin(3 * t + i))
        sail(
            v,
            xx + 0.079 * sin(t * 1.33 + i),
            yy + 0.063 * cos(t * 0.711 + i),
            angle + 0.069 * sin(t * 1.286 + i),
            t,
            val,
        )
