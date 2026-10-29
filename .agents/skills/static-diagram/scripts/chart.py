"""繪圖引擎：產生器與手畫共用的框、基本圖形與輸出流程。數值來自 tokens.py；主體怎麼排由呼叫的一方算。

用法 (Python)：sys.path.insert(0, "<skill>/scripts"); import chart (本檔不是獨立腳本)

一張圖分三段，交給 run 串起來：
1. layout(step) → geo：排主體，標題、圖例、畫布高用「① 框」的函式算；geo 是 dict，至少有圖寬 "W"
2. render(geo, step, mode) → SVG 字串：建 Canvas，依序 open → markers → head → 主體 → legend → notes → close
3. run(name, steps, outdir, layout, render, hint)：見「③ 流程」

① 框：卡片、標題、圖例、圖底。位置只由這裡算，呼叫的一方不自己畫
- MARGIN = 40：卡片內距 (design-principles/references/style.md「間距」)；GROUP = 24：標題、圖例、附註和主體之間
- head_width(spec, subtitles=None) → 標題、副標各自一行時最寬的一行；圖寬至少 head_width + 2 × MARGIN
- head(spec, W, pad=MARGIN, subtitles=None) → (標題基線, 副標位置 (x, y) 或 None, 主體上緣)：
  副標放得下時接在標題右側，否則換行。每一步的副標不同時傳全部 subtitles，位置依最寬的定，各步不跳動
- legend_lines(items, W, pad=MARGIN, samples=None) → 圖例依寬度換行後的行 (len 是行數)
- foot(主體下緣, 圖例行數, notes, pad=MARGIN) → (圖例第一行基線, 附註第一行基線, 畫布高)
- lines_span(top, n, role) → (第一行基線, 下緣)：圖例不放圖底時 (例：目錄樹放在標題下) 用它排
- Canvas.open(desc_lines)：<svg>、<desc> 色彩登記、卡片 (bg-soft、line 細框、container 圓角)
- Canvas.head(spec, ty, sub, subtitle=None)：標題與副標；subtitle 是這一步的副標 (預設 spec["subtitle"])
- Canvas.legend(items, W, ly, samples=None)：圖例。item = (kind, color, label)，內建的 kind 見 Canvas.sample；
  samples = {kind: (寬, draw(cv, x, y, color))} 加產生器自己的樣本。樣本要和圖上的實物同形同色
- Canvas.legend_item(x, y, item, samples=None) → 下一個項目的 x：自己排圖例的列時用
- Canvas.notes(notes, ny)：圖底附註
- 色彩登記：read_meanings(spec)、desc_lines(spec, meanings)、warn_emerald(spec, hues)；
  NEW_LABEL、NEW_DESC 是「這一步新增」的圖例用語與 <desc> 登記行

② 基本圖形：Canvas(mode, W, H, pad=MARGIN)，顏色參數一律寫 token 名 (例 "line-strong")，cv.c 是 {token 名: 色碼}
- text(x, y, s, role, fill, mono=False, weight=None, anchor="start", ind=1)：role 是圖的字號角色 (title、label、text、note)
- rect(x, y, w, h, fill=None, stroke=None, radius="box", width="box", dash=None)：radius、width 是 tokens 的圓角、線寬名；
  dash 是 "dashed" | "dotted"
- line(points, stroke="line-strong", arrow=False, dash=None)：折線 [(x, y), ...]，arrow 時終點加箭頭
- markers(colors)：箭頭 marker，每色一個，id 是 `ah-<token 名>`；畫箭頭 (含圖例的) 前先呼叫
- ring(x, y, w, h, rx, ind=1)：這一步新增的 emerald 外圈，rx 是元素本身的圓角
- sample(kind, color, x, y, samples=None)：圖例樣本
- a(s, ind=1)：直接加一行 SVG (內建圖形沒有的形狀、<g> 包組)；輸出照樣經 check.py 檢查
- close() → SVG 字串
- 量測：size(role)、tw(s, role, mono=False, weight=None) 估文字寬、mid_baseline(cy, role) 垂直置中的基線、fmt(v) 座標字串

③ 流程
- run(name, steps, outdir, layout, render, hint) → 有沒有問題：先排完每一步並檢查圖寬，有一步超過上限就印出 hint、
  整份不輸出；之後每一步 × 亮暗寫檔並跑 check.py。layout 每一步相同時回傳同一份 geo
- output_path(outdir, name, step, steps, mode)：只有一步時 `<name>.<mode>.svg`，兩步以上 `<name>.step<N>.<mode>.svg`
- write_checked(path, svg) → 有沒有問題：寫檔、跑 check.py、印出 ✓ / ✗ 與問題
- ensure_width(W, hint)、fail(msg)：結束並印出原因
"""

