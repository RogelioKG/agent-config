#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""目錄樹產生器：JSON spec (內含文字樹) → 每一步 × 亮暗各一個獨立 SVG。

用法：
    uv run scripts/dir_tree.py spec.json OUTDIR

輸出 OUTDIR/<name>.step<N>.<light|dark>.svg (只有一步時省略 .step<N>)，寫完逐一以 check.py 檢查並印出問題。
畫法照 design-principles/references/forms/catalog.md「目錄樹」；色票、字號、圓角、線寬讀 tokens.json (tokens.py)。

文字樹 (spec 的 tree：字串陣列，或一個多行字串；也可用 tree_file 指向文字檔，相對於 spec 所在目錄)：
    reel-friends/ [gen]
      Assets/                 # 附註
        Player.fbx [lock]
        … 12 個場景
- 一行一個項目，用空白縮排 (一階的寬度取最小的縮排)，一次只能往下一階。
- 名稱結尾 `/` 是目錄，其餘是檔案；只有目錄能有子項。以 `…` 或 `...` 開頭的是摺疊列 (灰字、不畫方塊)。
- `[key]`：tags 定義的類別或狀態，可寫好幾個。
- `# 附註`：`#` 前要有空白；附註排成名稱右側的一欄。

spec 頂層：
- name、topic (同主題登記用)、title、subtitle?
- tags：[{key, label, kind?, hue?, icon?, desc?}]；label 進圖例，desc (可省略) 進 <desc> 登記
    - kind "category" (預設)：hue 取 tokens 的色調或 "neutral"；標在目錄上時整棵子樹沿用，遇到另一個類別才換。
      沒有類別的項目用中性
    - kind "mark"：名稱後的小圖示，hue 取 tokens 的色調；icon "lock" | "dot" (預設 dot)
    - kind "excluded"：不填色的虛線外框 (例：不進版控)，框線用所屬類別的色調 (中性時 muted)，整棵子樹沿用
- legend?：{category?: 類別那列的列名, shape?: 形狀那列的列名, dir?: "目錄", file?: "檔案"}
- tree / tree_file
- steps?：[{subtitle?, focus?: [ref...], add?: [ref...]}]，一個元素一步
    - focus：這一步只亮這些項目 (連同子樹與上層)，其餘淡化到 dim-opacity
    - add：這些項目 (連同子樹) 從這一步才出現，外加 emerald 外圈；之前的步不畫，版面重排
    - ref：完整路徑 (`reel-friends/Assets/`) 或路徑結尾 (`Assets/`、`Art/Fish/`)，要唯一
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

import tokens
from chart import (
    GROUP,
    LEGEND_GAP,
    LINE_GAP,
    MARGIN,
    NEW_DESC,
    NEW_LABEL,
    SWATCH,
    Canvas,
    fmt,
    foot,
    head,
    head_width,
    legend_item_w,
    lines_span,
    run,
)
from textwidth import width
from tokens import DASH, DIM, RING, F, R, S

# 版面 (px)；間距照 design-principles/references/style.md「間距」
ROW = 28  # 列距
BOX_H = 22
INDENT = 28  # 一階縮排
TRUNK_DX = 12  # 直幹離父項左緣
PAD = 10  # 方塊內左右留白
FOLD = 6  # 檔案的折角
MARK_GAP = 8  # 方塊 → 名稱後的圖示
NOTE_GAP = 32  # 最寬的項目 → 附註欄 (組間距)
LEADER_MIN = 40  # 項目右緣到附註欄超過這個距離才畫引線
FOLD_GAP = 6  # 橫枝末端 → 摺疊列的字
HEAD_GAP = 12  # 圖例的列名 → 第一個項目
MARK_W = 11  # 名稱後的圖示寬
# 圖例的形狀樣本：高同 chart.SWATCH，寬依實物的比例
DIR_SAMPLE = 16
FILE_SAMPLE, FILE_SAMPLE_FOLD = 12, 3.5

NAME = F["text"]  # 名稱：text 字號、mono
NOTE = F["text"]  # 附註：說明，text 字號、muted


# ---------- 解析 ----------
LINE = re.compile(r"^(?P<ind>[ \t]*)(?P<rest>\S.*?)\s*$")
TAG = re.compile(r"\s*\[([\w-]+)\]")


