"""Original enamel miniatures with independent head, feet, eyelids, jaws and listening ears."""

from math import cos, pi, sin, sqrt
from types import SimpleNamespace

from .forms import Z, ball, clamp, cord, drop, enamel, group, hoop, loft, mesh, mix, plate


def colors():
    return SimpleNamespace(
        white=enamel("ffedc9", 0.02, 0.405, 0.01, 0.10),
        gold=enamel("efaa40", 0.75, 0.27, 0.032, 0.12),
        sun=enamel("ffcd64", 0.72, 0.22, 0.08),
        ochre=enamel("c76c19", 0.55, 0.33, 0.048),
        tea=enamel("853635", 0.13, 0.37),
        navy=enamel("0b304c", 0.23, 0.31, 0.03, 0.18),
        aqua=enamel("058b94", 0.28, 0.31, 0.02, 0.14),
        teal=enamel("075775", 0.19, 0.325, 0.01, 0.12),
        green=enamel("22bea2", 0.24, 0.269, 0.056),
        ember=enamel("d94a25", 0.14, 0.375, 0.02, 0.13),
        red=enamel("9b2621", 0.12, 0.4, 0.015, 0.23),
        sand=enamel("fd872e", 0.13, 0.375, 0.036, 0.2),
        apricot=enamel("ffa941", 0.12, 0.385, 0.025),
        cheek=enamel("ed7952", 0.06, 0.47),
        eye=enamel("091629", 0.04, 0.173, 0.02),
        bark=enamel("4a1f2a", 0.16, 0.30),
        gloss=enamel("fffadf", 0.03, 0.125, 1.8),
        spark=enamel("83ffff", 0.24, 0.20, 0.84),
        ruby=enamel("ff3c21", 0.18, 0.22, 0.23),
    )


def mark(parent, loc, r, bird, m, stroke=None):
    # A paired stamp, repeated on the two medallions and on the paper letter.
    g = group("Tide stamp", loc, parent)
    g.scale = (r, r, r)
    ink = stroke or m.sun
    hoop(g, Z, 0.92, 0.072, ink)
    if bird:
        for side in (-1, 1):
            cord(
                g,
                [
                    (-0.77, -0.02, 0),
                    (-0.36, -0.03, 0.34 * side),
                    (0, -0.03, 0.41 * side),
                    (0.36, -0.03, 0.34 * side),
                    (0.77, -0.02, 0),
                ],
                0.063,
                ink,
            )
        ball(g, (0, -0.05, 0), (0.21, 0.101, 0.24), ink)
    else:
        coords = []
        for i in range(50):
            a = 1.41 * i * 2 * pi / 49
            d = 0.69 - 0.59 * i / 49
            coords.append((d * cos(a), -0.04, d * sin(a), 0.78 + i / 120))
        cord(g, coords, 0.081, ink, bezier=False)
    return g


def jewel(g, m, bird):
    inset = m.ember if bird else m.aqua
    ball(g, (0, -0.482, 0.787), (0.176, 0.065, 0.176), m.gold)
    ball(g, (0, -0.536, 0.787), (0.149, 0.039, 0.149), inset)
    mark(g, (0, -0.578, 0.787), 0.121, bird, m)
    for s in (-1, 1):
        ball(g, (s * 0.183, -0.48, 0.815), 0.033, m.sun, n=20)


