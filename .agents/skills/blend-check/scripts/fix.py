"""Fix what report.json lists and write to another directory. The originals stay untouched.
Then says what changed, checks FIXED again (OUT/fixed/report.json) and makes before/after images of changed colours.

uv run run.py fix REPORT --out FIXED
    [--all]                      every Exception, except in models whose level is Error
    [--do MODEL:ISSUE[@N,N]]     one named issue (repeatable); MODEL may be *; @N limits it to those parts; also for confirmed Warnings
    [--fbx-export JSON]          the project's export settings; without them only the blend is written
    [--run SCRIPT.py]            run on each model before saving: define fix(name, body, rig, children), return what it did or None
"""
import argparse
import fnmatch
import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402
import pixpal  # noqa: E402
from mesh import FIXED, Mesh  # noqa: E402

MESH_FIXES = (*pixpal.RECOLOUR, "flipped", "duplicate-faces", "overlap", "zero-faces", "open-edges", "buried")


def select(objects):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objects:
        o.hide_set(False)
        o.hide_viewport = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def fix_linked(objects):
    """Make the data the model uses local, remove everything else that is linked."""
    for ob in objects:
        for x in (ob, ob.data, *(s.material for s in ob.material_slots)):
            if x and (x.library or x.override_library):
                x.make_local()
        for s in ob.material_slots:
            for n in s.material.node_tree.nodes if s.material and s.material.node_tree else ():
                if n.type == "TEX_IMAGE" and n.image and n.image.library:
                    n.image.make_local()
    for lib in list(bpy.data.libraries):
        for ob in [o for o in bpy.data.objects if o.library == lib or (o.instance_collection and o.instance_collection.library == lib)]:
            bpy.data.objects.remove(ob)
        bpy.data.libraries.remove(lib)
    return "removed links"


def fix_misdelivered(names):
    """Take objects out of asset collections; they stay in the file."""
    for n in names:
        ob = bpy.data.objects[n]
        for c in list(ob.users_collection):
            if c.asset_data or any(p.asset_data and c in p.children_recursive for p in bpy.data.collections):
                c.objects.unlink(ob)
        if not ob.users_collection:
            bpy.context.scene.collection.objects.link(ob)
    return f"taken out of the collection: {', '.join(names)}"


def fix_transform(objects):
    meshes = [o for o in objects if o.type == "MESH"]
    for o in meshes:
        if o.data.users > 1:
            o.data = o.data.copy()
    for o in meshes:  # parents first: children are compensated, then applied
        select([o])
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return "applied rotation and scale"


def smaller_of(m, pairs):
    """For each overlapping pair, the smaller face when the bigger one covers it completely."""
    out = []
    for a, b in pairs:
        a, b = sorted((a, b), key=lambda f: m.area[f])
        big = m.co[m.lv[m.ls[b]:m.ls[b] + m.lt[b]]]
        n = m.normal[b]
        side = np.cross(np.roll(big, -1, 0) - big, n)
        pts = m.co[m.lv[m.ls[a]:m.ls[a] + m.lt[a]]]
        if all((((p - big) * side).sum(1) <= 1e-4 * m.size * np.linalg.norm(side, axis=1)).all() for p in pts):
            out.append(a)
    return out


