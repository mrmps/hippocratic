"""Run blender -b -t 8 -P bottles/render.py from repo root after labels.py."""

import os
from math import cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = int(os.getenv("SAMPLES", "20"))
s.cycles.max_bounces = 5
s.cycles.use_denoising = True
s.render.resolution_x = 2400
s.render.resolution_y = 1200
s.render.resolution_percentage = int(os.getenv("PERCENT", "100"))
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.world = bpy.data.worlds.new("Studio")
s.world.color = (0.5, 0.52, 0.55)


def mat(name, c, rough, metal=0, trans=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    for key, v in [
        ("Base Color", (*c, 1)),
        ("Roughness", rough),
        ("Metallic", metal),
        ("Transmission Weight", trans),
    ]:
        p.inputs[key].default_value = v
    return m


amber = mat("Amber", (0.16, 0.034, 0.006), 0.19, 0.1, 0.58)
cap = mat("Polymer", (0.92, 0.92, 0.90), 0.37)
metal = mat("Aluminium", (0.56, 0.57, 0.59), 0.25, 0.84)
ground = mat("Porcelain", (0.62, 0.72, 0.72), 0.62)


def turn(section, material, x, ribs=0):
    n = 384
    verts = []
    faces = []
    for i in range(n + 1):
        a = 2 * pi * i / n - pi
        for j, (r, z) in enumerate(section):
            radius = r + (0.13 * cos(a * ribs) if ribs and r == 8.5 else 0)
            verts.append((x + radius * sin(a), -radius * cos(a), z))
            if i and j:
                k = len(verts) - 1
                faces.append((k - len(section) - 1, k - 1, k, k - len(section)))
    mesh = bpy.data.meshes.new(material.name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    uv = mesh.uv_layers.new()
    for p in mesh.polygons:
        p.use_smooth = True
        for idx in p.loop_indices:
            i, j = divmod(mesh.loops[idx].vertex_index, len(section))
            uv.data[idx].uv = (i / n, j / (len(section) - 1))
    obj = bpy.data.objects.new(material.name, mesh)
    s.collection.objects.link(obj)


labels = []
for x in (-25.5, 0, 25.5):
    turn(
        [
            (0, 0.25),
            (8, 0.25),
            (8.6, 0),
            (9, 0),
            (9.45, 0.16),
            (9.75, 0.5),
            (9.9, 1),
            (9.9, 21.5),
            (9.82, 22.15),
            (9.5, 22.9),
            (8.95, 23.5),
            (7.1, 24.6),
            (6.7, 25.1),
            (6.65, 25.6),
            (6.65, 26.4),
            (5.4, 26.4),
            (5.4, 24.8),
            (8.7, 21.7),
            (8.7, 2),
            (0, 2),
        ],
        amber,
        x,
    )
    turn(
        [
            (6.4, 26),
            (7.42, 26),
            (7.65, 26.2),
            (7.65, 26.45),
            (7.58, 26.55),
            (7.75, 26.8),
            (7.8, 27.1),
            (7.8, 29.3),
            (7.7, 29.5),
            (0, 29.5),
        ],
        metal,
        x,
    )
    turn(
        [
            (0, 29.25),
            (8.1, 29.25),
            (8.44, 29.4),
            (8.5, 29.6),
            (8.5, 31.65),
            (8.42, 31.85),
            (8.15, 32),
            (7.9, 32),
            (7.6, 31.87),
            (0, 31.87),
        ],
        cap,
        x,
        96,
    )
    label = mat("Label", (1, 1, 1), 0.74)
    tex = label.node_tree.nodes.new("ShaderNodeTexImage")
    tex.interpolation = "Closest"
    label.node_tree.links.new(
        tex.outputs[0], label.node_tree.nodes["Principled BSDF"].inputs[0]
    )
    labels.append(tex)
    turn([(10, 2.65), (10, 20.65)], label, x)

bpy.ops.mesh.primitive_plane_add(size=1000)
bpy.context.object.data.materials.append(ground)
bpy.ops.mesh.primitive_plane_add(
    size=500, location=(0, 52, 80), rotation=(pi / 2, 0, 0)
)
bpy.context.object.data.materials.append(ground)


def aim(obj, z):
    obj.rotation_euler = (
        (Vector((0, 0, z)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


for position, power, w, h in [
    ((-36, -63, 58), 62000, 48, 55),
    ((36, -63, 35), 48000, 29, 56),
    ((10, 35, 46), 55000, 55, 25),
]:
    bpy.ops.object.light_add(type="AREA", location=position)
    light = bpy.context.object
    light.data.energy = power
    light.data.shape = "RECTANGLE"
    light.data.size = w
    light.data.size_y = h
    aim(light, 15)
bpy.ops.object.camera_add(location=(0, -185, 30))
s.camera = bpy.context.object
aim(s.camera, 15.6)
s.camera.data.type = "ORTHO"
s.camera.data.ortho_scale = 77
s.camera.data.clip_end = 1000
blank = os.getenv("BLANK")
if blank:
    s.render.resolution_x = 800
    s.camera.data.ortho_scale = 38.5

for dpi in ["blank"] if blank else os.getenv("DPI", "203 300").split():
    for i, tex in enumerate(labels):
        filename = "blank.png" if blank else f"{dpi}-{i}.png"
        tex.image = bpy.data.images.load(str(Path("dist/bottles", filename).resolve()))
    s.render.filepath = str(Path(f"bottles/{dpi}.png").resolve())
    bpy.ops.render.render(write_still=True)
