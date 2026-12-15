"""Miniature tidepool, night harbour and a hanging bell. One Blender unit is one metre."""

from math import cos, pi, sin, sqrt
from random import Random
from types import SimpleNamespace

import bpy
import numpy as np

from .forms import (
    Z,
    ball,
    block,
    cord,
    drop,
    enamel,
    group,
    hoop,
    light,
    mesh,
    plate,
    spindle,
    tint,
)
from .keepers import sculpt

DECK = 1.19
# amplitude, wavelength, heading, phase. Angular velocities use deep-water dispersion.
SWELL = (
    (0.064, 4.17, 0.31, 0.1),
    (0.035, 2.70, 1.38, 0.38),
    (0.021, 1.69, -1.27, 1.13),
    (0.011, 0.91, 0.605, 2.9),
    (0.006, 0.55, 1.63, 0.65),
    (0.0026, 0.37, -0.11, 1.77),
)
WAVES = tuple(
    (amp, 2 * pi / w * cos(a), 2 * pi / w * sin(a), sqrt(9.81 * 2 * pi / w), phase)
    for amp, w, a, phase in SWELL
)


def wave(x, y, t):
    return sum(h * sin(kx * x + ky * y - omega * t + p) for h, kx, ky, omega, p in WAVES)


def series(x, y, t):
    return sum(h * np.sin(kx * x + ky * y - omega * t + p) for h, kx, ky, omega, p in WAVES)


class Ocean:
    def __init__(self, parent):
        # Dense only around the pier. Coarser vertices in the distance are continuous.
        def line(n, lo, hi):
            return np.concatenate(
                (
                    np.linspace(-55, lo, 75, endpoint=False),
                    np.linspace(lo, hi, n, endpoint=False),
                    np.linspace(hi, 55, 98),
                )
            ).astype("float32")

        x = line(270, -11.8, 11.8)
        y = line(269, -13.8, 8.74)
        w = len(x)
        X, Y = np.meshgrid(x, y)
        self.xyz = np.column_stack((X.ravel(), Y.ravel(), np.zeros(X.size, dtype="float32")))
        verts = self.xyz
        faces = [(i, i + 1, i + 1 + w, i + w) for i in range(len(verts) - w) if (i + 1) % w]
        mat = enamel("0c5667", 0.43, 0.161, 0.034)
        self.node = mesh(parent, verts, faces, mat, name="Tidal pool")
        self.update(0)

    def update(self, t):
        pts = self.xyz
        pts[:, 2] = series(pts[:, 0], pts[:, 1], t)
        verts = self.node.data.vertices
        verts.foreach_set("co", pts.ravel())
        self.node.data.update()


def air(parent, folder):
    night = bpy.context.scene.world.node_tree.nodes["Background"]
    night.inputs["Color"].default_value = tint("7f98cf")
    night.inputs["Strength"].default_value = 0.31
    mat = bpy.data.materials.new("Twilight field")
    mat.use_nodes = True
    tree = mat.node_tree
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(folder / "art" / "evening.png"))
    tex.extension = "EXTEND"
    gl = tree.nodes.new("ShaderNodeEmission")
    gl.inputs["Strength"].default_value = 1.36
    tree.links.new(tex.outputs["Color"], gl.inputs["Color"])
    tree.links.new(gl.outputs["Emission"], tree.nodes.get("Material Output").inputs["Surface"])
    pts = []
    uv = []
    for j in range(145):
        a = -pi + 2 * pi * j / 144
        for h, v in ((-2, 0), (0, 0), (37, 1), (69, 1)):
            pts.append((47 * sin(a), 47 * cos(a), h))
            uv.append((0.5 + 0.40 * a, v))
    faces = [(i, i + 1, i + 5, i + 4) for i in range(576) if i % 4 != 3]
    canvas = mesh(parent, pts, faces, mat, name="Evening")
    canvas.visible_shadow = False
    canvas.visible_diffuse = False
    layer = canvas.data.uv_layers.new(name="Elevation")
    for loop in canvas.data.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
    luna = ball(parent, (8.87, 18.76, 5.68), 1.51, enamel("ffd99b", 0.0, 0.99, 3.74), n=72)
    luna.visible_diffuse = False
    star = enamel("ffefc7", 0.02, 0.24, 3.51)
    rng = Random(707)
    for _ in range(178):
        angle = rng.uniform(-1.55, 1.55)
        z = rng.uniform(7.45, 22.8)
        size = rng.uniform(0.011, 0.037)
        ball(parent, (42 * sin(angle), 42 * cos(angle), z), size, star, n=9)
    # Slivers of low cloud, cut as curved ribbons in three different planes.
    for i in range(22):
        x = rng.uniform(-30, 29)
        y = rng.uniform(27.6, 36.8)
        z = rng.uniform(2.9, 9.6)
        span = rng.uniform(1.6, 6)
        phase = rng.random() * 10
        color = enamel(("fa9984", "d98a91", "f39a86")[i % 3], 0, 0.87, 0.62)
        pts = []
        for k in range(26):
            u = k / 25
            rise = 0.079 * sin(9 * u + phase)
            half = 0.113 * (sin(pi * u) ** 2) * (0.8 + 0.24 * sin(18 * u))
            pts.extend([(x + span * (u - 0.5), y, z + rise + side * half) for side in [-1, 1]])
        mesh(
            parent,
            pts,
            [(k, k + 2, k + 3, k + 1) for k in range(0, 50, 2)],
            color,
            name="Twilight cloud",
        )