def eyelid(root, side, m, upper):
    lid = group("Upper lid" if upper else "Lower lid", (0, -0.011, 0), root)
    # Two opposing partial shells rotate around a shared globe.
    points = []
    faces = []
    n = 29
    for j in range(15):
        angle = mix(-0.013, 1.851, j / 14) * (1 if upper else -1)
        for i in range(n):
            th = pi * (i / (n - 1) - 0.5) * 0.999
            points.append(
                (0.178 * sin(th), -0.189 * cos(angle) * cos(th), 0.213 * sin(angle) * cos(th))
            )
            if i and j:
                k = j * n + i
                face = (k - n - 1, k - n, k, k - 1)
                faces.append(face if upper else face[::-1])
    mesh(lid, points, faces, m.white, name="Porcelain shutter")
    if upper:
        path = []
        for i in range(23):
            u = i / 22
            t = pi * (u - 0.5)
            scale = sin(u * pi) ** 0.46 * (0.98 + 0.4 * side * (u - 0.5))
            path.append((0.179 * sin(t), -0.191 * cos(t), -0.004 * cos(t), scale))
        cord(lid, path, 0.013, m.bark, bezier=False)
    return lid


def eye(r, s, m):
    bird = r.bird
    pos = (s * 0.278, -0.582, 0.026 if bird else 0.013)
    g = group("Blink", pos, r.head, (0, 0, s * 0.15))
    ir = m.sun if bird else m.green
    lid = m.navy if bird else m.bark
    ball(g, (0, 0, 0.004), (0.155, 0.097, 0.199), lid, n=40)
    ball(g, (0, -0.031, -0.004), (0.143, 0.089, 0.183), m.eye, n=40)
    ball(g, (0, -0.070, -0.045), (0.122, 0.060, 0.13), ir)
    pupil = group("Gaze", Z, g)
    ball(pupil, (0, -0.112, 0.008), (0.115, 0.045, 0.148), m.eye, n=40)
    ball(pupil, (-0.043, -0.153, 0.071), (0.040, 0.013, 0.045), m.gloss, n=24)
    ball(pupil, (0.052, -0.144, -0.042), 0.014, m.gloss, n=16)
    cord(
        g,
        [
            (-0.144, -0.026, 0.04, 0.05),
            (-0.094, -0.048, 0.145),
            (0.012, -0.052, 0.195),
            (0.121, -0.039, 0.125),
            (0.166, -0.02, 0.058, 0.17),
        ],
        0.021,
        lid,
    )
    r.eyes.append((pupil, eyelid(g, s, m, True), eyelid(g, s, m, False)))
    brow = group("Brow", (s * 0.272, -0.609 if bird else -0.555, 0.27), r.head, (0, 0, s * 0.19))
    cord(
        brow,
        [
            (-s * 0.116, 0.02, 0.006, 0.25),
            (-s * 0.056, 0, 0.038, 1.02),
            (s * 0.049, 0.024, 0.045, 0.96),
            (s * 0.143, 0.08, 0.013, 0.17),
        ],
        0.024,
        lid,
    )
    r.brows.append(brow)


def compass(r, m):
    loc = (0.276, -0.795, 0.03)
    g = group("Day glass", loc, r.head, (0, 0, 0.068))
    r.lens = g
    hoop(g, Z, 0.241, 0.026, m.gold, n=64)
    hoop(g, (0, -0.01, 0), 0.265, 0.009, m.sun, n=64)
    hoop(g, (0, 0.014, 0), 0.211, 0.0075, m.aqua, n=64)
    for i in range(16):
        a = 2 * pi * i / 16
        if i % 4 == 0:
            plate(
                g,
                (0.254 * sin(a), -0.037, 0.254 * cos(a)),
                [(-0.025, 0), (0, 0.049), (0.025, 0), (0, -0.029)],
                0.024,
                m.sun,
                (0, a, 0),
                0.005,
            )
        else:
            ball(
                g,
                (0.241 * sin(a), -0.024, 0.241 * cos(a)),
                (0.0065, 0.0065, 0.014),
                m.sun,
                (0, a, 0),
                n=18,
            )
    # Curved catchlights leave the pupil uncovered.
    for start, end, rad in ((0.47, 1.72, 0.185), (3.89, 4.57, 0.191)):
        pts = [
            (rad * cos(t), -0.018, rad * sin(t), sin(pi * i / 9) ** 0.5)
            for i in range(10)
            for t in [mix(start, end, i / 9)]
        ]
        cord(g, pts, 0.007, m.spark)
    cord(
        r.head,
        [(0.532, -0.77, 0.025), (0.663, -0.63, 0.037), (0.725, -0.44, 0.08), (0.71, -0.19, 0.123)],
        0.026,
        m.gold,
    )
    ball(r.head, (0.714, -0.27, 0.117), 0.062, m.gold)
    ball(r.head, (0.74, -0.306, 0.122), 0.038, m.ruby)
    cord(
        r.head,
        [(0.604, -0.707, 0.03, 0.73), (0.656, -0.59, -0.25, 0.68), (0.68, -0.478, -0.31, 0.48)],
        0.014,
        m.sun,
    )
    drop(r.head, (0.68, -0.478, -0.376), (0.037, 0.037, 0.071), m.green)