import sys
from pathlib import Path
from xml.sax.saxutils import escape as esc

import tokens
from check import MAX_WIDTH, check_file
from textwidth import width
from tokens import DASH, MONO, RING, SANS, F, R, S

NEUTRAL = "muted"  # hue "neutral" 的填色：中性實色 (design-principles/references/style.md「填色」)

# 版面 (px)；間距照 design-principles/references/style.md「間距」
MARGIN = 40  # 一般的圖的卡片內距
GROUP = 24  # 組間距：標題、圖例、附註和主體之間
SUB_GAP = 14  # 標題 → 同一行的副標
SUB_LINE = 8  # 副標換行時，標題下緣到副標 (字號之外)
SWATCH = 10  # 圖例色塊邊長
ARROW_SAMPLE = 22  # 圖例裡箭頭樣本的長度
SAMPLE_GAP = 6  # 圖例樣本 → 文字
LEGEND_GAP = 20  # 圖例項目之間
LINE_GAP = 6  # 圖例、附註多行時的行距
FOOT_GAP = 12  # 圖例到附註 (同屬圖底，組內距離)

# 這一步新增：圖例的用語與 <desc> 的登記行 (design-principles/references/style.md「動態」的逐步顯示)
NEW_LABEL = "這一步新增"
NEW_DESC = f"{NEW_LABEL}: emerald 外圈 (外加在原本的框外)"


# ---------- ③ 流程：檔名、寫檔與自檢 ----------
def output_path(outdir, name, step, steps, mode):
    tag = f".step{step}" if steps > 1 else ""
    return Path(outdir) / f"{name}{tag}.{mode}.svg"


def ensure_width(W, hint):
    """圖寬超過上限 (design-principles/references/style.md「尺寸」) 時不輸出，印出怎麼改。"""
    if W > MAX_WIDTH:
        fail(f"圖寬 {W:g} 超過上限 {MAX_WIDTH}，沒有輸出：{hint}")


def write_checked(path, svg):
    path.write_text(svg, encoding="utf-8")
    issues = check_file(path)[2]
    print(f"{'✗' if issues else '✓'} {path}")
    for i in issues:
        print("  ⚠", i)
    return bool(issues)


# ---------- 量測與 ① 框的版面 ----------
def fail(msg):
    sys.exit(f"{Path(sys.argv[0]).stem}: {msg}")


def size(role):
    return F[role]["size"]


def tw(s, role, mono=False, weight=None):
    w = weight or F[role]["weight"]
    return width(s, size(role), bold=w >= 600, mono=mono)


def mid_baseline(cy, role):
    """讓文字視覺上垂直置中於 cy 的基線。"""
    return cy + 0.35 * size(role)


def fmt(v):
    """座標的字串：最多兩位小數，去掉多餘的 0。"""
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _subtitles(spec, subtitles):
    subs = [spec.get("subtitle")] if subtitles is None else subtitles
    return [s for s in subs if s]


def head_width(spec, subtitles=None):
    """標題、副標各自一行時最寬的一行 (圖寬至少要 head_width + 2 × pad)。"""
    if not spec.get("title"):
        return 0
    return max([tw(spec["title"], "title")] + [tw(s, "text") for s in _subtitles(spec, subtitles)])


