#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""時序圖產生器：JSON spec → 每一步 × 亮暗各一個獨立 SVG。回答「誰在什麼時候對誰做了什麼、彼此交錯的順序」。

用法：
    uv run scripts/sequence.py spec.json OUTDIR

輸出 OUTDIR/<name>.step<N>.<light|dark>.svg (只有一步時省略 .step<N>)，寫完逐一以 check.py 檢查並印出問題。
畫法照 design-principles/references/forms/catalog.md「時序圖」；色票、字號、圓角、線寬讀 tokens.json (tokens.py)。
版面全由資料決定：參與者由左而右排，events 由上而下排，生命線間距依文字寬度自動撐開，超過寬度上限時不輸出。

鍵名後的 ? 表示可省略。文字整段用反引號包住 (例 "`reg = 5`") 時用 mono 字型、不顯示反引號。

spec 頂層：
- name、topic (同主題登記用)、title?、subtitle?
- notes?：[字串]，圖底附註
- steps?：總步數 (預設 1)；每一步版面相同，只多畫該步出現的項目
- width?：畫布最小寬度；gap?：相鄰生命線的最小距離 (預設 120)
- legend?：false 時不畫圖例；或 {call?, return?, active?} 改圖例用語 (預設「呼叫」「回傳」「執行中」)
    - 有回傳訊息時才列呼叫 / 回傳的線型，有不帶 meaning 的活動框時才列「執行中」
- meanings：[{key, hue, label}]，hue 取 tokens 的色調或 "neutral"；label 進圖例與 <desc>
    - 用在註記、參與者、活動框時是淡色填色＋同色外框；用在訊息、區塊框時是線的顏色
- participants：[{id, label, sub?, meaning?}]，由左而右排；標頭在上，往下拉一條生命線。sub 是標頭裡的第二行灰字
- events：由上而下的項目陣列，每個項目是以下其中一種，都可加 step? (從第幾步出現) 與 dim? ([淡化的步數])

events 的項目：
- 訊息：{from, to, label?, kind?, meaning?, activate?, deactivate?}
    - kind "call" (預設，實線) | "return" (虛線)；from 與 to 相同時是對自己發的訊息 (往右繞回，label 在右側)
    - activate：true 時在 to 開一個活動框 (從箭頭處開始)；deactivate：true 時關掉 from 最內層的活動框
- 註記：{note: 字串或 [字串...], over: id | [id, id], side?, meaning?}
    - over 一個 id：置中蓋在那條生命線上；side "left" | "right" 時改放在生命線的那一側
    - over [id, id]：跨過兩條生命線之間的所有生命線
    - 一個字串一行
- 活動框：{activate: id, meaning?}、{deactivate: id}：不佔高度，在上一個項目和下一個項目之間開 / 關；
  可巢狀 (往右錯開)；到 events 結尾還沒關的自動關
- 同一列：{row: [訊息或註記...]}：這些項目畫在同一個高度 (同時發生)，左右不能重疊
- 區塊框：{block, label, events, else?, over?, meaning?}
    - block："loop" | "alt" | "opt" | "par" | "critical" | "break"，畫在框左上角的標籤裡；label 接在標籤右側
    - else：[{label, events}]，每一段用虛線隔開，label 寫在虛線下 (alt 的其他分支、par 的其他並行段)
    - over：[id, ...]，框至少涵蓋這些生命線 (預設只涵蓋框裡項目用到的)
    - 框的 step / dim 也套用到框裡的項目

