"""Rules for models coloured with ImphenziaPixPal. Only faces with a PixPal material are looked at."""
import os
import posixpath
from pathlib import Path

import bpy
import numpy as np

from mesh import components, home_dir, issue, located, real_path

BASE_COLOR = "ImphenziaPixPal_BaseColor.png"  # the palette
GRID = 128  # cells per side of the PixPal palette
SCROLL_X = 105  # columns from here to the right scroll
GLOW = (51, 73, 99, 120)  # x0, y0, x1, y1 in cells, inclusive, origin at bottom left
GRADIENTS = {"TREE": (1, 32, 15, 65), "WOOD": (17, 32, 31, 65), "ROCK": (33, 32, 47, 65),
             "BUSH": (49, 32, 63, 65), "ICE": (65, 32, 73, 65)}
RECOLOUR = ("uv-stretched", "uv-gradient", "uv-outside")
ORIGINAL = "original_path"  # custom property on an image: the path to put back before the file is returned


def is_pixpal(mat):
    if not mat:
        return False
    if "pixpal" in mat.name.lower():
        return True
    return bool(mat.node_tree) and any(n.type == "TEX_IMAGE" and n.image and "pixpal" in n.image.name.lower() for n in mat.node_tree.nodes)


def faces_of(ob, m):
    slots = np.array([is_pixpal(s.material) for s in ob.material_slots] or [False])
    return slots[np.clip(m.mat, 0, len(slots) - 1)]


def in_box(cells, box):
    x0, y0, x1, y1 = box
    return (cells[:, 0] >= x0) & (cells[:, 0] <= x1) & (cells[:, 1] >= y0) & (cells[:, 1] <= y1)


def uv_state(ob, m):
    """Per face booleans: (stretched, stretched inside one gradient, outside the palette, in the scrolling area, in the glow area)."""
    none = np.zeros(m.nf, bool)
    if m.uv is None or not m.nf:
        return none, none, none, none, none
    pix = faces_of(ob, m)
    lo, hi = np.minimum.reduceat(m.uv, m.ls), np.maximum.reduceat(m.uv, m.ls)
    outside = pix & ((lo < -1e-5).any(1) | (hi > 1 + 1e-5).any(1))
    cell = np.clip(np.floor(m.uv * GRID).astype(int), 0, GRID - 1)
    clo, chi = np.minimum.reduceat(cell, m.ls), np.maximum.reduceat(cell, m.ls)
    wide = pix & ~outside & ((hi - lo).max(1) * GRID > 0.01)  # faces not collapsed to a point

    # faces belong to one island when both ends of the shared edge have equal UVs
    a, b = m.pair[:, 0], m.pair[:, 1]
    fa, fb = m.lf[a], m.lf[b]
    joined = wide[fa] & wide[fb]
    a, b, fa, fb = a[joined], b[joined], fa[joined], fb[joined]
    swap = m.lv[a] != m.lv[b]
    b0, b1 = np.where(swap, m.nextl[b], b), np.where(swap, b, m.nextl[b])
    same = (np.abs(m.uv[a] - m.uv[b0]) < 1e-5).all(1) & (np.abs(m.uv[m.nextl[a]] - m.uv[b1]) < 1e-5).all(1)
    island = components(m.nf, fa[same], fb[same])

    ilo, ihi = np.full((m.nf, 2), GRID), np.full((m.nf, 2), -1)
    np.minimum.at(ilo, island, clo)
    np.maximum.at(ihi, island, chi)
    ilo, ihi = ilo[island], ihi[island]
    spread = wide & (ilo != ihi).any(1)
    gradient = none.copy()
    for box in GRADIENTS.values():
        gradient |= spread & in_box(ilo, box) & in_box(ihi, box)
    scroll = np.maximum.reduceat((cell[:, 0] >= SCROLL_X).astype(int), m.ls) > 0
    glow = np.maximum.reduceat(in_box(cell, GLOW).astype(int), m.ls) > 0
    return spread & ~gradient, gradient, outside, scroll, glow


def good_colours(ob, m, bad):
    """Bad face -> palette cell, spread inwards from the good faces of the same part. Unreachable faces are left out."""
    pix = faces_of(ob, m)
    cell = np.clip(np.floor(m.uv[m.ls] * GRID).astype(int), 0, GRID - 1)
    ok = pix & ~bad
    fa, fb = m.lf[m.pair[:, 0]], m.lf[m.pair[:, 1]]
    length = np.linalg.norm(m.co[m.lv[m.pair[:, 0]]] - m.co[m.lv[m.nextl[m.pair[:, 0]]]], axis=1)
    near = {}
    for x, y, l in zip(fa.tolist(), fb.tolist(), length.tolist()):
        near.setdefault(x, []).append((y, l))
        near.setdefault(y, []).append((x, l))
    colour = {}
    left = set(np.where(bad)[0].tolist())
    while left:
        ring = {}
        for f in left:
            votes = {}
            for g, l in near.get(f, ()):
                c = colour.get(g) or (tuple(cell[g].tolist()) if ok[g] else None)
                if c:
                    votes[c] = votes.get(c, 0) + l
            if votes:
                ring[f] = max(votes, key=lambda c: (votes[c], c))
        if not ring:
            break
        colour.update(ring)
        left -= set(ring)
    return colour


