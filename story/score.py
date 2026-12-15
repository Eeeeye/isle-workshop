"""An original score, tidal foley and dialogue mix for The Third Note."""

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

RATE = 48000
TAU = 2 * np.pi
BOOK = Path(__file__).resolve().parents[1] / "assets/tide/episode.json"


def axis(length):
    return np.arange(round(RATE * length), dtype="float64") / RATE


def tone(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def level(y):
    return max(1e-10, np.sqrt(np.mean(y * y)))


def shaped(signal, low, high):
    rule = butter(3, [low, high], fs=RATE, btype="bandpass", output="sos")
    return sosfilt(rule, signal)


def fall(x, attack, decay):
    env = -np.expm1(-x / attack) * np.exp(-x / decay)
    ramp = min(len(x) // 2, 940)
    env[-ramp:] *= np.linspace(1, 0, ramp)
    return env


def place(bus, at, y, gain, pan=0):
    start = round(at * RATE)
    n = min(len(y), len(bus) - start)
    if n <= 0:
        return
    lr = (pan + 1) * np.pi / 4
    bus[start : start + n, :] += y[:n, None] * gain * np.array([np.cos(lr), np.sin(lr)])


def pluck(hz, rng):
    x = axis(2.14)
    phase = TAU * hz * x + 0.36 * (1 - np.exp(-x / 0.008)) + 0.04 * np.sin(TAU * 3.9 * x)
    y = sum(
        a * np.sin(phase * k + offset) * np.exp(-x * (k - 1) * 1.54)
        for k, a, offset in [
            (1, 1.0, 0.06),
            (2.004, 0.629, 0.84),
            (3.022, 0.236, 0.407),
            (4.038, 0.149, 0.362),
            (5.063, 0.139, 0.6),
        ]
    )
    y += 0.19 * np.sin(phase * 0.995) * np.exp(-x * 1.28)
    breath = shaped(rng.standard_normal(x.size), 680, 6430)
    return (y + 0.22 * breath * np.exp(-x / 0.011)) * fall(x, 0.004, 0.469)


def chord(bus, at, notes, decay, gain):
    x = axis(decay)
    env = np.sin(np.pi * x / decay) ** 1.18
    for j, key in enumerate(notes):
        hz = tone(key)
        p = TAU * x * hz + 0.068 * np.sin(TAU * 0.737 * x + j * 2)
        z = env * (np.sin(p) + 0.249 * np.sin(p * 2 + 0.294) + 0.11 * np.sin(p * 2.986))
        place(bus, at, z, gain * (0.96**j), -0.43 + 0.26 * j)
        place(bus, at + 0.017, z * 0.34, gain, 0.39 - 0.122 * j)


def mallet(hz, rng):
    x = axis(0.725)
    z = TAU * hz * x + 0.231 * np.sin(687 * x) * np.exp(-x / 0.024)
    knock = np.sin(z) * fall(x, 0.001, 0.097) + 0.7 * np.sin(1.974 * z + 0.56) * fall(
        x, 0.0014, 0.047
    )
    click = shaped(rng.standard_normal(x.size), 480, 7390) * fall(x, 0.0006, 0.009)
    return knock + 0.31 * click + 0.316 * np.sin(z * 3.367) * fall(x, 0.0009, 0.023)


def bronze(hz, rng):
    x = axis(6.847)
    y = np.zeros_like(x)
    for k, gain, release in [
        (0.506, 0.38, 1.669),
        (1.0, 1, 1.815),
        (1.201, 0.253, 1.214),
        (1.499, 0.26, 1.029),
        (2.001, 0.36, 1.253),
        (2.431, 0.32, 0.672),
        (3.03, 0.23, 0.538),
        (4.17, 0.07, 0.348),
        (6.15, 0.091, 0.158),
    ]:
        t = TAU * x * hz * k
        warp = 0.27 * np.sin(13.36 * x) * np.exp(-x * 1.12)
        y += gain * fall(x, 0.0032, release) * (np.sin(t + warp) + 0.34 * np.sin(t * 1.0036 + warp))
    return y + 0.18 * shaped(rng.standard_normal(len(x)), 803, 5110) * fall(x, 0.0009, 0.065)


def tide(bus, rng):
    seconds = len(bus) / RATE
    x = axis(seconds)
    for i in range(2):
        wave = shaped(rng.standard_normal(x.size), 83, 454)
        foam = shaped(rng.standard_normal(x.size), 1190, 6473)
        breeze = shaped(rng.standard_normal(x.size), 372, 755)
        surge = (
            0.61 + 0.23 * np.sin(1.753 * x + i * 0.27) + 0.149 * np.sin(0.938 * x + i * 0.72)
        ) ** 2
        swell = np.interp(
            x,
            [0, 4, 6.7, 9.38, 10.0, 13.51, 15.27, 18.6, 20, 22.83, 25.31, 28.15, 31, 33, 36],
            [
                0.72,
                0.59,
                1.271,
                1.242,
                0.422,
                0.58,
                0.804,
                0.42,
                0.327,
                1,
                1.17,
                0.537,
                0.38,
                0.642,
                0.651,
            ],
        )
        bus[:, i] += swell * (
            0.0131 * wave / level(wave) * (0.56 + surge)
            + 0.007 * foam / level(foam) * surge
            + 0.0045 * breeze / level(breeze)
        )
    # Small curls of water breaking against the paper. Swept, upward droplet tones.
    for _ in range(69):
        at = rng.uniform(0, seconds)
        if 19.98 < at < 22.32 or 29.71 < at < 31.89:
            continue
        g = 0.024 if 6.1 < at < 9.52 or 22.63 < at < 26.18 else 0.0119
        t = axis(0.207)
        p = TAU * (rng.uniform(460, 1134) * t + rng.uniform(862, 3586) * t * t)
        place(
            bus,
            at,
            np.sin(p) * fall(t, 0.006, 0.036),
            g * rng.uniform(0.35, 0.98),
            rng.uniform(-0.81, 0.81),
        )


def music(bus, rng):
    for sec, notes, length, gain in [
        (0, [38, 50, 57, 64], 4.981, 0.023),
        (3.18, [43, 50, 57, 62], 3.92, 0.013),
        (5.924, [35, 47, 54, 62], 3.854, 0.014),
        (9.09, [40, 52, 59, 66], 4.95, 0.011),
        (12.36, [43, 50, 59, 62], 3.44, 0.015),
        (15.795, [33, 45, 52, 59], 4.53, 0.016),
        (19.54, [38, 50, 57, 64], 3.254, 0.013),
        (21.56, [38, 50, 57, 62], 5.377, 0.024),
        (24.975, [43, 50, 59, 62], 3.27, 0.016),
        (27.578, [45, 52, 59], 2.316, 0.012),
        (32.264, [38, 50, 57, 64], 3.635, 0.026),
    ]:
        chord(bus, sec, notes, length, gain)
    # A five-note figure leaves room for the two knocks, then returns in a different register.
    phrase = [
        (0.265, 62, 0.093),
        (0.725, 69, 0.066),
        (1.188, 76, 0.073),
        (1.923, 74, 0.076),
        (2.637, 69, 0.057),
        (3.183, 62, 0.049),
        (5.599, 67, 0.059),
        (5.962, 69, 0.058),
        (6.389, 71, 0.063),
        (8.721, 62, 0.05),
        (9.105, 66, 0.044),
        (12.261, 62, 0.058),
        (12.69, 71, 0.041),
        (14.857, 64, 0.064),
        (15.284, 57, 0.056),
        (16.066, 62, 0.049),
        (17.932, 62, 0.061),
        (18.249, 67, 0.057),
        (18.57, 69, 0.064),
        (18.826, 76, 0.057),
        (19.201, 78, 0.068),
        (20.983, 81, 0.031),
        (23.418, 69, 0.064),
        (23.855, 74, 0.076),
        (24.292, 81, 0.057),
        (24.942, 78, 0.044),
        (25.523, 76, 0.069),
        (26.162, 71, 0.053),
        (26.458, 74, 0.063),
        (28.016, 69, 0.045),
        (28.599, 76, 0.047),
        (29.119, 74, 0.054),
        (32.748, 50, 0.061),
        (33.045, 62, 0.062),
        (33.409, 69, 0.05),
        (34.171, 76, 0.066),
        (34.604, 78, 0.054),
        (35.081, 74, 0.086),
    ]
    for i, (sec, key, gain) in enumerate(phrase):
        place(bus, sec, pluck(tone(key), rng), gain, 0.347 * np.sin(i * 2.37))


def cues(bus, rng, book):
    fps = book["fps"]
    beats = book["beats"]
    for ff, hz, pan in zip(beats["calls"], (648, 784), (-0.213, 0.17), strict=True):
        place(bus, ff / fps, mallet(hz, rng), 0.223, pan)
        place(bus, ff / fps + 0.146, mallet(hz * 0.981, rng), 0.035, -pan)
    for ff, hz in zip(beats["echo"], (652, 783), strict=True):
        place(bus, ff / fps, mallet(hz, rng), 0.155, 0.44)
    for ff, hz, pan in zip(
        beats["lights"],
        (392, 523, 659, 784, 988, 1175),
        (-0.237, 0.251, -0.608, 0.56, -0.68, 0.625),
        strict=True,
    ):
        place(bus, ff / fps, mallet(hz, rng), 0.107, pan)
    for at in (3.698, 4.283, 4.514, 5.666, 18.497, 18.926, 19.396):
        place(bus, at, mallet(1458, rng), 0.027, -0.48)
    # Metals and glass. The bell has no simultaneous narration.
    for at, freq in ((10.063, 1567.98), (10.646, 1760), (18.678, 880), (20.605, 1174.66)):
        place(bus, at, bronze(freq, rng), 0.0193, 0.245)
    place(bus, beats["chime"] / fps, bronze(293.66, rng), 0.176)
    # A rubbing noise builds at each crease. Three much shorter fibers snap into place.
    for sec, length, contrast, pan in [
        (19.68, 1.91, 1.1, -0.42),
        (21.289, 0.319, 1.15, 0.0),
        (26.266, 0.835, 1.519, -0.176),
        (26.855, 0.934, 1.179, 0.228),
        (27.752, 0.287, 1.49, 0.17),
    ]:
        t = axis(length)
        y = shaped(rng.standard_normal(t.size), 711, 4591)
        env = np.sin(np.pi * t / length) ** 2
        z = env * y * (0.034 + 0.023 * np.sin(t * 94.58) + 0.011 * np.sin(t * 183.35)) * contrast
        place(bus, sec, z, 1.0, pan)


def space(bus, rng, late):
    echo = np.zeros_like(bus)
    seconds = 1.21 if late else 0.649
    x = axis(seconds)
    for i in range(2):
        reverb = shaped(rng.standard_normal(len(x)), 187, 4082) * np.exp(-x * 5.22 / seconds)
        reverb[: int(0.027 * RATE)] = 0
        reverb /= np.sqrt(np.sum(reverb**2))
        response = fftconvolve(bus[:, i], reverb)
        echo[:, i] = response[: len(bus)]
        for d, a in ((0.057, 0.241), (0.103, 0.164), (0.173, 0.125)):
            p = int(RATE * (d + i * 0.006))
            echo[p:, i] += a * bus[:-p, 1 - i]
    return echo


def speech(bus, folder, book):
    x = axis(book["duration"])
    duck = np.ones_like(x)
    for i, line in enumerate(book["lines"]):
        voice, rate = sf.read(folder / f"line-{i}.wav")
        if rate != 24000 or voice.ndim != 1:
            raise ValueError(i)
        y = resample_poly(voice, 2, 1)
        y = shaped(y, 90, 10400)
        y += 0.144 * shaped(y, 1588, 4672)
        y = np.tanh(1.41 * y)
        start = line["frame"] / book["fps"]
        end = start + len(y) / RATE
        if not 0.4 < end - start or end > line["until"] / book["fps"]:
            raise ValueError(f"Voice timing {i}")
        place(bus, start, y, 0.139 / level(y), -0.128 if line["who"] == "sight" else 0.125)
        duck = np.minimum(
            duck,
            np.interp(
                x, [start - 0.19, start + 0.057, end + 0.098, end + 0.364], [1, 0.614, 0.614, 1]
            ),
        )
    return duck


def mix(root):
    book = json.loads(BOOK.read_text(encoding="utf-8"))
    sec = book["duration"]
    rng = np.random.default_rng(3117)
    bed, fx, room, talk = [np.zeros((sec * RATE, 2)) for _ in range(4)]
    music(bed, rng)
    cues(fx, rng, book)
    tide(room, rng)
    duck = speech(talk, root / "audio", book)
    main = bed + fx
    master = (
        (main + 0.205 * space(main, rng, True) + room) * duck[:, None]
        + talk
        + 0.073 * space(talk, rng, False)
    )
    x = axis(sec)
    master *= np.interp(x, [0, 0.174, sec - 0.641, sec], [0, 1, 1, 0])[:, None]
    master = 0.873 * np.tanh(master * 1.659)
    if not np.isfinite(master).all() or np.abs(master).max() >= 0.883:
        raise ValueError("Mix check failed")
    sf.write(root / "mixed.wav", master, RATE, subtype="PCM_24")
    print(
        "mix",
        master.shape,
        "peak/RMS dBFS",
        np.round(20 * np.log10([np.abs(master).max(), level(master)]), 2),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--into", required=True, type=Path)
    mix(parser.parse_args().into)