def tree_lines(spec, base):
    if "tree_file" in spec:
        return (base / spec["tree_file"]).read_text(encoding="utf-8").splitlines()
    t = spec["tree"]
    return t.splitlines() if isinstance(t, str) else list(t)


def parse_tree(lines, tags):
    """回傳 node 清單 (依出現順序)：{name, depth, kind, tags, note, parent, children, path}。"""
    rows = []
    for ln, raw in enumerate(lines, 1):
        m = LINE.match(raw.replace("\t", "    "))
        if not m:
            continue
        rest = m["rest"]
        parts = re.split(r"\s#(?:\s|$)", " " + rest, maxsplit=1)
        head = parts[0].strip()
        note = parts[1].strip() if len(parts) > 1 else None
        found = TAG.findall(head)
        name = TAG.sub("", head).strip()
        for k in found:
            if k not in tags:
                sys.exit(f"第 {ln} 行：tags 沒有定義 [{k}]")
        rows.append((ln, len(m["ind"]), name, found, note or None))
    if not rows:
        sys.exit("tree 是空的")
    indents = sorted({r[1] for r in rows if r[1] > 0})
    unit = indents[0] if indents else 1
    nodes = []
    stack = []  # 每一階目前的 node
    for ln, ind, name, found, note in rows:
        if ind % unit:
            sys.exit(f"第 {ln} 行：縮排 {ind} 不是 {unit} 的倍數")
        depth = ind // unit
        if depth > len(stack):
            sys.exit(f"第 {ln} 行：一次縮排超過一階")
        if depth == 0 and nodes:
            sys.exit(f"第 {ln} 行：只能有一個根")
        stack = stack[:depth]
        parent = stack[-1] if stack else None
        if parent is not None and nodes[parent]["kind"] != "dir":
            sys.exit(f"第 {ln} 行：{nodes[parent]['name']} 不是目錄 (結尾沒有 /)，不能有子項")
        kind = "fold" if name.startswith(("…", "...")) else "dir" if name.endswith("/") else "file"
        i = len(nodes)
        path = (nodes[parent]["path"] if parent is not None else "") + name
        nodes.append(
            {"i": i, "name": name, "depth": depth, "kind": kind, "tags": found, "note": note,
             "parent": parent, "children": [], "path": path}
        )
        if parent is not None:
            nodes[parent]["children"].append(i)
        stack.append(i)
    return nodes


def resolve(nodes, ref):
    exact = [n["i"] for n in nodes if n["path"] == ref]
    if exact:
        return exact[0]
    hits = [n["i"] for n in nodes if n["path"].endswith("/" + ref.lstrip("/"))]
    if len(hits) != 1:
        sys.exit(f"ref「{ref}」{'找不到' if not hits else '不唯一：' + '、'.join(nodes[h]['path'] for h in hits)}")
    return hits[0]


def subtree(nodes, i):
    out = [i]
    for c in nodes[i]["children"]:
        out += subtree(nodes, c)
    return out


def ancestors(nodes, i):
    out = []
    while nodes[i]["parent"] is not None:
        i = nodes[i]["parent"]
        out.append(i)
    return out


