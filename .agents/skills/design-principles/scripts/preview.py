#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""從 assets/tokens.json 產生亮暗並排的預覽頁。

用法：uv run scripts/preview.py 輸出.html [--tokens tokens.json]

內容：中性底與文字、六個色調 (實色、淡色、當字色，含直接放在頁面底上)、控制項狀態
(含 focus 外框與逐步顯示的外圈並列)、contrast.py 的每組檢查結果、
圖的四個字號角色 (1:1 px)、文件版面的各級字號、示意小圖 (memory layout 的 bit 與 byte 視角、
含本步新增的流程)。所有顏色與字號都來自 tokens，HTML 與 CSS 只用變數。
SVG 的 width 等於 viewBox 寬，字以實際 px 顯示。
網址加 `?measure` 時，頁尾印出每段示意文字的實際字號與 SVG 縮放倍率 (JSON)，供無頭瀏覽器驗證。
"""

import argparse
import json
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contrast import checks  # noqa: E402

FIG_ROLES = ("title", "label", "text", "note")


def font_list(names):
    return ", ".join(f'"{n}"' if " " in n else n for n in names)


def shared_vars(t):
    f = t["font"]
    out = [f"--sans: {font_list(f['sans'])}", f"--mono: {font_list(f['mono'])}",
           f"--num: var(--{f['num']['family']})", f"--num-weight: {f['num']['weight']}"]
    for group in ("figure", "page"):
        for role, v in t["type"][group].items():
            k = f"{group}-{role}"
            out += [f"--fs-{k}: {v['size']}px", f"--fw-{k}: {v['weight']}"]
            if "line-height" in v:
                out.append(f"--lh-{k}: {v['line-height']}")
            out.append(f"--ff-{k}: var(--{v.get('family', 'sans')})")
    out += [f"--radius-{k}: {v}px" for k, v in t["radius"].items()]
    out += [f"--stroke-{k}: {v}px" for k, v in t["stroke"].items()]
    out.append(f"--dim-opacity: {t['motion']['dim-opacity']}")
    out += [f"--{k}: {v}" for k, v in t["state"].items()]
    return ";\n  ".join(out)


def color_vars(t, mode):
    return ";\n  ".join(f"--{k}: {v[mode]}" for k, v in t["color"].items()) + f";\n  color-scheme: {mode}"


# ---------- 示意小圖 (座標是版面，不是字號或顏色) ----------

def txt(x, y, s, role, fill="ink", anchor="start", mono=False):
    fam = "var(--num)" if mono else "var(--sans)"
    w = f"var(--fw-figure-{role})"
    return (f'<text data-role="{role}" x="{x}" y="{y}" text-anchor="{anchor}" '
            f'style="font-family:{fam};font-size:var(--fs-figure-{role});font-weight:{w};fill:var(--{fill})">{escape(s)}</text>')


def rect(x, y, w, h, fill, stroke, sw="box", r="cell", extra=""):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'style="rx:var(--radius-{r});fill:var(--{fill});stroke:var(--{stroke});stroke-width:var(--stroke-{sw});{extra}"/>')


def ticks(x, y, n, unit, h, stroke):
    out = []
    for k in range(1, n):
        tx = x + k * unit - 1
        out.append(f'<line x1="{tx}" y1="{y}" x2="{tx}" y2="{y + 5}" style="stroke:var(--{stroke});stroke-width:var(--stroke-hairline)"/>')
        out.append(f'<line x1="{tx}" y1="{y + h - 5}" x2="{tx}" y2="{y + h}" style="stroke:var(--{stroke});stroke-width:var(--stroke-hairline)"/>')
    return out


def svg(w, h, body, mode, label):
    m = []
    for name in ("line-strong", "amber", "violet"):
        m.append(f'<marker id="ah-{name}-{mode}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                 f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" style="fill:var(--{name})"/></marker>')
    return (f'<svg class="fig" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
            f'<defs>{"".join(m)}</defs>{body.replace("MODE", mode)}</svg>')


def fig_bits(mode):
    x0, y0, cw, h = 16, 76, 19, 46
    s = [txt(16, 28, "32-bit 位址怎麼切", "title")]
    for hi, lo, name, val, hue in [(31, 22, "dir index", "0x000", "blue"),
                                   (21, 12, "table index", "0x001", "violet"),
                                   (11, 0, "offset", "0x234", "cyan")]:
        n = hi - lo + 1
        x, w = x0 + (31 - hi) * cw, n * cw - 2
        s.append(rect(x, y0, w, h, f"{hue}-soft", hue))
        s += ticks(x, y0, n, cw, h, hue)
        s.append(txt(x + w / 2, y0 + 20, name, "label", anchor="middle"))
        s.append(txt(x + w / 2, y0 + 38, val, "text", fill=hue, anchor="middle", mono=True))
        s.append(txt(x + 1, y0 - 7, str(hi), "note", fill="muted", mono=True))
        s.append(txt(x + w - 1, y0 - 7, str(lo), "note", fill="muted", anchor="end", mono=True))
    return svg(640, 156, "".join(s), mode, "32-bit 位址怎麼切")


def fig_struct(mode):
    x0, cw, h = 104, 40, 36
    s = [txt(16, 28, "struct task 的排列", "title")]
    y = 52
    rows = [(0, [(0, 4, "pid", "blue"), (4, 4, None, None)]),
            (8, [(0, 8, "*mm", "violet")]),
            (None, None),
            (0x80, [(0, 2, "flags", "pink"), (2, 6, None, None)])]
    for off, cells in rows:
        if off is None:
            s.append(txt(x0 + 4 * cw, y + 20, "⋮", "label", fill="muted", anchor="middle"))
            s.append(txt(x0 - 10, y + 18, "+0x10 ~ +0x80", "note", fill="muted", anchor="end", mono=True))
            y += 30
            continue
        s.append(txt(x0 - 10, y + 23, f"+0x{off:02x}", "note", fill="muted", anchor="end", mono=True))
        for st, n, name, hue in cells:
            x, w = x0 + st * cw, n * cw - 2
            fill, stroke = (f"{hue}-soft", hue) if hue else ("bg-muted", "line-strong")
            s.append(rect(x, y, w, h, fill, stroke))
            s += ticks(x, y, n, cw, h, stroke)
            if name:
                s.append(txt(x + w / 2, y + 24, name, "label", anchor="middle"))
        if off == 8:
            ax = x0 + 8 * cw
            s.append(f'<path d="M{ax - 2} {y + h / 2} H{ax + 28}" style="fill:none;stroke:var(--violet);stroke-width:var(--stroke-line)" marker-end="url(#ah-violet-MODE)"/>')
            s.append(rect(ax + 32, y, 112, h, "bg", "line-strong", r="small"))
            s.append(txt(ax + 88, y + 24, "mm_struct", "label", anchor="middle"))
        y += h + 6
    s.append(txt(x0, y + 22, "灰色＝padding · 箭頭＝指標", "text", fill="muted"))
    return svg(600, y + 40, "".join(s), mode, "struct task 的排列")


def fig_flow(mode):
    s = [txt(20, 28, "一次位址轉換", "title")]
    y, x, w = 56, 20, 130
    boxes = [("虛擬位址", "0x00001234", "blue", "box", False),
             ("查 TLB", "miss", "cyan", "box", True),
             ("page walk", "2 × RAM", "amber", "box", False),
             ("實體位址", "0x00005234", "emerald", "box", False)]
    arrows = ["line-strong", "amber", "line-strong"]
    for i, (name, val, hue, sw, dim) in enumerate(boxes):
        g = rect(x, y, w, 50, f"{hue}-soft", hue, sw=sw, r="box")
        g += txt(x + 14, y + 22, name, "label")
        g += txt(x + 14, y + 40, val, "note", fill=hue, mono=True)
        style = ' style="opacity:var(--dim-opacity)"' if dim else ""
        if i == 3:  # 這一步新出現：原本的框外外加一圈
            g += rect(x - 3, y - 3, w + 6, 56, "emerald", "emerald", sw="emphasis", r="container", extra="fill:none")
        s.append(f"<g{style}>{g}</g>")
        if i < 3:
            c = arrows[i]
            s.append(f'<path d="M{x + w + 2} {y + 25} H{x + w + 30}" style="fill:none;stroke:var(--{c});stroke-width:var(--stroke-line)" marker-end="url(#ah-{c}-MODE)"/>')
        x += w + 34
    s.append(txt(20, y + 84, "emerald 外圈＝這一步新出現 · amber＝代價 · 淡化＝這一步用不到", "note", fill="muted"))
    return svg(680, 160, "".join(s), mode, "一次位址轉換")


# ---------- 頁面區塊 ----------

def swatch(name, value):
    return (f'<div class="sw"><span class="chip" style="background:var(--{name})"></span>'
            f'<code>{escape(name)}</code><span class="hex">{escape(value)}</span></div>')


def hue_row(h, t, mode):
    c = t["color"]
    return (f'<div class="hue">'
            f'<div class="solid" style="background:var(--{h});color:var(--on-tone)"><b>{h}</b><span>{c[h][mode]}</span></div>'
            f'<div class="soft" style="background:var(--{h}-soft);border-color:var(--{h})"><b>{h}-soft</b><span>{c[h + "-soft"][mode]}</span></div>'
            f'<div class="astext" style="color:var(--{h})">{h} 當字色 · 0x1F</div></div>')


def contrast_block(t, mode):
    rows = []
    for req, name, val, th in checks(t["color"], t["hues"], mode):
        if th is None:
            cls, mark = "info", "參考"
        elif val >= th:
            cls, mark = "ok", f"≥ {th:g}"
        else:
            cls, mark = "bad", f"< {th:g}"
        rows.append(f'<div class="cr {cls}"><span>{escape(name)}</span><b>{val:.2f}</b><i>{mark}</i></div>')
    bad = sum(1 for r in rows if 'class="cr bad"' in r)
    head = "全部通過" if bad == 0 else f"{bad} 項未通過"
    return f'<p class="crhead">{head}</p><div class="crgrid">{"".join(rows)}</div>'


def controls_block():
    return ('<div class="ctl"><button>一般</button><button class="hover">hover</button>'
            '<button class="on">選中</button><button disabled>停用</button>'
            '<button class="focus">focus</button><span class="newring">這一步新出現</span></div>')


def type_block(t):
    out = ['<h4>圖 (type.figure，1:1)</h4>']
    names = {"title": "標題", "label": "主要文字", "text": "內文", "note": "註解"}
    for r in FIG_ROLES:
        v = t["type"]["figure"][r]
        out.append(f'<div class="ts"><span data-role="{r}" style="font-size:var(--fs-figure-{r});font-weight:var(--fw-figure-{r})">'
                   f'{names[r]} {r} page table 0x1F</span><em>{r} · {v["size"]}px · {v["weight"]}</em></div>')
    out.append('<h4>文件版面 (type.page)</h4>')
    for r, v in t["type"]["page"].items():
        fam = f"var(--ff-page-{r})"
        lh = f"line-height:var(--lh-page-{r});" if "line-height" in v else ""
        out.append(f'<div class="ts"><span style="font-family:{fam};font-size:var(--fs-page-{r});font-weight:var(--fw-page-{r});{lh}">'
                   f'用 page table 換算 virtual address</span><em>{r} · {v["size"]}px · {v["weight"]}</em></div>')
    return "".join(out)


def panel(t, mode):
    c = t["color"]
    neutrals = "".join(swatch(n, c[n][mode]) for n in
                       ("bg-page", "bg", "bg-soft", "bg-muted", "bg-deep", "guide", "line", "line-strong"))
    texts = "".join(swatch(n, c[n][mode]) for n in ("ink", "ink-2", "muted", "on-tone"))
    hues = "".join(hue_row(h, t, mode) for h in t["hues"])
    figs = "".join(f'<div class="card figcard">{f(mode)}</div>' for f in (fig_bits, fig_struct, fig_flow))
    return f'''<section class="panel {mode}">
<h2>{mode}</h2>
<div class="card"><h3>中性底與線</h3><div class="grid">{neutrals}</div>
<h3>文字</h3>
<p style="color:var(--ink)">ink 主文字</p><p style="color:var(--ink-2)">ink-2 次要文字</p>
<p style="color:var(--muted)">muted 說明、附註、副標</p>
<p style="font-family:var(--num);font-weight:var(--num-weight)">num 讀數 0x00401234 · 16.0 GiB</p>
<div class="grid">{texts}</div></div>
<div class="card"><h3>六個色調：實色 / 淡色 / 當字色</h3>{hues}</div>
<div class="onpage">{"".join(f'<span style="color:var(--{h})">{h}</span>' for h in t["hues"])} · 色調字直接放在 bg-page 上</div>
<div class="card"><h3>控制項狀態</h3>{controls_block()}</div>
<div class="card"><h3>字號</h3>{type_block(t)}</div>
{figs}
<div class="card"><h3>對比 (contrast.py)</h3>{contrast_block(t, mode)}</div>
</section>'''


CSS = """
* { box-sizing: border-box; }
body { margin: 0; font-family: var(--sans); }
.wrap { display: flex; flex-wrap: wrap; }
.panel { flex: 1 0 760px; background: var(--bg-page); color: var(--ink); padding: 24px;
  font-size: var(--fs-page-meta); line-height: var(--lh-page-meta); }