def bird_head(r, m):
    g = r.head
    ball(g, Z, (0.754, 0.621, 0.638), m.teal, n=56)
    # Cream cheek disks and a darker hood produce a compact, owl-like silhouette.
    ball(g, (0, -0.294, -0.128), (0.663, 0.373, 0.47), m.white, n=48)
    for s in (-1, 1):
        ball(
            g,
            (s * 0.282, -0.409, 0.034),
            (0.354, 0.251, 0.382),
            m.white,
            (0, s * 0.15, s * 0.11),
            n=44,
        )
        ball(
            g, (s * 0.512, -0.544, -0.169), (0.099, 0.025, 0.044), m.cheek, (0, -0.14 * s, s * 0.48)
        )
        for k in range(3):
            drop(
                g,
                (s * (0.623 + 0.017 * k), -0.119 + 0.025 * k, -0.192 + 0.112 * k),
                (0.116, 0.182, 0.157),
                [m.teal, m.green, m.aqua][k],
                (0, s * (1.97 - 0.39 * k), 0),
            )
        fold = [
            (0.046 * s, -0.556, 0.303, 0.05),
            (0.234 * s, -0.518, 0.43, 0.85),
            (0.482 * s, -0.376, 0.414, 1.0),
            (0.73 * s, -0.16, 0.497, 0.06),
        ]
        cord(g, fold, 0.056, m.aqua)
        cord(g, [(a, b - 0.017, c - 0.045, w) for a, b, c, w in fold], 0.013, m.sun)
        eye(r, s, m)
    crest = group("Three tide feathers", (0, -0.011, 0.533), g)
    r.crest = crest
    for j in (1, -1, 0):
        ht = 0.483 - 0.121 * abs(j)
        section = group(
            "Feather", (j * 0.134, abs(j) * 0.055, 0), crest, (-0.57 - 0.19 * abs(j), j * 0.65, 0)
        )
        drop(section, (0, 0, ht * 0.46), (0.102, 0.089, 0.548 * ht), m.green if j == 0 else m.aqua)
        cord(
            section,
            [
                (0, -0.061, -0.02, 0.08),
                (0, -0.105, ht * 0.31),
                (0, -0.058, ht * 0.78, 0.5),
                (0, -0.015, ht, 0.05),
            ],
            0.011,
            m.sun,
        )
        ball(section, (0, 0, ht + 0.013), 0.021, m.gold, n=18)
    # Frontal teardrop inlay.
    drop(g, (0, -0.601, 0.313), (0.071, 0.041, 0.14), m.gold, (0, pi, 0))
    drop(g, (0, -0.635, 0.339), (0.043, 0.022, 0.074), m.spark, (0, pi, 0))
    ball(g, (0, -0.666, -0.177), (0.131, 0.119, 0.059), m.bark)
    loft(
        g,
        (0, -0.637, -0.146),
        [
            (-0.033, 0.009, 0.018, 0, -0.232),
            (-0.018, 0.081, 0.103, 0, -0.139),
            (0, 0.152, 0.171, 0, -0.055),
            (0.042, 0.138, 0.146, 0, -0.066),
            (0.104, 0.055, 0.078, 0, -0.012),
            (0.113, 0.012, 0.013),
        ],
        m.apricot,
        n=32,
    )
    r.jaw = group("Beak", (0, -0.621, -0.187), g)
    ball(r.jaw, (0, -0.098, -0.018), (0.108, 0.134, 0.053), m.ochre)
    ball(r.jaw, (0, -0.178, 0.024), (0.071, 0.061, 0.018), m.ember)
    compass(r, m)


