#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""學習路徑 (DAG) 示意圖產生器。

用法：
    uv run scripts/learning_path.py spec.json out.svg [--trials 200] [--seed 7] [--save-order]

spec 格式、版面搜尋方式與節點樣式見 references/guides/learning-path.md。
輸出後以 check.py 檢查，印出問題。
"""

import argparse
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape as esc

from check import (
    BORDER,
    BOX_TEXT,
    CARD,
    MAIN_TEXT,
    NOTE_TEXT,
    SUB_TEXT,
    blend,
    check_file,
)
from textwidth import width

# 卡片、文字色照 check.py (SKILL.md)；節點與箭頭照 references/guides/learning-path.md
W, EDGE = 900, "#6b7480"
BW, BH = 156, 46  # 節點尺寸
GAP = 11  # 同列節點的間距
RANK_GAP = 48  # 上下兩列的間距 (夠高，線才不會貼著節點轉彎)
CLEAR = 3  # 線和無關節點之間至少留的距離 (版面評分用)
MAX_GRAPH_W = 820  # 卡片內容區寬
TOP = 96  # 圖的起點：標題、副標之下
JUNCTION_LABEL = "Shared prerequisites"  # 匯流點的圖例
FONT = "'Noto Sans TC','Noto Sans CJK TC','Microsoft JhengHei','PingFang TC',sans-serif"


def cmt(t):
    """註解內不能出現 --。"""
    return str(t).replace("--", "–")


def mix(accent):
    """節點底色：強調色 20% 混入卡片底。"""
    return blend(accent, 0.2, CARD)


# ---------- dot 版面 ----------
def dot_source(spec, order):
    minlen = {(m[0], m[1]): m[2] for m in spec.get("minlen", [])}
    L = [
        "digraph G {",
        f"graph [rankdir=TB, nodesep={GAP / 72:.4f}, ranksep={RANK_GAP / 72:.4f}, splines=spline];",
        f"node [shape=box, fixedsize=true, width={BW / 72:.4f}, height={BH / 72:.4f}];",
        "edge [arrowsize=0.7];",
    ]
    L += [f'"{n}";' for n in order]
    for i, j in enumerate(spec.get("junctions", [])):
        jid = f"__J{i}"
        L.append(f'"{jid}" [shape=point, width=0.08, height=0.08];')
        L += [f'"{s}" -> "{jid}" [arrowhead=none];' for s in j["from"]]
        L += [f'"{jid}" -> "{d}";' for d in j["to"]]
    for a, b in spec["edges"]:
        attr = f" [minlen={minlen[(a, b)]}]" if (a, b) in minlen else ""
        L.append(f'"{a}" -> "{b}"{attr};')
    for grp in spec.get("same_rank", []):
        L.append("{rank=same; " + " ".join(f'"{n}"' for n in grp) + "}")
    L.append("}")
    return "\n".join(L)


def run_dot(spec, order):
    out = subprocess.run(
        ["dot", "-Tjson"],
        input=dot_source(spec, order),
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(out)


def parse(g):
    """回傳 (圖寬, 圖高, {名稱: (x, y)}, [(tail, head, 控制點, 箭頭端點)])，座標為 dot 原始座標 (y 向上)。"""
    bb = [float(v) for v in g["bb"].split(",")]
    pos, gid = {}, {}
    for o in g["objects"]:
        if "pos" in o and "nodes" not in o:
            pos[o["name"]] = tuple(map(float, o["pos"].split(",")))
            gid[o["_gvid"]] = o["name"]
    edges = []
    for e in g["edges"]:
        pts, end = [], None
        for p in e["pos"].split():
            if p.startswith("e,"):
                end = tuple(map(float, p[2:].split(",")))
            elif not p.startswith("s,"):
                pts.append(tuple(map(float, p.split(","))))
        edges.append((gid[e["tail"]], gid[e["head"]], pts, end))
    return bb[2], bb[3], pos, edges


# ---------- 版面評分 ----------
def _bezier(p0, p1, p2, p3, n=8):
    return [
        tuple(
            (1 - t) ** 3 * p0[k]
            + 3 * (1 - t) ** 2 * t * p1[k]
            + 3 * (1 - t) * t**2 * p2[k]
            + t**3 * p3[k]
            for k in (0, 1)
        )
        for t in (i / n for i in range(n + 1))
    ]


def _poly(pts, end):
    poly = [pts[0]]
    for i in range(1, len(pts), 3):
        poly += _bezier(poly[-1], *pts[i : i + 3])[1:]
    return poly + ([end] if end else [])


def _cross(a, b, c, d):
    o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0


def score(spec, g):
    gw, _gh, pos, edges = parse(g)
    polys = [(t, h, _poly(p, e)) for t, h, p, e in edges]
    hits = 0
    for name, (x, y) in pos.items():
        if name not in spec["nodes"]:
            continue
        box = (
            x - BW / 2 - CLEAR,
            y - BH / 2 - CLEAR,
            x + BW / 2 + CLEAR,
            y + BH / 2 + CLEAR,
        )
        for t, h, poly in polys:
            if name not in (t, h) and any(
                box[0] < px < box[2] and box[1] < py < box[3] for px, py in poly
            ):
                hits += 1
    cross = 0
    for i in range(len(polys)):
        for j in range(i + 1, len(polys)):
            (ti, hi, pi), (tj, hj, pj) = polys[i], polys[j]
            if {ti, hi} & {tj, hj}:
                continue
            cross += sum(
                _cross(pi[k], pi[k + 1], pj[m], pj[m + 1])
                for k in range(len(pi) - 1)
                for m in range(len(pj) - 1)
            )
    return (gw > MAX_GRAPH_W, hits, cross, gw)


def search(spec, trials, seed):
    """回傳評分最好的節點宣告順序 (第一個試的是 spec 裡的順序)。"""
    ids = list(spec["nodes"])
    rnd = random.Random(seed)
    orders = [ids] + [rnd.sample(ids, len(ids)) for _ in range(trials - 1)]
    return min(orders, key=lambda o: score(spec, run_dot(spec, o)))


# ---------- 輸出 SVG ----------
def render(spec, g, path):
    gw, gh, pos, edges = parse(g)
    used = [
        c
        for c in spec["categories"]
        if any(n["cat"] == c["key"] for n in spec["nodes"].values())
    ]
    ox = round((W - gw) / 2)
    X = lambda x: round(x + ox)
    Y = lambda y: round(TOP + gh - y)
    P = {n: (X(x), Y(y)) for n, (x, y) in pos.items()}
    nodes = spec["nodes"]
    order = sorted((n for n in P if n in nodes), key=lambda n: (P[n][1], P[n][0]))
    label = lambda n: nodes[n]["name"] if n in nodes else "junction"
    legend_y = round(TOP + gh + 44)
    H = legend_y + 34

    L = []
    a = L.append
    a(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">'
    )
    a(f"  <desc>palette (色彩登記，主題：{esc(spec['topic'])})")
    for c in used:
        a(f"    {esc(c['label'])}: {c['accent']} outline / {mix(c['accent'])} fill")
    a("    arrow-solid: prerequisite → next topic")
    if spec.get("junctions"):
        a("    junction-dot: several prerequisites feeding several topics")
    a("  </desc>")
    a("  <defs>")
    a(
        '    <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
    )
    a(f'      <path d="M0 0 L10 5 L0 10 z" fill="{EDGE}"/>')
    a("    </marker>")
    a("  </defs>")
    a("")
    a("  <!-- 卡片與標題 -->")
    a(
        f'  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="{CARD}" stroke="{BORDER}"/>'
    )
    a(
        f'  <text x="40" y="44" font-size="20" font-weight="700" fill="{MAIN_TEXT}">{esc(spec["title"])}</text>'
    )
    a(
        f'  <text x="40" y="70" font-size="13" fill="{NOTE_TEXT}">{esc(spec["subtitle"])}</text>'
    )

    rows = []
    for t, h, pts, end in edges:
        q = [(X(x), Y(y)) for x, y in pts]
        d = f"M{q[0][0]} {q[0][1]}" + "".join(
            " C" + " ".join(f"{x} {y}" for x, y in q[i : i + 3])
            for i in range(1, len(q), 3)
        )
        if end:
            d += f" L{X(end[0])} {Y(end[1])}"
        rows.append((P[t][1], P[t][0], P[h][1], P[h][0], t, h, d, end is not None))
    a("")
    a("  <!-- 依賴箭頭：前置 → 後續 (先畫，節點蓋在上面) -->")
    a(f'  <g fill="none" stroke="{EDGE}" stroke-width="1.4">')
    for *_, t, h, d, arrow in sorted(rows):
        mk = ' marker-end="url(#ah)"' if arrow else ""
        a(f'    <path d="{d}"{mk}/>  <!-- {cmt(label(t))} → {cmt(label(h))} -->')
    a("  </g>")
    for i, j in enumerate(spec.get("junctions", [])):
        x, y = P[f"__J{i}"]
        a(
            f"  <!-- 匯流點：{cmt(' + '.join(nodes[s]['name'] for s in j['from']))} 一起通往下一列 -->"
        )
        a(f'  <circle cx="{x}" cy="{y}" r="3.5" fill="{EDGE}"/>')

    a("")
    a("  <!-- 節點外框：依類別分組，顏色見 desc -->")
    a('  <g stroke-width="1.5">')
    for c in used:
        a(
            f'    <g fill="{mix(c["accent"])}" stroke="{c["accent"]}">  <!-- {cmt(c["label"])} -->'
        )
        for n in order:
            if nodes[n]["cat"] == c["key"]:
                x, y = P[n]
                a(
                    f'      <rect x="{x - BW // 2}" y="{y - BH // 2}" width="{BW}" height="{BH}" rx="8"/>  <!-- {cmt(nodes[n]["name"])} -->'
                )
        a("    </g>")
    a("  </g>")

    a("")
    a("  <!-- 節點文字：名稱、細項 (閱讀順序) -->")
    a('  <g text-anchor="middle">')
    a(f'    <g font-size="14" font-weight="700" fill="{BOX_TEXT}">')
    for n in order:
        a(f'      <text x="{P[n][0]}" y="{P[n][1] - 3}">{esc(nodes[n]["name"])}</text>')
    a("    </g>")
    a(f'    <g font-size="12" fill="{BOX_TEXT}">')
    for n in order:
        if nodes[n].get("detail"):
            a(
                f'      <text x="{P[n][0]}" y="{P[n][1] + 14}">{esc(nodes[n]["detail"])}</text>'
            )
    a("    </g>")
    a("  </g>")

    a("")
    a("  <!-- 圖例 -->")
    labels = [c["label"] for c in used] + (
        [JUNCTION_LABEL] if spec.get("junctions") else []
    )
    ws = [20 + width(t, 12) for t in labels]
    lx = (W - sum(ws) - 22 * (len(labels) - 1)) / 2
    xs = []
    for w in ws:
        xs.append(round(lx))
        lx += w + 22
    a('  <g stroke-width="1.5">')
    for c, x in zip(used, xs):
        a(
            f'    <rect x="{x}" y="{legend_y - 10}" width="14" height="14" rx="3" fill="{mix(c["accent"])}" stroke="{c["accent"]}"/>'
        )
    a("  </g>")
    if spec.get("junctions"):
        a(
            f'  <circle cx="{xs[-1] + 7}" cy="{legend_y - 3}" r="3.5" fill="{EDGE}"/>  <!-- 圖例：匯流點 -->'
        )
    a(f'  <g font-size="12" fill="{SUB_TEXT}">')
    for t, x in zip(labels, xs):
        a(f'    <text x="{x + 20}" y="{legend_y + 1}">{esc(t)}</text>')
    a("  </g>")
    a("</svg>")
    Path(path).write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("out")
    ap.add_argument("--trials", type=int, default=200)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--save-order", action="store_true")
    args = ap.parse_args()

    if not shutil.which("dot"):
        sys.exit("找不到 dot：需要系統安裝 graphviz")
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    ids = set(spec["nodes"])
    refs = {n for e in spec["edges"] for n in e} | {
        n for j in spec.get("junctions", []) for n in j["from"] + j["to"]
    }
    if refs - ids:
        sys.exit(f"edges/junctions 用到未定義的節點：{sorted(refs - ids)}")

    order = spec.get("order")
    if not order:
        order = search(spec, args.trials, args.seed)
        if args.save_order:
            spec["order"] = order
            Path(args.spec).write_text(
                json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
    g = run_dot(spec, order)
    too_wide, hits, cross, gw = score(spec, g)
    render(spec, g, args.out)
    print(f"版面：寬 {gw:.0f}px、穿過或貼近無關節點的線 {hits}、交叉 {cross}")
    if too_wide:
        print(f"⚠ 圖寬超過 {MAX_GRAPH_W}px：把葉節點用 minlen 往下移、或減少同列節點")
    for i in check_file(args.out)[2]:
        print("⚠", i)


if __name__ == "__main__":
    main()
