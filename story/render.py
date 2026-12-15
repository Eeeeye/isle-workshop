"""Background renderer. The episode, rig and timing files are all local."""

import argparse
import json
import sys
import time
from math import cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from story import forms as F  # noqa: E402
from story.keepers import colors, pose, sculpt  # noqa: E402


def setup(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 0
    scene.frame_end = 863
    scene.render.fps = 24
    scene.render.engine = "CYCLES"
    scene.render.film_transparent = False
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 26
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = args.percent
    scene.cycles.samples = args.samples
    scene.cycles.seed = 141
    scene.cycles.use_animated_seed = False
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.sample_clamp_indirect = 4.0
    scene.cycles.use_adaptive_sampling = False
    scene.render.use_motion_blur = False
    if args.metal:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.refresh_devices()
        active = False
        for device in prefs.devices:
            device.use = device.type == "METAL"
            active = active or device.use
        if not active:
            raise ValueError("Metal requested but unavailable. Retry without --metal.")
        scene.cycles.device = "GPU"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.05
    scene.world = bpy.data.worlds.new("Marine air")
    if not scene.world.node_tree:
        scene.world.use_nodes = True
    ambient = scene.world.node_tree.nodes["Background"]
    ambient.inputs["Color"].default_value = F.tint("acbfe7")
    ambient.inputs["Strength"].default_value = 0.41
    cam = F.obj(bpy.data.cameras.new("Lens"), None, None)
    scene.camera = cam
    cam.data.clip_end = 230
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_blades = 8
    return scene


def camera(scene, loc, at, lens=55, focus=None, stop=4.5):
    cam = scene.camera
    cam.location = loc
    cam.data.lens = lens
    F.look(cam, at)
    cam.data.dof.focus_distance = (Vector(focus or at) - cam.location).length
    cam.data.dof.aperture_fstop = stop


def portraits(scene, m):
    root = F.group("Workshop")
    sight = sculpt("Lumen", root, (-1.03, 0, 0), True, m)
    sound = sculpt("Tilli", root, (1.02, 0, 0), False, m)
    pose(sight, 0.0, turn=0.17, tilt=-0.065, bank=0.081, look=0.15)
    pose(sound, 0.0, turn=-0.223, tilt=-0.063, bank=-0.05, look=-0.175)
    stage = F.enamel("f0e5cb", rough=0.84)
    verts = []
    path = [(-14.0, -0.008), (2.0, -0.008)]
    for j in range(1, 33):
        t = pi * j / 64
        path.append((2 + 2.8 * sin(t), 2.792 - 2.8 * cos(t)))
    path.append((4.8, 15))
    for y, z in path:
        verts.extend([(-18, y, z), (18, y, z)])
    F.mesh(root, verts, [(i, i + 1, i + 3, i + 2) for i in range(0, len(verts) - 2, 2)], stage)
    F.light("ffe8c5", 611, (-3.8, -4.3, 6.28), (0, 0, 1.1), 4.0)
    F.light("cbefff", 248, (4, -2.4, 3.3), (0, 0, 1), 3.7)
    F.light("fff0b7", 658, (1.98, 2.86, 4.91), (0, 0, 1.39), 2.36)
    camera(scene, (0, -8.7, 2.45), (0, 0, 1.17), 58, (0, -0.49, 1.38), 6.3)
    return sight, sound


def output(scene, path):
    path.parent.mkdir(exist_ok=True, parents=True)
    start = time.monotonic()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print(f"frame {path.name} · {time.monotonic() - start:.2f}s", flush=True)


def sheets(scene, m, folder):
    """Orthographic references use the actual speaking rigs, including their side and back details."""
    a, b = portraits(scene, m)
    output(scene, folder / "previews" / "keepers.png")
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 2.96
    scene.camera.data.dof.use_dof = False
    scene.render.resolution_x = 872
    scene.render.resolution_y = 984
    camera(scene, (0, -9.61, 1.682), (0, 0, 1.16))
    for actor, other, title in [(a, b, "sight"), (b, a, "sound")]:
        for node in other.root.children_recursive:
            node.hide_render = True
        for node in actor.root.children_recursive:
            node.hide_render = False
        actor.root.location.x = 0.0
        pose(actor, 0.0)
        for view, angle in [("front", 0.0), ("profile", pi / 2), ("back", pi)]:
            actor.root.rotation_euler.z = angle
            output(scene, folder / "previews" / f"{title}-{view}.png")


def run():
    ap = argparse.ArgumentParser()
    ap.add_argument("--into", required=True, type=Path)
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--percent", type=int, default=100)
    ap.add_argument("--metal", action="store_true")
    ap.add_argument(
        "--mode",
        choices=("portrait", "poses", "studies", "film", "boards", "library"),
        default="portrait",
    )
    ap.add_argument("--frames", default="")
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    scene = setup(args)
    m = colors()
    if args.mode == "library":
        sheets(scene, m, args.into)
        return
    if args.mode in ("film", "boards"):
        from story.action import effects, frame
        from story.harbour import harbour

        book = json.loads((ROOT / "assets/tide/episode.json").read_text(encoding="utf-8"))
        timing = json.loads((args.into / "audio/timing.json").read_text(encoding="utf-8"))
        s = harbour(m, args.into)
        effects(s)
        total = book["duration"] * book["fps"]
        if args.mode == "film" and args.percent != 100:
            raise ValueError("Use --mode boards for smaller images")
        folder = args.into / ("frames" if args.mode == "film" else "previews")
        folder.mkdir(parents=True, exist_ok=True)
        selected = (
            range(total)
            if args.mode == "film"
            else [int((x["frame"] + x["until"]) / 2) for x in book["shots"]]
        )
        if args.frames:
            selected = []
            for span in args.frames.split(","):
                if "-" in span:
                    a, b = span.split("-")
                    selected.extend(range(int(a), int(b) + 1))
                else:
                    selected.append(int(span))
        for f in selected:
            if f < 0 or f >= total:
                raise ValueError(f)
            target = folder / f"f{f:04}.png"
            if target.exists() and args.resume:
                continue
            frame(scene, s, book, timing, f, camera)
            tmp = folder / ("pending-" + target.name)
            output(scene, tmp)
            tmp.replace(target)
        return
    if args.mode == "studies":
        from story.harbour import harbour

        s = harbour(m, args.into)
        pose(s.sight, 0.52, turn=0.29, tilt=0.13, look=0.33)
        pose(s.sound, 0.52, turn=-0.25, tilt=0.1, look=-0.34, listen=0.84)
        for label, loc, at, lens, stop in [
            ("bay", (-3.21, -17.12, 4.2), (0, 0, 2.447), 46, 9),
            ("platform", (0.82, -9.81, 2.98), (0, -0.351, 2.484), 51, 5.8),
            ("hearing", (0.27, -5.59, 2.96), (1.26, -0.89, 2.661), 48, 3.8),
            ("sight", (-0.47, -5.49, 2.86), (-1.12, -0.978, 2.63), 53, 3.58),
            ("bell", (2.8, -7.83, 3.43), (-0.14, 0.37, 3.61), 47, 4.1),
        ]:
            camera(scene, loc, at, lens, at, stop)
            output(scene, args.into / "previews" / (label + ".png"))
        return
    a, b = portraits(scene, m)
    output(scene, args.into / "previews" / "duo.png")
    if args.mode == "poses":
        for i, r in enumerate([a, b]):
            d = (1, -1)[i]
            pose(
                r,
                1.42,
                turn=0.76 * d,
                tilt=-0.135,
                bank=-0.103 * d,
                mouth=0.97,
                listen=0.92,
                point=0.87,
            )
            cx = r.root.location.x
            camera(
                scene,
                (cx + 0.157 * d, -4.78, 1.65),
                (cx + 0.134 * d, 0, 1.306),
                48,
                (cx, -0.56, 1.54),
                4.8,
            )
            output(scene, args.into / "previews" / ("talk" + str(i) + ".png"))


if __name__ == "__main__":
    run()
