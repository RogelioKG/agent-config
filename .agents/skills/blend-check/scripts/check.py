"""Check every model in a directory (blend and fbx files with the same name). Read-only.

uv run run.py check DIR --out OUT
    [--textures DIR]        directory of the PixPal textures, or a project that contains them; default: the path stored in the blend files
    [--fbx-export JSON]     the project's export settings (bpy.ops.export_scene.fbx arguments); makes fbx problems an Exception
    [--no-shots]            skip the images

OUT/report.json holds everything, stdout is a summary, images are OUT/<model>.png and OUT/<model>_<issue>.png.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixpal  # noqa: E402
from mesh import Mesh, components, exported_mesh, issue, located, real_path  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

LEVELS = ("Pass", "Warning", "Exception", "Error")
BEND_DEG = 5.0
SHOT_JOBS = 4


# ---------- checks: return face or edge indices ----------

def zero_faces(m):
    return np.where(m.area <= 1e-12 * m.size ** 2)[0]


def duplicate_faces(m):
    """Faces whose vertices sit at the same positions, except the first of each set."""
    key = np.round(m.co / max(m.size * 1e-5, 1e-12)).astype(np.int64)
    _, vid = np.unique(key, axis=0, return_inverse=True)
    vid, seen, dup = vid.ravel(), set(), []
    for f in range(m.nf):
        k = tuple(sorted(vid[m.lv[m.ls[f]:m.ls[f] + m.lt[f]]].tolist()))
        if k in seen:
            dup.append(f)
        seen.add(k)
    return np.array(dup, int)


def flipped_faces(m):
    """Faces that disagree with the rest of their part, or the whole part when a closed part points inwards.

    A wide open part (a single sheet) has no inside, so only consistency is checked.
    """
    if not len(m.pair):
        return np.empty(0, int)
    a, b = m.pair[:, 0], m.pair[:, 1]
    fa, fb = m.lf[a], m.lf[b]
    clash = m.lv[a] == m.lv[b]  # neighbours normally walk their shared edge in opposite directions
    side = components(m.nf, fa[~clash], fb[~clash])
    bad = np.zeros(m.nf, bool)
    open_loops = m.edge_faces[m.le] == 1
    for p in range(m.nparts):
        s = m.fpart == p
        groups, n = np.unique(side[s], return_counts=True)
        if len(groups) > 1:
            touched = set(side[np.concatenate([fa[clash], fb[clash]])].tolist())
            main = groups[n.argmax()]
            bad |= s & (side != main) & np.isin(side, list(touched))
        loops = s[m.lf]
        if open_loops[loops].mean() < 0.05:
            sign = np.where(bad, -1, 1)
            mid = m.center[s].mean(0)
            vol = (np.einsum("ij,ij->i", m.center[s] - mid, m.normal[s]) * m.area[s] * sign[s]).sum()
            if vol < -1e-3 * m.area[s].sum() ** 1.5:
                bad[s] = ~bad[s]
    return np.where(bad)[0]


def open_edges(m):
    return np.where(m.edge_faces == 1)[0]


def closable(m, edges):
    """Open edges that disappear once coincident vertices are merged."""
    key = np.round(m.co / max(m.size * 1e-5, 1e-12)).astype(np.int64)
    _, vid = np.unique(key, axis=0, return_inverse=True)
    k = np.sort(vid.ravel()[m.ev[edges]], 1)
    _, inv, n = np.unique(k, axis=0, return_inverse=True, return_counts=True)
    return edges[n[inv.ravel()] > 1]


def weights_of(me, v):
    return {g.group: g.weight for g in me.vertices[v].groups if g.weight > 1e-3}


def same_weights(a, b):
    return all(abs(a.get(g, 0) - b.get(g, 0)) < 0.01 for g in a.keys() | b.keys())


def torn(me, m, seam):
    """Sets of vertices that lie on each other along a seam but follow different bones: the seam opens in motion."""
    verts = np.unique(m.ev[seam])
    key = np.round(m.co[verts] / max(m.size * 1e-5, 1e-12)).astype(np.int64)
    at = {}
    for v, k in zip(verts.tolist(), map(tuple, key.tolist())):
        at.setdefault(k, []).append(v)
    return [g for g in at.values() if any(not same_weights(weights_of(me, g[0]), weights_of(me, v)) for v in g[1:])]


def bent_ngons(m):
    dot = np.einsum("ij,ij->i", m.tri_normal, m.normal[m.tri_face])
    bent = (m.lt[m.tri_face] > 4) & (m.tri_area > 1e-9 * m.size ** 2) & (dot < math.cos(math.radians(BEND_DEG)))
    return np.unique(m.tri_face[bent])


def body_test(m):
    """Return a function telling whether a point is inside the body (part 0): odd crossings on most of three rays."""
    body = BVHTree.FromPolygons([Vector(v) for v in m.co.tolist()], m.tri[m.fpart[m.tri_face] == 0].tolist())
    rays = [Vector(d).normalized() for d in ((.31, .2, .93), (-.7, .41, .58), (.1, -.9, .42))]

    def inside(p):
        votes = 0
        for d in rays:
            o, k = Vector(p), 0
            while k < 200 and (h := body.ray_cast(o, d)[0]) is not None:
                o, k = h + d * 1e-5 * m.size, k + 1
            votes += k % 2
        return votes >= 2
    return inside


def overlaps(m, skip):
    """Pairs of coplanar faces whose interiors overlap. BVHTree.overlap does not report coplanar triangles."""
    use = np.where(~np.isin(m.tri_face, skip) & (m.tri_area > 1e-10 * m.size ** 2))[0]
    if not len(use):
        return []
    row, face, tol = np.arange(len(use)), m.tri_face[use], 1e-4 * m.size
    pts, nrm = m.co[m.tri[use]].astype(np.float64), m.tri_normal[use].astype(np.float64)
    axis = np.abs(nrm).argmax(1)
    nrm *= np.sign(nrm[row, axis])[:, None]
    dist = np.einsum("ij,ij->i", nrm, pts[:, 0])
    flat = np.stack([pts[row, :, (axis + 1) % 3], pts[row, :, (axis + 2) % 3]], 2)  # projected onto the plane
    lo, hi = flat.min(1), flat.max(1)
    pairs = []
    for shift in (0.0, 0.5):  # planes split by a bin border meet in the other round
        key = np.concatenate([axis[:, None], np.floor(nrm * 200 + shift), np.floor(dist[:, None] / tol + shift)], 1).astype(np.int64)
        _, group = np.unique(key, axis=0, return_inverse=True)
        group = group.ravel()
        order = np.lexsort((lo[:, 0], group))
        left, d = row, 0
        while True:  # sweep: groups are sorted by left edge, compare with the d-th next until it starts past the right edge
            d += 1
            left = left[left + d < len(order)]
            i, j = order[left], order[left + d]
            near = (group[i] == group[j]) & (lo[j, 0] < hi[i, 0] - tol / 10)
            left, i, j = left[near], i[near], j[near]
            if not len(left):
                break
            hit = (lo[i, 1] < hi[j, 1]) & (lo[j, 1] < hi[i, 1]) & (face[i] != face[j])
            pairs.append(np.stack([i[hit], j[hit]], 1))
    if not pairs:
        return []
    i, j = np.concatenate(pairs).T
    ok = (np.abs(np.einsum("ij,ij->i", nrm[i], nrm[j])) > 0.9999) & (np.abs(np.einsum("ikj,ij->ik", pts[j] - pts[i][:, :1], nrm[i])).max(1) < tol / 2)
    i, j = i[ok], j[ok]
    for second in (False, True):  # separating axis: overlapping triangles overlap along every edge normal
        a = flat[j if second else i]
        e = np.roll(a, -1, 1) - a
        n = np.stack([-e[..., 1], e[..., 0]], 2) / np.linalg.norm(e, axis=2)[..., None]
        pa, pb = np.einsum("nvk,nek->nve", flat[i], n), np.einsum("nvk,nek->nve", flat[j], n)
        ok = (np.minimum(pa.max(1), pb.max(1)) - np.maximum(pa.min(1), pb.min(1)) > tol / 10).all(1)
        i, j = i[ok], j[ok]
    return sorted({(int(min(x, y)), int(max(x, y))) for x, y in zip(face[i], face[j])})


def crossings(m, skip, inside):
    """(faces where a part cuts through itself, parts buried in the body). Faces in skip are ignored."""
    eps = 1e-5 * m.size
    V = [Vector(v) for v in m.co.tolist()]
    keep = ~np.isin(m.tri_face, skip) & (m.tri_area > 0)
    T, TF = m.tri[keep].tolist(), m.tri_face[keep].tolist()
    N = [Vector(n) for n in m.tri_normal[keep].tolist()]
    part = m.fpart[m.tri_face[keep]].tolist()
    P = [V[i].to_tuple(6) for i in range(len(V))]

    def inside_tri(x, b, tol):
        p = [V[i] for i in T[b]]
        return all((p[(k + 1) % 3] - p[k]).cross(x - p[k]).dot(N[b]) > tol * (p[(k + 1) % 3] - p[k]).length for k in range(3))

    def pierces(a, b):
        p0 = V[T[b][0]]
        for i in range(3):
            u, v = V[T[a][i]], V[T[a][(i + 1) % 3]]
            du, dv = (u - p0).dot(N[b]), (v - p0).dot(N[b])
            if du * dv < 0 and min(abs(du), abs(dv)) > eps and inside_tri(u + (v - u) * (du / (du - dv)), b, eps):
                return True
        return False

    own, pairs = set(), set()
    tree = BVHTree.FromPolygons(V, T, epsilon=0.0)
    for a, b in tree.overlap(tree):
        if a >= b or TF[a] == TF[b]:
            continue
        if not {P[i] for i in T[a]} & {P[i] for i in T[b]} and (pierces(a, b) or pierces(b, a)):
            if part[a] == part[b]:
                own |= {TF[a], TF[b]}
            else:
                pairs.add(tuple(sorted((part[a], part[b]))))

    buried = [p for p in range(1, m.nparts) if (0, p) not in pairs and all(inside(m.co[i]) for i in np.where(m.vpart == p)[0])]
    return np.array(sorted(own), int), buried


def mesh_issues(ob, me, bones):
    """All issues of one mesh object. bones: set of bone names, None for a static model."""
    m, out = Mesh(me), []
    if not m.nf:
        return m, out

    if bones is not None:
        rigged = any(x.type == "ARMATURE" and x.object for x in ob.modifiers)
        if not rigged and ob.parent_type != "BONE":
            out.append(issue("no-binding", "Error", ob))
        elif rigged:
            idx = {g.index for g in ob.vertex_groups if g.name in bones}
            free = np.array([not any(g.group in idx and g.weight > 0 for g in v.groups) for v in me.vertices])
            if free.any():
                faces = np.unique(m.lf[free[m.lv]])
                out.append(located("no-weights", "Error", ob, m, faces, vertices=int(free.sum())) if len(faces)
                           else issue("no-weights", "Error", ob, vertices=int(free.sum())))

    zero, dup = zero_faces(m), duplicate_faces(m)
    dup = np.setdiff1d(dup, zero)
    if len(zero):
        out.append(located("zero-faces", "Exception", ob, m, zero))
    if len(dup):
        out.append(located("duplicate-faces", "Exception", ob, m, dup))
    if len(f := flipped_faces(m)):
        out.append(located("flipped", "Exception", ob, m, f))
    inside = body_test(m)
    e = open_edges(m)
    seam = closable(m, e) if len(e) else e
    # openings inside the body (the root of an inserted part) cannot be seen: keep only those that merging closes
    hidden = np.array([m.vpart[m.ev[x, 0]] != 0 and inside(m.co[m.ev[x]].mean(0)) for x in e.tolist()], bool)
    if len(e := e[~hidden | np.isin(e, seam)]):
        out.append(located("open-edges", "Warning", ob, m, edges=e, closable=len(seam), torn=len(torn(me, m, seam))))
    if len(f := bent_ngons(m)):
        out.append(located("bent-ngons", "Warning", ob, m, f))

    skip = np.concatenate([zero, dup])
    own, buried = crossings(m, skip, inside)
    if len(own):
        out.append(located("self-cross", "Warning", ob, m, own))
    if lap := overlaps(m, skip):
        out.append(located("overlap", "Warning", ob, m, sorted({f for p in lap for f in p})))
    if buried:
        out.append(located("buried", "Warning", ob, m, np.where(np.isin(m.fpart, buried))[0]))

    return m, out + pixpal.issues(ob, m)


# ---------- objects ----------

def rig_of(ob):
    for m in ob.modifiers:
        if m.type == "ARMATURE" and m.object:
            return m.object
    p = ob.parent
    while p and p.type != "ARMATURE":
        p = p.parent
    return p


def helpers_of(objects):
    """Objects used by modifiers, and custom bone shapes."""
    found = set()
    for ob in objects:
        for m in ob.modifiers:
            for p in m.bl_rna.properties:
                if p.type == "POINTER" and isinstance(v := getattr(m, p.identifier), bpy.types.Object) and v.type != "ARMATURE":
                    found.add(v)
        if ob.type == "ARMATURE":
            found |= {b.custom_shape for b in ob.pose.bones if b.custom_shape}
    return found


def pick_model(stem, fbx_names):
    """(body, rig, children), or None without a mesh (rig and animation files)."""
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.users_scene]
    if not meshes:
        return None
    shapes = helpers_of([o for o in bpy.data.objects if o.type == "ARMATURE"])
    meshes = [o for o in meshes if o not in shapes]
    if not meshes:
        return None
    body = max(meshes, key=lambda o: (o.name == stem, o.library is None, o.name in fbx_names, len(o.data.polygons)))
    while body.name != stem and body.parent and body.parent.type == "MESH":
        body = body.parent
    helpers = helpers_of([body, *body.children_recursive])
    children = [o for o in body.children_recursive if o not in helpers and o.type not in {"CAMERA", "LIGHT"}]
    return body, rig_of(body), children


def object_issues(body, rig, children, fbx_names):
    """Objects delivered by mistake, and child objects to confirm."""
    delivered = {o for c in bpy.data.collections if c.asset_data and not c.library for o in c.all_objects}
    helpers = helpers_of([o for o in (body, rig, *children) if o])
    kids, missing, extra = [], [], []
    for ob in bpy.data.objects:
        if ob in (body, rig) or ob.library or not ob.users_scene:
            continue
        in_fbx = fbx_names is not None and ob.name in fbx_names
        if ob in children:
            (kids if in_fbx or fbx_names is None else missing).append(ob.name)
        elif in_fbx or (ob in delivered and ob not in helpers):
            extra.append(ob.name)
    out = []
    if extra:
        out.append(issue("misdelivered", "Warning", names=extra))
    if kids or missing:
        out.append(issue("children", "Warning", names=kids + missing, not_in_fbx=missing))
    return out


def unapplied(ob):
    s = ob.matrix_world.to_3x3()
    return max(abs(s[i][j] - (i == j)) for i in range(3) for j in range(3)) > 1e-4


# ---------- blend against fbx ----------

def snapshot(ob):
    """Data to compare, in world space."""
    if ob.type == "ARMATURE":
        return {"bones": sorted(b.name for b in ob.data.bones)}
    if ob.type != "MESH":
        return {}
    me, _ = exported_mesh(ob)
    m = Mesh(me)
    M = np.array(ob.matrix_world)
    s = {"co": m.co @ M[:3, :3].T + M[:3, 3], "tris": len(m.tri), "smooth": bool(m.smooth.any()),
         "materials": sorted({x.material.name for x in ob.material_slots if x.material}), "uv": None}
    if m.uv is not None:
        lo, hi = np.full((m.nv, 2), np.inf), np.full((m.nv, 2), -np.inf)
        np.minimum.at(lo, m.lv, m.uv)
        np.maximum.at(hi, m.lv, m.uv)
        s["uv"] = np.nan_to_num(np.concatenate([lo, hi], 1), posinf=0, neginf=0)
    return s


def differences(a, b):
    out = []
    if a.get("bones") != b.get("bones"):
        out.append("bones")
    if "co" not in a or "co" not in b:
        return out
    if len(a["co"]) != len(b["co"]):
        out.append(f"vertices {len(a['co'])} / {len(b['co'])}")
    if a["tris"] != b["tris"]:
        out.append(f"triangles {a['tris']} / {b['tris']}")
    size = [np.ptp(x["co"], axis=0) for x in (a, b)]
    tol = max(1e-4 * size[0].max(), 1e-6)
    if np.abs(size[0] - size[1]).max() > tol:
        out.append(f"size {size[0].round(3).tolist()} / {size[1].round(3).tolist()}")
    elif len(a["co"]) == len(b["co"]):
        if np.abs(a["co"] - b["co"]).max() > tol:
            out.append("shape or position")
        elif (a["uv"] is None) != (b["uv"] is None) or (a["uv"] is not None and np.abs(a["uv"] - b["uv"]).max() > 1e-4):
            out.append("UV")
    if a["materials"] != b["materials"]:
        out.append(f"materials {a['materials']} / {b['materials']}")
    if a["smooth"] != b["smooth"]:
        out.append("shading")
    return out


def load_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.fbx_import(filepath=path)
    return {o.name: (o.type, snapshot(o)) for o in bpy.data.objects}


# ---------- one model ----------

def facts_of(body, rig, children):
    u = bpy.context.scene.unit_settings

    def one(ob):
        d = {"name": ob.name, "type": ob.type, "parent": ob.parent and ob.parent.name, "library": ob.library and ob.library.filepath,
             "location": list(ob.matrix_world.translation), "rotation": list(ob.matrix_world.to_euler()), "scale": list(ob.matrix_world.to_scale()),
             "collections": [c.name for c in ob.users_collection]}
        if ob.type == "MESH":
            pts = np.array([ob.matrix_world @ Vector(c) for c in ob.bound_box])
            d |= {"min": pts.min(0).tolist(), "max": pts.max(0).tolist(), "vertices": len(ob.data.vertices), "faces": len(ob.data.polygons),
                  "smooth_faces": sum(p.use_smooth for p in ob.data.polygons), "materials": [s.material.name if s.material else None for s in ob.material_slots],
                  "modifiers": [m.type for m in ob.modifiers], "uv_layers": [x.name for x in ob.data.uv_layers]}
        if ob.type == "ARMATURE":
            d["bones"] = [b.name for b in ob.data.bones]
        return {k: [round(x, 5) if isinstance(x, float) else x for x in v] if isinstance(v, list) else v for k, v in d.items()}

    return {"unit": {"system": u.system, "scale": round(u.scale_length, 5), "length": u.length_unit},
            "body": body.name, "rig": rig and rig.name, "children": [c.name for c in children],
            "objects": [one(o) for o in bpy.data.objects if o.users_scene],
            "collections": [{"name": c.name, "asset": bool(c.asset_data), "objects": [o.name for o in c.objects]} for c in bpy.data.collections if not c.library],
            "actions": [a.name for a in bpy.data.actions]}


def check_model(stem, blend, fbx, can_export):
    """The result of one model, or None when there is no mesh."""
    out = {"name": stem, "blend": blend, "fbx": fbx, "issues": [], "facts": {}}
    issues = out["issues"]
    fbx_objects = load_fbx(fbx) if fbx else None
    if not blend:
        if not any(t == "MESH" for t, _ in fbx_objects.values()):
            return None
        issues.append(issue("no-blend", "Error"))
        return out

    bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False, use_scripts=False)
    out["textures"] = pixpal.texture_dir()
    picked = pick_model(stem, set(fbx_objects or ()))
    if not picked:
        return None
    body, rig, children = picked
    has_rig = bool(rig) or any(o.type == "ARMATURE" and o.users_scene for o in bpy.data.objects)
    bones = None if not has_rig else {b.name for b in rig.data.bones} if rig else set()
    out["facts"] = facts_of(body, rig, children)
    out["pixpal"] = pixpal.used_by([body, *children])
    out["lost_textures"] = [i.filepath for i in pixpal.lost_images()] if out["pixpal"] else []

    bad = [o.name for o in (body, rig, *children) if o and unapplied(o)]
    if bad:
        issues.append(issue("transform", "Error" if has_rig else "Exception", names=bad))
    if bpy.data.libraries:
        issues.append(issue("linked", "Exception", names=[os.path.basename(real_path(x.filepath)) for x in bpy.data.libraries]))
    issues += object_issues(body, rig, children, None if fbx_objects is None else set(fbx_objects))

    tris = parts = 0
    for ob in [body, *(c for c in children if c.type == "MESH")]:
        me, raw = exported_mesh(ob)
        m, found = mesh_issues(ob, me, bones)
        for i in found:
            i["raw"] = raw  # False: indices belong to the mesh after modifiers
        issues += found
        tris, parts = tris + len(m.tri), parts + m.nparts
    out["facts"] |= {"triangles": tris, "parts": parts}

    if fbx_objects is None:
        return out
    diff = []
    for ob in (body, rig, *children):
        if not ob:
            continue
        if ob.name in fbx_objects:
            diff += [f"{ob.name}: {d}" for d in differences(snapshot(ob), fbx_objects[ob.name][1])]
        elif ob not in children:
            diff.append(f"{ob.name}: not in the fbx")
    diff += [f"{n}: not in the blend" for n in fbx_objects if n not in bpy.data.objects]
    if diff:
        issues.append(issue("fbx-differs", "Exception" if can_export else "Error", differences=diff))
    return out


def level_of(issues):
    return max((i["level"] for i in issues), key=LEVELS.index, default="Pass")


def summary(r):
    print(f"\n{r['name']}  {r['level']}  triangles {r['facts'].get('triangles', '?')}  parts {r['facts'].get('parts', '?')}" + ("  PixPal" if r.get("pixpal") else ""))
    for i in sorted(r["issues"], key=lambda i: -LEVELS.index(i["level"])):
        s = f"  {i['level']:9} {i['id']}"
        if "count" in i:
            s += f"  {i['count']} {i['unit']}"
        s += "".join(f"  {k} {i[k]}" for k in ("closable", "torn", "zones", "vertices", "not_in_fbx", "right_inside") if i.get(k))
        s += "".join(f"  {', '.join(i[k])}" for k in ("names", "differences") if i.get(k))
        print(s)
        for p in i.get("parts", [])[:8]:
            v = p["view"]
            print(f"            @{p['part']} {p['where']} {p['count']}  part faces {p['part_faces']}  center {[round(x, 2) for x in v['center']]} extent {v['size']:.2f}")


def run_shots(report, names):
    """One Blender per model, at most SHOT_JOBS at a time."""
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots.py")
    jobs, queue = [], list(names)
    while queue or jobs:
        while queue and len(jobs) < SHOT_JOBS:
            n = queue.pop(0)
            jobs.append((n, subprocess.Popen([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", script, "--", report, n],
                                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)))
        n, p = jobs.pop(0)
        text = p.communicate()[0].decode("utf-8", "replace")
        if p.returncode:
            print(f"image failed {n}\n{text[-1500:]}")
        else:
            print("\n".join(l for l in text.splitlines() if l.startswith("image ")))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("dir")
    a.add_argument("--out", required=True)
    a.add_argument("--textures")
    a.add_argument("--fbx-export")
    a.add_argument("--no-shots", action="store_true")
    a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
    tex = a.textures and pixpal.find_textures(a.textures)
    if a.textures and not tex:
        sys.exit(f"no {pixpal.BASE_COLOR} in {a.textures}")
    run(a.dir, a.out, tex, bool(a.fbx_export), not a.no_shots)


def run(folder, out, textures, can_export, shots):
    """Check a directory, write OUT/report.json, print the summary; returns the results."""
    t0 = time.perf_counter()
    files = {}
    for f in sorted(os.listdir(folder)):
        stem, ext = os.path.splitext(f)
        if ext.lower() in (".blend", ".fbx"):
            files.setdefault(stem, {})[ext.lower()] = os.path.join(os.path.abspath(folder), f)
    models, skipped = [], []
    for stem, f in files.items():
        r = check_model(stem, f.get(".blend"), f.get(".fbx"), can_export)
        if r:
            models.append(r)
        else:
            skipped.append(stem)
    tex = textures or next((r["textures"] for r in models if r.get("textures")), None)
    for r in models:
        if lost := r.pop("lost_textures", None):
            r["issues"].append(pixpal.path_issue(lost, r["blend"], tex))
        r["level"] = level_of(r["issues"])
    models.sort(key=lambda r: -LEVELS.index(r["level"]))
    os.makedirs(out, exist_ok=True)
    path = os.path.join(os.path.abspath(out), "report.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"dir": os.path.abspath(folder), "textures": tex and os.path.abspath(tex), "models": models, "skipped": skipped}, f, ensure_ascii=False)
    for r in models:
        summary(r)
    if alone := [r["name"] for r in models if not r["fbx"]]:
        print(f"\nblend only, no fbx to compare: {', '.join(alone)}")
    if skipped:
        print(f"\nno mesh, skipped: {', '.join(skipped)}")
    if not tex and any(r.get("pixpal") for r in models):
        print("\nPixPal textures not found, colours in the images are wrong; pass --textures")
    print(f"\nchecked in {time.perf_counter() - t0:.1f}s  {path}")
    if shots:
        run_shots(path, [r["name"] for r in models if r["blend"]])
        print(f"total {time.perf_counter() - t0:.1f}s")
    return models


if __name__ == "__main__":
    main()
