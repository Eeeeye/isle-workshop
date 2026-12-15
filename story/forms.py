"""Small geometry and lighting vocabulary, evaluated inside Blender."""

from functools import cache
from math import cos, pi, sin

import bpy
from mathutils import Vector

Z = (0, 0, 0)
FLAT = (pi / 2, 0, 0)
ONE = (1, 1, 1)


def clamp(x, a=0, b=1):
    return min(b, max(a, x))


def mix(a, b, u):
    return a + (b - a) * u


def ease(x, a=0, b=1):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def tint(hexcode):
    def linear(u):
        return u / 12.92 if u <= 0.04045 else ((u + 0.055) / 1.055) ** 2.4

    return tuple(linear(x / 255) for x in bytes.fromhex(hexcode.strip("#"))) + (1.0,)


@cache
def enamel(c, metal=0.0, rough=0.36, lit=0.0, grain=0.0):
    mat = bpy.data.materials.new("Enamel " + c)
    mat.use_nodes = True
    mat.diffuse_color = tint(c)
    tree = mat.node_tree
    bs = tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = mat.diffuse_color
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Coat Weight"].default_value = 0.14 if rough < 0.53 else 0.04
    bs.inputs["Coat Roughness"].default_value = 0.225
    bs.inputs["Emission Color"].default_value = mat.diffuse_color
    bs.inputs["Emission Strength"].default_value = lit
    if grain:
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 67.0
        noise.inputs["Detail"].default_value = 2.3
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = grain
        bump.inputs["Distance"].default_value = 0.015
        tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return mat


def shine(mat, value):
    mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = value


def matval(mat):
    return enamel(mat) if isinstance(mat, str) else mat


def obj(data, mat, parent, loc=Z, scale=ONE, rot=Z, name=None):
    if data is not None and mat and len(data.materials) == 0:
        data.materials.append(matval(mat))
    item = bpy.data.objects.new(name or data.name, data)
    bpy.context.scene.collection.objects.link(item)
    if parent:
        item.parent = parent
    item.location = loc
    item.rotation_euler = rot
    item.scale = scale
    return item


def group(label, loc=Z, parent=None, rot=Z):
    node = obj(None, None, parent, loc, rot=rot, name=label)
    node.empty_display_size = 0.09
    return node


def geometry(verts, faces, name, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    return data


def mesh(parent, verts, faces, mat, loc=Z, rot=Z, name="Shape", smooth=True):
    return obj(geometry(verts, faces, name, smooth), mat, parent, loc, rot=rot)


def strip_indices(n, levels, closed=False, caps=True):
    faces = []
    for j in range(levels - 1 + int(closed)):
        a = j * n
        b = ((j + 1) % levels) * n
        for i in range(n):
            k = (i + 1) % n
            faces.append((a + i, a + k, b + k, b + i))
    if caps:
        faces.extend((tuple(range(n - 1, -1, -1)), tuple(range((levels - 1) * n, levels * n))))
    return faces


@cache
def orb(mat, n, top):
    verts = []
    m = max(8, n // 2)
    for j in range(m + 1):
        a = pi * (j / m - 0.5) * 0.9996
        z = sin(a)
        r = cos(a) * (1 - top * z)
        for i in range(n):
            t = 2 * pi * i / n
            verts.append((r * cos(t), r * sin(t), z))
    return geometry(verts, strip_indices(n, m + 1), "Pearl")


def ball(parent, loc, scale, mat, rot=Z, top=0, n=32, name=None):
    if isinstance(scale, (float, int)):
        scale = (scale,) * 3
    return obj(orb(matval(mat), n, top), mat, parent, loc, scale, rot, name)


def loft(parent, loc, profile, mat, rot=Z, n=42, name="Thrown clay", smooth=True):
    # (height, horizontal radius, depth radius, x shift, y shift)
    pts = []
    for row in profile:
        z, x, y, dx, dy = (list(row) + [0.0, 0.0])[:5]
        for i in range(n):
            a = i * 2 * pi / n
            pts.append((dx + x * cos(a), dy + y * sin(a), z))
    return mesh(parent, pts, strip_indices(n, len(profile)), mat, loc, rot, name, smooth)


def spindle(parent, loc, profile, mat, rot=Z, n=56, name="Spindle", smooth=True):
    return loft(parent, loc, [(z, r, r) for z, r in profile], mat, rot, n, name, smooth)


@cache
def circle_shape(mat, ratio, n, sides):
    pts = []
    for j in range(sides):
        a = 2 * pi * j / sides
        r = 1 + ratio * cos(a)
        for i in range(n):
            t = 2 * pi * i / n
            pts.append((r * cos(t), r * sin(t), ratio * sin(a)))
    return geometry(pts, strip_indices(n, sides, True, False), "Fillet")


def hoop(parent, loc, r, thick, mat, rot=FLAT, n=48, sides=10):
    return obj(circle_shape(matval(mat), thick / r, n, sides), mat, parent, loc, (r, r, r), rot)


def cord(parent, points, r, mat, cyclic=False, bezier=True, resolution=4):
    cu = bpy.data.curves.new("Gilded thread", "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = resolution
    cu.bevel_depth = r
    cu.bevel_resolution = 2
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER" if bezier else "POLY")
    pts = sp.bezier_points if bezier else sp.points
    pts.add(len(points) - 1)
    for q, v in zip(pts, points, strict=True):
        if bezier:
            q.co = v[:3]
            q.handle_left_type = q.handle_right_type = "AUTO"
        else:
            q.co = (*v[:3], 1.0)
        if len(v) == 4:
            q.radius = v[3]
    sp.use_cyclic_u = cyclic
    return obj(cu, mat, parent)


def bevel(item, amount, segments=3):
    if amount > 0:
        mod = item.modifiers.new("Soft corners", "BEVEL")
        mod.width = amount
        mod.segments = segments
        mod.harden_normals = True
    return item


def block(parent, loc, size, mat, rounding=0.025, rot=Z):
    a, b, c = [s / 2 for s in size]
    vs = [
        (-a, -b, -c),
        (a, -b, -c),
        (a, b, -c),
        (-a, b, -c),
        (-a, -b, c),
        (a, -b, c),
        (a, b, c),
        (-a, b, c),
    ]
    return bevel(mesh(parent, vs, strip_indices(4, 2), mat, loc, rot, "Block", False), rounding)


def plate(parent, loc, shape, depth, mat, rot=Z, r=0.013):
    # Planar silhouette in local X/Z with soft bevel.
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(shape, shape[1:] + shape[:1], strict=True))
    if area > 0:
        shape = shape[::-1]
    vs = [(x, y, z) for y in (-depth / 2, depth / 2) for x, z in shape]
    return bevel(mesh(parent, vs, strip_indices(len(shape), 2), mat, loc, rot, "Stamp", False), r)


def drop(parent, loc, size, mat, rot=Z, n=28):
    return ball(parent, loc, size, mat, rot, 0.53, n)


def look(item, at):
    item.rotation_euler = (Vector(at) - item.location).to_track_quat("-Z", "Y").to_euler()


def light(color, power, loc, at=None, size=1, parent=None):
    data = bpy.data.lights.new("Lantern", "AREA" if at is not None else "POINT")
    data.energy = power
    data.color = tint(color)[:3]
    if at is not None:
        data.shape = "DISK"
        data.size = size
    else:
        data.shadow_soft_size = size
    node = obj(data, None, parent, loc)
    if at is not None:
        look(node, at)
    return node