def settle_weights(ob, m, seam):
    """Before a seam is merged: where its sides follow different bones, copy the weights of the other half of the model.

    Only when the other half proves which side is right, for every such place. Returns (may the seam be merged, text or None).
    """
    me = ob.data
    clash = check.torn(me, m, seam)
    if not clash:
        return True, None
    failed = f"not merged: the sides follow different bones at {len(clash)} places and the other half of the model does not tell which is right"
    names = {g.index: g.name for g in ob.vertex_groups}
    index = {n: i for i, n in names.items()}
    mine = np.isin(m.vpart, [p for p in np.unique(m.vpart[m.ev[seam].ravel()]) if p != 0])
    mine[[v for g in clash for v in g]] = True
    rest = np.where(~mine)[0]
    if not len(rest):
        return False, failed
    tree = KDTree(len(rest))
    for v in rest.tolist():
        tree.insert(m.co[v].tolist(), v)
    tree.balance()
    body = m.co[m.vpart == 0][:, 0]
    middle = float(body.min() + body.max())
    want = {}
    for v in np.where(mine)[0].tolist():
        x, y, z = m.co[v].tolist()
        _, other, far = tree.find(Vector((middle - x, y, z)))
        flipped = {bpy.utils.flip_name(names[g]): w for g, w in check.weights_of(me, other).items()}
        if far > 5e-3 * m.size or any(n not in index for n in flipped):
            return False, failed
        want[v] = {index[n]: w for n, w in flipped.items()}
    if not all(any(check.same_weights(check.weights_of(me, v), want[v]) for v in g) for g in clash):
        return False, failed
    wrong = [v for v in want if not check.same_weights(check.weights_of(me, v), want[v])]
    for v in wrong:
        for g in ob.vertex_groups:
            if g.index in want[v]:
                g.add([v], want[v][g.index], "REPLACE")
            else:
                g.remove([v])
    return True, f"{len(wrong)} vertices followed the wrong bones, weights taken from the other half of the model"


def state(ob, grid):
    """Faces and weights by position, to tell what a fix changed."""
    m, me = Mesh(ob.data), ob.data
    at = list(map(tuple, np.round(m.co / grid).astype(np.int64).tolist()))
    lv, uv = m.lv.tolist(), m.uv
    faces = {}
    for s, n in zip(m.ls.tolist(), m.lt.tolist()):
        faces[frozenset(at[v] for v in lv[s:s + n])] = None if uv is None else uv[s:s + n].mean(0)
    weights = {}
    for v, k in enumerate(at):
        weights.setdefault(k, []).append(check.weights_of(me, v))
    return m.nf, faces, weights


def changes(a, b):
    both = a[1].keys() & b[1].keys()
    uv = sum(a[1][k] is not None and b[1][k] is not None and np.abs(a[1][k] - b[1][k]).max() > 1e-5 for k in both)
    weights = sum(not any(check.same_weights(w, x) for x in a[2][k]) for k in a[2].keys() & b[2].keys() for w in b[2][k])
    return f"faces {a[0]} -> {b[0]}, moved or new {len(b[1].keys() - both)}, UV changed {uv}, vertices with other weights {weights}, the other faces, UVs and weights identical"


def visible(i, r, wanted):
    """The parts of an issue that are still there after the fix, for the comparison."""
    gone = {p["part"] for b in r["issues"] if b["id"] == "buried" and b["object"] == i["object"] for p in b["parts"]} if "buried" in wanted else set()
    return [p for p in i.get("parts", ()) if p["part"] not in (gone & wanted["buried"] if wanted.get("buried") else gone)]