def texture_dir():
    for i in bpy.data.images:
        if i.filepath and "pixpal" in i.name.lower() and os.path.exists(p := real_path(i.filepath)):
            return os.path.dirname(os.path.realpath(p))
    return None


def find_textures(folder):
    """The directory with the PixPal textures in folder or anywhere below it, e.g. a whole project."""
    for root, dirs, files in os.walk(folder):
        if BASE_COLOR in files:
            return root
        dirs[:] = sorted(d for d in dirs if d[0] != ".")
    return None


def lost_images():
    return [i for i in bpy.data.images if "pixpal" in i.name.lower() and i.filepath and not i.packed_file and not i.library
            and not os.path.exists(real_path(i.filepath))]


def project_of(stored, textures):
    """The directory in which a stored relative path leads to textures, judged by the part after the `..`; None when it cannot be told."""
    if not stored.startswith("//"):
        return None
    tail = [x for x in posixpath.dirname(posixpath.normpath(stored[2:].replace("\\", "/"))).split("/") if x not in ("", ".", "..")]
    have = Path(textures).resolve().parts
    if not tail or [os.path.normcase(x) for x in have[-len(tail):]] != [os.path.normcase(x) for x in tail]:
        return None
    return Path(*have[:-len(tail)])


def path_issue(lost, blend, textures):
    """lost: stored paths that lead nowhere. right_inside: the project a blend was taken out of; its path is right once it is back."""
    if not textures or not all(os.path.exists(os.path.join(textures, os.path.basename(p.replace("\\", "/")))) for p in lost):
        return issue("texture-path", "Error", names=lost)
    homes = {project_of(p, textures) for p in lost}
    home = homes.pop() if len(homes) == 1 else None
    if home and not Path(home_dir(blend)).resolve().is_relative_to(home):
        return issue("texture-path", "Exception", names=lost, right_inside=str(home))
    return issue("texture-path", "Exception", names=lost)


def repair_paths(blend, textures, borrowed):
    """borrowed (the stored path is right inside its project): an absolute path for now, restore_paths undoes it.
    Otherwise a path relative to the place of the original blend; absolute when the textures are on another drive.
    """
    done = []
    for i in lost_images() if textures else ():
        p = os.path.join(textures, os.path.basename(i.filepath.replace("\\", "/")))
        if os.path.exists(p):
            if borrowed:
                i[ORIGINAL], i.filepath = i.filepath, os.path.abspath(p)
            else:
                try:
                    i.filepath = "//" + os.path.relpath(p, home_dir(blend)).replace("\\", "/")
                except ValueError:
                    i.filepath = p
            done.append(i.filepath)
    return done


def restore_paths():
    done = []
    for i in bpy.data.images:
        if ORIGINAL in i:
            i.filepath = i[ORIGINAL]
            del i[ORIGINAL]
            done.append(i.filepath)
    return done


def used_by(objects):
    return any(is_pixpal(s.material) for o in objects for s in o.material_slots)


def issues(ob, m):
    if m.uv is None:
        return [issue("no-uv", "Error", ob)] if faces_of(ob, m).any() else []
    out = []
    spread, gradient, outside, scroll, glow = uv_state(ob, m)
    bad = spread | outside
    done = good_colours(ob, m, bad) if bad.any() else {}
    lost = {int(m.fpart[f]) for f in np.where(bad)[0] if int(f) not in done}
    for id, faces in (("uv-stretched", spread), ("uv-outside", outside)):
        for level, pick in (("Error", True), ("Exception", False)):
            s = np.where(faces & (np.isin(m.fpart, list(lost)) == pick))[0]
            if len(s):
                zones = {k: int(v[s].sum()) for k, v in (("scroll", scroll), ("glow", glow & ~scroll)) if v[s].any() and id == "uv-stretched"}
                out.append(located(id, level, ob, m, s, zones=zones))
    if gradient.any():
        out.append(located("uv-gradient", "Warning", ob, m, np.where(gradient)[0]))
    return out


def recolour(ob, m, wanted, pick):
    """Collapse bad UVs to the cell of the nearest good face. pick(faces, id) limits the faces to the wanted parts."""
    spread, gradient, outside, _, _ = uv_state(ob, m)
    bad = np.zeros(m.nf, bool)
    for id, mask in zip(RECOLOUR, (spread, gradient, outside)):
        if id in wanted:
            bad[pick(np.where(mask)[0], id)] = True
    colour, n = good_colours(ob, m, bad | spread | outside), 0
    for f in np.where(bad)[0].tolist():
        if f in colour:
            m.uv[m.ls[f]:m.ls[f] + m.lt[f]] = (np.array(colour[f]) + 0.5) / GRID
            n += 1
    ob.data.uv_layers.active.data.foreach_set("uv", m.uv.ravel())
    return [(id, f"recoloured {n} of {int(bad.sum())} faces") for id in RECOLOUR if id in wanted]


def relink(textures):
    """Point missing textures to the given directory."""
    for i in bpy.data.images:
        if "pixpal" in i.name.lower() and i.filepath:
            p = real_path(i.filepath)
            if textures and not os.path.exists(p):
                p = os.path.join(textures, os.path.basename(p))
            i.filepath = p
            i.reload()