def shells(r, s, m):
    # An open spiral mouth and gold fluting distinguish each shell from a cat ear.
    g = group("Listening shell", (0.495 * s, 0.02, 0.355), r.head, (-0.16, s * 0.625, s * 0.13))
    r.ears.append(g)
    drop(g, (0, 0, 0.249), (0.304, 0.198, 0.41), m.ember)
    drop(g, (0, -0.073, 0.293), (0.263, 0.156, 0.368), m.gold, n=56)
    drop(g, (0, -0.116, 0.297), (0.231, 0.141, 0.345), m.white, n=56)
    drop(g, (0, -0.177, 0.263), (0.201, 0.092, 0.267), m.sand, n=48)
    drop(g, (0, -0.213, 0.219), (0.171, 0.083, 0.192), m.red)
    pts = []
    for i in range(49):
        a = i / 48 * 0.94 * 3 * pi
        d = 0.166 - 0.142 * i / 48
        pts.append(
            (
                s * d * sin(a),
                -0.262 - 0.044 * sin(pi * i / 96),
                0.211 + d * 1.29 * cos(a),
                0.36 + 0.91 * sin(pi * i / 74) ** 0.56,
            )
        )
    cord(g, pts, 0.020, m.apricot, bezier=False)
    ball(g, (0, -0.312, 0.211), 0.039, m.gloss, n=22)
    for i in range(5):
        a = pi * 0.42 + i * pi * 0.128
        ball(g, (s * (0.222 * sin(a)), -0.17, 0.214 + 0.158 * cos(a)), 0.015, m.sun, n=16)
    hoop(g, (s * 0.237, -0.045, 0.118), 0.062, 0.014, m.sun)
    drop(g, (s * 0.24, -0.042, 0.002), (0.038, 0.037, 0.081), m.green)
    # A separate pair of tips catches the rim light in profile.
    for j in range(3):
        cord(
            g,
            [
                (s * (0.045 + 0.045 * j), 0.155, 0.02, 0.15),
                (s * (0.087 + 0.03 * j), 0.196, 0.181),
                (s * (0.089 + 0.013 * j), 0.138, 0.401, 0.6),
                (s * 0.044, 0.055, 0.59, 0.03),
            ],
            0.018,
            m.apricot,
        )


