"""Poses, cues and framing for FG-01. Every pose can be evaluated out of order."""

from math import cos, exp, pi, sin
from random import Random

import bpy
from mathutils import Vector

from . import paper
from .forms import Z, ball, ease, enamel, mix, shine, spindle, tint
from .keepers import pose


def keys(t, pairs):
    if t <= pairs[0][0]:
        return pairs[0][1]
    for (start, a), (end, b) in zip(pairs[:-1], pairs[1:], strict=True):
        if start <= t <= end:
            return mix(a, b, ease(t, start, end))
    return pairs[-1][1]


def window(f, a, b, c, d):
    return ease(f, a, b) * (1 - ease(f, c, d))


def soft(f, j, w):
    return exp(-(((f - j) / w) ** 2))


def wink(f, events):
    return max(1 - ease(abs(f - i), 0.14, 3.13) for i in events)


def envelope(data, f, role):
    for event in data:
        n = f - event["frame"]
        if event["who"] != role or n < 0 or n >= len(event["open"]):
            continue
        return min(1, event["open"][n] * 1.28)
    return 0


def keepers(s, f, t, phonemes):
    say = envelope(phonemes, f, "sight")
    # Turning the ring anticipates each direction change. Near the strike, hold the eyeline.
    turn = keys(
        f,
        [
            (0, 0.12),
            (53, 0.29),
            (75, 0.145),
            (123, 0.33),
            (141, 0.067),
            (169, 0.28),
            (251, 0.21),
            (299, 0.776),
            (325, 0.592),
            (368, 0.32),
            (399, 0.618),
            (440, 0.424),
            (478, 0.482),
            (516, 0.505),
            (538, 0.616),
            (611, 0.119),
            (663, 0.18),
            (709, 0.64),
            (734, 0.751),
            (764, 0.341),
            (798, 0.096),
            (843, -0.269),
            (863, -0.21),
        ],
    )
    tilt = keys(
        f,
        [
            (0, 0.01),
            (52, 0.152),
            (81, 0.141),
            (105, 0.211),
            (125, 0.05),
            (153, 0.238),
            (297, -0.038),
            (327, -0.134),
            (359, 0.248),
            (388, 0.147),
            (413, 0.062),
            (448, -0.342),
            (481, -0.164),
            (515, 0.091),
            (541, -0.214),
            (625, 0.157),
            (661, 0.238),
            (704, 0.021),
            (730, -0.007),
            (766, 0.076),
            (800, 0.224),
            (863, 0.047),
        ],
    )
    twist = 2.18 * ease(f, 83, 115) - 1.37 * ease(f, 126, 143) + 4.311 * ease(f, 422, 500)
    speak = sin(t * 12.76) * say
    pose(
        s.sight,
        t,
        turn=turn + 0.026 * sin(t * 2.126),
        tilt=tilt + 0.043 * speak + 0.027 * sin(t * 2.34),
        bank=0.07 * sin(t * 2.54)
        + 0.088 * window(f, 346, 366, 385, 399)
        - 0.128 * window(f, 410, 440, 468, 504),
        lift=0.017 * say + 0.026 * soft(f, 523, 6),
        mouth=0.94 * say,
        blink=max(
            wink(f, (26, 114, 164, 282, 349, 404, 529, 631, 689, 759, 823)),
            0.398 * window(f, 78, 92, 102, 109),
        ),
        look=0.65 * sin(t * 2.11) + turn * 0.61 + 0.32 * sin(6.4 * t),
        spin=twist,
        listen=window(f, 419, 432, 532, 545),
        point=0.75 * window(f, 82, 104, 122, 154) + 0.88 * window(f, 426, 464, 516, 542),
    )
    say = envelope(phonemes, f, "sound")
    audible = window(f, 183, 228, 269, 311) + window(f, 717, 737, 825, 857)
    turn = keys(
        f,
        [
            (0, -0.145),
            (48, -0.21),
            (91, -0.607),
            (145, -0.379),
            (235, -0.123),
            (258, -0.047),
            (305, -0.67),
            (329, -0.54),
            (368, -0.29),
            (398, -0.673),
            (423, -0.533),
            (437, 0.029),
            (459, -0.52),
            (488, -0.71),
            (525, -0.423),
            (546, -0.492),
            (624, -0.163),
            (677, -0.195),
            (717, -0.675),
            (737, -0.566),
            (755, 0.065),
            (770, 0.31),
            (791, 0.066),
            (843, 0.44),
            (863, 0.239),
        ],
    )
    tilt = keys(
        f,
        [
            (0, 0.042),
            (187, 0.156),
            (236, 0.042),
            (268, 0.134),
            (310, -0.049),
            (338, -0.177),
            (377, 0.062),
            (405, -0.023),
            (445, -0.266),
            (476, -0.111),
            (504, 0.039),
            (531, -0.241),
            (635, 0.164),
            (693, 0.211),
            (712, -0.013),
            (737, 0.054),
            (752, -0.043),
            (775, 0.026),
            (802, 0.173),
            (860, 0.089),
        ],
    )
    pose(
        s.sound,
        t,
        turn=turn + 0.026 * sin(t * 2.8),
        tilt=tilt + sin(t * 14.2) * say * 0.032 + 0.023 * sin(t * 3.48),
        bank=-0.064 * sin(t * 2.1) - 0.227 * audible + 0.137 * soft(f, 418, 17),
        lift=0.028 * soft(f, 526, 8) + 0.014 * say,
        mouth=say,
        blink=wink(f, (31, 94, 166, 247, 304, 386, 447, 515, 578, 686, 732, 798)),
        look=turn + 0.058 * sin(t * 6.8) + 0.47 * sin(t * 3.4),
        listen=audible,
        point=0.677 * window(f, 237, 251, 266, 277) + 0.59 * window(f, 480, 511, 523, 544),
        signal=window(f, 398, 422, 444, 467),
    )
    for i, (ear, lamp) in enumerate(zip(s.sound.ears, s.earlights, strict=True)):
        strength = sum(
            soft(f, j + i * 8, 4.53) for j in (182, 201, 237, 253, 731, 763, 781, 817, 848)
        )
        lamp.data.energy = 0.047 * audible + 0.369 * strength
        ear.rotation_euler.x = -0.16 - 0.236 * strength + 0.105 * audible * sin(8.3 * t + i * 1.48)