def islands(parent):
    rng = Random(842)
    # Stacked asymmetrical silhouettes and a few lights near the water line.
    for index, (dist, pigment, power) in enumerate(
        ((23.4, "6c6084", 0.56), (15.4, "414872", 0.38), (9.7, "1a3556", 0.35))
    ):
        paint = enamel(pigment, 0.05, 0.81, power)
        for j in range(22):
            x = rng.uniform(-1.38, 1.38) * dist
            y = dist + rng.random() * 1.2
            if -0.41 < x / dist < 0.36 and index == 2:
                continue
            h = rng.uniform(0.02, 0.095) * dist * (1.52 if abs(x) > 0.6 * dist else 1.0)
            wid = dist * rng.uniform(0.095, 0.274)
            peak = x + rng.uniform(-0.38, 0.38) * wid
            n = 31
            pts = []
            for k in range(n):
                xx = x - wid + 2 * wid * k / (n - 1)
                v = (xx - peak) / wid
                f = (1 - min(1, abs(v))) ** 1.5
                z = h * f * (0.9 + 0.08 * sin(13 * v) + 0.12 * rng.random())
                pts.extend(
                    (
                        (xx, y, -0.22),
                        (xx, y + rng.uniform(0.04, 0.25), z + 0.09),
                        (xx, y + 1.32, -0.25),
                    )
                )
            mesh(
                parent,
                pts,
                [(k, k + 3, k + 4, k + 1) for k in range(3 * (n - 1)) if k % 3 != 2],
                paint,
                name="Headland",
                smooth=False,
            )
            if j % 2 and h > 0.45:
                for _ in range(rng.randrange(2, 7)):
                    size = rng.uniform(0.012, 0.036)
                    ball(
                        parent,
                        (peak + rng.uniform(-0.17, 0.28), y - 0.09, 0.14 + 0.13 * rng.random()),
                        size,
                        enamel("ffa557", 0.0, 0.26, 5.14),
                        n=10,
                    )


