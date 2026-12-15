"""Composite the frame-locked episode, write the master and verify its media properties."""

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile as sf
from PIL import Image

from .score import RATE, level
from .titles import typeset

ROOT = Path(__file__).resolve().parents[1]
FILM = ROOT / "assets/tide"
BOOK = FILM / "episode.json"
FILTER = "scale=out_color_matrix=bt709,format=yuv444p,ass=filename=scene.ass:fontsdir=fonts,format=yuv420p"


def media(folder, *args, raw=False):
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-nostdin",
        "-loglevel",
        "error",
        "-hide_banner",
        "-y",
        *map(str, args),
    ]
    result = subprocess.run(
        cmd,
        cwd=folder,
        stdin=subprocess.DEVNULL,
        check=True,
        stdout=subprocess.PIPE if raw else subprocess.DEVNULL,
    )
    return result.stdout


def inputs(book, folder, frames):
    for i in range(frames):
        with Image.open(folder / "frames" / f"f{i:04}.png") as still:
            if still.size != (book["width"], book["height"]) or still.mode != "RGB":
                raise ValueError(f"Bad render {i}")
            still.verify()
    with sf.SoundFile(folder / "mixed.wav") as mix:
        if mix.samplerate != RATE or mix.channels != 2 or mix.frames != book["duration"] * RATE:
            raise ValueError("Picture and soundtrack do not match")
    typeset(book, folder)


def encode(book, folder, target, frames):
    fps = book["fps"]
    total = frames / fps
    # Build in the local staging directory, with a fixed encoder and metadata stripped.
    media(
        folder,
        "-framerate",
        fps,
        "-start_number",
        "0",
        "-i",
        "frames/f%04d.png",
        "-i",
        "mixed.wav",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map_metadata",
        "-1",
        "-t",
        f"{total:.8f}",
        "-vf",
        FILTER,
        "-r",
        fps,
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-preset",
        "medium",
        "-crf",
        "20",
        "-profile:v",
        "high",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-g",
        fps * 2,
        "-keyint_min",
        fps,
        "-pix_fmt",
        "yuv420p",
        "-force_key_frames",
        ",".join(f"{s['frame'] / fps:.8f}" for s in book["shots"] if s["frame"] < frames),
        "-af",
        "volume=0.8dB",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        RATE,
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        "-metadata",
        "title=" + book["series"] + " · " + book["title"],
        "-metadata",
        "comment=" + book["label"],
        target,
    )


def validate(book, folder, master, frames):
    full = master.read_bytes()
    if not (
        full[4:8] == b"ftyp"
        and 0 < full.find(b"moov") < full.find(b"mdat")
        and b"avc1" in full
        and b"mp4a" in full
        and book["label"].encode() in full
    ):
        raise ValueError("Expected a tagged, streamable H.264/AAC master")
    probe = imageio_ffmpeg.read_frames(str(master))
    try:
        meta = next(probe)
    finally:
        probe.close()
    if not (
        meta["source_size"] == (book["width"], book["height"])
        and meta["fps"] == book["fps"]
        and meta["codec"] == "h264"
        and meta["audio_codec"] == "aac"
        and abs(meta["duration"] - frames / book["fps"]) < 1 / book["fps"]
    ):
        raise ValueError("Stream attributes differ from the episode sheet")
    # Decode the full movie to estimate motion, detect black frames and check duration.
    rgb = media(
        folder,
        "-i",
        master,
        "-an",
        "-pix_fmt",
        "rgb24",
        "-vf",
        "scale=160:90:flags=area",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "pipe:1",
        raw=True,
    )
    rgb = np.frombuffer(rgb, dtype=np.uint8).reshape(-1, 90, 160, 3)
    if len(rgb) != frames:
        raise ValueError(f"Expected {frames} frames, found {len(rgb)}")
    contrast = rgb.astype(np.float32).std(axis=(1, 2, 3))
    if np.min(contrast) < 14:
        raise ValueError("Unexpected dark or flat frame")
    data = media(
        folder, "-i", master, "-vn", "-ac", 2, "-ar", RATE, "-f", "f32le", "pipe:1", raw=True
    )
    audio = np.frombuffer(data, "<f4").reshape(-1, 2)
    seconds = frames / book["fps"]
    if abs(len(audio) - seconds * RATE) > 2048:
        raise ValueError("Audio duration")
    if not np.isfinite(audio).all() or np.max(np.abs(audio)) > 0.973 or level(audio) < 0.034:
        raise ValueError("Level outside target")
    movement = []
    for shot in book["shots"]:
        if shot["until"] > frames:
            continue
        batch = rgb[shot["frame"] : shot["until"] : 4].astype(np.float32)
        d = np.abs(np.diff(batch, axis=0)).mean()
        if d < 0.33:
            raise ValueError(f"Static shot {shot['key']}")
        movement.append(round(float(d), 2))
    for event in book["lines"]:
        if event["until"] <= frames:
            start, stop = [round(event[key] * RATE / book["fps"]) for key in ("frame", "until")]
            if level(audio[start:stop]) < 0.043:
                raise ValueError("Silent line")
    return dict(
        width=meta["source_size"][0],
        height=meta["source_size"][1],
        frames=frames,
        fps=int(meta["fps"]),
        seconds=seconds,
        level_dbfs=round(float(20 * np.log10(level(audio))), 2),
        peak_dbfs=round(float(20 * np.log10(np.abs(audio).max())), 2),
        motion_rgb=movement,
        size=len(full),
        sha256=hashlib.sha256(full).hexdigest(),
    )