# ---------- 圖 ----------
class Tree:
    def __init__(self, spec, base):
        self.spec = spec
        self.tags = {t["key"]: t for t in spec.get("tags", [])}
        for t in self.tags.values():
            kind = t.setdefault("kind", "category")
            if kind not in ("category", "mark", "excluded"):
                sys.exit(f"tag {t['key']} 的 kind {kind} 不認得")
            hue = t.get("hue")
            if kind == "category" and hue not in tokens.HUES + ["neutral"]:
                sys.exit(f"tag {t['key']} 的 hue {hue} 不在 tokens 的色調內 (或 neutral)")
            if kind == "mark" and hue not in tokens.HUES:
                sys.exit(f"tag {t['key']} 的 hue {hue} 不在 tokens 的色調內")
        self.nodes = parse_tree(tree_lines(spec, base), self.tags)
        self.steps = spec.get("steps") or [{}]
        if len(self.steps) > 1 and any(t.get("hue") == "emerald" for t in self.tags.values()):
            sys.exit("有多步時 emerald 留給「這一步新增」，類別與狀態改用其他色調")
        # 類別、狀態沿子樹往下
        for n in self.nodes:
            p = self.nodes[n["parent"]] if n["parent"] is not None else None
            own = [k for k in n["tags"] if self.tags[k]["kind"] == "category"]
            n["cat"] = own[-1] if own else (p["cat"] if p else None)
            n["excluded"] = any(self.tags[k]["kind"] == "excluded" for k in n["tags"]) or bool(p and p["excluded"])
            n["marks"] = [k for k in n["tags"] if self.tags[k]["kind"] == "mark"]
        # 每個 node 從第幾步出現
        self.appear = {n["i"]: 1 for n in self.nodes}
        for s, st in enumerate(self.steps, 1):
            for ref in st.get("add", []):
                for j in subtree(self.nodes, resolve(self.nodes, ref)):
                    self.appear[j] = max(self.appear[j], s)
        for n in self.nodes:  # 子項不早於父項
            if n["parent"] is not None:
                self.appear[n["i"]] = max(self.appear[n["i"]], self.appear[n["parent"]])
        self.measure()

    # --- 量測 ---
    def box_w(self, n):
        if n["kind"] == "fold":  # 摺疊列是說明，用 sans
            return FOLD_GAP + width(n["name"], NAME["size"])
        tw = width(n["name"], NAME["size"], mono=True)
        extra = FOLD - 2 if n["kind"] == "file" else 0
        return tw + 2 * PAD + extra

    def mark_w(self, n):
        return sum(MARK_GAP + MARK_W for _ in n["marks"])

    def measure(self):
        for n in self.nodes:
            n["x"] = MARGIN + n["depth"] * INDENT
            n["w"] = self.box_w(n)
            n["right"] = n["x"] + n["w"] + self.mark_w(n)
        self.content_right = max(n["right"] for n in self.nodes)
        self.note_x = self.content_right + NOTE_GAP
        notes = [width(n["note"], NOTE["size"]) for n in self.nodes if n["note"]]
        right = self.note_x + max(notes) if notes else self.content_right
        legend_w = max(self.legend_widths() or [0])
        self.subs = [st.get("subtitle", self.spec.get("subtitle")) for st in self.steps]
        self.W = math.ceil(max(right, MARGIN + legend_w, MARGIN + head_width(self.spec, self.subs)) + MARGIN)
        # 標題 → 圖例 (標題下、樹的上方，design-principles/references/forms/catalog.md「目錄樹」) → 樹
        self.ty, self.sub_pos, top = head(self.spec, self.W, MARGIN, self.subs)
        n = len(self.legend_rows())
        ly, bottom = lines_span(top, n, "text")
        self.legend_y = [ly + k * (F["text"]["size"] + LINE_GAP) for k in range(n)]
        self.top = bottom + GROUP

    # --- 圖例 ---
    def legend_rows(self, step=None):
        """圖例的列；給 step 時只列這一步看得到的類別、狀態 (列數不變，版面不跳)。"""
        lg = self.spec.get("legend", {})
        nodes = [n for n in self.nodes if step is None or self.appear[n["i"]] <= step]
        used = {k for n in nodes for k in n["tags"]} | {n["cat"] for n in nodes if n["cat"]}
        cats = [
            ("box", ("bg-deep", "line-strong", "hairline"), t["label"]) if t["hue"] == "neutral" else ("solid", t["hue"], t["label"])
            for t in self.tags.values()
            if t["kind"] == "category" and t["key"] in used
        ]
        shape = [("dir", None, lg.get("dir", "目錄")), ("file", None, lg.get("file", "檔案"))]
        shape += [("mark", t, t["label"]) for t in self.tags.values() if t["kind"] == "mark" and t["key"] in used]
        shape += [("dashed", "muted", t["label"]) for t in self.tags.values() if t["kind"] == "excluded" and t["key"] in used]
        if len(self.steps) > 1 and (step is None or step > 1 and step in self.appear.values()):
            shape.append(("ring", "emerald", NEW_LABEL))
        rows = []
        if cats or any(t["kind"] == "category" for t in self.tags.values()):
            rows.append((lg.get("category"), cats))
        rows.append((lg.get("shape"), shape))
        return rows

    def head_w(self, rows):
        heads = [h for h, _ in rows if h]
        return max(width(h, F["text"]["size"]) for h in heads) + HEAD_GAP if heads else 0

    def legend_widths(self):
        rows = self.legend_rows()
        hw = self.head_w(rows)
        out = []
        for _h, items in rows:
            w = hw + sum(legend_item_w(it, SAMPLES) for it in items)
            out.append(w + LEGEND_GAP * (len(items) - 1))
        return out

    # --- 每一步的版面 ---
    def layout(self, step):
        vis = [n for n in self.nodes if self.appear[n["i"]] <= step]
        st = self.steps[step - 1]
        top = self.top
        cy = {}
        for k, n in enumerate(vis):
            cy[n["i"]] = top + BOX_H / 2 + k * ROW
        H = foot(top + (len(vis) - 1) * ROW + BOX_H, 0, [])[2]
        lit = None
        if st.get("focus"):
            lit = set()
            for ref in st["focus"]:
                i = resolve(self.nodes, ref)
                lit |= set(subtree(self.nodes, i)) | set(ancestors(self.nodes, i))
        return {"vis": [n["i"] for n in vis], "cy": cy, "H": H, "sub": self.subs[step - 1], "lit": lit}