def pier(parent, m):
    root = group("Stone landing", Z, parent)
    rock = enamel("243852", 0.07, 0.81, 0, 0.24)
    patina = enamel("195466", 0.43, 0.41, 0.02, 0.22)
    brass = enamel("b67836", 0.74, 0.31, 0.035)
    plank = [
        enamel(c, 0.06, 0.62, 0.01, 0.17)
        for c in ("8e4e3c", "8b4d3c", "a1583b", "91523f", "995741")
    ]
    spindle(
        root,
        Z,
        [(-0.36, 2.86), (0.1, 3.0), (0.72, 2.93), (0.81, 3.13), (1, 3.17), (1.1, 3.2)],
        rock,
        n=96,
    )
    for z, r, w, mat in (
        (0.13, 2.98, 0.06, patina),
        (0.31, 2.97, 0.037, brass),
        (0.77, 3.109, 0.062, patina),
        (0.891, 3.155, 0.022, brass),
        (0.99, 3.17, 0.046, patina),
        (1.099, 3.199, 0.034, brass),
    ):
        hoop(root, (0, 0, z), r, w, mat, rot=Z, n=104)
    radius = 3.19
    for i in range(19):
        y0 = -radius + i * 2 * radius / 19 + 0.006
        y1 = -radius + (i + 1) * 2 * radius / 19 - 0.006
        shape = []
        for k in range(9):
            y = y0 + (y1 - y0) * k / 8
            shape.append((sqrt(radius * radius - y * y), y))
        shape = shape + [(-x, y) for x, y in shape[::-1]]
        plate(
            root,
            (0, 0, DECK - 0.046),
            shape,
            0.092,
            plank[(i * 7) % len(plank)],
            rot=(pi / 2, 0, 0),
            r=0.009,
        )
    for r, ink in ((3.113, brass), (3.041, brass), (2.682, patina), (2.646, brass)):
        hoop(root, (0, 0, DECK - 0.001), r, 0.0115, ink, rot=Z, n=112)
    for i in range(48):
        a = pi * i / 24
        x, y = cos(a), sin(a)
        block(
            root,
            (2.933 * x, 2.933 * y, DECK),
            (0.14 if i % 3 == 0 else 0.064, 0.019, 0.01),
            brass,
            0.004,
            rot=(0, 0, a),
        )
    for j in range(24):
        a = j * pi / 12
        node = group("Brace", (2.956 * sin(a), -2.956 * cos(a), 0.514), root, rot=(0, 0, a))
        block(node, Z, (0.25, 0.133, 0.52), patina, 0.04)
        ball(node, (0, -0.087, 0.02), 0.058, brass, n=16)
        if j % 3 == 0:
            hoop(node, (0, -0.151, 0.009), 0.142, 0.025, brass)
    stands = []
    for i in range(7):
        a = (-0.02 + i * 1.04 / 6) * pi
        x, y = 2.91 * cos(a), 2.91 * sin(a)
        n = group("Quay post", (x, y, DECK), root)
        stands.append((x, y, DECK + 0.51))
        spindle(
            n,
            Z,
            [
                (0, 0.135),
                (0.084, 0.146),
                (0.123, 0.106),
                (0.51, 0.086),
                (0.68, 0.118),
                (0.73, 0.108),
            ],
            patina,
            n=16,
            smooth=False,
        )
        for z in (0.14, 0.48, 0.54, 0.61, 0.68):
            hoop(n, (0, 0, z), 0.101, 0.018, brass, rot=Z, n=24, sides=6)
        if i in (0, 6):
            lantern(n, (0, 0, 0.689), m)
        else:
            ball(n, (0, 0, 0.756), 0.091, m.gold)
    for a, b in zip(stands[:-1], stands[1:], strict=True):
        x, y, z = a
        dx, dy, _ = b
        cord(root, [a, ((x + dx) * 0.5, (y + dy) * 0.5, z - 0.181), b], 0.037, "a66940")
    return root


def lantern(parent, loc, m):
    root = group("Quayside lamp", loc, parent)
    spindle(root, Z, [(0.0, 0.22), (0.08, 0.239), (0.12, 0.174), (0.15, 0.169)], m.navy, n=12)
    ball(root, (0, 0, 0.336), (0.191, 0.191, 0.244), enamel("ff9c45", 0.01, 0.42, 4.61))
    for i in range(6):
        a = i * pi / 3
        cord(
            root,
            [
                (r * sin(a), r * cos(a), z)
                for r, z in ((0.131, 0.125), (0.197, 0.335), (0.134, 0.533))
            ],
            0.013,
            m.ochre,
        )
    spindle(
        root,
        Z,
        [(0.517, 0.154), (0.563, 0.267), (0.59, 0.247), (0.66, 0.106), (0.735, 0.047)],
        m.teal,
        n=8,
        smooth=False,
    )
    hoop(root, (0, 0, 0.568), 0.26, 0.016, m.gold, Z)
    drop(root, (0, 0, 0.767), (0.046, 0.046, 0.085), m.gold)
    light("ff8129", 9.0, (0, -0.228, 0.346), size=0.226, parent=root)