def effects(s):
    paper.rig(s)
    liquid = enamel("fff397", 0.0, 0.26, 9.28)
    torch = enamel("ffb247", 0.06, 0.22, 4.23)
    s.ray = spindle(s.root, Z, [(0, 0.18), (0.041, 0.91), (0.91, 0.89), (1, 0.21)], liquid, n=12)
    s.glow = ball(s.root, Z, 0.061, liquid)
    s.stream = []
    rng = Random(124)
    for i in range(44):
        p = ball(s.root, Z, 0.01, liquid if i % 2 else torch, n=10)
        s.stream.append((p, rng.uniform(-1, 1), rng.uniform(0, 6.28), rng.random()))
    s.drift = []
    speck = enamel("ffcf7f", 0.039, 0.415, 3.197)
    for i in range(73):
        sign = (-1, 1)[i % 2]
        seed = (sign * rng.uniform(2.016, 7.4), rng.uniform(-3.12, 7.23), rng.uniform(0.465, 4.074))
        p = ball(s.root, seed, 0.011, speck, n=8)
        s.drift.append((p, seed, rng.random() * pi * 2))


def glass(material, level, cold, warm):
    bs = material.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = tuple(
        mix(a, b, level) for a, b in zip(tint(cold), tint(warm), strict=True)
    )


def signal(s, t, f, beats):
    cue = beats["chime"]
    dt = max(0, (f - cue) / 24)
    hit = soft(f, cue + 1, 2.43)
    level = ease(f, cue + 1, cue + 14)
    ray = window(f, 475, 489, cue, cue + 7)
    reflection = window(f, 433, 471, cue, cue + 11) * (0.85 + 0.149 * sin(8 * t))
    s.bell.rotation_euler.y = -0.352 * sin(4.22 * dt) * exp(-1.17 * dt)
    s.tongue.rotation_euler.y = -0.695 * sin(6.04 * dt) * exp(-1.34 * dt)
    glass(s.glass, level, "173452", "ffb84e")
    glass(s.bright, level, "294560", "ffe198")
    shine(s.glass, 4.67 * level)
    shine(s.bright, 8.11 * level)
    shine(s.note, 0.069 + 8.76 * hit + 0.58 * level)
    s.bulb.data.energy = (113 + 5 * sin(t * 3)) * level
    s.flash.data.energy = 83.65 * hit + level * 12.36
    s.lenslight.data.energy = 0.67 * reflection + 0.64 * hit
    bpy.context.view_layer.update()
    start = s.sight.lens.matrix_world @ Vector((0.093, -0.05, 0.17))
    end = s.tongue.matrix_world @ Vector((0, -0.071, -1.19))
    finish = start.lerp(end, ease(f, 477, cue))
    s.glow.hide_render = reflection < 0.002
    s.glow.location = start
    s.glow.scale = (0.087 * reflection,) * 3
    s.ray.hide_render = ray < 0.001 or f < 478
    if not s.ray.hide_render:
        path = finish - start
        s.ray.location = start
        s.ray.rotation_euler = path.to_track_quat("Z", "Y").to_euler()
        s.ray.scale = (0.014 * ray, 0.014 * ray, path.length)
    for dust, x, a, b in s.stream:
        age = dt - 0.13 * b
        dust.hide_render = age < 0 or age > 0.96
        if dust.hide_render:
            continue
        r = (0.39 + b * 1.823) * age
        dust.location = (
            r * cos(a),
            0.419 + r * sin(a),
            2.39 + (1.197 + 1.562 * x) * age - 3.625 * age**2,
        )
        scale = 0.028 * (0.4 + 0.6 * b) * (1.0 - ease(age, 0.184, 0.96))
        dust.scale = (scale, scale, scale)
    for p, (x, y, z), phase in s.drift:
        p.location = (
            x + 0.28 * sin(t * 1.082 + phase),
            y + 0.121 * sin(t + phase),
            z + 0.246 * sin(t * 2 + phase * 0.69),
        )
        p.scale = (0.002 + 0.012 * (0.5 + 0.5 * sin(t * 3.82 + phase)) ** 3,) * 3