# ---------- 圖示 (樹上與圖例共用) ----------
def file_path(x, y, w, h, fold=FOLD):
    i = S["box"] / 2
    x1, y1, x2, y2 = x + i, y + i, x + w - i, y + h - i
    body = f"M{fmt(x1)} {fmt(y1)}H{fmt(x2 - fold)}L{fmt(x2)} {fmt(y1 + fold)}V{fmt(y2)}H{fmt(x1)}Z"
    corner = f"M{fmt(x2 - fold)} {fmt(y1)}V{fmt(y1 + fold)}H{fmt(x2)}"
    return body, corner


def file_shape(cv, x, y, w, h, fill, stroke, dash=None, fold=FOLD, ind=2):
    """折角的檔案外框。"""
    body, corner = file_path(x, y, w, h, fold)
    d = f' stroke-dasharray="{dash}"' if dash else ""
    f = cv.c[fill] if fill else "none"
    cv.a(f'<path d="{body}" fill="{f}" stroke="{cv.c[stroke]}" stroke-width="{S["box"]}" stroke-linejoin="round"{d}/>', ind)
    cv.a(f'<path d="{corner}" fill="none" stroke="{cv.c[stroke]}" stroke-width="{S["box"]}" stroke-linejoin="round"/>', ind)


def lock(cv, x, cy, hue, ind):
    """鎖頭：寬 MARK_W、高約 13，x 是左緣、cy 是中線。"""
    by = cy - 2
    cv.a(
        f'<path d="M{fmt(x + 2.5)} {fmt(by)}V{fmt(by - 2.5)}A3 3 0 0 1 {fmt(x + 8.5)} {fmt(by - 2.5)}V{fmt(by)}" fill="none" stroke="{cv.c[hue]}" stroke-width="{S["emphasis"]}"/>',
        ind,
    )
    cv.a(f'<rect x="{fmt(x)}" y="{fmt(by)}" width="{MARK_W}" height="8" rx="{R["segment"]}" fill="{cv.c[hue]}"/>', ind)


def mark(cv, t, x, cy, ind=1):
    """名稱後的小圖示 (tag 的 icon)：寬 MARK_W，x 是左緣、cy 是中線。"""
    if t.get("icon") == "lock":
        lock(cv, x, cy, t["hue"], ind)
    else:
        cv.a(f'<circle cx="{fmt(x + MARK_W / 2)}" cy="{fmt(cy)}" r="4" fill="{cv.c[t["hue"]]}"/>', ind)