def fix_mesh(ob, wanted):
    """wanted: {issue id: set of parts, None for all}. Returns [(id, what was done)].

    Issues are searched again on the original mesh so the indices match. Topology changes come last.
    """
    if ob.data.users > 1:
        ob.data = ob.data.copy()
    me, done = ob.data, []
    m = Mesh(me)

    def faces(items, id):
        items, p = np.asarray(items, int), wanted[id]
        return items if p is None else items[np.isin(m.fpart[items], list(p))]

    if any(i in wanted for i in pixpal.RECOLOUR):
        done += pixpal.recolour(ob, m, wanted, faces)

    seam = []
    if "open-edges" in wanted:
        e, p = check.closable(m, check.open_edges(m)), wanted["open-edges"]
        seam = [int(i) for i in e if p is None or int(m.vpart[m.ev[i, 0]]) in p]
        merge, text = settle_weights(ob, m, seam)
        if text:
            done.append(("open-edges", text))
        if not merge:
            seam = []

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    zero = check.zero_faces(m)
    dup = np.setdiff1d(check.duplicate_faces(m), zero)
    flip = [bm.faces[f] for f in faces(check.flipped_faces(m), "flipped")] if "flipped" in wanted else []
    kill = [int(f) for f in faces(dup, "duplicate-faces")] if "duplicate-faces" in wanted else []
    if "overlap" in wanted:
        lap = check.overlaps(m, np.concatenate([zero, dup]))
        small = faces(smaller_of(m, lap), "overlap").tolist()
        kill += small
        done.append(("overlap", f"deleted {len(small)} faces of {len(lap)} pairs"))
    if "buried" in wanted:
        _, inner = check.crossings(m, np.concatenate([zero, dup]), check.body_test(m))
        inner = [p for p in inner if wanted["buried"] is None or p in wanted["buried"]]
        gone = np.where(np.isin(m.fpart, inner))[0].tolist()
        kill += gone
        done.append(("buried", f"deleted {len(inner)} parts, {len(gone)} faces"))
    kill = [bm.faces[f] for f in sorted(set(kill))]
    thin = [bm.faces[f] for f in faces(zero, "zero-faces")] if "zero-faces" in wanted else []
    seam_verts = {v for i in seam for v in bm.edges[i].verts}

    if flip:
        bmesh.ops.reverse_faces(bm, faces=flip)
        done.append(("flipped", f"flipped {len(flip)} faces"))
    if kill:
        if "duplicate-faces" in wanted:
            done.append(("duplicate-faces", "deleted duplicate faces"))
        bmesh.ops.delete(bm, geom=kill, context="FACES")
    if thin:
        bmesh.ops.dissolve_degenerate(bm, dist=1e-6 * m.size, edges=list({e for f in thin if f.is_valid for e in f.edges}))
        rest = [f for f in bm.faces if f.calc_area() <= 1e-12 * m.size ** 2]
        if rest:
            bmesh.ops.delete(bm, geom=rest, context="FACES")
        done.append(("zero-faces", f"removed {len(thin)} faces"))
    if seam_verts:
        before = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=[v for v in seam_verts if v.is_valid], dist=2e-5 * m.size)
        done.append(("open-edges", f"merged {before - len(bm.verts)} vertices"))
    if flip or kill or thin or seam_verts:
        bm.to_mesh(me)
        me.update()
    bm.free()
    return done


def export_fbx(path, objects, settings):
    select(objects)
    kinds = {o.type for o in objects} & {"MESH", "ARMATURE", "EMPTY"}
    bpy.ops.export_scene.fbx(filepath=path, **{**settings, "object_types": kinds, "use_selection": True})


