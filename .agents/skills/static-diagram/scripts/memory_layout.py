#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""memory layout 圖產生器：JSON spec → 每一步 × 亮暗各一個獨立 SVG。

用法：
    uv run scripts/memory_layout.py spec.json OUTDIR

輸出 OUTDIR/<name>.step<N>.<light|dark>.svg (只有一步時省略 .step<N>)，寫完逐一以 check.py 檢查並印出問題。
畫法照 design-principles/references/forms/memory-layout.md；色票、字號、圓角、線寬讀 tokens.json (tokens.py)。
byte 視角 (unit: "byte"，低位址在左上) 與 bit 視角 (unit: "bit"，高位列在上、MSB 在左，每列上方標每段起訖的 bit 號)。

鍵名後的 ? 表示可省略。

spec 頂層：
- name、unit ("byte" | "bit")、topic (同主題登記用)、title、subtitle?
- steps?：總步數 (預設 1)
- legend?：false 時不畫圖例 (配色已在作品裡登記並解碼過時才用)
- row_units?：每列單位數 (預設 byte 8、bit 32；bit 每格不到 20 時改 16)
- cell?：每格寬 (預設 20)。超過寬度上限時不輸出並提示改法；bit 視角放不下時調小 cell 或改 row_units 16
- pad_label?：padding 在圖例的名稱 (預設 "padding"，例："reserved")
- positions?：true (預設：每列左側標 offset，略過的區段畫 ⋮) | false (只畫重點欄位；不相鄰的列之間留小空隙)
- frame?："union" (每一步同一個畫框，元素位置不動，預設) | "fit" (每一步只框到已出現的元素)
- meanings：[{key, hue, tone?, label}]，hue 取 tokens 的色調；tone "soft" 畫淡色＋同色外框 (成對欄位的第二層)；label 進圖例與 <desc>
- types：{型別名: {size, fields: [{name, offset, size, meaning?, pad?, step?}]}}
    - 型別名就是區域內左上角顯示的名稱 (例：`task_struct`)
    - offset、size 可寫 "0x.." 字串；欄位用 step 指定從第幾步出現 (欄位沒有 dim)
- nodes：[{id, kind: "struct" | "block", step?, dim?, ...}]
    - struct：type、header? (區域上方的另一行名稱，例：哪一個實例「TID 91」；不要再寫一次型別名)、
      address? (結構起點位址，寫在結構左上方)、values? {欄位: 值}、notes? {欄位: 值的解讀，寫在方塊正下方灰字}、
      pointers? {欄位: 目標 node id}、meaning? (address 的色)
    - block：label、meaning (一塊沒有欄位的記憶體，例：kernel stack)
    - dim?：[步數, ...]，這些步整個 node 淡化到 dim-opacity (這一步用不到的部分)；自動版面與手排都能用
- groups?：[{id, label, members, step?}]：自動版面時是欄頂的開放括號；手排時是框住成員的虛線框，組名在框內左上角
- layout：自動版面時必填，{main: [...], above?: [...], below?: [...]}。main 由左而右排欄，above / below 的
  node 對齊到 align (預設是指向它的第一個 struct) 的那一欄

手排 (任一 node 有 at 時，全部 node 都要有 at，layout 不用；都沒有 at 時用自動版面)：
- node.at：[x, y]，區域左上角的 SVG 座標。header、address 畫在區域上方 (address 貼著區域，header 在 address 上面)。
  整個手排版面離標題不到組間距時，連同 via、label_at 一起往下移
- block 可加 w?、h? (預設寬同 struct 區域、高 40)
- arrows?：[{from: "node.欄位", to: "node" | "node.欄位", start?, start_at?, end?, end_at?, via?, label?, label_at?, step?}]
    - start / end：從哪一邊出、進哪一邊 ("top" | "bottom" | "left" | "right")；start_at / end_at：沿那一邊的位置 (0～1，預設 0.5)
    - via：中間的轉折點 [[x, y], ...]，線段可以斜；轉角自動圓角
    - label：true (用來源欄位名) 或自訂文字；預設放在最長一段的中點旁 (label_side："right" | "left" | "above" | "below")，
      label_at：[x, y] 直接指定 (文字左下角)。標籤用箭頭的色
    - 沒有 start / end / via 的箭頭照自動路線走；沒有 arrows 時由 node.pointers 產生並自動路線