.panel h2 { margin: 0 0 16px; font-size: var(--fs-page-headline); font-weight: var(--fw-page-headline); }
.card { background: var(--bg-soft); border: var(--stroke-hairline) solid var(--line); border-radius: var(--radius-container);
  padding: 16px 18px; margin-bottom: 16px; overflow-x: auto; }
.card h3 { margin: 0 0 10px; font-size: var(--fs-page-subhead); font-weight: var(--fw-page-subhead); }
.card h4 { margin: 14px 0 6px; font-size: var(--fs-page-minor); font-weight: var(--fw-page-minor); color: var(--ink-2); }
.card p { margin: 2px 0 6px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 8px; margin-bottom: 14px; }
.sw { display: flex; align-items: center; gap: 8px; font-size: var(--fs-page-caption); color: var(--ink-2); }
.chip { width: 26px; height: 26px; border-radius: var(--radius-cell); border: var(--stroke-hairline) solid var(--line-strong); flex: none; }
code, .hex { font-family: var(--mono); font-size: var(--fs-page-caption); }
.hex { color: var(--muted); }
.hue { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; margin-bottom: 8px; align-items: center; }
.solid, .soft { border-radius: var(--radius-small); padding: 8px 12px; display: flex; justify-content: space-between;
  font-size: var(--fs-page-caption); border: var(--stroke-box) solid transparent; }
