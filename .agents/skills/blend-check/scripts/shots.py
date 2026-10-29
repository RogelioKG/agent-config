"""Render images of one model. Read-only. check.py calls this; use it directly to compare colours after a fix.

uv run run.py shots REPORT MODEL
    [--compare BLEND]       before (top) and after (bottom, BLEND) of every UV issue in REPORT

OUT/<model>.png                    four views: textured on top, wireframe below
OUT/<model>_<issue>.png            one column per part (at most 4): textured on top, the problem in red below
OUT/<model>_<issue>_compare.png    only the affected part, so nothing hides it
"""
import argparse
import json
import os
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixpal  # noqa: E402
from mesh import Mesh, exported_mesh  # noqa: E402

W, H = 640, 480
RED = (0.9, 0.02, 0.02, 1)


def load(path, textures):
    bpy.ops.wm.open_mainfile(filepath=path, load_ui=False, use_scripts=False)
    pixpal.relink(textures)
    s = bpy.context.scene
    s.render.engine = "BLENDER_WORKBENCH"
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100
    s.render.image_settings.compression = 0
    s.display.render_aa = "5"
    s.render.use_compositing = s.render.use_sequencer = False
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "Standard", "None", 1.5
    s.display.shading.light = "STUDIO"
    s.display.shading.show_cavity = False
    s.camera = bpy.data.objects.new("shot", bpy.data.cameras.new("shot"))
    s.collection.objects.link(s.camera)
    s.camera.data.type, s.camera.data.clip_start = "ORTHO", 0.001


def show(objects):
    for o in bpy.data.objects:
        o.hide_render = o not in objects


def render(target, direction, scale, textured):
    s, cam = bpy.context.scene, bpy.context.scene.camera
    d = Vector(direction).normalized()
    s.display.shading.color_type = "TEXTURE" if textured else "OBJECT"
    cam.location = Vector(target) + d * scale * 5
    cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    cam.data.ortho_scale, cam.data.clip_end = scale, scale * 20
    with tempfile.TemporaryDirectory() as t:
        s.render.filepath = os.path.join(t, "r.png")
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(s.render.filepath)
        px = np.empty(W * H * 4, np.float32)
        im.pixels.foreach_get(px)
        bpy.data.images.remove(im)
    return px.reshape(H, W, 4)


def sheet(rows, path):
    px = np.concatenate([np.concatenate(r, 1) for r in rows[::-1]], 0)
    im = bpy.data.images.new("sheet", px.shape[1], px.shape[0])
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw, im.file_format = path, "PNG"
    im.save()
    print("image " + path)


def wire(ob, size):
    w = ob.copy()
    w.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(w)
    m = w.modifiers.new("w", "WIREFRAME")
    m.thickness, m.use_even_offset = size * 0.0014, False
    w.data.materials.clear()
    w.color = (0, 0, 0, 1)
    return w


def marker(ob, me, part, size):
    """A red object made of the problem faces or edges."""
    if "edges" in part:
        d = bpy.data.curves.new("mark", "CURVE")
        d.dimensions, d.bevel_depth = "3D", size * 0.003
        for e in part["edges"]:
            sp = d.splines.new("POLY")
            sp.points.add(1)
            for p, v in zip(sp.points, me.edges[e].vertices):
                p.co = (*me.vertices[v].co, 1)
    else:
        d = bpy.data.meshes.new("mark")
        d.from_pydata([v.co[:] for v in me.vertices], [], [me.polygons[f].vertices[:] for f in part["faces"]])
    o = bpy.data.objects.new("mark", d)
    o.matrix_world, o.color = ob.matrix_world, RED
    bpy.context.scene.collection.objects.link(o)
    return o


def isolate(ob, me, pts, tol):
    """Keep only faces whose vertices all lie on pts."""
    tree = KDTree(len(pts))
    for i, p in enumerate(pts):
        tree.insert(p, i)
    tree.balance()
    near = [tree.find(v.co)[2] < tol for v in me.vertices]
    o = ob.copy()
    o.data = me.copy()
    o.modifiers.clear()
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(near[v.index] for v in f.verts)], context="FACES")
    bm.to_mesh(o.data)
    return o


def frame(ob, part, size):
    v, m = part["view"], ob.matrix_world
    return m @ Vector(v["center"]), m.to_3x3() @ Vector(v["normal"]), max(v["size"] * 1.8, size * 0.15)


def overview(meshes, path):
    pts = np.array([o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box])
    lo, hi = pts.min(0), pts.max(0)
    mid, ext = (lo + hi) / 2, hi - lo
    size = float(ext.max())
    long = ext[1] > 1.5 * ext[0]  # long from front to back: zoom in on the front
    front = [mid[0], lo[1] + ext[1] * 0.14, mid[2]] if long else mid
    views = [(mid, (1, 0, 0), size * 1.1), (front, (0.8, -1, 0.35), size * (0.5 if long else 1.4)),
             (mid, (0, -1, 0), max(ext[0], ext[2] * W / H) * 1.1), (mid, (-0.8, 1, 0.5), size * 1.15)]
    wires = [wire(o, size) for o in meshes]
    rows = []
    for textured in (True, False):
        show(meshes if textured else meshes + wires)
        rows.append([render(*v, textured) for v in views])
    for w in wires:
        bpy.data.objects.remove(w)
    sheet(rows, path)
    return size


def main():
    a = argparse.ArgumentParser()
    a.add_argument("report")
    a.add_argument("model")
    a.add_argument("--compare")
    a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
    with open(a.report, encoding="utf-8") as f:
        rep = json.load(f)
    r = next(m for m in rep["models"] if m["name"] == a.model)
    base = os.path.join(os.path.dirname(os.path.abspath(a.report)), a.model)
    marked = [i for i in r["issues"] if i.get("parts")]
    names = [r["facts"]["body"], *r["facts"]["children"]]

    def meshes():
        return [o for n in names if (o := bpy.data.objects.get(n)) and o.type == "MESH"]

    def size():
        return max(max(o.dimensions) for o in meshes())

    if a.compare:
        marked = [i for i in marked if i["id"] in pixpal.RECOLOUR]
        rows, where = {i["id"]: [] for i in marked}, {}
        for path in (r["blend"], a.compare):
            load(path, rep["textures"])
            for i in marked:
                ob, row = bpy.data.objects[i["object"]], []
                me, _ = exported_mesh(ob)
                for p in i["parts"][:4]:
                    key = (ob.name, p["part"])
                    if key not in where:
                        m = Mesh(me)
                        where[key] = m.co[m.vpart == p["part"]].tolist()
                    o = isolate(ob, me, where[key], 1e-4 * size())
                    show([o])
                    row.append(render(*frame(ob, p, size()), True))
                    bpy.data.objects.remove(o)
                rows[i["id"]].append(row)
        for k, v in rows.items():
            sheet(v, f"{base}_{k}_compare.png")
        return

    load(r["blend"], rep["textures"])
    s = overview(meshes(), base + ".png")
    for i in marked:
        ob = bpy.data.objects[i["object"]]
        me, _ = exported_mesh(ob)
        w, rows = wire(ob, s), [[], []]
        for p in i["parts"][:4]:
            mark = marker(ob, me, p, s)
            show(meshes())
            rows[0].append(render(*frame(ob, p, s), True))
            show([w, mark])
            rows[1].append(render(*frame(ob, p, s), False))
            bpy.data.objects.remove(mark)
        bpy.data.objects.remove(w)
        sheet(rows, f"{base}_{i['id']}.png")


main()
