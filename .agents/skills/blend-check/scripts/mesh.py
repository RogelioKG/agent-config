"""Mesh data in numpy and the format of an issue, shared by the other scripts."""
import os

import bpy
import numpy as np

FIXED = "fixed"  # name of the directory for fixed files, next to the originals


def read(coll, attr, n, dtype, width=1):
    a = np.empty(n * width, dtype)
    coll.foreach_get(attr, a)
    return a.reshape(-1, width) if width > 1 else a


def components(n, a, b):
    """Join a[i] with b[i]; return each node's group, named after its smallest node."""
    lab = np.arange(n)
    while len(a):
        m = np.minimum(lab[a], lab[b])
        new = lab.copy()
        np.minimum.at(new, a, m)
        np.minimum.at(new, b, m)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    return lab


class Mesh:
    """Mesh data in numpy arrays. A part is one connected piece; part 0 has the most faces (the body)."""

    def __init__(self, me):
        nv, ne, self.nf, nl = len(me.vertices), len(me.edges), len(me.polygons), len(me.loops)
        self.nv = nv
        self.co = read(me.vertices, "co", nv, np.float32, 3)
        self.ev = read(me.edges, "vertices", ne, np.int32, 2)
        self.ls = read(me.polygons, "loop_start", self.nf, np.int32)
        self.lt = read(me.polygons, "loop_total", self.nf, np.int32)
        self.area = read(me.polygons, "area", self.nf, np.float32)
        self.center = read(me.polygons, "center", self.nf, np.float32, 3)
        self.normal = read(me.polygons, "normal", self.nf, np.float32, 3)
        self.mat = read(me.polygons, "material_index", self.nf, np.int32)
        self.smooth = read(me.polygons, "use_smooth", self.nf, bool)
        self.lv = read(me.loops, "vertex_index", nl, np.int32)
        self.le = read(me.loops, "edge_index", nl, np.int32)
        self.uv = read(me.uv_layers.active.data, "uv", nl, np.float32, 2) if me.uv_layers.active and nl else None
        self.lf = np.repeat(np.arange(self.nf), self.lt)  # loop -> face
        self.nextl = np.arange(nl) + 1  # next loop in the same face
        if self.nf:
            self.nextl[self.ls + self.lt - 1] = self.ls
        self.size = float(np.ptp(self.co, axis=0).max()) if nv else 0.0

        self.edge_faces = np.bincount(self.le, minlength=ne)
        order = np.argsort(self.le, kind="stable")
        start = np.concatenate([[0], np.cumsum(self.edge_faces)[:-1]]).astype(int)
        two = np.where(self.edge_faces == 2)[0]
        self.pair = np.stack([order[start[two]], order[start[two] + 1]], 1) if len(two) else np.empty((0, 2), int)

        lab = components(nv, self.ev[:, 0], self.ev[:, 1])
        face_lab = lab[self.lv[self.ls]] if self.nf else np.empty(0, int)
        ids, n = np.unique(face_lab, return_counts=True)
        rank = {int(i): k for k, i in enumerate(ids[np.argsort(-n, kind="stable")])}
        self.vpart = np.array([rank.get(int(x), -1) for x in lab], int)
        self.fpart = np.array([rank[int(x)] for x in face_lab], int)
        self.nparts = len(rank)

        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        self.tri = read(me.loop_triangles, "vertices", nt, np.int32, 3)
        self.tri_face = read(me.loop_triangles, "polygon_index", nt, np.int32)
        self.tri_normal = read(me.loop_triangles, "normal", nt, np.float32, 3)
        self.tri_area = read(me.loop_triangles, "area", nt, np.float32)

    def faces_of_edges(self, edges):
        return self.lf[np.isin(self.le, edges)]


def exported_mesh(ob):
    """The mesh an export would write: all modifiers but the armature. Returns (mesh, is it the original mesh)."""
    if not any(m.type != "ARMATURE" and m.show_viewport for m in ob.modifiers):
        return ob.data, True
    hidden = [m for m in ob.modifiers if m.type == "ARMATURE" and m.show_viewport]
    for m in hidden:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    for m in hidden:
        m.show_viewport = True
    return me, False


def where(m, p, lo, hi):
    """Rough position of a part. Front is -Y; left and right are the model's own."""
    c = (m.co[m.vpart == p].mean(0) - lo) / np.maximum(hi - lo, 1e-9)
    words = ["left" if c[0] > 0.6 else "right" if c[0] < 0.4 else "middle",
             "front" if c[1] < 1 / 3 else "back" if c[1] > 2 / 3 else "", "top" if c[2] > 2 / 3 else "bottom" if c[2] < 1 / 3 else ""]
    return "-".join(w for w in words if w)


def broad_side(co, m):
    """Direction, away from the middle of the model, from which points show their largest outline."""
    n = np.linalg.eigh(np.cov((co - co.mean(0)).T))[1][:, 0]
    out = n.dot((co.min(0) + co.max(0)) / 2 - (m.co.min(0) + m.co.max(0)) / 2)
    return -n if out < -1e-3 * m.size or (abs(out) <= 1e-3 * m.size and n.sum() < 0) else n


def view(co, normals, m):
    """Where a camera should look: centre, outward direction, extent (object space)."""
    c = (co.min(0) + co.max(0)) / 2
    n = normals.sum(0) if len(normals) else np.zeros(3)
    if np.linalg.norm(n) < 0.3 * np.abs(normals).sum(0).max(initial=0) or not n.any():
        n = broad_side(co, m)  # both sides of a thin sheet cancel out
    n = n / np.linalg.norm(n)
    return {"center": np.round(c, 5).tolist(), "normal": np.round(n, 4).tolist(), "size": round(float(np.ptp(co, axis=0).max()), 5)}


def issue(id, level, ob=None, **more):
    return {"id": id, "level": level, "object": ob and ob.name, **more}


def located(id, level, ob, m, faces=(), edges=(), **more):
    """An issue with a position: face or edge indices grouped by part."""
    kind, items = ("edges", np.asarray(edges, int)) if len(edges) else ("faces", np.asarray(faces, int))
    part = m.vpart[m.ev[items, 0]] if kind == "edges" else m.fpart[items]
    lo, hi = m.co.min(0), m.co.max(0)
    parts = []
    for p in np.unique(part):
        mine = items[part == p]
        if kind == "edges":
            pts, nrm = m.co[m.ev[mine].ravel()], m.normal[m.faces_of_edges(mine)]
        else:
            pts, nrm = m.co[m.lv[np.isin(m.lf, mine)]], m.normal[mine] * m.area[mine, None]
        parts.append({"part": int(p), "where": where(m, p, lo, hi), "count": len(mine), "part_faces": int((m.fpart == p).sum()),
                      "view": view(pts, nrm, m), kind: mine.tolist()})
    parts.sort(key=lambda x: -x["count"])
    return issue(id, level, ob, count=len(items), unit=kind, parts=parts, **more)


def home_dir(blend):
    """Where relative paths of a blend file start: files in `fixed` go back to the directory above."""
    d = os.path.dirname(os.path.abspath(blend))
    return os.path.dirname(d) if os.path.basename(d) == FIXED else d


def real_path(p):
    """A path stored in a blend file -> a path on this machine. Separators depend on the system that saved it."""
    p = p.replace("\\", "/")
    full = os.path.normpath(bpy.path.abspath(p))
    if bpy.data.filepath and not os.path.exists(full):
        home = os.path.normpath(bpy.path.abspath(p, start=home_dir(bpy.data.filepath)))
        return home if os.path.exists(home) else full
    return full
