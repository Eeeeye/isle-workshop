"""Local synthetic dubbing. Derive timing, mouth openings and a sound edit from one script."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "assets/tide/episode.json"
WEIGHTS = {
    "kokoro-v1.0.onnx": "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}
CAST = {
    "sight": {"am_puck": 0.50, "am_michael": 0.28, "am_fenrir": 0.22},
    "sound": {"af_heart": 0.55, "af_bella": 0.21, "af_nova": 0.24},
}


def checked_file(folder, name, digest):
    path = folder / name
    with path.open("rb") as f:
        got = hashlib.file_digest(f, "sha256").hexdigest()
    if got != digest:
        raise ValueError(f"Unexpected content in {name}")
    return path


def voices(folder):
    onnx, vectors = [checked_file(folder, n, h) for n, h in WEIGHTS.items()]
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(
        str(onnx), sess_options=options, providers=["CPUExecutionProvider"]
    )
    engine = Kokoro.from_session(session, str(vectors))
    timbres = {
        name: sum(engine.get_voice_style(code) * weight for code, weight in layers.items())
        for name, layers in CAST.items()
    }
    return engine, timbres


def generate(engine, timbres, line, fps):
    length = (line["until"] - line["frame"]) / fps
    speed = line["speed"]
    for _ in range(4):
        audio, rate, phones = engine.create_timed(
            line["text"], voice=timbres[line["who"]], speed=speed, lang="en-us"
        )
        if rate != 24000 or not np.all(np.isfinite(audio)):
            raise ValueError("Unexpected voice output")
        active = np.flatnonzero(np.abs(audio) > 0.014)
        start = max(0, active[0] - 1300)
        end = min(len(audio), active[-1] + 2500)
        if (end - start) / rate <= length - 0.04:
            break
        speed *= 1.02 * (end - start) / rate / length
        if speed > 1.24:
            raise ValueError(f"Split the line at frame {line['frame']}")
    else:
        raise ValueError("Speech exceeds the reserved time")
    samples = audio[start:end].copy().astype(np.float64)
    samples[:160] *= np.linspace(0, 1, 160)
    samples[-800:] *= np.linspace(1, 0, 800)
    rms = np.sqrt(np.mean(samples**2))
    samples *= min(0.14 / rms, 0.84 / np.abs(samples).max())
    hop = rate // fps
    speech = np.pad(samples, (0, (-len(samples)) % hop)).reshape(-1, hop)
    power = np.sqrt(np.mean(speech**2, axis=1))
    opening = np.convolve(
        np.clip((power - 0.009) / 0.18, 0, 1) ** 0.68, [0.15, 0.68, 0.17], mode="same"
    )
    marks = [
        [
            p.phoneme,
            round(max(0, float(p.start - start / rate)), 4),
            round(min(len(samples) / rate, float(p.end - start / rate)), 4),
        ]
        for p in phones
        if p.end > start / rate and p.start < end / rate
    ]
    meta = {
        "who": line["who"],
        "frame": line["frame"],
        "speed": round(float(speed), 4),
        "duration": round(len(samples) / rate, 5),
        "phonemes": marks,
        "open": opening.round(4).tolist(),
    }
    return samples, meta


def prepare(models, dest):
    book = json.loads(BOOK.read_text(encoding="utf-8"))
    fps = book["fps"]
    folder = dest / "audio"
    folder.mkdir(exist_ok=True, parents=True)
    engine, timbres = voices(models)
    timing = []
    for i, line in enumerate(book["lines"]):
        samples, cues = generate(engine, timbres, line, fps)
        sf.write(folder / f"line-{i}.wav", samples, 24000, subtype="FLOAT")
        timing.append(cues)
        print(line["frame"], line["who"], line["text"], cues["duration"], "s", flush=True)
    (folder / "timing.json").write_text(
        json.dumps(timing, ensure_ascii=False, indent=1), encoding="utf-8"
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--models", type=Path, required=True)
    args.add_argument("--into", type=Path, required=True)
    opts = args.parse_args()
    prepare(opts.models, opts.into)