def head(spec, W, pad=MARGIN, subtitles=None):
    """回傳 (標題基線, 副標位置 (x, y) 或 None, 主體上緣)。

    副標放得下就接在標題右側，否則換到下一行。subtitles：每一步的副標不同時傳全部，依最寬的決定位置，各步不跳動。"""
    if not spec.get("title"):
        return None, None, pad
    ty = pad + size("title")
    sub = None
    y = ty
    subs = _subtitles(spec, subtitles)
    if subs:
        sx = pad + tw(spec["title"], "title") + SUB_GAP
        if sx + max(tw(s, "text") for s in subs) <= W - pad:
            sub = (sx, ty)
        else:
            y = ty + size("text") + SUB_LINE
            sub = (pad, y)
    return ty, sub, y + GROUP


def lines_span(top, n, role):
    """從 top 起排 n 行 role 字號的文字 (圖例、附註)：回傳 (第一行基線, 下緣)。"""
    base = top + size(role) - 2
    return base, base + (n - 1) * (size(role) + LINE_GAP) + 3


def sample_w(kind, color=None, samples=None):
    """圖例樣本的寬。samples 見 Canvas.sample。"""
    if samples and kind in samples:
        return samples[kind][0]
    if kind in ("arrow", "arrow-dashed"):
        n = len(color) if isinstance(color, list) else 1
        return n * ARROW_SAMPLE + (n - 1) * SAMPLE_GAP
    return SWATCH


def legend_item_w(item, samples=None):
    kind, color, label = item
    return sample_w(kind, color, samples) + SAMPLE_GAP + tw(label, "text")


def legend_lines(items, W, pad=MARGIN, samples=None):
    """圖例項目依寬度換行：回傳 [[(x, item), ...], ...]。item = (kind, color, label)。"""
    lines, cur, x = [], [], pad
    for it in items:
        w = legend_item_w(it, samples)
        if cur and x + w > W - pad:
            lines.append(cur)
            cur, x = [], pad
        cur.append((x, it))
        x += w + LEGEND_GAP
    if cur:
        lines.append(cur)
    return lines


def foot(y, legend_n, notes, pad=MARGIN):
    """主體下緣 y → (圖例第一行基線, 附註第一行基線, 畫布高)。"""
    ly = ny = None
    if legend_n:
        ly, y = lines_span(y + GROUP, legend_n, "text")
    if notes:
        ny, y = lines_span(y + (FOOT_GAP if legend_n else GROUP), len(notes), "note")
    return ly, ny, round(y + pad)