def fox_head(r, m):
    g = r.head
    ball(g, (0, 0, 0), (0.719, 0.616, 0.611), m.sand, n=56)
    ball(g, (0, -0.252, -0.171), (0.659, 0.396, 0.426), m.white, n=48)
    for s in (-1, 1):
        shells(r, s, m)
        for j in range(2):
            drop(
                g,
                (s * (0.537 + j * 0.045), -0.253, -0.259 + 0.12 * j),
                (0.168, 0.156, 0.214),
                m.white,
                (0, s * (1.24 + 0.22 * j), s * 0.09),
            )
        ball(
            g,
            (s * 0.263, -0.38, -0.045),
            (0.372, 0.243, 0.307),
            m.white,
            (0, s * 0.16, s * 0.14),
            n=40,
        )
        ball(
            g,
            (s * 0.455, -0.555, -0.148),
            (0.125, 0.022, 0.057),
            m.cheek,
            (0.13, -s * 0.12, s * 0.423),
        )
        for i in (-1, 0, 1):
            k = 0.455 + 0.047 * i
            ball(g, (s * k, -0.58 + 0.02 * i, -0.14 + 0.01 * i), 0.011, m.white, n=16)
        eye(r, s, m)
    for i in (1, -1, 0):
        z = 0.424 + 0.025 * abs(i)
        drop(g, (0.124 * i, -0.447, z), (0.059, 0.034, 0.119), m.ember, (0.594, i * 0.423, 0))
    plate(
        g,
        (0, -0.566, 0.267),
        [(0, 0.111), (0.063, 0.013), (0, -0.068), (-0.063, 0.013)],
        0.033,
        m.sun,
        (0.471, 0, 0),
        0.011,
    )
    ball(g, (0, -0.585, 0.28), (0.032, 0.02, 0.037), m.green)
    # Muzzle and lower lip move separately; the open mouth scales in local space.
    r.mouth = ball(g, (0, -0.629, -0.242), (0.116, 0.052, 0.045), m.bark, n=30)
    r.jaw = group("Lower lip", (0, -0.55, -0.255), g)
    ball(r.jaw, (0, -0.103, -0.031), (0.161, 0.089, 0.078), m.white)
    ball(r.jaw, (0, -0.134, 0.014), (0.092, 0.041, 0.024), m.cheek)
    for s in (-1, 1):
        ball(g, (s * 0.092, -0.61, -0.173), (0.143, 0.122, 0.116), m.white, (0, -0.12 * s, 0))
        cord(
            g,
            [
                (0, -0.725, -0.18, 0.41),
                (0.041 * s, -0.724, -0.224, 0.77),
                (0.109 * s, -0.72, -0.234),
                (0.178 * s, -0.704, -0.202, 0.12),
            ],
            0.012,
            m.bark,
        )
    ball(g, (0, -0.729, -0.132), (0.081, 0.059, 0.059), m.bark, (0, pi, 0), top=0.285)
    ball(g, (-0.016, -0.78, -0.114), (0.021, 0.008, 0.009), m.apricot, n=16)


def wing(r, s, m):
    g = group(
        "Fin" if r.bird else "Paw", (s * 0.397, -0.003, 0.803), r.body, (-0.125, -0.31 * s, 0)
    )
    r.wings.append(g)
    if r.bird:
        drop(g, (s * 0.071, 0, -0.203), (0.177, 0.303, 0.372), m.teal, (0, pi, 0))
        for j in (-1, 0, 1):
            drop(
                g,
                (s * 0.13, 0.152 * j, -0.309),
                (0.13, 0.14, 0.293 - 0.054 * abs(j)),
                [m.aqua, m.green, m.aqua][j + 1],
                (pi + j * 0.31, 0, 0),
            )
            cord(
                g,
                [
                    (s * 0.15, 0.15 * j, -0.537 + 0.03 * abs(j), 0.13),
                    (s * 0.234, 0.179 * j, -0.421),
                    (s * 0.255, 0.193 * j, -0.285, 0.3),
                ],
                0.013,
                m.sun,
            )
        ball(g, (s * 0.079, -0.078, -0.066), (0.189, 0.234, 0.201), m.navy)
        hoop(g, (s * 0.081, -0.07, -0.178), 0.16, 0.018, m.gold, rot=Z)
    else:
        ball(g, (0.062 * s, -0.018, -0.177), (0.151, 0.181, 0.308), m.ember, (0, 0.002, 0))
        hoop(g, (0.062 * s, -0.041, -0.317), 0.151, 0.022, m.gold, rot=Z)
        ball(g, (0.062 * s, -0.041, -0.277), (0.159, 0.191, 0.086), m.aqua)
        ball(g, (0.062 * s, -0.064, -0.41), (0.138, 0.158, 0.152), m.white)
        for j in (-1, 0, 1):
            ball(
                g,
                (0.063 * s + 0.067 * j, -0.146, -0.486 + 0.023 * abs(j)),
                (0.049, 0.071, 0.06),
                m.white,
                n=20,
            )