def tower(parent, m, stage):
    root = group("Beacon", (0, 0.61, DECK), parent)
    green = enamel("1c6066", 0.48, 0.331, 0.01, 0.19)
    alloy = enamel("b7782f", 0.66, 0.306, 0.037, 0.17)
    tile = enamel("0c3853", 0.44, 0.254, 0.063)
    gilt = m.gold
    # An open cradle with swept wooden knees leaves the clapper and boat visible.
    for side in (-1, 1):
        g = group("Gate leg", (0.746 * side, 0, 0), root)
        spindle(
            g,
            Z,
            [
                (0, 0.23),
                (0.076, 0.257),
                (0.19, 0.189),
                (0.21, 0.201),
                (0.324, 0.149),
                (2.18, 0.116),
                (2.246, 0.156),
                (2.356, 0.149),
                (2.41, 0.224),
                (2.543, 0.178),
            ],
            green,
            n=20,
            smooth=False,
        )
        for h, r in (
            (0.125, 0.223),
            (0.327, 0.147),
            (0.414, 0.147),
            (1.93, 0.136),
            (2.16, 0.141),
            (2.28, 0.156),
            (2.414, 0.226),
        ):
            hoop(g, (0, 0, h), r, 0.021, alloy, rot=Z, n=24)
        for i in range(5):
            a = 2 * pi * i / 5
            cord(
                g,
                [
                    (0.15 * sin(a), 0.15 * cos(a), 0.39, 0.3),
                    (0.138 * sin(a + 0.3), 0.138 * cos(a + 0.3), 1.2),
                    (0.127 * sin(a + 0.6), 0.127 * cos(a + 0.6), 1.944, 0.3),
                ],
                0.014,
                gilt,
            )
        cord(g, [(0, 0, 1.849), (0.20 * side, 0, 2.24), (0.513 * side, 0, 2.478)], 0.061, gilt)
    block(root, (0, 0, 2.515), (2.67, 0.57, 0.196), tile, 0.053)
    block(root, (0, 0, 2.421), (2.66, 0.51, 0.039), gilt, 0.014)
    for side in (-1, 1):
        drop(root, (1.32 * side, 0, 2.69), (0.098, 0.095, 0.192), gilt, (0, 0.57 * side, 0))
        hoop(root, (side * 1.253, 0, 2.325), 0.074, 0.015, gilt)
        drop(root, (side * 1.253, 0, 2.155), (0.041, 0.043, 0.112), m.ember)
    # The bell and clapper have independent pivots, with the hinge at the top.
    top = group("Bell mount", (0, -0.18, 2.409), root)
    stage.bell = group("Bronze bell", Z, top)
    bell = stage.bell
    hoop(bell, (0, 0, -0.117), 0.132, 0.034, gilt)
    spindle(
        bell,
        Z,
        [
            (-1.031, 0.431),
            (-1.045, 0.47),
            (-1.0, 0.487),
            (-0.927, 0.438),
            (-0.805, 0.398),
            (-0.678, 0.373),
            (-0.384, 0.351),
            (-0.304, 0.333),
            (-0.232, 0.237),
            (-0.204, 0.147),
            (-0.193, 0.112),
            (-0.155, 0.078),
        ],
        alloy,
        n=80,
    )
    for z, r, w, mat in (
        (-1.019, 0.481, 0.023, gilt),
        (-0.963, 0.461, 0.013, gilt),
        (-0.86, 0.421, 0.013, green),
        (-0.826, 0.409, 0.018, gilt),
        (-0.787, 0.401, 0.021, green),
        (-0.438, 0.364, 0.017, gilt),
        (-0.391, 0.359, 0.014, green),
        (-0.325, 0.348, 0.026, gilt),
        (-0.209, 0.148, 0.025, gilt),
    ):
        hoop(bell, (0, 0, z), r, w, mat, Z)
    for i in range(18):
        a = pi * i / 9
        g = group("Hammered boss", (0.387 * sin(a), -0.387 * cos(a), -0.696), bell, rot=(0, 0, a))
        ball(g, Z, 0.026, gilt, n=12)
        if i % 3 == 0:
            plate(
                g,
                (0, 0, 0.136),
                [(0, 0.085), (0.038, 0), (0, -0.089), (-0.038, 0)],
                0.019,
                green,
                r=0.005,
            )
    stage.tongue = group("Clapper", Z, top)
    stage.note = enamel("ff9920", 0.635, 0.186, 0.07)
    spindle(stage.tongue, Z, [(-1.24, 0.027), (-1.12, 0.031), (-0.936, 0.033)], gilt)
    ball(stage.tongue, (0, 0, -1.199), (0.109, 0.111, 0.117), stage.note)
    hoop(stage.tongue, (0, 0, -1.284), 0.061, 0.013, gilt)
    drop(stage.tongue, (0, 0, -1.444), (0.043, 0.048, 0.131), m.ember)
    cap = group("Upper light", (0, 0, 2.622), root)
    spindle(
        cap,
        Z,
        [(0, 0.597), (0.089, 0.716), (0.119, 0.733), (0.147, 0.626), (0.194, 0.569)],
        green,
        n=16,
        smooth=False,
    )
    hoop(cap, (0, 0, 0.097), 0.705, 0.035, gilt, Z)
    stage.glass = enamel("ffb84e", 0.21, 0.237, 0.001)
    stage.bright = enamel("fff0a6", 0.10, 0.167, 0.002)
    # Finned Fresnel body and central opal.
    spindle(
        cap,
        Z,
        [
            (0.179, 0.38),
            (0.231, 0.442),
            (0.34, 0.486),
            (0.562, 0.503),
            (0.742, 0.492),
            (0.873, 0.459),
            (0.948, 0.407),
            (0.982, 0.392),
        ],
        stage.glass,
        n=64,
    )
    for i in range(11):
        u = i / 10
        hoop(
            cap,
            (0, 0, 0.226 + 0.709 * u),
            0.446 + 0.073 * sin(pi * u) - 0.025 * u,
            0.024,
            stage.bright if 3 <= i <= 6 else stage.glass,
            Z,
        )
    for i in range(8):
        a = pi * 0.125 + pi * i / 4
        spindle(
            cap,
            (0.557 * sin(a), -0.557 * cos(a), 0),
            [(0.152, 0.061), (0.231, 0.038), (0.899, 0.033), (0.978, 0.057)],
            gilt,
            n=14,
        )
    spindle(
        cap,
        Z,
        [
            (0.925, 0.587),
            (0.991, 0.892),
            (1.029, 0.877),
            (1.124, 0.589),
            (1.266, 0.267),
            (1.441, 0.092),
        ],
        tile,
        n=8,
        smooth=False,
    )
    for i in range(8):
        a = pi * i / 4
        cord(
            cap,
            [
                (r * sin(a), r * cos(a), h)
                for h, r in ((0.979, 0.908), (1.07, 0.787), (1.189, 0.458), (1.409, 0.123))
            ],
            0.025,
            gilt,
        )
    hoop(cap, (0, 0, 1.004), 0.859, 0.024, alloy, Z, n=8)
    ball(cap, (0, 0, 1.442), 0.108, gilt)
    drop(cap, (0, 0, 1.593), (0.056, 0.056, 0.149), gilt)
    stage.bulb = light("ffad3a", 0, (0, -0.693, 0.581), size=0.446, parent=cap)
    stage.flash = light("ffab39", 0, (0, -0.35, -1.21), size=0.283, parent=top)
    return root