def main():
    a = argparse.ArgumentParser()
    a.add_argument("report")
    a.add_argument("--out", required=True)
    a.add_argument("--all", action="store_true")
    a.add_argument("--do", action="append", default=[])
    a.add_argument("--fbx-export")
    a.add_argument("--run")
    a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
    with open(a.report, encoding="utf-8") as f:
        rep = json.load(f)
    settings = None
    if a.fbx_export:
        with open(a.fbx_export, encoding="utf-8") as f:
            settings = json.load(f)
    if os.path.isdir(a.out) and os.path.samefile(a.out, rep["dir"]) and os.path.basename(rep["dir"]) != FIXED:
        sys.exit("--out must not be the directory of the originals")
    hook = runpy.run_path(a.run)["fix"] if a.run else None
    os.makedirs(a.out, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 when a fixed file is fixed again

    here = os.path.dirname(os.path.abspath(a.report))
    after = here if os.path.basename(here) == FIXED else os.path.join(here, FIXED)
    os.makedirs(after, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="asset-fix-")  # the files before the fix: they may be fixed in place
    fixed, compare = {}, []

    asked = []
    for d in a.do:
        who, _, what = d.rpartition(":")
        what, _, parts = what.partition("@")
        asked.append((who, what, {int(x) for x in parts.split(",")} if parts else None))
    unused = {(w, i) for w, i, _ in asked}

    for r in rep["models"]:
        wanted = {}
        for i in r["issues"]:
            if a.all and r["level"] != "Error" and i["level"] == "Exception":
                wanted[i["id"]] = None
        for who, what, parts in asked:
            if fnmatch.fnmatchcase(r["name"], who) and any(i["id"] == what for i in r["issues"]):
                wanted[what] = None if parts is None or wanted.get(what, ()) is None else set(wanted.get(what, ())) | parts
                unused.discard((who, what))
        if not r["blend"] or not (wanted or (hook and r["level"] != "Error")):
            continue

        with open(r["blend"], "rb") as f:
            packed = f.read(7) != b"BLENDER"
        bpy.ops.wm.open_mainfile(filepath=r["blend"], load_ui=True, use_scripts=False)
        facts, by_id = r["facts"], {i["id"]: i for i in r["issues"]}
        done = []
        body = bpy.data.objects[facts["body"]]
        rig = bpy.data.objects.get(facts["rig"] or "")
        children = [bpy.data.objects[n] for n in facts["children"] if n in bpy.data.objects]
        model = [o for o in (body, rig, *children) if o]

        old = {}
        if "transform" not in wanted:
            old = {o.name: (state(o, g), g) for o in model if o.type == "MESH" and (g := max(o.dimensions) * 1e-5)}

        if "linked" in wanted:
            done.append(("linked", fix_linked(model)))
        if "texture-path" in wanted and (paths := pixpal.repair_paths(r["blend"], rep["textures"], "right_inside" in by_id["texture-path"])):
            done.append(("texture-path", ", ".join(paths)))
        if "misdelivered" in wanted:
            done.append(("misdelivered", fix_misdelivered(by_id["misdelivered"]["names"])))
        if "transform" in wanted and by_id["transform"]["level"] == "Exception":
            done.append(("transform", fix_transform(model)))
        mesh_ids = {k: v for k, v in wanted.items() if k in MESH_FIXES}
        for n in sorted({i["object"] for i in r["issues"] if i["id"] in mesh_ids and i["object"]}):
            ob = bpy.data.objects[n]
            if any(v is not None for v in mesh_ids.values()) and any(m.type != "ARMATURE" and m.show_viewport for m in ob.modifiers):
                sys.exit(f"{n} has unapplied modifiers, part numbers do not match; name the issue without @")
            done += [(k, f"{n} {t}") for k, t in fix_mesh(ob, mesh_ids)]
        if hook and (text := hook(r["name"], body, rig, children)):
            done.append(("run", str(text)))
        if not (wanted or done):
            continue

        out = os.path.join(os.path.abspath(a.out), r["name"])
        if any(k in pixpal.RECOLOUR for k in wanted):
            before = {**r, "blend": shutil.copy2(r["blend"], tmp), "issues": [{**i, "parts": kept} for i in r["issues"] if (kept := visible(i, r, wanted))]}
            with open(p := os.path.join(after, r["name"] + "_before.json"), "w", encoding="utf-8") as f:
                json.dump({**rep, "models": [before]}, f)
            compare.append((r["name"], p, out + ".blend"))
        bpy.ops.wm.save_as_mainfile(filepath=out + ".blend", copy=True, relative_remap=False, compress=packed)
        if settings is not None:
            export_fbx(out + ".fbx", model, settings)
            if "fbx-differs" in wanted:
                done.append(("fbx-differs", "exported from the blend"))
        left = [k for k in wanted if k not in {d[0] for d in done}]
        print(f"\nfixed {r['name']}  {out}.blend" + (" and .fbx" if settings is not None else "  (no export settings, no fbx written)"))
        for k, t in done:
            print(f"  {k}  {t}")
        for k in left:
            print(f"  {k}  not fixed by the script")
        for n, (was, g) in old.items():
            print(f"  changed in {n}: {changes(was, state(bpy.data.objects[n], g))}")
        fixed[r["name"]] = {k for k, _ in done}
    for who, what in sorted(unused):
        print(f"\nnot in the report: {who}:{what}")
    if fixed:
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots.py")
        jobs = [(n, subprocess.Popen([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", script, "--",
                                      before, n, "--compare", new], stdout=subprocess.PIPE, stderr=subprocess.STDOUT), before) for n, before, new in compare]
        print("\n--- check of the fixed files")
        for r in check.run(a.out, after, rep["textures"], settings is not None, False):
            if still := fixed.get(r["name"], set()) & {i["id"] for i in r["issues"]}:
                print(f"still there after the fix, counts as Error: {r['name']} {', '.join(sorted(still))}")
        for n, p, before in jobs:
            text = p.communicate()[0].decode("utf-8", "replace")
            os.remove(before)
            print("\n".join(l for l in text.splitlines() if l.startswith("image ")) if not p.returncode else f"image failed {n}\n{text[-1500:]}")
    shutil.rmtree(tmp, ignore_errors=True)


main()
