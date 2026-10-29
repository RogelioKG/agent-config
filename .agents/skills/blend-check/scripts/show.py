"""Lay out a Blender window around one issue. Started by `run.py show REPORT MODEL:ISSUE`, on a copy of the blend.

One 3D view per place (at most 4, parts close together share one), then the UV editor for UV issues or the whole model.
The problem is selected in edit mode. Places hidden from outside get X-Ray.
Prints `ready` or `failed` as the last line, which run.py waits for.
"""
import json
import math
import os
import sys
import traceback

import blf
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixpal  # noqa: E402
from mesh import Mesh, broad_side, exported_mesh, real_path  # noqa: E402

PLACES = 4
WORDS = {"left": "左", "right": "右", "middle": "中間", "front": "前", "back": "後", "top": "上", "bottom": "下"}
UNITS = {"faces": "面", "edges": "條邊"}
labels = {}


def places(parts):
    """Parts close together make one place, seen from the part with the most problems."""
    out = []
    for p in sorted(parts, key=lambda p: -p["count"]):
        c = Vector(p["view"]["center"])
        for g in out:
            if (c - Vector(g[0]["view"]["center"])).length < 0.75 * max(p["view"]["size"], g[0]["view"]["size"]):
                g.append(p)
                break
        else:
            out.append([p])
    return out


def direction(m, tree, group):
    """(where to look from, is the place hidden). Parts other than the body are not looked at edge-on, or nobody recognises them."""
    d, part = Vector(group[0]["view"]["normal"]).normalized(), group[0]["part"]
    if part:
        side = Vector(broad_side(m.co[m.vpart == part], m))
        if is_hidden(m, tree, group, d):
            d = side
        elif abs(d.dot(side)) < 0.3:
            d = (d + side * 0.8).normalized()
    return d, is_hidden(m, tree, group, d)