def illumination(s):
    # Large soft key and a cold kick from the sea.
    light("ffe1c4", 441, (-4.4, -6.1, 7.92), (0, -0.1, 2.38), 4.5)
    light("a4caff", 227, (4, -4.11, 4.23), (0.9, -0.7, 2.7), 3.94)
    light("ffc077", 922, (3.7, 4.9, 6.73), (0, -0.26, 1.91), 3.05)
    light("64cdff", 592, (-5.8, 2.3, 4.28), (-1.14, 0, 1.29), 2.8)
    light("8bc5ff", 232, (-4.45, -2.6, 10.27), (0, -6, 0), 4.19)
    s.earlights = []
    for ear in s.sound.ears:
        s.earlights.append(light("ffc476", 0, (0, -0.323, 0.279), size=0.098, parent=ear))
    s.lenslight = light("ffc352", 0, (0, -0.108, 0.043), size=0.098, parent=s.sight.lens)


def harbour(m, folder):
    root = group("Mist harbour")
    s = SimpleNamespace(root=root, m=m)
    air(root, folder)
    islands(root)
    s.water = Ocean(root)
    pier(root, m)
    tower(root, m, s)
    s.sight = sculpt("Lumen", root, (-1.378, -0.74, DECK), True, m)
    s.sound = sculpt("Tilli", root, (1.372, -0.75, DECK), False, m)
    illumination(s)
    return s