def framing(s, book, scene, camera, f):
    shot = next(row for row in book["shots"] if row["frame"] <= f < row["until"])
    key = shot["key"]
    v = (f - shot["frame"]) / (shot["until"] - shot["frame"] - 1)
    u = 0.36 * v + 0.64 * ease(v)
    x, y, a = s.turn
    if key == "inlet":
        camera(
            scene,
            (-3.196 + 2.18 * u, -18.121 + 3.28 * u, 4.1 - 0.46 * u),
            (0, 0, 2.346 + 0.067 * u),
            45,
            stop=9,
        )
    elif key == "watch":
        camera(
            scene,
            (-0.579 - 0.37 * u, -6.493 + 0.495 * u, 2.912 - 0.142 * u),
            (-1.452 + 0.051 * u, -1.121, 2.767 + 0.037 * u),
            51,
            (-1.121, -1.31, 2.611),
            3.63,
        )
    elif key == "drift":
        camera(
            scene,
            (x + 1.713 - 2.872 * u, y - 3.798, 4.209 - 0.862 * u),
            (x, y, 0.566),
            48,
            (x, y, 0.735),
            5.81,
        )
    elif key == "listen":
        camera(
            scene,
            (0.88 + 0.317 * u, -6.234 + 0.324 * u, 3.125 - 0.078 * u),
            (1.392 + 0.166 * u, -1.061, 2.807),
            49,
            (1.21, -1.322, 2.745),
            3.71,
        )
    elif key == "dark":
        camera(
            scene,
            (1.233 - 0.869 * u, -9.172 + 0.639 * u, 3.447 - 0.214 * u),
            (-0.133 + 0.107 * u, -0.013, 3.554),
            46,
            (-0.638, -0.319, 3.279),
            5.9,
        )
    elif key == "borrow":
        camera(
            scene,
            (-0.681 + 0.746 * u, -11.492 + 1.724 * u, 2.896 - 0.41 * u),
            (-0.061, 0, 2.493 + 0.059 * u),
            49,
            (0, -1.141, 2.62),
            5.42,
        )
    elif key == "answer":
        lift = ease(f, 515, 545)
        camera(
            scene,
            (-0.592 - 0.147 * u, -6.592 - 0.974 * lift, 2.883 - 0.387 * lift),
            (-1.163 + 0.019 * u + 1.134 * lift, -0.416, 2.675 + 1.359 * lift),
            63 - 8 * lift,
            (-0.24, 0.138, 2.644 + 1.29 * lift),
            4.91,
        )
    elif key == "arrival":
        camera(
            scene,
            (x + 2.146 - 2.118 * u, y - 4.63 + 0.394 * u, 3.411 + 0.741 * u),
            (x * 0.917, y + 0.392, 0.563 + 0.032 * u),
            40 + 2 * u,
            (x, y, 0.618),
            5.66,
        )
    elif key == "stamp":
        camera(
            scene,
            (x + 0.555 - 0.669 * u, y - 3.979 + 0.216 * u, 2.571 - 0.129 * u),
            (x, y + 0.133, 0.625),
            47 + 2.5 * u,
            (x, y + 0.165, 0.627),
            6.22,
        )
    elif key == "hush":
        camera(
            scene,
            (0.166 + 0.862 * u, -9.163 - 0.246 * u, 3.108 - 0.215 * u),
            (0.087 + 0.398 * u, -0.98, 2.538),
            48,
            (0.414, -1.28, 2.619),
            4.6,
        )
    elif key == "fleet":
        camera(
            scene,
            (-1.28 + 0.9 * u, -17.564 - 5.639 * u, 4.981 + 2.349 * u),
            (0, -0.846, 1.768 + 0.191 * u),
            37.5,
            (0, -2.0, 1.591),
            10.31,
        )
    else:
        raise ValueError(key)


def frame(scene, s, book, timing, f, camera):
    scene.frame_set(f)
    t = f / book["fps"]
    keepers(s, f, t, timing)
    paper.sea(s, book, f, t)
    signal(s, t, f, book["beats"])
    framing(s, book, scene, camera, f)