def bib(g, m):
    # Conform the contrasting inlay to the supporting ellipsoid.
    def skin(x, z, pad=0.006):
        zz = (z - 0.533) / 0.476
        a = 0.41 * (1 - 0.228 * zz)
        y = -0.157 - 0.296 * (1 - 0.228 * zz) * sqrt(max(0.001, 1 - zz * zz - (x / a) ** 2))
        return (x, y - pad, z)

    verts = []
    n = 64
    for j in range(17):
        d = (j + 0.0002) / 16
        for i in range(n):
            t = 2 * pi * i / n
            verts.append(
                skin(0.233 * d * cos(t) * (1 - 0.19 * d * sin(t)), 0.487 + 0.24 * d * sin(t))
            )
    faces = []
    for j in range(16):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces.append((a, a + n, b + n, b))
    mesh(g, verts, faces, m.white)
    cord(g, verts[-n:], 0.008, m.gold, cyclic=True, bezier=False)
    for j in range(2):
        for side in (-1, 1):
            cord(
                g,
                [
                    (*skin(0, 0.513 - j * 0.113, 0.013), 0.15),
                    (*skin(0.074 * side, 0.561 - j * 0.113, 0.013), 0.84),
                    (*skin(0.15 * side, 0.531 - j * 0.113, 0.013), 0.05),
                ],
                0.012,
                m.gold,
            )


def body(r, m):
    g = r.body
    bird = r.bird
    outer = m.navy if bird else m.ember
    inner = m.aqua if bird else m.sand
    # Tapered ceramic belly, overlapped shoulder mantle and standing collar.
    ball(g, (0, 0.007, 0.576), (0.491, 0.416, 0.568), outer, top=0.16, n=42)
    ball(g, (0, -0.157, 0.533), (0.41, 0.296, 0.476), inner, top=0.228, n=56)
    bib(g, m)
    trim = m.ember if bird else m.teal
    ball(g, (0, -0.02, 0.931), (0.554, 0.469, 0.213), trim, n=48)
    for j in (-1, 0, 1):
        a = hoop(
            g,
            (0, -0.012, 0.882 + j * 0.065),
            0.468,
            0.049 if j != 0 else 0.054,
            trim if j else m.gold,
            rot=Z,
        )
        a.scale.y *= 0.909
    for s in (-1, 1):
        wing(r, s, m)
        foot = group("Step", (0.222 * s, -0.023, 0), r.root)
        ball(foot, (0, 0, 0.183), (0.114, 0.108, 0.166), m.ochre if bird else m.red, n=24)
        for j in (-1, 0, 1):
            ball(
                foot,
                (j * 0.079, -0.114, 0.082),
                (0.089, 0.188 - 0.025 * abs(j), 0.085 - 0.01 * abs(j)),
                m.apricot if bird else m.white,
                (0, 0, 0.26 * j),
                n=24,
            )
        if bird:
            drop(g, (s * 0.153, 0.486, 0.455), (0.103, 0.126, 0.358), m.aqua, (-2.06, -s * 0.4, 0))
    jewel(g, m, bird)
    r.stream = group("Flying knot", (-0.27 if bird else 0.26, 0.235, 0.863), g)
    if bird:
        for j in (-1, 1):
            cord(
                r.stream,
                [
                    (0, 0, 0, 0.91),
                    (-0.31, 0.142, 0.11 * j, 0.83),
                    (-0.622, 0.163, 0.103 * j + 0.14),
                    (-0.816, 0.32, 0.132 * j + 0.045, 0.03),
                ],
                0.087,
                m.ember if j == 1 else m.ochre,
            )
    else:
        r.tail = group("Tide tail", (0.24, 0.221, 0.356), g)
        loft(
            r.tail,
            Z,
            [
                (-0.12, 0.06, 0.044, 0, 0),
                (0, 0.152, 0.12, 0.189, 0.09),
                (0.16, 0.235, 0.209, 0.412, 0.16),
                (0.38, 0.278, 0.241, 0.554, 0.21),
                (0.56, 0.223, 0.201, 0.618, 0.224),
                (0.72, 0.116, 0.111, 0.679, 0.212),
                (0.77, 0.06, 0.051, 0.681, 0.2),
            ],
            m.ember,
        )
        drop(r.tail, (0.684, 0.195, 0.724), (0.179, 0.172, 0.269), m.white, (0.026, -0.34, 0))