# ---------- 畫布：① 框與 ② 基本圖形 ----------
class Canvas:
    def __init__(self, mode, W, H, pad=MARGIN):
        self.mode, self.W, self.H, self.pad = mode, W, H, pad
        self.c = tokens.palette(mode)
        self.out = []

    def a(self, s, ind=1):
        self.out.append("  " * ind + s)

    def text(self, x, y, s, role, fill, mono=False, weight=None, anchor="start", ind=1):
        st = F[role]
        w = weight or st["weight"]
        fam = f' font-family="{MONO}"' if mono else ""
        anc = f' text-anchor="{anchor}"' if anchor != "start" else ""
        self.a(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{st["size"]}" font-weight="{w}"{fam}{anc} fill="{self.c[fill]}">{esc(s)}</text>',
            ind,
        )

    def markers(self, colors):
        self.a("<defs>")
        for col in sorted(set(colors)):
            self.a(
                f'<marker id="ah-{col}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">',
                2,
            )
            self.a(f'<path d="M0 0 L10 5 L0 10 z" fill="{self.c[col]}"/>', 3)
            self.a("</marker>", 2)
        self.a("</defs>")

    def rect(self, x, y, w, h, fill=None, stroke=None, radius="box", width="box", dash=None):
        f = self.c[fill] if fill else "none"
        st = f' stroke="{self.c[stroke]}" stroke-width="{S[width]}"' if stroke else ""
        if stroke and dash:
            st += f' stroke-dasharray="{DASH[dash]}"' + (' stroke-linecap="round"' if dash == "dotted" else "")
        self.a(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{R[radius]}" fill="{f}"{st}/>')

    def line(self, points, stroke="line-strong", arrow=False, dash=None):
        d = "M" + " L".join(f"{x:g} {y:g}" for x, y in points)
        extra = f' marker-end="url(#ah-{stroke})"' if arrow else ""
        if dash:
            extra += f' stroke-dasharray="{DASH[dash]}"' + (' stroke-linecap="round"' if dash == "dotted" else "")
        self.a(f'<path d="{d}" fill="none" stroke="{self.c[stroke]}" stroke-width="{S["line"]}"{extra}/>')

    def open(self, desc_lines):
        W, H, c = self.W, self.H, self.c
        self.out.append(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{SANS}">'
        )
        for i, line in enumerate(desc_lines):
            pre = "<desc>" if i == 0 else "  "
            self.a(pre + esc(line))
        self.a("</desc>")
        self.a(
            f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{R["container"]}" fill="{c["bg-soft"]}" stroke="{c["line"]}" stroke-width="{S["hairline"]}"/>'
        )

    def head(self, spec, ty, sub, subtitle=None):
        """subtitle：這一步的副標 (預設 spec["subtitle"])。"""
        if ty is None:
            return
        self.text(self.pad, ty, spec["title"], "title", "ink")
        subtitle = subtitle if subtitle is not None else spec.get("subtitle")
        if sub and subtitle:
            self.text(sub[0], sub[1], subtitle, "text", "muted")

    def sample(self, kind, col, x, y, samples=None):
        """圖例樣本：左緣 x、文字基線 y。

        內建的 kind (col 是 token 名)：
        - solid：色塊；box：淡色＋外框，col 是色調 (畫 <色調>-soft＋色調) 或 (填色, 框色[, 線寬名])
        - outline、dashed：只有外框 (實線、虛線)；ring：這一步新增的外圈
        - arrow、arrow-dashed：箭頭 (先呼叫 markers)，col 給清單時每色一支
        samples = {kind: (寬, draw(cv, x, y, col))}：產生器自己的樣本 (要和圖上的實物同形同色)。"""
        c, top = self.c, y - SWATCH + 1
        if samples and kind in samples:
            samples[kind][1](self, x, y, col)
        elif kind in ("arrow", "arrow-dashed"):
            d = f' stroke-dasharray="{DASH["dashed"]}"' if kind == "arrow-dashed" else ""
            for i, ac in enumerate(col if isinstance(col, list) else [col]):
                ax = x + i * (ARROW_SAMPLE + SAMPLE_GAP)
                self.a(
                    f'<path d="M{fmt(ax)} {fmt(y - 4)}H{fmt(ax + ARROW_SAMPLE)}" stroke="{c[ac]}" stroke-width="{S["line"]}"{d} marker-end="url(#ah-{ac})"/>'
                )
        elif kind == "ring":
            self.a(
                f'<rect x="{fmt(x + 1)}" y="{fmt(top + 1)}" width="{SWATCH - 2}" height="{SWATCH - 2}" rx="{R["segment"]}" fill="none" stroke="{c[col]}" stroke-width="{S["emphasis"]}"/>'
            )
        elif kind == "solid":
            self.a(f'<rect x="{fmt(x)}" y="{fmt(top)}" width="{SWATCH}" height="{SWATCH}" rx="{R["segment"]}" fill="{c[col]}"/>')
        elif kind in ("box", "outline", "dashed"):
            if kind == "box":
                fill, stroke, w = (*col, "box")[:3] if isinstance(col, tuple) else (f"{col}-soft", col, "box")
            else:
                fill, stroke, w = None, col, "box"
            d = f' stroke-dasharray="{DASH["dashed"]}"' if kind == "dashed" else ""
            self.a(
                f'<rect x="{fmt(x + 0.5)}" y="{fmt(top + 0.5)}" width="{SWATCH - 1}" height="{SWATCH - 1}" rx="{R["segment"]}" fill="{c[fill] if fill else "none"}" stroke="{c[stroke]}" stroke-width="{S[w]}"{d}/>'
            )
        else:
            fail(f"圖例樣本 {kind} 不認得")

    def legend_item(self, x, y, item, samples=None):
        """畫一個圖例項目 (樣本＋文字)，回傳下一個項目的 x。"""
        kind, col, label = item
        self.sample(kind, col, x, y, samples)
        self.text(x + sample_w(kind, col, samples) + SAMPLE_GAP, y, label, "text", "ink-2")
        return x + legend_item_w(item, samples) + LEGEND_GAP

    def legend(self, items, W, ly, samples=None):
        """圖例：依寬度換行 (legend_lines)，第一行基線 ly。"""
        if ly is None or not items:
            return
        self.a("<!-- 圖例 -->")
        for i, line in enumerate(legend_lines(items, W, self.pad, samples)):
            y = ly + i * (size("text") + LINE_GAP)
            for x, item in line:
                self.legend_item(x, y, item, samples)

    def notes(self, notes, ny):
        for i, n in enumerate(notes):
            self.text(self.pad, ny + i * (size("note") + LINE_GAP), n, "note", "muted")

    def ring(self, x, y, w, h, rx, ind=1):
        self.a(
            f'<rect x="{x - RING:.1f}" y="{y - RING:.1f}" width="{w + 2 * RING:.1f}" height="{h + 2 * RING:.1f}" rx="{tokens.ring_radius(rx, RING):g}" fill="none" stroke="{self.c["emerald"]}" stroke-width="{S["emphasis"]}"/>',
            ind,
        )

    def close(self):
        self.out.append("</svg>")
        return "\n".join(self.out) + "\n"


# ---------- ① 框：色彩登記 ----------
def color_of(hue):
    return NEUTRAL if hue == "neutral" else hue


def read_meanings(spec):
    ms = {m["key"]: m for m in spec.get("meanings", [])}
    for m in ms.values():
        if m["hue"] != "neutral" and m["hue"] not in tokens.HUES:
            fail(f"meaning {m['key']} 的 hue {m['hue']} 不是 tokens 的色調或 neutral")
    return ms


def desc_lines(spec, meanings):
    """登記只來自 meanings (含這張圖沒用到的)，加上固定的「這一步新增」；
    同主題的圖給同一份 meanings，登記就一致。"""
    out = [f"palette (色彩登記，主題：{spec['topic']})"]
    for m in meanings.values():
        out.append(f"{m['label']}: {color_of(m['hue'])}")
    out.append(NEW_DESC)
    return out


def warn_emerald(spec, hues):
    """分步的圖用 emerald 外圈標「這一步新增」；emerald 一張圖只取一個意思 (design-principles/references/style.md「填色」)。"""
    if spec.get("steps", 1) > 1 and "emerald" in hues:
        print(f"注意：{spec['name']} 分步顯示時 emerald 已是「這一步新增」，又拿來表示其他意思", file=sys.stderr)


# ---------- ③ 流程：主流程 ----------
def run(name, steps, outdir, layout, render, hint):
    """產生器的主流程：每一步 × 亮暗輸出並自檢，回傳有沒有問題。

    layout(step) → geo (dict，至少有圖寬 "W")；版面每一步都一樣時回傳同一份。
    render(geo, step, mode) → SVG 字串。hint：圖寬超過上限時給使用者的改法。
    先排完每一步並檢查圖寬，有一步放不下就整份不輸出。"""
    geos = [layout(step) for step in range(1, steps + 1)]
    for geo in geos:
        ensure_width(geo["W"], hint)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    failed = False
    for step, geo in enumerate(geos, 1):
        for mode in tokens.MODES:
            failed |= write_checked(output_path(out, name, step, steps, mode), render(geo, step, mode))
    return failed