class Renderer:
    def __init__(self, tree, L, step, mode):
        self.T, self.L, self.step, self.mode = tree, L, step, mode
        self.cv = Canvas(mode, tree.W, L["H"])
        self.c = self.cv.c

    def dimmed(self, i):
        lit = self.L["lit"]
        return lit is not None and i not in lit

    def new(self, i):
        return self.step > 1 and self.T.appear[i] == self.step

    # 名稱的樣式：(方塊填色, 外框, 字色, 字重)
    def style(self, n):
        cat = self.T.tags[n["cat"]]["hue"] if n["cat"] else "neutral"
        if n["excluded"]:  # 不填色的虛線外框，框線沿用類別的色調
            return None, "muted" if cat == "neutral" else cat, "ink", 600 if n["kind"] == "dir" else 400
        if n["kind"] == "dir":
            return ("bg-deep", None, "ink", 600) if cat == "neutral" else (cat, None, "on-tone", 600)
        return ("bg", "line-strong", "ink", 400) if cat == "neutral" else (f"{cat}-soft", cat, "ink", 400)

    # --- 各部分 ---
    def lines(self):
        T, L, c = self.T, self.L, self.c
        vis = set(L["vis"])
        self.cv.a("")
        self.cv.a("<!-- 連線：直幹 + 橫枝 -->", 1)
        self.cv.a(f'<g stroke="{c["line-strong"]}" stroke-width="{S["line"]}" fill="none">', 1)
        for p in T.nodes:
            kids = [k for k in p["children"] if k in vis]
            if p["i"] not in vis or not kids:
                continue
            vx = p["x"] + TRUNK_DX
            prev = L["cy"][p["i"]] + BOX_H / 2
            for j, k in enumerate(kids):
                ky = L["cy"][k]
                dim_trunk = all(self.dimmed(q) for q in kids[j:])
                op = f' opacity="{DIM}"' if dim_trunk else ""
                self.cv.a(f'<path d="M{fmt(vx)} {fmt(prev)}V{fmt(ky)}"{op}/>', 2)
                op = f' opacity="{DIM}"' if self.dimmed(k) else ""
                self.cv.a(f'<path d="M{fmt(vx)} {fmt(ky)}H{fmt(T.nodes[k]["x"])}"{op}/>', 2)
                prev = ky
        self.cv.a("</g>", 1)

    def node(self, n):
        T, L, c = self.T, self.L, self.c
        x, cy, w = n["x"], L["cy"][n["i"]], n["w"]
        y = cy - BOX_H / 2
        base = cy + NAME["size"] * 0.35
        if n["kind"] == "fold":
            self.cv.text(x + FOLD_GAP, base, n["name"], "text", "muted", ind=2)
        else:
            fill, stroke, ink, weight = self.style(n)
            if n["kind"] == "dir":
                if fill == "bg-deep":  # 中性目錄加細框，暗色時才和卡片底分得開
                    i = S["hairline"] / 2
                    self.cv.a(
                        f'<rect x="{fmt(x + i)}" y="{fmt(y + i)}" width="{fmt(w - 2 * i)}" height="{fmt(BOX_H - 2 * i)}" rx="{R["small"] / 2:g}" fill="{c[fill]}" stroke="{c["line-strong"]}" stroke-width="{S["hairline"]}"/>'
                    )
                elif fill:
                    self.cv.a(f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{BOX_H}" rx="{R["small"] / 2:g}" fill="{c[fill]}"/>')
                else:
                    i = S["box"] / 2
                    self.cv.a(
                        f'<rect x="{fmt(x + i)}" y="{fmt(y + i)}" width="{fmt(w - 2 * i)}" height="{fmt(BOX_H - 2 * i)}" rx="{R["small"] / 2:g}" fill="{c["bg-soft"]}" stroke="{c[stroke]}" stroke-width="{S["box"]}" stroke-dasharray="{DASH["dashed"]}"/>'
                    )
            else:
                file_shape(self.cv, x, y, w, BOX_H, fill or "bg-soft", stroke, dash=DASH["dashed"] if n["excluded"] else None)
            self.cv.text(x + PAD, base, n["name"], "text", ink, mono=True, weight=weight, ind=2)
            if self.new(n["i"]):
                self.cv.ring(x, y, w, BOX_H, R["small"] / 2)
        mx = x + w
        for k in n["marks"]:
            mark(self.cv, T.tags[k], mx + MARK_GAP, cy, 2)
            mx += MARK_GAP + MARK_W
        if n["note"]:
            if T.note_x - n["right"] > LEADER_MIN:
                self.cv.a(
                    f'<path d="M{fmt(n["right"] + 10)} {fmt(cy)}H{fmt(T.note_x - 10)}" stroke="{c["line-strong"]}" stroke-width="{S["hairline"]}" stroke-dasharray="{DASH["dotted"]}" stroke-linecap="round"/>'
                )
            self.cv.text(T.note_x, cy + NOTE["size"] * 0.35, n["note"], "text", "muted", ind=2)

    def scrims(self):
        """淡化：在這一步用不到的列上蓋一層半透明卡片底 (效果同 dim-opacity，字色檢查仍看原本的底)。"""
        T, L = self.T, self.L
        dim = [i for i in L["vis"] if self.dimmed(i)]
        if not dim:
            return
        self.cv.a("")
        self.cv.a("<!-- 淡化：這一步用不到的項目 -->", 1)
        self.cv.a(f'<g fill="{self.c["bg-soft"]}" opacity="{fmt(1 - DIM)}">', 1)
        for i in dim:
            n = T.nodes[i]
            x0 = n["x"] - RING - 1
            x1 = (T.note_x + width(n["note"], NOTE["size"]) if n["note"] else n["right"]) + 4
            self.cv.a(f'<rect x="{fmt(x0)}" y="{fmt(L["cy"][i] - ROW / 2)}" width="{fmt(x1 - x0)}" height="{ROW}"/>', 2)
        self.cv.a("</g>", 1)

    def legend(self):
        """圖例：一列一個列名 (類別、形狀)，每列不換行。"""
        T, cv = self.T, self.cv
        rows = T.legend_rows(self.step)
        hw = T.head_w(T.legend_rows())
        self.cv.a("<!-- 圖例 -->")
        for (name, items), y in zip(rows, T.legend_y):
            if name:
                cv.text(MARGIN, y, name, "text", "muted")
            x = MARGIN + hw
            for it in items:
                x = cv.legend_item(x, y, it, SAMPLES)

    def desc(self):
        T, spec = self.T, self.T.spec
        out = [f"palette (色彩登記，主題：{spec['topic']})"]
        for t in T.tags.values():
            extra = f" ({t['desc']})" if t.get("desc") else ""
            if t["kind"] == "category":
                if t["hue"] == "neutral":
                    out.append(f"{t['label']}: 中性 bg-deep 目錄方塊 / bg 檔案外框{extra}")
                else:
                    out.append(f"{t['label']}: {t['hue']} 目錄方塊 / {t['hue']}-soft 檔案外框{extra}")
            elif t["kind"] == "mark":
                out.append(f"{t['label']}: {t['hue']} 名稱後的圖示{extra}")
            else:
                out.append(f"{t['label']}: 虛線外框、不填色 (框線用所屬類別的色調，中性時 muted){extra}")
        out += [
            "shape-dir: 實色方塊＝目錄 (中性目錄加 line-strong 細框)",
            "shape-file: 折角外框＝檔案",
            "line-solid: line-strong 直幹與橫枝＝上下層",
            "note: 右側一欄灰字＝附註",
        ]
        if len(T.steps) > 1:
            out += [NEW_DESC, "淡化: 這一步用不到的項目"]
        return out

    def render(self):
        T, L, cv = self.T, self.L, self.cv
        cv.open(self.desc())
        cv.head(T.spec, T.ty, T.sub_pos, L["sub"])
        self.legend()
        self.lines()
        self.cv.a("")
        self.cv.a("<!-- 項目 -->", 1)
        self.cv.a('<g id="tree">', 1)
        for i in L["vis"]:
            self.node(T.nodes[i])
        self.cv.a("</g>", 1)
        self.scrims()
        return cv.close()


def dir_sample(cv, x, y, _col):
    cv.a(f'<rect x="{fmt(x)}" y="{fmt(y - SWATCH + 1)}" width="{DIR_SAMPLE}" height="{SWATCH}" rx="{R["segment"]}" fill="{cv.c["muted"]}"/>')


def file_sample(cv, x, y, _col):
    file_shape(cv, x, y - SWATCH + 1, FILE_SAMPLE, SWATCH, None, "muted", fold=FILE_SAMPLE_FOLD, ind=1)


def mark_sample(cv, x, y, t):
    mark(cv, t, x, y - 4)


SAMPLES = {"dir": (DIR_SAMPLE, dir_sample), "file": (FILE_SAMPLE, file_sample), "mark": (MARK_W, mark_sample)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("outdir")
    args = ap.parse_args()
    sp = Path(args.spec)
    spec = json.loads(sp.read_text(encoding="utf-8"))
    tree = Tree(spec, sp.parent)
    failed = run(
        spec["name"],
        len(tree.steps),
        args.outdir,
        lambda step: {"W": tree.W, **tree.layout(step)},
        lambda L, step, mode: Renderer(tree, L, step, mode).render(),
        "縮短側註、摺疊項目 (見 design-principles/references/forms/catalog.md「目錄樹」的大小) 或拆圖",
    )
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
