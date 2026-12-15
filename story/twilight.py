"""Learn a continuous evening sky from an original sparse colour study.

Horizontal positions follow the projected width. Height runs from the horizon
to zenith. This network supplies the colour field, not characters or geometry.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

# Landward edge, blue inlet, harbour, afterglow, moon, edge.
LONGITUDE = [0, 0.27, 0.45, 0.59, 0.69, 1]
STUDY = [
    (0.0, "de9785 f49e77 ffad85 ffc89a ffdb9e f49770"),
    (0.042, "d78587 e99082 f99d7a ffb887 ffc292 e07f77"),
    (0.113, "97638a b77487 d7787f e8857e ef9282 ae6483"),
    (0.20, "594d80 62518b 7d5793 a0628a af657f 61497d"),
    (0.32, "293f70 343f76 3d427c 57477e 5b4679 263c65"),
    (0.46, "103264 132d5b 202d69 252e64 252961 11254d"),
    (0.66, "0d2446 0b2145 0d204b 102354 121e46 0b1e40"),
    (1.0, "081430 080e2a 0b1335 0c1437 080d2c 081336"),
]


def features(x, y):
    return np.stack(
        (
            2 * x - 1,
            2 * y - 1,
            np.exp(-4 * y),
            np.exp(-15 * y),
            np.sin(x * np.pi),
            np.cos(np.pi * x),
            np.exp(-(((x - 0.64) / 0.14) ** 2)),
        ),
        axis=-1,
    )


def forward(x, w):
    a = np.tanh(x @ w[0] + w[1])
    b = np.tanh(a @ w[2] + w[3])
    return a, b, b @ w[4] + w[5]


def study():
    pairs = [(x, y, h) for y, row in STUDY for x, h in zip(LONGITUDE, row.split(), strict=True)]
    inputs = np.array([[x, y] for x, y, _ in pairs])
    targets = np.array([list(bytes.fromhex(hexcode)) for _, _, hexcode in pairs]) / 255.0
    x = features(*inputs.T)
    rng = np.random.default_rng(315)
    weights = []
    for i, j in ((7, 28), (28, 20), (20, 3)):
        weights.extend([rng.normal(0, np.sqrt(1 / i), (i, j)), np.zeros(j)])
    m, v = [[np.zeros_like(w) for w in weights] for _ in range(2)]
    for step in range(1, 1801):
        a, b, pred = forward(x, weights)
        error = (pred - targets) / len(x)
        db = (error @ weights[4].T) * (1 - b * b)
        da = (db @ weights[2].T) * (1 - a * a)
        gradients = [
            x.T @ da,
            da.sum(axis=0),
            a.T @ db,
            db.sum(axis=0),
            b.T @ error,
            error.sum(axis=0),
        ]
        eta = 0.013 * (1 - step / 1900)
        for k, g in enumerate(gradients):
            m[k] = 0.9 * m[k] + 0.1 * g
            v[k] = 0.99 * v[k] + 0.01 * g * g
            weights[k] -= eta * (m[k] / (1 - 0.9**step)) / (np.sqrt(v[k] / (1 - 0.99**step)) + 1e-8)
    mae = np.abs(forward(x, weights)[2] - targets).mean() * 255
    if not mae < 5:
        raise ValueError("Check sky study error before rendering")
    print(f"sky study · {len(pairs)} swatches · mean absolute RGB channel error {mae:.3f} / 255")
    return weights


def export(folder):
    w = study()
    y, x = np.mgrid[1:0:512j, 0:1:1024j]
    rgb = forward(features(x, y).astype("float32"), [t.astype("float32") for t in w])[2]
    dither = np.random.default_rng(17).normal(0, 0.45, rgb.shape[:2] + (1,))
    out = np.clip(np.rint(255 * rgb + dither), 0, 255).astype("uint8")
    folder.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(folder / "evening.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--into", type=Path, required=True)
    export(ap.parse_args().into)