.soft { color: var(--ink); }
.solid span, .soft span { font-family: var(--mono); }
.astext { font-size: var(--fs-page-label); font-weight: 600; }
.ts { display: flex; align-items: baseline; justify-content: space-between; gap: 16px;
  border-bottom: var(--stroke-hairline) solid var(--line); padding: 6px 0; }
.ts em { font-style: normal; font-family: var(--mono); font-size: var(--fs-page-caption); color: var(--muted); white-space: nowrap; }
.figcard svg { display: block; flex: none; }
.crhead { font-weight: 600; }
.crgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 2px 14px;
  font-size: var(--fs-page-caption); }
.cr { display: grid; grid-template-columns: 1fr auto 3.6em; gap: 6px; }
.cr b { font-family: var(--num); font-weight: var(--num-weight); }
.cr i { font-style: normal; color: var(--muted); }
.cr.bad, .cr.bad i { color: var(--amber); }
.cr.info { color: var(--muted); }
.onpage { margin: 0 0 16px; font-size: var(--fs-page-label); font-weight: 600; color: var(--muted); }
.onpage span { margin-right: 10px; }
.ctl { display: flex; flex-wrap: wrap; gap: 16px; align-items: center; padding: 6px; }
.ctl button { font: inherit; font-size: var(--fs-page-caption); padding: 4px 14px; color: var(--ink);
  background: var(--bg); border: var(--stroke-hairline) solid var(--line); border-radius: var(--radius-pill); }