箭頭用來源欄位的色調 (沒有就是 line-strong)；圖例的「指標」用同樣的色，每種色一支。
"""

import argparse
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape as esc

import tokens
from chart import (
    MARGIN,
    NEW_DESC,
    NEW_LABEL,
    Canvas,
    foot,
    head,
    head_width,
    legend_lines,
    run,
    warn_emerald,
)
from textwidth import width
from tokens import DASH, DIM, FIT, MONO, RING, F, R, S

# 版面 (px)；間距照 design-principles/references/style.md「間距」
CELL = 20  # 一格的寬 (spec 的 cell 可改)
MIN_BIT_CELL = 20  # bit 視角每格至少這麼寬 (design-principles/references/forms/memory-layout.md「格子」)
BITNUM_H = 16  # bit 視角列上方 bit 號所佔的高
NOTE_H = 18  # 方塊下方欄位解讀灰字所佔的高
REGION_PAD = 10  # 結構區域內緣到格子
FIELD_H_PLAIN = 40  # 欄位方塊高：只有名字
FIELD_H_VALUE = 52  # 欄位方塊高：名字＋值兩行 (兩行之間要留得出組內間距)
FIELD_H = FIELD_H_PLAIN  # 依 spec 定，見 Layout.__init__
FIELD_GAP = 2  # 同列欄位間的細縫 (design-principles/references/forms/memory-layout.md：1～2)
TICK = 4  # 單位邊界刻線長
ROW_GAP = 6  # 列與列之間
GAP_H = 6  # positions: false 時，記憶體裡不相鄰的兩列之間多留的空隙 (加上前後 ROW_GAP)
SKIP_H = 20  # ⋮ 列高
NAME_LINE = 26  # 區域左上角名稱 (第一行) 所佔的高
OFFSET_GAP = 8  # offset 標註到區域左緣
COL_GAP, GROUP_GAP = 40, 80  # 組內、組間 (組間 ≥ 組內 2 倍)
CHANNEL = 14  # 指標箭頭在區域右側走的通道
STAGE = 14  # 箭頭轉進目標前的轉折距離
CORNER = 6  # 箭頭轉角圓弧
BLOCK_H = 40
WIDTH_HINT_MANUAL = f"手排的寬由 node.at 決定 (最右的區域右緣 + {MARGIN})：把右側的 at、via、label_at 一起往左移，或縮小欄距"
WIDTH_HINT_AUTO = "減少 main 的欄數、調小 cell，或 bit 視角改 row_units 16"
FRAME_PAD = 16  # 組框內緣到成員
FRAME_LABEL = 24  # 組框左上角組名所佔的高
ABOVE_GAP = 8  # 區域上緣到 address 基線
# 區域 (bg-muted) 裡的中性底：欄位比區域亮一階 (design-principles/references/style.md「底色與深度」)，
# padding 比區域暗 (design-principles/references/forms/memory-layout.md)；bg-soft 是卡片底，不當方塊填色
NEUTRAL_FIELD = {"light": "bg", "dark": "bg-deep"}
PAD_FILL = {"light": "bg-deep", "dark": "bg"}


def parse_int(v):
    return int(v, 0) if isinstance(v, str) else int(v)


def hexoff(v):
    return f"+0x{v:x}"


def skip_label(row):
    return f"{hexoff(row['from'])} ~ {hexoff(row['to'])}"


# ---------- 結構的列 ----------
def struct_rows(tdef, row_units, positions=True, bit=False):
    """依 offset 把欄位排成列：[{"kind": "line", "off", "segs"}, {"kind": "skip", "from", "to"}]。

    positions 為 False 時不畫 ⋮：略過的區段改成一段小空隙 ({"kind": "gap"})，結構頭尾略過的部分不畫。
    bit 為 True 時 (bit 視角)：高位列在上、列內高位 (MSB) 在左；seg 另記 lo、hi (絕對 bit 號)。
    """
    size = parse_int(tdef["size"])
    lines = {}
    for f in tdef["fields"]:
        off, n = parse_int(f["offset"]), parse_int(f["size"])
        if off + n > size:
            sys.exit(f"欄位 {f.get('name', 'pad')} 超出結構大小")
        first, last = off // row_units, (off + n - 1) // row_units
        if last - first > 1:
            sys.exit(f"欄位 {f.get('name')} 跨超過兩列，尚未支援")
        for li in range(first, last + 1):
            lo = max(off, li * row_units)
            hi = min(off + n, (li + 1) * row_units)
            start = lo - li * row_units
            if bit:  # MSB 在左：從左數的格位
                start = row_units - (start + hi - lo)
            lines.setdefault(li, []).append(
                {"field": f, "start": start, "n": hi - lo, "lead": li == last if bit else li == first,
                 "lo": lo, "hi": hi - 1}
            )
    rows, cur = [], 0
    for li in sorted(lines):
        if li * row_units > cur and (positions or rows):
            rows.append({"kind": "skip", "from": cur, "to": li * row_units} if positions else {"kind": "gap"})
        rows.append({"kind": "line", "off": li * row_units, "segs": sorted(lines[li], key=lambda s: s["start"])})
        cur = (li + 1) * row_units
    if cur < size and positions:
        rows.append({"kind": "skip", "from": cur, "to": size})
    return rows[::-1] if bit else rows


def row_height(row):
    return {"skip": SKIP_H, "gap": GAP_H}.get(row["kind"], FIELD_H)


# ---------- 版面 ----------
class Layout:
    def __init__(self, spec, upto=None):
        """upto：這份版面要畫到第幾步 (圖例的行數取到這一步為止最多的)；預設 spec 的總步數。"""
        self.spec = spec
        self.upto = upto or spec.get("steps", 1)
        unit = spec.get("unit", "byte")
        if unit not in ("byte", "bit"):
            sys.exit(f"不認得的 unit：{unit}")
        self.unit = unit
        self.bit = unit == "bit"
        self.row_units = spec.get("row_units", 32 if self.bit else 8)
        self.cell = spec.get("cell", CELL)
        if self.bit and self.cell < MIN_BIT_CELL:
            sys.exit(f"bit 視角每格至少 {MIN_BIT_CELL}：改 row_units 16 (design-principles/references/forms/memory-layout.md「格子」)")
        self.pad_label = spec.get("pad_label", "padding")
        self.nodes = {n["id"]: n for n in spec["nodes"]}
        # 有任何欄位寫值時，整張圖的欄位一起加高，各列等高
        global FIELD_H
        FIELD_H = FIELD_H_VALUE if any(n.get("values") for n in spec["nodes"]) else FIELD_H_PLAIN
        self.meanings = {m["key"]: m for m in spec.get("meanings", [])}
        for m in self.meanings.values():
            if m["hue"] not in tokens.HUES:
                sys.exit(f"meaning {m['key']} 的 hue {m['hue']} 不在 tokens 的色調內")
        warn_emerald(spec, [m["hue"] for m in self.meanings.values()])
        self.types = spec["types"]
        self.positions = spec.get("positions", True)
        self.rows = {t: struct_rows(d, self.row_units, self.positions, self.bit) for t, d in self.types.items()}
        self.row_extra = {t: self._row_extra(t) for t in self.types}
        self.manual = any("at" in n for n in spec["nodes"])
        if self.manual:
            missing = [n["id"] for n in spec["nodes"] if "at" not in n]
            if missing:
                sys.exit(f"手排時每個 node 都要有 at：{missing}")
            self.tiers = [[], [n["id"] for n in spec["nodes"]], []]
        else:
            if "layout" not in spec:
                sys.exit("沒有手排 (node.at) 時要給 layout：{main: [...], above?: [...], below?: [...]}")
            lay = spec["layout"]
            self.tiers = [lay.get("above", []), lay["main"], lay.get("below", [])]
        for tier in self.tiers:
            for nid in tier:
                if nid not in self.nodes:
                    sys.exit(f"layout 用到未定義的 node：{nid}")
        self.arrows = self._arrows()
        self.pointers = [(a["src"], a["field"], a["tgt"]) for a in self.arrows]
        if self.manual:
            self.place_manual()
        else:
            self.place()

    def _arrows(self):
        out = []
        if "arrows" in self.spec:
            for a in self.spec["arrows"]:
                src, field = a["from"].split(".", 1)
                tgt, _, tfield = a["to"].partition(".")
                for end in (src, tgt):
                    if end not in self.nodes:
                        sys.exit(f"箭頭的端點 node 不存在：{end}")
                out.append({**a, "src": src, "field": field, "tgt": tgt, "tfield": tfield or None})
            return out
        for n in self.spec["nodes"]:
            if n["kind"] != "struct":
                continue
            for fname, tgt in n.get("pointers", {}).items():
                if tgt in self.nodes:
                    out.append({"src": n["id"], "field": fname, "tgt": tgt, "tfield": None})
        return out

    def _row_extra(self, tname):
        """每列上方 (bit 號) 與下方 (欄位值的解讀) 多佔的高。"""
        notes = set()
        for n in self.nodes.values():
            if n["kind"] == "struct" and n["type"] == tname:
                notes |= set(n.get("notes", {}))
        out = []
        for r in self.rows[tname]:
            pre = BITNUM_H if self.bit and r["kind"] == "line" else 0
            post = NOTE_H if r["kind"] == "line" and any(s["field"].get("name") in notes for s in r["segs"]) else 0
            out.append((pre, post))
        return out

    def byte_off(self, off):
        """列左側的 offset 一律以 byte 計 (bit 視角的列起點 ÷ 8)。"""
        return off // 8 if self.bit else off

    def region_w(self):
        return self.row_units * self.cell + 2 * REGION_PAD

    def offset_label_w(self, tname):
        w = 0
        for r in self.rows[tname]:
            t = skip_label(r) if r["kind"] == "skip" else hexoff(self.byte_off(r["off"]))
            w = max(w, width(t, F["note"]["size"], mono=True))
        return w

    def struct_h(self, tname):
        rows = self.rows[tname]
        extra = sum(a + b for a, b in self.row_extra[tname])
        return 2 * REGION_PAD + sum(row_height(r) for r in rows) + ROW_GAP * (len(rows) - 1) + NAME_LINE + extra

    def tier_types(self, tier):
        return {self.nodes[n]["type"] for n in tier if self.nodes[n]["kind"] == "struct"}

    def place(self):
        spec, rw = self.spec, self.region_w()
        main = self.tiers[1]
        group_of = {m: g["id"] for g in spec.get("groups", []) for m in g["members"]}
        shared = {i: len(self.tier_types(t)) == 1 for i, t in enumerate(self.tiers)}
        # 欄的 x：offset 欄共用時只在最左欄留 offset 標註
        label_w = max(
            [self.offset_label_w(t) for i, tier in enumerate(self.tiers) for t in self.tier_types(tier)] or [0]
        ) if self.positions else -OFFSET_GAP
        x = MARGIN + label_w + OFFSET_GAP
        self.col_x = {}
        for i, nid in enumerate(main):
            if i:
                same = group_of.get(nid) is not None and group_of.get(nid) == group_of.get(main[i - 1])
                x += COL_GAP if same else GROUP_GAP
                if not shared[1]:
                    x += label_w + OFFSET_GAP
            self.col_x[nid] = x
            x += rw
        self.content_right = x + (CHANNEL + 6 if self.arrows else 0)  # 指標箭頭的通道
        self.set_width(self.content_right)

        # 對齊欄
        incoming = {}
        for src, _f, tgt in self.pointers:
            incoming.setdefault(tgt, []).append(src)
        self.x = dict(self.col_x)
        for tier in (self.tiers[0], self.tiers[2]):
            for nid in tier:
                n = self.nodes[nid]
                al = n.get("align") or (incoming.get(nid) or [None])[0]
                if al not in self.col_x:
                    sys.exit(f"{nid} 沒有可對齊的欄 (設定 align 或讓主列的 struct 指向它)")
                self.x[nid] = self.col_x[al]

        # y：標題 → 組標籤 → 欄頂名稱 → above → 位址 → main → below → 圖例
        y = self.top
        self.group_y = None
        if spec.get("groups"):
            self.group_y = y + F["text"]["size"]
            self.bracket_y = self.group_y + 8
            y = self.bracket_y + 14
        self.header_y = None
        if any(self.nodes[n].get("header") for n in main):
            self.header_y = y + F["label"]["size"]
            y = self.header_y + 12
        self.tier_y = {}
        self.y = {}
        self.h = {}
        above = self.tiers[0]
        if above:
            self.tier_y[0] = y
            th = max(self.node_h(n) for n in above)
            for nid in above:
                self.y[nid] = y
                self.h[nid] = self.node_h(nid)
            y += th + STAGE + 8
        self.address_y = None
        if any(self.nodes[n].get("address") for n in main):
            self.address_y = y + F["text"]["size"]
            y = self.address_y + 8
        self.tier_y[1] = y
        th = max(self.node_h(n) for n in main)
        for nid in main:
            self.y[nid], self.h[nid] = y, self.node_h(nid)
        y += th
        below = self.tiers[2]
        if below:
            y += 2 * STAGE + 4
            self.tier_y[2] = y
            th = max(self.node_h(n) for n in below)
            for nid in below:
                self.y[nid], self.h[nid] = y, self.node_h(nid)
            y += th
        self.set_height(y)
        self.shared = shared
        self.label_w = label_w

    def above_h(self, nid):
        """區域上方 header、address 佔的高 (從區域上緣往上算)。"""
        n = self.nodes[nid]
        if not (n.get("address") or n.get("header")):
            return 0
        h = ABOVE_GAP
        if n.get("address"):
            h += F["text"]["size"]
        if n.get("header"):
            h += (ABOVE_GAP if n.get("address") else 0) + F["label"]["size"]
        return h

    def place_manual(self):
        self.x, self.y, self.h, self.w = {}, {}, {}, {}
        for nid, n in self.nodes.items():
            self.x[nid], self.y[nid] = n["at"]
            self.w[nid] = n.get("w", self.region_w()) if n["kind"] == "block" else self.region_w()
            self.h[nid] = n.get("h", BLOCK_H) if n["kind"] == "block" else self.struct_h(n["type"])
        self.frames = {}
        for g in self.spec.get("groups", []):
            ms = [m for m in g["members"] if m in self.nodes]
            if not ms:
                continue
            x0 = min(self.x[m] for m in ms) - FRAME_PAD
            y0 = min(self.y[m] - self.above_h(m) - 4 for m in ms) - FRAME_PAD - FRAME_LABEL
            x1 = max(self.x[m] + self.w[m] for m in ms) + FRAME_PAD
            y1 = max(self.y[m] + self.h[m] for m in ms) + FRAME_PAD
            self.frames[g["id"]] = (x0, y0, x1 - x0, y1 - y0)
        boxes = [self.rect(n) for n in self.nodes] + list(self.frames.values())
        pts = [p for a in self.arrows for p in a.get("via", [])]
        right = max([b[0] + b[2] for b in boxes] + [p[0] for p in pts])
        bottom = max([b[1] + b[3] for b in boxes] + [p[1] for p in pts])
        if self.positions:
            left = min(self.x[n] for n in self.nodes) - OFFSET_GAP - max(
                self.offset_label_w(self.nodes[n]["type"]) for n in self.nodes if self.nodes[n]["kind"] == "struct"
            )
            if left < MARGIN:
                sys.exit(f"offset 標註會超出左邊界：node 的 x 至少再右移 {MARGIN - left:.0f}")
        self.set_width(right)
        # 手排的版面碰到標題時整體往下移，和標題隔一個組間距
        top = min(
            [self.y[n] - self.above_h(n) for n in self.nodes]
            + [f[1] for f in self.frames.values()]
            + [p[1] for p in pts]
        )
        dy = max(0, self.top - top)
        if dy:
            for n in self.nodes:
                self.y[n] += dy
            self.frames = {k: (x, y + dy, w, h) for k, (x, y, w, h) in self.frames.items()}
            for a in self.arrows:
                if "via" in a:
                    a["via"] = [(x, y + dy) for x, y in a["via"]]
                if "label_at" in a:
                    a["label_at"] = (a["label_at"][0], a["label_at"][1] + dy)
        self.set_height(bottom + dy)
        self.shared = {0: False, 1: False, 2: False}

    def set_width(self, right):
        """內容右緣 → 圖寬 (至少放得下標題與副標)，再排標題。"""
        self.W = max(round(right + MARGIN), round(head_width(self.spec) + 2 * MARGIN))
        self.ty, self.sub, self.top = head(self.spec, self.W)

    def set_height(self, bottom):
        """主體下緣 → 圖例基線與畫布高；圖例行數取各步最多的，畫框不隨步數變；legend: false 時不留圖例的位置。"""
        n = 0
        if self.spec.get("legend", True):
            n = max(len(legend_lines(self.legend_items(s, "light"), self.W)) for s in range(1, self.upto + 1))
        self.legend_y, _, self.H = foot(bottom, n, [])

    # --- 圖例 ---
    @staticmethod
    def on(obj, step):
        return obj.get("step", 1) <= step

    def legend_items(self, step, mode):
        items = []
        used = self.used_meanings(step)
        for m in self.meanings.values():
            if m["key"] in used:
                items.append(("box" if m.get("tone") == "soft" else "solid", m["hue"], m["label"]))
        if self.has_pad(step):  # 卡片底上加細框，淡色才看得見
            items.append(("box", (PAD_FILL[mode], "line-strong", "hairline"), self.pad_label))
        arrows = self.arrow_colors(step)
        if arrows:  # 圖例的箭頭和圖上的箭頭同色，每種色一支
            items.append(("arrow", arrows, "指標"))
        if step > 1:
            items.append(("ring", "emerald", NEW_LABEL))
        return items

    def arrow_colors(self, step):
        """畫出來的指標箭頭用到的色 (和 Renderer.pointers 同一套：來源欄位的色調，沒有就 line-strong)。"""
        cols = []
        for a in self.arrows:
            if self.on(self.nodes[a["src"]], step) and self.on(self.nodes[a["tgt"]], step) and self.on(a, step):
                fdef = next(x for x in self.types[self.nodes[a["src"]]["type"]]["fields"] if x.get("name") == a["field"])
                m = fdef.get("meaning")
                col = self.meanings[m]["hue"] if m else "line-strong"
                if col not in cols:
                    cols.append(col)
        return cols

    def used_meanings(self, step):
        used = set()
        for n in self.nodes.values():
            if not self.on(n, step):
                continue
            if n["kind"] == "block" and n.get("meaning"):
                used.add(n["meaning"])
            if n["kind"] == "struct":
                if n.get("meaning") and n.get("address"):
                    used.add(n["meaning"])
                for f in self.types[n["type"]]["fields"]:
                    if f.get("meaning") and self.on(f, step):
                        used.add(f["meaning"])
        return used

    def has_pad(self, step):
        return any(
            f.get("pad") and self.on(f, step)
            for n in self.nodes.values()
            if n["kind"] == "struct" and self.on(n, step)
            for f in self.types[n["type"]]["fields"]
        )

    def node_h(self, nid):
        n = self.nodes[nid]
        return self.struct_h(n["type"]) if n["kind"] == "struct" else BLOCK_H

    def rect(self, nid):
        w = self.w[nid] if getattr(self, "w", None) else self.region_w()
        return self.x[nid], self.y[nid], w, self.h[nid]

    def row_geom(self, nid):
        """[(row, y_top, h)]。"""
        n = self.nodes[nid]
        y = self.y[nid] + REGION_PAD + NAME_LINE
        out = []
        for r, (pre, post) in zip(self.rows[n["type"]], self.row_extra[n["type"]]):
            h = row_height(r)
            y += pre
            out.append((r, y, h))
            y += h + post + ROW_GAP
        return out

    def field_box(self, nid, fname):
        """欄位第一段方塊 (x, y, w, h)。"""
        cx = self.x[nid] + REGION_PAD
        for r, y, _h in self.row_geom(nid):
            if r["kind"] != "line":
                continue
            for s in r["segs"]:
                if s["field"].get("name") == fname and s["lead"]:
                    c = self.cell
                    return cx + s["start"] * c + FIELD_GAP / 2, y, s["n"] * c - FIELD_GAP, FIELD_H
        sys.exit(f"{nid} 沒有欄位 {fname}")


# ---------- 輸出 ----------
def rounded_path(pts, r=CORNER):
    d = f"M{pts[0][0]:g} {pts[0][1]:g}"
    for i in range(1, len(pts) - 1):
        (ax, ay), (px, py), (bx, by) = pts[i - 1], pts[i], pts[i + 1]
        l1 = ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
        l2 = ((bx - px) ** 2 + (by - py) ** 2) ** 0.5
        rr = min(r, l1 / 2, l2 / 2)
        ux, uy = ((px - ax) / l1, (py - ay) / l1) if l1 else (0, 0)
        vx, vy = ((bx - px) / l2, (by - py) / l2) if l2 else (0, 0)
        d += f" L{px - ux * rr:g} {py - uy * rr:g} Q{px:g} {py:g} {px + vx * rr:g} {py + vy * rr:g}"
    d += f" L{pts[-1][0]:g} {pts[-1][1]:g}"
    return d


class Renderer:
    def __init__(self, lay, step, mode):
        self.L, self.step, self.mode = lay, step, mode
        self.cv = Canvas(mode, lay.W, lay.H)
        self.c = self.cv.c

    def on(self, obj):
        return self.L.on(obj, self.step)

    def new(self, obj_step):
        return self.step > 1 and obj_step == self.step

    def hue(self, meaning):
        return self.L.meanings[meaning]["hue"] if meaning else None

    # --- 結構 ---
    def struct(self, nid):
        L, n = self.L, self.L.nodes[nid]
        x, y, w, h = L.rect(nid)
        c = self.c
        self.cv.a(f'<g id="{esc(nid)}">', 1)
        self.cv.a(
            f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{R["box"]}" fill="{c["bg-muted"]}" stroke="{c["line"]}" stroke-width="{S["hairline"]}"/>'
        )
        if self.new(n.get("step", 1)):
            self.cv.ring(x, y, w, h, R["box"], ind=2)
        cx = x + REGION_PAD
        values = n.get("values", {})
        for r, ry, rh in L.row_geom(nid):
            if r["kind"] == "gap":
                continue
            if r["kind"] == "skip":  # ⋮ 畫成三個點：常用字型多半沒有 U+22EE
                mx = cx + L.row_units * L.cell / 2
                dots = "".join(
                    f'<circle cx="{mx:g}" cy="{ry + rh / 2 + k * 5:g}" r="1.5"/>' for k in (-1, 0, 1)
                )
                self.cv.a(f'<g fill="{c["muted"]}">{dots}</g>')
                continue
            for s in r["segs"]:
                f = s["field"]
                if not self.on(f):
                    continue
                self.field(cx, ry, s, values.get(f.get("name")))
                note = n.get("notes", {}).get(f.get("name"))
                if note and s["lead"]:  # 欄位值的解讀：方塊正下方灰字
                    mid = cx + (s["start"] + s["n"] / 2) * L.cell
                    self.cv.text(mid, ry + FIELD_H + 14, note, "note", "muted", anchor="middle", ind=2)
            if L.bit:  # bit 號：每段起訖，置中在該格上方
                self.bit_numbers(cx, ry, r["segs"])
        # 型別名：區域內左上角的第一行 (起點位址在區域外的左上方)
        self.cv.text(x + REGION_PAD, y + REGION_PAD + F["label"]["size"], n["type"], "label", "ink-2", mono=True, ind=2)
        self.cv.a("</g>", 1)

    def bit_numbers(self, cx, ry, segs):
        cw = self.L.cell
        labels = {}
        for s in segs:
            labels[s["start"]] = s["hi"]
            labels[s["start"] + s["n"] - 1] = s["lo"]
        self.cv.a(f'<g font-size="{F["note"]["size"]}" font-family="{MONO}" text-anchor="middle" fill="{self.c["muted"]}">')
        for col, b in sorted(labels.items()):
            self.cv.a(f'<text x="{cx + (col + 0.5) * cw:g}" y="{ry - 5:g}">{b}</text>', 3)
        self.cv.a("</g>")

    def field(self, cx, ry, seg, value):
        c, f = self.c, seg["field"]
        CELL = self.L.cell
        bx = cx + seg["start"] * CELL + FIELD_GAP / 2
        bw = seg["n"] * CELL - FIELD_GAP
        hue = self.hue(f.get("meaning"))
        soft = hue and self.L.meanings[f["meaning"]].get("tone") == "soft"
        if f.get("pad"):
            fill, stroke, tick, ink = c[PAD_FILL[self.mode]], None, c["line-strong"], None
        elif soft:  # 淡色：加同色調外框，放 ink 字 (design-principles/references/style.md「填色」)
            fill, stroke, tick, ink = c[hue + "-soft"], c[hue], c[hue], "ink"
        elif hue:
            fill, stroke, tick, ink = c[hue], None, c["on-tone"], "on-tone"
        else:
            fill, stroke, tick, ink = c[NEUTRAL_FIELD[self.mode]], c["line-strong"], c["line-strong"], "ink-2"
        sk = f' stroke="{stroke}" stroke-width="{S["box"]}"' if stroke else ""
        self.cv.a(f'<rect x="{bx:g}" y="{ry:g}" width="{bw:g}" height="{FIELD_H}" rx="{R["segment"]}" fill="{fill}"{sk}/>')
        if seg["n"] > 1:  # 單位邊界刻線
            d = "".join(
                f"M{cx + k * CELL:g} {ry:g}v{TICK}M{cx + k * CELL:g} {ry + FIELD_H:g}v-{TICK}"
                for k in range(seg["start"] + 1, seg["start"] + seg["n"])
            )
            self.cv.a(f'<path d="{d}" stroke="{tick}" stroke-width="{S["hairline"]}"/>')
        if self.new(f.get("step", 1)):
            self.cv.ring(bx, ry, bw, FIELD_H, R["segment"], ind=2)
        mid = bx + bw / 2
        if ink and seg["lead"]:
            name = f.get("name", "")
            # 欄位名 text 粗體、值小一級 note 一般粗細 (design-principles/references/forms/memory-layout.md)；長度由刻線表示，不另寫寬度
            # 放不下 (超過 FIT) 時名字退到 note (design-principles/references/style.md「防溢出」)
            nrole = "text" if width(name, F["text"]["size"], mono=True) <= FIT * bw else "note"
            if value is None:
                self.cv.text(mid, ry + FIELD_H / 2 + 4.5, name, nrole, ink, mono=True, weight=600, anchor="middle", ind=2)
            else:
                self.cv.text(mid, ry + FIELD_H / 2 - 4, name, nrole, ink, mono=True, weight=600, anchor="middle", ind=2)
                self.cv.text(mid, ry + FIELD_H / 2 + 13, value, "note", ink, mono=True, weight=400, anchor="middle", ind=2)

    def block(self, nid):
        L, n, c = self.L, self.L.nodes[nid], self.c
        x, y, w, h = L.rect(nid)
        hue = self.hue(n.get("meaning"))
        fill, stroke = (c[hue + "-soft"], c[hue]) if hue else (c["bg"], c["line-strong"])
        self.cv.a(f'<g id="{esc(nid)}">', 1)
        self.cv.a(
            f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{R["box"]}" fill="{fill}" stroke="{stroke}" stroke-width="{S["box"]}"/>'
        )
        if self.new(n.get("step", 1)):
            self.cv.ring(x, y, w, h, R["box"], ind=2)
        self.cv.text(x + w / 2, y + h / 2 + 5, n["label"], "label", "ink", anchor="middle", ind=2)
        self.cv.a("</g>", 1)

    # --- 指標 ---
    def pointer_route(self, src, fname, tgt):
        L = self.L
        bx, by, bw, bh = L.field_box(src, fname)
        sx, sy, sw, sh = L.rect(src)
        tx, ty, tw, th = L.rect(tgt)
        if self.new(L.nodes[tgt].get("step", 1)):  # 箭頭停在本步新增的外框上
            tx, ty, tw, th = tx - RING, ty - RING, tw + 2 * RING, th + 2 * RING
        ch = sx + sw + CHANNEL
        start = (bx + bw, by + bh / 2)
        if tx <= ch <= tx + tw:  # 通道落在目標寬度內：直接進上 / 下緣
            if ty + th <= sy:
                return [start, (ch, start[1]), (ch, ty + th)]
            return [start, (ch, start[1]), (ch, ty)]
        if ch > tx + tw and abs(tx + tw / 2 - sx - sw / 2) < 1:  # 目標在同一欄：轉折後進上 / 下緣
            ex = tx + tw - 16
            if ty + th <= sy:
                return [start, (ch, start[1]), (ch, ty + th + STAGE), (ex, ty + th + STAGE), (ex, ty + th)]
            return [start, (ch, start[1]), (ch, ty - STAGE), (ex, ty - STAGE), (ex, ty)]
        # 目標在別欄：走到目標名稱那一行 (結構起點) 的高度，從側邊進
        if L.nodes[tgt]["kind"] == "struct":
            ey = L.y[tgt] + REGION_PAD + F["label"]["size"] * 0.6
        else:
            ey = ty + th / 2
        side = tx + tw if ch > tx + tw else tx
        return [start, (ch, start[1]), (ch, ey), (side, ey)]

    @staticmethod
    def edge_point(rect, side, at):
        x, y, w, h = rect
        return {
            "top": (x + w * at, y),
            "bottom": (x + w * at, y + h),
            "left": (x, y + h * at),
            "right": (x + w, y + h * at),
        }[side]

    def manual_route(self, a):
        L = self.L
        src_rect = L.field_box(a["src"], a["field"])
        start = self.edge_point(src_rect, a.get("start", "right"), a.get("start_at", 0.5))
        if a.get("tfield"):
            tgt_rect = L.field_box(a["tgt"], a["tfield"])
            new = self.new(next(f for f in L.types[L.nodes[a["tgt"]]["type"]]["fields"] if f.get("name") == a["tfield"]).get("step", 1))
        else:
            tgt_rect = L.rect(a["tgt"])
            new = self.new(L.nodes[a["tgt"]].get("step", 1))
        side = a.get("end", "top")
        ex, ey = self.edge_point(tgt_rect, side, a.get("end_at", 0.5))
        if new:  # 箭頭停在本步新增的外圈上：沿法線往外推，不改沿邊的位置
            dx, dy = {"top": (0, -1), "bottom": (0, 1), "left": (-1, 0), "right": (1, 0)}[side]
            ex, ey = ex + dx * RING, ey + dy * RING
        end = (ex, ey)
        return [start] + [tuple(v) for v in a.get("via", [])] + [end]

    @staticmethod
    def label_pos(a, pts, text):
        """標籤位置：label_at 指定 [x, y] (左下角)；否則放在最長一段的中點旁，label_side 決定哪一側。"""
        if a.get("label_at"):
            x, y = a["label_at"]
            return x, y, "start"
        segs = list(zip(pts, pts[1:]))
        (x0, y0), (x1, y1) = max(segs, key=lambda s: (s[1][0] - s[0][0]) ** 2 + (s[1][1] - s[0][1]) ** 2)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        vertical = abs(y1 - y0) >= abs(x1 - x0)
        side = a.get("label_side", "right" if vertical else "above")
        gap, size = 6, F["text"]["size"]
        return {
            "right": (mx + gap, my + size * 0.35, "start"),
            "left": (mx - gap, my + size * 0.35, "end"),
            "above": (mx, my - gap, "middle"),
            "below": (mx, my + gap + size * 0.75, "middle"),
        }[side]

    def pointers(self):
        L = self.L
        drawn = [
            a
            for a in L.arrows
            if self.on(L.nodes[a["src"]]) and self.on(L.nodes[a["tgt"]]) and self.on(a)
        ]
        if not drawn:
            return
        self.cv.a("")
        self.cv.a("<!-- 指標：欄位 → 指向的結構 -->", 1)
        labels = []
        for a in drawn:
            s, f = a["src"], a["field"]
            fdef = next(x for x in L.types[L.nodes[s]["type"]]["fields"] if x.get("name") == f)
            color = self.hue(fdef.get("meaning")) or "line-strong"  # 新的箭頭也保留來源欄位的色
            manual = any(k in a for k in ("start", "end", "via")) or a.get("tfield")
            pts = self.manual_route(a) if manual else self.pointer_route(s, f, a["tgt"])
            self.cv.a(
                f'<path id="ptr-{esc(s)}-{esc(f)}" d="{rounded_path(pts)}" fill="none" stroke="{self.c[color]}" stroke-width="{S["line"]}" marker-end="url(#ah-{color})"/>'
            )
            if a.get("label"):
                text = f if a["label"] is True else a["label"]
                labels.append((*self.label_pos(a, pts, text), text, color))
        for lx, ly, anchor, t, color in labels:  # 連線標籤：只寫關係，用箭頭的色
            self.cv.text(lx, ly, t, "text", color, mono=True, anchor=anchor)

    # --- 組、欄頂 ---
    def chrome(self):
        L, c, spec = self.L, self.c, self.L.spec
        if L.manual:
            return self.chrome_manual()
        for g in spec.get("groups", []):
            if not self.on(g):
                continue
            members = [m for m in g["members"] if self.on(L.nodes[m])]
            x0 = min(L.col_x[m] for m in members)
            x1 = max(L.col_x[m] for m in members) + L.region_w()
            color = "line-strong"  # 括號保留原色，新的一組靠成員的外圈標示
            self.cv.a(f'<g id="{esc(g["id"])}">', 1)
            self.cv.text(x0, L.group_y, g["label"], "text", "ink-2", weight=600, ind=2)
            yb = L.bracket_y
            self.cv.a(
                f'<path d="M{x0:g} {yb + 6:g}V{yb:g}H{x1:g}V{yb + 6:g}" fill="none" stroke="{c[color]}" stroke-width="{S["line"]}"/>'
            )
            self.cv.a("</g>", 1)
        for nid in L.tiers[1]:
            n = L.nodes[nid]
            if not self.on(n):
                continue
            if n.get("header"):
                self.cv.text(L.col_x[nid], L.header_y, n["header"], "label", "ink")
            if n.get("address"):
                hue = self.hue(n.get("meaning"))
                self.cv.text(L.col_x[nid], L.address_y, n["address"], "text", hue or "ink-2", mono=True, weight=tokens.NUM["weight"])

    def chrome_manual(self):
        """手排：組框 (虛線、組名在框內左上角)，每個 node 上方的 header 與 address。"""
        L, c = self.L, self.c
        for g in L.spec.get("groups", []):
            if not self.on(g) or g["id"] not in L.frames:
                continue
            x, y, w, h = L.frames[g["id"]]
            self.cv.a(f'<g id="{esc(g["id"])}">', 1)
            self.cv.a(
                f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{R["container"]}" fill="none" stroke="{c["line-strong"]}" stroke-width="{S["box"]}" stroke-dasharray="{DASH["dashed"]}"/>'
            )
            self.cv.text(x + FRAME_PAD, y + FRAME_PAD + F["text"]["size"] - 2, g["label"], "text", "ink-2", weight=600, ind=2)
            self.cv.a("</g>", 1)
        for nid, n in L.nodes.items():
            if not self.on(n):
                continue
            x, y = L.x[nid], L.y[nid]
            base = y - ABOVE_GAP
            if n.get("address"):
                hue = self.hue(n.get("meaning"))
                self.cv.text(x, base, n["address"], "text", hue or "ink-2", mono=True, weight=tokens.NUM["weight"])
                base -= F["text"]["size"] + ABOVE_GAP
            if n.get("header"):
                self.cv.text(x, base, n["header"], "label", "ink")

    def offsets(self):
        L = self.L
        if not L.positions:
            return
        self.cv.a("")
        self.cv.a("<!-- offset：每列左側 -->", 1)
        self.cv.a(f'<g font-size="{F["note"]["size"]}" font-family="{MONO}" text-anchor="end" fill="{self.c["muted"]}">', 1)
        for ti, tier in enumerate(L.tiers):
            structs = [n for n in tier if L.nodes[n]["kind"] == "struct"]
            if L.shared[ti]:
                visible = [n for n in structs if self.on(L.nodes[n])]
                structs = visible[:1]
            for nid in structs:
                if not self.on(L.nodes[nid]):
                    continue
                x = L.x[nid] - OFFSET_GAP
                for r, ry, rh in L.row_geom(nid):
                    if r["kind"] == "skip":
                        t = skip_label(r)
                        yy = ry + rh / 2 + 4
                    else:
                        t, yy = hexoff(L.byte_off(r["off"])), ry + FIELD_H / 2 + 4
                    self.cv.a(f'<text x="{x:g}" y="{yy:g}">{esc(t)}</text>', 2)
        self.cv.a("</g>", 1)

    def legend(self):
        L = self.L
        self.cv.legend(L.legend_items(self.step, self.mode), L.W, L.legend_y)

    def desc(self):
        L, spec = self.L, self.L.spec
        out = [f"palette (色彩登記，主題：{spec['topic']})"]
        for m in L.meanings.values():
            out.append(f"{m['label']}: {m['hue']} 欄位與指標 / {m['hue']}-soft 沒有欄位的記憶體")
        out += [
            f"padding: {PAD_FILL['light']} (亮) / {PAD_FILL['dark']} (暗)",
            NEW_DESC,
            "arrow: 指標欄位 → 它指向的結構",
            "region: bg-muted 區域＝一個結構，左上角是型別名",
        ]
        if L.manual and L.spec.get("groups"):
            out.append("frame-dashed: line-strong 虛線框＝一組 (例：同一個 process)，組名在框內左上角")
        return out

    def render(self):
        L, cv = self.L, self.cv
        cv.open(self.desc())
        cv.markers({"line-strong"} | {m["hue"] for m in L.meanings.values()})
        cv.head(L.spec, L.ty, L.sub)
        self.chrome()
        self.offsets()
        for tier in L.tiers:
            for nid in tier:
                n = L.nodes[nid]
                if not self.on(n):
                    continue
                self.cv.a("")
                dim = self.step in n.get("dim", [])  # 這一步用不到的 node 淡化 (design-principles/references/style.md「動態」的逐步顯示)
                if dim:
                    self.cv.a(f'<g opacity="{DIM}">', 1)
                (self.struct if n["kind"] == "struct" else self.block)(nid)
                if dim:
                    self.cv.a("</g>", 1)
        self.pointers()
        self.legend()
        return cv.close()


def visible_spec(spec, step):
    """frame: fit 用：只留到這一步為止出現的 node、group 與 layout 項目。"""
    keep = {n["id"] for n in spec["nodes"] if n.get("step", 1) <= step}
    s = dict(spec)
    s["nodes"] = [n for n in spec["nodes"] if n["id"] in keep]
    s["groups"] = [g for g in spec.get("groups", []) if g.get("step", 1) <= step]
    if "layout" in spec:
        s["layout"] = {k: [n for n in v if n in keep] for k, v in spec["layout"].items()}
    if "arrows" in spec:  # 兩端都已出現的箭頭才留
        s["arrows"] = [a for a in spec["arrows"] if {a["from"].split(".")[0], a["to"].split(".")[0]} <= keep]
    return s


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("outdir")
    args = ap.parse_args()
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    frame = spec.get("frame", "union")
    if frame not in ("union", "fit"):
        sys.exit(f"不認得的 frame：{frame}")
    union = Layout(spec) if frame == "union" else None

    def layout(step):  # frame: fit 時每一步只框到已出現的元素，逐步重算版面
        lay = union or Layout(visible_spec(spec, step), step)
        return {"W": lay.W, "lay": lay}

    manual = any("at" in n for n in spec["nodes"])
    failed = run(
        spec["name"],
        spec.get("steps", 1),
        args.outdir,
        layout,
        lambda geo, step, mode: Renderer(geo["lay"], step, mode).render(),
        WIDTH_HINT_MANUAL if manual else WIDTH_HINT_AUTO,
    )
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