def sculpt(label, parent, loc, bird, m):
    base = group(label, loc, parent)
    r = SimpleNamespace(root=base, bird=bird, eyes=[], wings=[], brows=[], ears=[])
    r.body = group("Coat", Z, base)
    body(r, m)
    r.head = group("Mask", (0, -0.033, 1.48), r.body)
    if bird:
        bird_head(r, m)
    else:
        fox_head(r, m)
    return r


def pose(
    r,
    t,
    turn=0.0,
    tilt=0.0,
    bank=0.0,
    lift=0.0,
    mouth=0.0,
    blink=0.0,
    look=0.0,
    spin=0.0,
    listen=0.0,
    point=0.0,
    signal=0.0,
):
    f = 0.0 if r.bird else 1.33
    r.body.location.z = 0.014 * sin(t * 3.48 + f) + lift
    r.body.rotation_euler = (0.01 * sin(t * 2 + f), bank * 0.24, turn * 0.23)
    r.head.rotation_euler = (tilt, bank * 0.76, turn * 0.77)
    for i, s in enumerate((-1, 1)):
        pupil, upper, lower = r.eyes[i]
        upper.rotation_euler.x = mix(-1.721, 0.116, clamp(blink))
        lower.rotation_euler.x = mix(1.721, 0.116, clamp(blink))
        pupil.location.x = 0.032 * clamp(look, -1, 1)
        brow = r.brows[i]
        brow.rotation_euler.y = s * (0.084 - 0.116 * mouth - 0.279 * listen)
        brow.location.z = 0.271 + 0.03 * mouth - 0.025 * blink + 0.014 * listen
        arm = r.wings[i]
        gesture = point if s == (-1 if not r.bird else 1) else 0
        arm.rotation_euler.x = -0.24 - 0.052 * sin(t * 2.17 + f) - 1.12 * gesture
        arm.rotation_euler.y = -s * (
            0.26 + 0.078 * sin(t * 2.307 + f) + 1.53 * gesture + 0.16 * listen
        )
        arm.rotation_euler.z = -s * 0.24 * gesture
        if not r.bird and s == 1:
            arm.scale.z = 1 + 0.159 * signal
            arm.rotation_euler.x -= 0.151 * signal
            arm.rotation_euler.y -= 1.813 * signal
            arm.rotation_euler.z += 0.153 * signal
    if r.bird:
        r.jaw.rotation_euler.x = 0.03 + 0.43 * mouth
        r.crest.rotation_euler.x = 0.039 * sin(t * 3.24) + 0.123 * listen
        r.stream.rotation_euler.y = 0.108 * sin(t * 3.293) + 0.085 * sin(t * 1.72)
        r.lens.rotation_euler.y = spin
    else:
        r.mouth.scale.z = 0.029 + 0.083 * mouth
        r.mouth.location.z = -0.231 - 0.054 * mouth
        r.mouth.location.y = -0.637 - 0.038 * mouth
        r.jaw.location.z = -0.255 - 0.104 * mouth
        r.tail.rotation_euler.x = -0.208 + 0.162 * sin(t * 2.76)
        r.tail.rotation_euler.y = 0.131 * sin(t * 2.313)
        for i, s in enumerate((-1, 1)):
            r.ears[i].rotation_euler.y = s * (0.622 + 0.04 * sin(t * 3.277 + i) - 0.315 * listen)
            r.ears[i].rotation_euler.z = s * (0.13 + 0.24 * listen)