def stills(book, folder, dest):
    picks = [38, 93, 185, 266, 350, 435, 519, 559, 689, 747, 838]
    cells = []
    for shot, f in zip(book["shots"], picks, strict=True):
        if not shot["frame"] <= f < shot["until"]:
            raise ValueError(shot["key"])
        cells.append((f, 576, dest / "shots" / (shot["key"] + ".webp")))
    cells.extend([(38, 1440, dest / "cover.webp"), (689, 1024, dest / "letter.webp")])
    for f, w, p in cells:
        convert(folder, folder / "frames" / f"f{f:04}.png", p, w)
    for key in book["cast"]:
        for angle in ("front", "profile", "back"):
            name = key + "-" + angle
            convert(
                folder, folder / "previews" / (name + ".png"), dest / "cast" / (name + ".webp"), 872
            )
    convert(folder, folder / "previews" / "keepers.png", dest / "cast" / "pair.webp", 1440)


def convert(folder, src, p, w):
    p.parent.mkdir(parents=True, exist_ok=True)
    media(
        folder,
        "-i",
        src,
        "-frames:v",
        "1",
        "-map_metadata",
        "-1",
        "-vf",
        f"scale={w}:-2:flags=lanczos,format=yuv420p",
        "-quality",
        "89",
        p,
    )
    with Image.open(p) as im:
        if im.width != w or im.format != "WEBP":
            raise ValueError(p.name)


def fingerprints(folder):
    names = ["episode.json", "accessible.vtt", "cover.webp", "letter.webp"]
    sources = [folder / name for name in names] + sorted(folder.glob("*/*.webp"))
    return {
        p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sources
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--into", type=Path, required=True)
    parser.add_argument("--frames", type=int)
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--stills", action="store_true")
    parser.add_argument("--verify", action="store_true")
    opt = parser.parse_args()
    root = opt.into.resolve()
    root.mkdir(parents=True, exist_ok=True)
    book = json.loads(BOOK.read_text(encoding="utf-8"))
    length = book["duration"] * book["fps"]
    if opt.frames is not None and (opt.release or not 0 < opt.frames <= length):
        parser.error("Release requires the full episode")
    frames = opt.frames or length
    if opt.verify:
        observed = validate(book, root, FILM / "inlet.mp4", length)
        expected = json.loads((FILM / "episode.verify.json").read_text(encoding="utf-8"))
        files = fingerprints(FILM)
        if (
            any(
                observed[k] != expected[k]
                for k in ("sha256", "frames", "width", "height", "seconds", "fps", "size")
            )
            or files != expected["assets"]
            or len(observed["motion_rgb"]) != len(book["shots"])
        ):
            raise ValueError("Recheck the film, script, captions or artwork")
        print(json.dumps(observed, indent=2))
        return
    if opt.stills:
        stills(book, root, FILM)
        return
    inputs(book, root, frames)
    result = root / ("inlet.mp4" if frames == length else "preview.mp4")
    encode(book, root, result, frames)
    report = validate(book, root, result, frames)
    print(json.dumps(report, indent=2))
    if opt.release:
        stills(book, root, FILM)
        shutil.copyfile(result, FILM / "inlet.mp4")
        shutil.copyfile(root / "accessible.vtt", FILM / "accessible.vtt")
        report["assets"] = fingerprints(FILM)
        (FILM / "episode.verify.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