def is_hidden(m, tree, group, d):
    """Whether most of the problem is covered when looked at from direction d."""
    pts = []
    for p in group:
        if "edges" in p:
            pts += [Vector(m.co[m.ev[e]].mean(0)) for e in p["edges"]]
        else:
            pts += [Vector(m.center[f]) for f in p["faces"] if Vector(m.normal[f]).dot(d) > 0.1]
    pts = pts[::max(1, len(pts) // 40)]
    covered = sum(tree.ray_cast(q + d * 2e-3 * m.size, d)[0] is not None for q in pts)
    return not pts or covered > 0.8 * len(pts)


def draw_label():
    if text := labels.get(bpy.context.area.as_pointer()):
        scale = bpy.context.preferences.system.ui_scale
        blf.size(0, 18 * scale)
        blf.color(0, 1, 1, 1, 1)
        blf.position(0, 15 * scale, 15 * scale, 0)
        blf.draw(0, text)


def within(win, area):
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=next(r for r in area.regions if r.type == "WINDOW"))


def select(ob, group_faces, group_edges):
    me = ob.data
    if group_edges:
        verts = {v for e in group_edges for v in me.edges[e].vertices}
        bpy.context.tool_settings.mesh_select_mode = (False, True, False)
    else:
        verts = set()
        bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    me.vertices.foreach_set("select", [i in verts for i in range(len(me.vertices))])
    me.edges.foreach_set("select", [i in group_edges for i in range(len(me.edges))])
    me.polygons.foreach_set("select", [i in group_faces for i in range(len(me.polygons))])


def aim(area, center, normal, extent, xray, issue_id):
    """extent: what the shorter side of the view must hold."""
    sp = area.spaces.active
    sp.show_region_ui = sp.show_region_toolbar = False
    r = sp.region_3d
    r.view_perspective, r.view_location = "ORTHO", center
    r.view_rotation = normal.to_track_quat("Z", "Y")
    r.view_distance = extent * sp.lens / 72 * max(area.width, area.height) / min(area.width, area.height)  # 72: twice Blender's 36 mm sensor
    sp.clip_start = 1e-4
    sp.shading.type = "SOLID"
    sp.shading.light, sp.shading.color_type = "STUDIO", "SINGLE" if xray else "TEXTURE"
    sp.shading.show_xray, sp.shading.xray_alpha = xray, 0.4
    o = sp.overlay
    o.show_overlays = True
    o.show_statvis = o.show_floor = o.show_axis_x = o.show_axis_y = o.show_cursor = False
    o.show_face_orientation = issue_id == "flipped"


def steps(rep, model, issue, wanted, png):
    """Every yield lets Blender redraw: areas have no size before that and cannot be split again."""
    r = next(x for x in rep["models"] if x["name"] == model)
    i = next(x for x in r["issues"] if x["id"] == issue)
    ob = bpy.data.objects[i["object"]]
    facts = next(o for o in r["facts"]["objects"] if o["name"] == ob.name)
    if (len(ob.data.vertices), len(ob.data.polygons)) != (facts["vertices"], facts["faces"]):
        raise RuntimeError("the blend changed after this report, run check again")
    pixpal.relink(rep["textures"])

    win = bpy.context.window_manager.windows[0]
    if bpy.context.mode != "OBJECT":
        with bpy.context.temp_override(window=win):
            bpy.ops.object.mode_set(mode="OBJECT")
    me, raw = exported_mesh(ob)
    if not raw:  # the numbers belong to the mesh after modifiers
        ob.data = me
    for mod in list(ob.modifiers):
        if mod.type != "ARMATURE":
            ob.modifiers.remove(mod)
        else:
            mod.show_viewport = False
    m = Mesh(ob.data)
    tree = BVHTree.FromPolygons([Vector(v) for v in m.co.tolist()], m.tri.tolist())
    parts = [p for p in i["parts"] if not wanted or p["part"] in wanted]
    if issue == "flipped":  # their normals point inwards: look from the other side
        for p in parts:
            m.normal[p["faces"]] *= -1
            p["view"]["normal"] = [-x for x in p["view"]["normal"]]
    groups = places(parts)
    shown, uv = groups[:PLACES], issue in pixpal.RECOLOUR
    panels = len(shown) + 1

    area = max(win.screen.areas, key=lambda a: a.width * a.height)
    area.type = "VIEW_3D"
    keep = area.as_pointer()
    yield
    while others := [a for a in win.screen.areas if a.as_pointer() != keep]:  # closing one can make the next one closable
        for a in sorted(others, key=lambda a: a.width * a.height):
            try:
                with within(win, a):
                    if bpy.ops.screen.area_close() == {"FINISHED"}:
                        break
            except RuntimeError:
                pass
        else:
            break
        yield

    def views():
        return sorted((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: (a.x, -a.y))

    columns = panels if panels <= 3 else math.ceil(panels / 2)
    for k in range(columns, 1, -1):
        a = max(views(), key=lambda a: a.x)
        with within(win, a):
            bpy.ops.screen.area_split(direction="VERTICAL", factor=1 / k)
        yield
    tall = [a.as_pointer() for a in views()][:panels - columns]
    for t in tall:
        a = next(a for a in win.screen.areas if a.as_pointer() == t)
        with within(win, a):
            bpy.ops.screen.area_split(direction="HORIZONTAL", factor=0.5)
        yield
    cells = views()

    with within(win, cells[0]):
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
            if o.type == "ARMATURE":
                o.hide_set(True)
        ob.hide_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        select(ob, {f for p in parts for f in p.get("faces", ())}, {e for p in parts for e in p.get("edges", ())})
        bpy.context.tool_settings.use_uv_select_sync = False
        bpy.ops.object.mode_set(mode="EDIT")

    M = ob.matrix_world
    turn = M.to_3x3()
    for a, g in zip(cells, shown):
        v, (look, xray) = g[0]["view"], direction(m, tree, g)
        aim(a, M @ Vector(v["center"]), turn @ look, max(v["size"] * 2.2, m.size * 0.1), xray, issue)
        text = "".join(WORDS.get(w, w) for w in g[0]["where"].split("-")) + f"：{sum(p['count'] for p in g)} {UNITS[i['unit']]}"
        labels[a.as_pointer()] = text + ("（被擋住，透視）" if xray else "")
        print(f"view: parts {[p['part'] for p in g]}  {g[0]['where']}  {sum(p['count'] for p in g)} {i['unit']}  hidden from outside: {xray}")
    last = cells[len(shown)]
    if uv:
        last.ui_type = "UV"
        last.spaces.active.image = next((x for x in bpy.data.images if os.path.basename(real_path(x.filepath)) == pixpal.BASE_COLOR), None)
        yield
        with within(win, last):
            bpy.ops.uv.select_all(action="SELECT")
            bpy.ops.image.view_all(fit_view=True)
    else:
        lo, hi = Vector(m.co.min(0)), Vector(m.co.max(0))
        aim(last, M @ ((lo + hi) / 2), turn @ direction(m, tree, shown[0])[0], m.size * 1.2, False, issue)
        labels[last.as_pointer()] = "整個模型"
    bpy.types.SpaceView3D.draw_handler_add(draw_label, (), "WINDOW", "POST_PIXEL")
    if len(groups) > PLACES:
        print(f"{len(groups) - PLACES} more places not shown, name them with @")
    yield 0.6
    with bpy.context.temp_override(window=win, screen=win.screen):
        bpy.ops.screen.screenshot(filepath=png)
    print("image " + png)


def main():
    report, model, issue, wanted, png = sys.argv[sys.argv.index("--") + 1:]
    with open(report, encoding="utf-8") as f:
        rep = json.load(f)
    run = steps(rep, model, issue, {int(x) for x in wanted.split(",")} if wanted != "-" else None, png)

    def tick():
        try:
            return next(run) or 0.05
        except StopIteration:
            print("ready", flush=True)
        except Exception:
            traceback.print_exc()
            print("failed", flush=True)
            os._exit(1)  # nothing to look at: do not leave the window open

    bpy.app.timers.register(tick, first_interval=0.2)


main()