.ctl .hover { border-color: var(--muted); background: var(--bg-muted); }
.ctl .on { background: var(--ink); border-color: var(--ink); color: var(--on-tone); }
.ctl button:disabled { opacity: var(--disabled-opacity); }
.ctl .focus { outline: var(--stroke-focus) solid var(--ink); outline-offset: var(--stroke-focus-offset); }
.newring { font-size: var(--fs-page-caption); padding: 4px 14px; background: var(--emerald-soft);
  border: var(--stroke-box) solid var(--emerald); border-radius: var(--radius-box);
  outline: var(--stroke-emphasis) solid var(--emerald); outline-offset: 2px; }
"""

MEASURE = """
<script>
if (location.search.includes('measure')) {
  const out = { svgScale: [], roles: {} };
  for (const s of document.querySelectorAll('svg.fig')) {
    out.svgScale.push(+(s.getBoundingClientRect().width / s.viewBox.baseVal.width).toFixed(3));
  }
  for (const el of document.querySelectorAll('[data-role]')) {
    const k = (el.closest('svg') ? 'svg ' : 'html ') + el.dataset.role;
    const px = parseFloat(getComputedStyle(el).fontSize);
    (out.roles[k] ||= new Set()).add(px);
  }
  for (const k in out.roles) out.roles[k] = [...out.roles[k]];
  const pre = document.createElement('pre'); pre.id = 'measure'; pre.textContent = JSON.stringify(out);
  document.body.append(pre);
}
</script>"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out")
    p.add_argument("--tokens", default=Path(__file__).resolve().parent.parent / "assets/tokens.json")
    a = p.parse_args()
    t = json.loads(Path(a.tokens).read_text())
    css = (f":root {{\n  {shared_vars(t)};\n}}\n.light {{\n  {color_vars(t, 'light')};\n}}\n"
           f".dark {{\n  {color_vars(t, 'dark')};\n}}\n{CSS}")
    weights = ";".join(str(w) for w in t["font"]["weights"])
    web = dict.fromkeys(t["font"]["sans"][:2] + t["font"]["mono"][:1])  # 前兩個 sans 與第一個 mono 是網路字型
    families = "&".join(f"family={n.replace(' ', '+')}:wght@{weights}" for n in web)
    html = f"""<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>色票預覽</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{families}&display=swap">
<style>{css}</style></head>
<body><div class="wrap">{panel(t, "light")}{panel(t, "dark")}</div>{MEASURE}</body></html>
"""
    Path(a.out).write_text(html)
    print(a.out)


if __name__ == "__main__":
    main()