逐步顯示：step > 1 的註記與參與者標頭外加 emerald 外圈；訊息、活動框、區塊框保留原色不加外圈。
活動框在關掉它的項目出現之前，只畫到這一步最後一個項目。
"""

import argparse
import json
import sys
from pathlib import Path

from chart import (
    MARGIN,
    NEW_LABEL,
    SWATCH,
    Canvas,
    color_of,
    desc_lines,
    fail,
    fmt,
    foot,
    head,
    head_width,
    legend_lines,
    mid_baseline,
    read_meanings,
    run,
    size,
    tw,
    warn_emerald,
)
from tokens import DIM, R, S

# 版面 (px)；間距照 design-principles/references/style.md「間距」
MIN_GAP = 120  # 相鄰生命線的最小距離
HEAD_GAP = 24  # 相鄰兩個標頭之間 (組間距)
HEAD_PAD = 14  # 標頭、註記框內左右留白
HEAD_TOP = 8  # 標頭裡第一行文字上方留白
TOP_GAP = 30  # 標頭 → 第一個項目
ROW_GAP = 24  # 項目之間
END_GAP = 24  # 最後一個項目 → 生命線末端
ACT_W = 10  # 活動框寬
ACT_STEP = 5  # 巢狀活動框往右錯開
LABEL_PAD = 14  # 訊息標籤兩側到生命線的最小留白
LABEL_DY = 7  # 訊息標籤基線在箭頭上方多少
MIN_ARROW = 48  # 訊息箭頭最短
SELF_W = 26  # 對自己的訊息往右繞出的寬
SELF_H = 18  # 對自己的訊息往下的高
SELF_LABEL = 8  # 繞線 → 右側標籤
CLEAR = 14  # 註記、標籤離相鄰生命線
SIDE_GAP = 8  # 側邊註記離生命線 (活動框) 的距離
OVER = 22  # 跨生命線的註記超出兩端生命線
NOTE_PAD_Y = 8  # 註記框內上下留白
NOTE_LINE = 5  # 註記行距 (字號之外)
ROW_ITEM_GAP = 16  # 同一列兩個項目之間
BLOCK_LIFE = 32  # 區塊框離涵蓋的生命線
BLOCK_PAD = 16  # 區塊框離框內最外側的項目
TAG_INSET = 6  # 標籤離框線
TAG_PAD = 8  # 標籤內左右留白
TAG_H = 20
DIV_H = 32  # else 虛線 → 下一段第一個項目
OCC = 4  # 生命線遇到文字時兩端多留的空白
TIP_GAP = 4  # 箭頭兩端離生命線 (活動框)

KINDS = ("loop", "alt", "opt", "par", "critical", "break")
LINE = "muted"  # 訊息的線色 (沒有 meaning 時)
LIFE = "line-strong"  # 生命線


def seg(s):
    """整段反引號 → (文字, mono)。"""
    s = str(s)
    if len(s) >= 2 and s[0] == s[-1] == "`":
        return s[1:-1], True
    return s, False


def text_w(s, role="text", weight=None):
    t, mono = seg(s)
    return tw(t, role, mono=mono, weight=weight)


# ---------- 解析 ----------
class Spec:
    def __init__(self, spec):
        self.spec = spec
        self.meanings = read_meanings(spec)
        ps = spec.get("participants") or fail("participants 是空的")
        self.parts = ps
        self.idx = {}
        for i, p in enumerate(ps):
            if p["id"] in self.idx:
                fail(f"參與者 id {p['id']} 重複")
            self.idx[p["id"]] = i
            self.meaning(p.get("meaning"), f"參與者 {p['id']}")
        if not spec.get("events"):
            fail("events 是空的")
        self.events = self.norm_list(spec["events"], 1, frozenset())

    def meaning(self, key, where):
        if key is not None and key not in self.meanings:
            fail(f"{where} 的 meaning {key} 沒有定義")
        return key

    def pid(self, ref, where):
        if ref not in self.idx:
            fail(f"{where}：參與者 {ref} 沒有定義")
        return self.idx[ref]

    def norm_list(self, evs, step, dim):
        return [self.norm(e, step, dim) for e in evs]

    def norm(self, e, pstep, pdim):
        step = max(e.get("step", 1), pstep)
        dim = pdim | frozenset(e.get("dim", []))
        base = {"step": step, "dim": dim}
        if "row" in e:
            items = [self.norm(x, step, dim) for x in e["row"]]
            for x in items:
                if x["t"] not in ("msg", "self", "note"):
                    fail("row 裡只能放訊息或註記")
            return {"t": "row", "items": items, **base}
        if "block" in e:
            if e["block"] not in KINDS:
                fail(f"block {e['block']} 不是 {' / '.join(KINDS)}")
            secs = [(e.get("label", ""), self.norm_list(e.get("events", []), step, dim))]
            metas = [(step, dim)]
            for s in e.get("else", []):
                sst, sdim = max(s.get("step", 1), step), dim | frozenset(s.get("dim", []))
                secs.append((s.get("label", ""), self.norm_list(s.get("events", []), sst, sdim)))
                metas.append((sst, sdim))
            if not any(evs for _, evs in secs):
                fail(f"block {e['block']}「{e.get('label', '')}」裡沒有項目")
            over = [self.pid(r, f"block {e['block']}") for r in e.get("over", [])]
            return {
                "t": "block", "kind": e["block"], "secs": secs, "metas": metas, "over": over,
                "meaning": self.meaning(e.get("meaning"), f"block {e['block']}"), **base,
            }
        if "note" in e:
            lines = e["note"] if isinstance(e["note"], list) else [e["note"]]
            over = e.get("over")
            if over is None:
                fail(f"註記「{lines[0]}」缺少 over")
            ids = over if isinstance(over, list) else [over]
            ix = sorted(self.pid(r, f"註記「{lines[0]}」") for r in ids)
            side = e.get("side")
            if side not in (None, "left", "right"):
                fail(f"註記「{lines[0]}」的 side 只能是 left / right")
            if side and ix[0] != ix[-1]:
                fail(f"註記「{lines[0]}」跨多條生命線時不能有 side")
            return {
                "t": "note", "lines": lines, "a": ix[0], "b": ix[-1], "side": side,
                "meaning": self.meaning(e.get("meaning"), f"註記「{lines[0]}」"), **base,
            }
        if "from" in e and "to" in e:
            label = e.get("label", "")
            a, b = self.pid(e["from"], f"訊息「{label}」"), self.pid(e["to"], f"訊息「{label}」")
            kind = e.get("kind", "call")
            if kind not in ("call", "return"):
                fail(f"訊息「{label}」的 kind 只能是 call / return")
            return {
                "t": "self" if a == b else "msg", "a": a, "b": b, "label": label, "ret": kind == "return",
                "meaning": self.meaning(e.get("meaning"), f"訊息「{label}」"),
                "activate": bool(e.get("activate")), "deactivate": bool(e.get("deactivate")), **base,
            }
        if "activate" in e:
            return {"t": "act", "p": self.pid(e["activate"], "activate"),
                    "meaning": self.meaning(e.get("meaning"), "activate"), **base}
        if "deactivate" in e:
            return {"t": "deact", "p": self.pid(e["deactivate"], "deactivate"), **base}
        fail(f"看不懂的項目：{json.dumps(e, ensure_ascii=False)[:80]}")


def walk(evs):
    """所有葉項目 (含 row 裡的、block 裡的)。"""
    for e in evs:
        if e["t"] == "row":
            yield from e["items"]
        elif e["t"] == "block":
            yield e
            for _, sub in e["secs"]:
                yield from walk(sub)
        else:
            yield e


# ---------- 水平版面 ----------
def note_w(n):
    w = max(text_w(s) for s in n["lines"])
    return w + 2 * HEAD_PAD


def head_w(p):
    w = max(tw(p["label"], "label"), tw(p.get("sub", ""), "text") if p.get("sub") else 0)
    return max(w + 2 * HEAD_PAD, 64)


def tag_w(b):
    return tw(b["kind"], "note", weight=600) + 2 * TAG_PAD


def anchors(it):
    """(左端生命線, 偏移, 右端生命線, 偏移)：項目在水平方向的範圍。"""
    t = it["t"]
    if t == "msg":
        return min(it["a"], it["b"]), 0, max(it["a"], it["b"]), 0
    if t == "self":
        return it["a"], 0, it["a"], ACT_W / 2 + SELF_W + SELF_LABEL + text_w(it["label"])
    w = note_w(it)
    if it["a"] != it["b"]:
        return it["a"], -OVER, it["b"], OVER
    if it["side"] == "right":
        return it["a"], ACT_W / 2 + SIDE_GAP, it["a"], ACT_W / 2 + SIDE_GAP + w
    if it["side"] == "left":
        return it["a"], -(ACT_W / 2 + SIDE_GAP + w), it["a"], -(ACT_W / 2 + SIDE_GAP)
    return it["a"], -w / 2, it["a"], w / 2


def positions(sp):
    n = len(sp.parts)
    gap_min = sp.spec.get("gap", MIN_GAP)
    hw = [head_w(p) for p in sp.parts]
    cons = []  # (a, b, need)：x[b] - x[a] ≥ need

    def leaf(it):
        pl, ol, pr, orr = anchors(it)
        if it["t"] == "msg":
            lw = text_w(it["label"]) if it["label"] else 0
            cons.append((pl, pr, max(MIN_ARROW, lw + 2 * LABEL_PAD) + ACT_W))
        if it["t"] == "note" and it["a"] != it["b"]:
            cons.append((it["a"], it["b"], note_w(it) - 2 * OVER))
        # 不蓋到相鄰的生命線
        if pl > 0 and ol < 0:
            cons.append((pl - 1, pl, -ol + CLEAR + ACT_W / 2))
        if pr < n - 1 and orr > 0:
            cons.append((pr, pr + 1, orr + CLEAR + ACT_W / 2))

    def row(items):
        for it in items:
            leaf(it)
        ordered = sorted(items, key=lambda it: (anchors(it)[0], anchors(it)[1]))
        for A, B in zip(ordered, ordered[1:]):
            _, _, ar, aro = anchors(A)
            bl, blo, _, _ = anchors(B)
            g = 0 if A["t"] == B["t"] == "msg" else ROW_ITEM_GAP
            need = aro - blo + g
            if bl > ar:
                cons.append((ar, bl, need))
            elif bl < ar or need > 0:
                fail("row 裡的項目左右重疊，改放到不同列或換參與者順序")

    def visit(evs):
        for e in evs:
            if e["t"] == "row":
                row(e["items"])
            elif e["t"] == "block":
                for _, sub in e["secs"]:
                    visit(sub)
            elif e["t"] in ("msg", "self", "note"):
                leaf(e)

    visit(sp.events)
    d = [max(gap_min, hw[i] / 2 + hw[i + 1] / 2 + HEAD_GAP) for i in range(n - 1)]
    for a, b, need in sorted(cons, key=lambda c: c[1] - c[0]):
        if a >= b:
            continue
        have = sum(d[a:b])
        if have < need:
            for k in range(a, b):
                d[k] += (need - have) / (b - a)
    xs = [0.0]
    for g in d:
        xs.append(xs[-1] + g)
    return xs, hw


# ---------- 垂直版面 (同時算出每個項目的座標) ----------
class Layout:
    def __init__(self, sp, xs, hw, top):
        self.sp, self.xs, self.hw = sp, xs, hw
        self.items = []  # 畫的東西：dict(kind, step, dim, x0, x1, ...)
        self.occ = []  # 生命線要斷開的文字範圍：(x0, x1, y0, y1, step)
        self.stack = {i: [] for i in range(len(xs))}
        sub = any(p.get("sub") for p in sp.parts)
        self.head_top = top
        self.head_h = HEAD_TOP * 2 + size("label") + (size("text") + 6 if sub else 0) + 2
        self.y = top + self.head_h + TOP_GAP
        for i, p in enumerate(sp.parts):
            self.items.append({"kind": "head", "p": i, "step": 1, "dim": frozenset(),
                               "x0": xs[i] - hw[i] / 2, "x1": xs[i] + hw[i] / 2})
        self.seq(sp.events)
        end = self.y - ROW_GAP + END_GAP
        for p in self.stack:
            while self.stack[p]:
                self.close(p, end, None)
        self.end = end

    # 活動框
    def depth(self, p):
        return len(self.stack[p])

    def edge(self, p, side):
        k = self.depth(p)
        return self.xs[p] + ((k - 1) * ACT_STEP + ACT_W / 2) * side if k else self.xs[p]

    def bars_now(self):
        """此刻開著的活動框的左右範圍。"""
        return [(self.xs[p] + a["level"] * ACT_STEP - ACT_W / 2, self.xs[p] + a["level"] * ACT_STEP + ACT_W / 2)
                for p, st in self.stack.items() for a in st]

    def open(self, p, y, src):
        self.stack[p].append({"y0": y, "meaning": src.get("meaning"), "step": src["step"],
                              "dim": src["dim"], "level": self.depth(p)})

    def close(self, p, y, src):
        if not self.stack[p]:
            fail(f"deactivate {self.sp.parts[p]['id']}：沒有開著的活動框")
        a = self.stack[p].pop()
        cx = self.xs[p] + a["level"] * ACT_STEP
        self.items.append({
            "kind": "bar", "p": p, "x0": cx - ACT_W / 2, "x1": cx + ACT_W / 2, "y0": a["y0"], "y1": y,
            "meaning": a["meaning"], "step": a["step"], "dim": a["dim"],
            "close_step": src["step"] if src else 1,
        })

    # 項目高度
    def height(self, it):
        if it["t"] == "msg":
            return 26 if it["label"] else 10
        if it["t"] == "self":
            return SELF_H + 4
        n = len(it["lines"])
        return NOTE_PAD_Y * 2 + n * size("text") + (n - 1) * NOTE_LINE + 4

    def seq(self, evs):
        for e in evs:
            t = e["t"]
            if t == "act":
                self.open(e["p"], self.y - ROW_GAP / 2, e)
            elif t == "deact":
                self.close(e["p"], self.y - ROW_GAP / 2, e)
            elif t == "block":
                self.block(e)
            else:
                items = e["items"] if t == "row" else [e]
                h = max(self.height(it) for it in items)
                for it in items:
                    self.place(it, self.y + (h - self.height(it)) / 2)
                self.y += h + ROW_GAP

    def text_item(self, x, base, s, role, fill, step, dim, weight=None, anchor="start", occ=True):
        """anchor 為 middle 時 x 是中心點；occ：生命線、活動框遇到這段字時斷開。"""
        t, mono = seg(s)
        w = tw(t, role, mono=mono, weight=weight)
        x0 = x - w / 2 if anchor == "middle" else x
        self.items.append({"kind": "text", "x": x, "y": base, "s": t, "mono": mono, "role": role, "anchor": anchor,
                           "fill": fill, "weight": weight, "step": step, "dim": dim, "x0": x0, "x1": x0 + w})
        if occ:
            self.occ.append((x0 - OCC, x0 + w + OCC, base - 0.8 * size(role) - OCC, base + 0.25 * size(role) + OCC, step))

    def place(self, it, top):
        st, dm = it["step"], it["dim"]
        col = color_of(self.sp.meanings[it["meaning"]]["hue"]) if it.get("meaning") else LINE
        if it["t"] == "msg":
            a, b = it["a"], it["b"]
            side = 1 if self.xs[b] > self.xs[a] else -1
            y = top + (20 if it["label"] else 5)
            x0 = self.edge(a, side) + side * TIP_GAP
            if it["deactivate"]:
                self.close(a, y, it)
            if it["activate"]:
                self.open(b, y, it)
            x1 = self.edge(b, -side) - side * TIP_GAP
            self.items.append({"kind": "arrow", "pts": [(x0, y), (x1, y)], "col": col, "ret": it["ret"],
                               "step": st, "dim": dm, "x0": min(x0, x1), "x1": max(x0, x1), "top": top, "bot": top + self.height(it)})
            if it["label"]:
                self.text_item((x0 + x1) / 2, y - LABEL_DY, it["label"], "text", "ink", st, dm, anchor="middle")
        elif it["t"] == "self":
            p = it["a"]
            y = top + 2
            xs = self.edge(p, 1) + TIP_GAP
            if it["deactivate"]:
                self.close(p, y + SELF_H, it)
            if it["activate"]:
                self.open(p, y + SELF_H, it)
            xe = self.edge(p, 1) + TIP_GAP
            xr = max(xs, xe) + SELF_W
            self.items.append({"kind": "arrow", "pts": [(xs, y), (xr, y), (xr, y + SELF_H), (xe, y + SELF_H)],
                               "col": col, "ret": it["ret"], "step": st, "dim": dm, "x0": xs, "x1": xr,
                               "top": top, "bot": top + self.height(it)})
            if it["label"]:
                self.text_item(xr + SELF_LABEL, mid_baseline(y + SELF_H / 2, "text"), it["label"], "text", "ink", st, dm)
        else:
            pl, ol, pr, orr = anchors(it)
            x0, x1 = self.xs[pl] + ol, self.xs[pr] + orr
            w = max(x1 - x0, note_w(it))
            cx = (x0 + x1) / 2
            x0, x1 = cx - w / 2, cx + w / 2
            h = self.height(it)
            self.items.append({"kind": "note", "x0": x0, "x1": x1, "y0": top, "y1": top + h,
                               "meaning": it.get("meaning"), "step": st, "dim": dm, "top": top, "bot": top + h})
            base = top + NOTE_PAD_Y + 0.8 * size("text") + 2
            for line in it["lines"]:  # 註記框裡的字：生命線已被框擋住，不必再斷開
                self.text_item(cx, base, line, "text", "ink", st, dm, anchor="middle", occ=False)
                base += size("text") + NOTE_LINE

    def block(self, b):
        st, dm = b["step"], b["dim"]
        top = self.y
        n0 = len(self.items)
        hdr_bars = self.bars_now()
        self.y = top + TAG_INSET * 2 + TAG_H + 8
        divs = []
        for i, (lab, evs) in enumerate(b["secs"]):
            if i:
                dy = self.y - ROW_GAP / 2
                divs.append((dy, lab, *b["metas"][i], self.bars_now()))
                self.y = dy + DIV_H
            self.seq(evs)
        bot = self.y - ROW_GAP + BLOCK_PAD
        self.y = bot + ROW_GAP
        # 左右：涵蓋用到的生命線、框裡的項目、標籤
        inner = [it for it in self.items[n0:] if it["kind"] != "bar"]
        used = set(b["over"])
        for e in walk([s for _, evs in b["secs"] for s in evs]):
            for k in ("a", "b", "p"):
                if k in e:
                    used.add(e[k])
        lo = min([self.xs[p] - BLOCK_LIFE for p in used] + [it["x0"] - BLOCK_PAD for it in inner])
        hi = max([self.xs[p] + BLOCK_LIFE for p in used] + [it["x1"] + BLOCK_PAD for it in inner])
        # 標籤 (碰到開著的活動框時往右移)
        ty = top + TAG_INSET
        tx = avoid(lo + TAG_INSET, tag_w(b), hdr_bars)
        labels = []  # (x, 基線, 文字, step, dim)
        if b["secs"][0][0]:
            lx = avoid(tx + tag_w(b) + 8, text_w(b["secs"][0][0]), hdr_bars)
            labels.append((lx, mid_baseline(ty + TAG_H / 2, "text"), b["secs"][0][0], st, dm))
        for dy, lab, dst, ddim, bars in divs:
            if lab:
                labels.append((avoid(lo + TAG_INSET + 4, text_w(lab), bars), dy + 4 + 0.8 * size("text") + 2, lab, dst, ddim))
        hi = max([hi, tx + tag_w(b) + TAG_INSET] + [x + text_w(lab) + TAG_INSET + 4 for x, _, lab, _, _ in labels])
        col = color_of(self.sp.meanings[b["meaning"]]["hue"]) if b["meaning"] else LIFE
        self.items[n0:n0] = [{"kind": "frame", "x0": lo, "x1": hi, "y0": top, "y1": bot, "col": col,
                              "step": st, "dim": dm, "meaning": b["meaning"]}] + [
            {"kind": "div", "x0": lo, "x1": hi, "y": dy, "col": col, "step": dst, "dim": ddim} for dy, _, dst, ddim, _ in divs]
        self.items.insert(n0 + len(divs) + 1, {"kind": "tag", "x0": tx, "x1": tx + tag_w(b), "y0": ty, "s": b["kind"],
                                               "meaning": b["meaning"], "step": st, "dim": dm})
        self.occ.append((tx - OCC, tx + tag_w(b) + OCC, ty - OCC, ty + TAG_H + OCC, st))
        for x, y, lab, lst, ldim in labels:
            self.text_item(x, y, lab, "text", "ink-2", lst, ldim)

def avoid(x, w, bars):
    """文字 [x, x + w] 碰到活動框時往右移到框後。"""
    moved = True
    while moved:
        moved = False
        for a, b in bars:
            if x < b + OCC and x + w > a - OCC:
                x, moved = b + 6, True
    return x


def legend_items(sp, L, step):
    lg = sp.spec.get("legend", {})
    if lg is False:
        return []
    lg = lg if isinstance(lg, dict) else {}
    vis = [it for it in L.items if it["step"] <= step]
    used = {}
    for it in vis:
        m = it.get("meaning")
        if m and m not in used:
            used[m] = {"note": "box", "head": "box", "bar": "bar", "arrow": "arrow", "frame": "frame", "tag": "frame"}.get(it["kind"])
    for it in vis:  # 參與者標頭的 meaning
        if it["kind"] == "head":
            m = sp.parts[it["p"]].get("meaning")
            if m and m not in used:
                used[m] = "box"
    items = []
    for k, m in sp.meanings.items():
        if k in used:
            col = color_of(m["hue"])
            if used[k] == "box":
                items.append(("box", ("bg-deep", "muted") if col == "muted" else col, m["label"]))
            else:
                items.append(({"frame": "outline"}.get(used[k], used[k]), col, m["label"]))
    if any(it["kind"] == "arrow" and it["ret"] for it in vis):
        items.append(("arrow", LINE, lg.get("call", "呼叫")))
        items.append(("arrow-dashed", LINE, lg.get("return", "回傳")))
    if any(it["kind"] == "bar" and not it["meaning"] for it in vis):
        items.append(("bar", None, lg.get("active", "執行中")))
    if step > 1:
        items.append(("ring", "emerald", NEW_LABEL))
    return items


# ---------- 版面 ----------
def layout(spec):
    sp = Spec(spec)
    xs, hw = positions(sp)
    # 第一次排出左右範圍，再平移到左邊界 MARGIN
    L = Layout(sp, xs, hw, 0)
    xmin = min(it["x0"] for it in L.items if "x0" in it)
    xmax = max(it["x1"] for it in L.items if "x1" in it)
    W = max(spec.get("width", 0), round(xmax - xmin + 2 * MARGIN))
    W = max(W, round(head_width(spec) + 2 * MARGIN))
    dx = MARGIN + (W - 2 * MARGIN - (xmax - xmin)) / 2 - xmin  # 主體置中
    xs = [x + dx for x in xs]
    ty, sub, top = head(spec, W, MARGIN)
    L = Layout(sp, xs, hw, top)
    hues = [m["hue"] for m in sp.meanings.values()]
    warn_emerald(spec, hues)
    steps = spec.get("steps", 1)
    leg = legend_items(sp, L, steps)
    n_leg = len(legend_lines(leg, W, MARGIN, SAMPLES)) if leg else 0
    notes = list(spec.get("notes", []))
    ly, ny, H = foot(L.end, n_leg, notes, MARGIN)
    return {"W": W, "H": H, "ty": ty, "sub": sub, "sp": sp, "L": L, "ly": ly, "ny": ny, "notes": notes}


# ---------- 畫 ----------
def desc(spec, meanings):
    """登記來自 meanings (含這張圖沒用到的)：色調登記實色與淡色兩層 (線用實色、框用淡色＋實色外框)。"""
    out = desc_lines(spec, meanings)
    for i, m in enumerate(meanings.values(), 1):
        out[i] = f"{m['label']}: " + ("muted / bg-deep" if m["hue"] == "neutral" else f"{m['hue']} / {m['hue']}-soft")
    return out


def fills(sp, meaning):
    """(填色, 框色)：meaning 的淡色＋同色外框；沒有 meaning 時是中性方塊。"""
    if not meaning:
        return "bg", "line-strong"
    hue = sp.meanings[meaning]["hue"]
    return ("bg-deep", "muted") if hue == "neutral" else (f"{hue}-soft", hue)


def render(spec, geo, step, mode):
    sp, L, W = geo["sp"], geo["L"], geo["W"]
    cv = Canvas(mode, W, geo["H"], pad=MARGIN)
    c = cv.c
    cv.open(desc(spec, sp.meanings))
    cols = {it["col"] for it in L.items if it["kind"] == "arrow"}
    leg = legend_items(sp, L, step)
    cols |= {k[1] for k in leg if k[0].startswith("arrow")}
    cv.markers(cols or {LINE})
    cv.head(spec, geo["ty"], geo["sub"])
    vis = [it for it in L.items if it["step"] <= step]

    def wrap(it, fn):
        dim = step in it["dim"]
        if dim:
            cv.a(f'<g opacity="{DIM}">')
        fn(it)
        if dim:
            cv.a("</g>")

    def frame(it):
        if it["kind"] == "div":
            cv.line([(it["x0"], it["y"]), (it["x1"], it["y"])], stroke=it["col"], dash="dashed")
        else:
            cv.rect(it["x0"], it["y0"], it["x1"] - it["x0"], it["y1"] - it["y0"], stroke=it["col"], radius="small")

    def tag(it):
        if it["meaning"]:
            hue = sp.meanings[it["meaning"]]["hue"]
            fill, ink = (color_of(hue), "on-tone")
        else:
            fill, ink = "bg-deep", "ink-2"
        cv.rect(it["x0"], it["y0"], it["x1"] - it["x0"], TAG_H, fill=fill, radius="focus")
        cv.text(it["x0"] + TAG_PAD, mid_baseline(it["y0"] + TAG_H / 2, "note"), it["s"], "note", ink, weight=600)

    def bar(it):
        y1 = it["y1"]
        if it["close_step"] > step:  # 關掉它的項目還沒出現：畫到這一步最後一個項目
            bots = [x["bot"] for x in vis if "bot" in x and it["y0"] <= x["top"] <= it["y1"]]
            y1 = max(bots) if bots else it["y0"] + ROW_GAP
        fill, stroke = fills(sp, it["meaning"])
        # 被註記蓋住的段不畫 (伸進註記下一點，藏住圓角)；遇到文字斷開
        r = R["segment"]
        cuts = [(n["y0"] + r, n["y1"] - r) for n in vis
                if n["kind"] == "note" and n["x0"] < it["x0"] and n["x1"] > it["x1"] and n["y1"] > it["y0"] and n["y0"] < y1]
        cuts += [(o[2], o[3]) for o in occ if o[0] < it["x1"] and o[1] > it["x0"] and o[3] > it["y0"] and o[2] < y1]
        cuts.sort()
        y = it["y0"]
        for a, b in cuts + [(max(y1, it["y0"] + 6), None)]:
            if a > y:
                cv.rect(it["x0"], y, ACT_W, a - y, fill=fill, stroke=stroke, radius="segment")
            if b is None:
                break
            y = max(y, b)

    def arrow(it):
        cv.line(it["pts"], stroke=it["col"], arrow=True, dash="dashed" if it["ret"] else None)

    def note(it):
        fill, stroke = fills(sp, it["meaning"])
        w, h = it["x1"] - it["x0"], it["y1"] - it["y0"]
        cv.rect(it["x0"], it["y0"], w, h, fill=fill, stroke=stroke, radius="small")
        if step > 1 and it["step"] == step:
            cv.ring(it["x0"], it["y0"], w, h, R["small"])

    def text(it):
        cv.text(it["x"], it["y"], it["s"], it["role"], it["fill"], mono=it["mono"], weight=it["weight"], anchor=it["anchor"])

    def header(it):
        p = sp.parts[it["p"]]
        fill, stroke = fills(sp, p.get("meaning"))
        x0, w, h = it["x0"], it["x1"] - it["x0"], L.head_h
        cv.rect(x0, L.head_top, w, h, fill=fill, stroke=stroke, radius="box")
        cx = (it["x0"] + it["x1"]) / 2
        if p.get("sub"):
            base = L.head_top + HEAD_TOP + 0.8 * size("label") + 2
        else:
            base = mid_baseline(L.head_top + h / 2, "label")
        cv.text(cx, base, p["label"], "label", "ink", anchor="middle")
        if p.get("sub"):
            cv.text(cx, base + size("text") + 6, p["sub"], "text", "muted", anchor="middle")

    # 疊放：區塊框 → 生命線 → 活動框 → 訊息 → 註記 → 文字 → 標頭
    occ = [o for o in L.occ if o[4] <= step]
    cv.a("<!-- 區塊框 -->")
    for it in vis:
        if it["kind"] in ("frame", "div"):
            wrap(it, frame)
    cv.a("<!-- 生命線 -->")
    for i, x in enumerate(L.xs):
        y0, y1 = L.head_top + L.head_h, L.end
        cuts = sorted((o[2], o[3]) for o in occ if o[0] <= x <= o[1] and o[3] > y0 and o[2] < y1)
        segs, y = [], y0
        for a, b in cuts:
            if a > y:
                segs.append((y, a))
            y = max(y, b)
        if y < y1:
            segs.append((y, y1))
        for a, b in segs:
            cv.a(f'<path d="M{x:g} {a:g} V{b:g}" fill="none" stroke="{c[LIFE]}" stroke-width="{S["hairline"]}"/>')
    for kind, fn in (("bar", bar), ("arrow", arrow), ("note", note), ("tag", tag), ("text", text), ("head", header)):
        for it in vis:
            if it["kind"] == kind:
                wrap(it, fn)
    cv.legend(leg, W, geo["ly"], SAMPLES)
    cv.notes(geo["notes"], geo["ny"])
    return cv.close()


def bar_sample(cv, x, y, col):
    """圖例的活動框：和圖上的活動框同色 (col 是 meaning 的色，None 時中性)。"""
    f, s = ("bg", "line-strong") if col is None else (("bg-deep", "muted") if col == "muted" else (f"{col}-soft", col))
    c = cv.c
    cv.a(f'<rect x="{fmt(x + 2)}" y="{fmt(y - SWATCH - 1)}" width="6" height="{SWATCH + 4}" rx="{R["segment"]}" fill="{c[f]}" stroke="{c[s]}" stroke-width="{S["box"]}"/>')


SAMPLES = {"bar": (SWATCH, bar_sample)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("outdir")
    args = ap.parse_args()
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    for k in ("name", "topic"):
        if k not in spec:
            fail(f"缺少 {k}")
    geo = layout(spec)
    failed = run(
        spec["name"],
        spec.get("steps", 1),
        args.outdir,
        lambda _step: geo,
        lambda geo, step, mode: render(spec, geo, step, mode),
        "縮短標籤或副標、調小 gap，或拆圖",
    )
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
