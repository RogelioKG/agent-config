#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查 SVG 是否符合設計規則，列出需要修正的地方。

用法：uv run scripts/check.py a.svg [b.svg ...]

色票、字號都讀 design-principles/assets/tokens.json (見 tokens.py)；亮暗由卡片底色判斷。
檢查項目：圖寬上限、字級 (tokens 的四個圖字號；上標字級只用在 <tspan>)、標題長度、顏色 (只能用 tokens 的色、色調要登記)、方塊填色、
文字超出卡片、框內溢出、依底色的字色規則、字色對比、文字重疊、括號、線與圓角的 token、同主題登記一致、同主題色調一義、不支援的寫法。實作上的判定：
- 圖寬：viewBox 的寬與 width 屬性都不超過 MAX_WIDTH (design-principles/references/style.md「尺寸」)。
- 座標：位置都以 viewBox 的原點 (min-x、min-y) 為準，原點可以不是 0。
- 卡片：第一個蓋住整個 viewBox 寬的 rect。
- 方塊填色：卡片以外的 rect 不用線的 token (guide、line、line-strong) 當填色；中性實色用 muted
  (design-principles/references/style.md「填色」)。只看 rect，path 等其他形狀的填色交給目視。
- 底色：文字之前最後畫的不透明填色方塊 (沒有就是卡片底)；只有外框的框、圖樣不算。
  之後疊上的半透明疊色不改底色，只在算對比時和底色合成。
- 字色規則：中性底 → ink、ink-2、muted (色調只在 bg-page、bg、bg-soft、bg-muted 上)；
  `<色調>-soft` → ink、ink-2、該色調；色調實色、muted、ink → on-tone。
- 登記：`<desc>` 第一行含「主題：名稱」，之後每行 `項目: 內容`；內容裡的色碼或色調 token 名
  (例 `blue / blue-soft`) 算登記。亮暗兩張用 token 名登記時內容相同，同主題一致檢查會通過。
- 線與圓角：stroke-dasharray 要是 tokens 的 dash 值，stroke-width 要是 stroke 值，rect 的 rx、ry 要是 radius 值
  (0 與 none 表示沒有，不檢查)。寫在 <g> 上的也算。
- 同主題一致：同名的項目要用同一組色調家族 (實色與 -soft 算同一家族，例 `blue` 與 `blue / blue-soft` 一致)；
  項目沒有色調時比內容裡的中性 token，連中性 token 都沒有時比整段內容。只出現在部分圖裡的項目不算錯 (每種圖登記的項目不同)。
- 同主題色調一義：每個項目內容裡出現的色調 token (例 `blue`、`blue-soft`，色碼換成對應的色調 token) 算該項目用的色調。
  同一個色調 token 在 A 圖登記給的項目，和在 B 圖登記給的項目完全沒有交集時，算「同一色調在同主題代表兩種意思」。
  限制：只比較不同圖之間 (同一張圖裡同色調的兩個項目可能是成對欄位的兩層，交給目視)；
  只看項目名稱，同義但名稱不同的項目會被誤報，名稱相同但意思不同的漏報；中性色不比較。
- 括號：英數字緊接括號分不出是程式碼呼叫還是說明，不檢查，交給目視。
- 不支援的寫法：class、data- 屬性、<style>、transform (含 patternTransform 等屬性與 style 裡的 transform)。
  本檔只讀元素屬性與繼承的字級，這些寫法會讓判定失準。
- 文字範圍以 textwidth.py 估算 (font-family 為 tokens 的 mono 時以等寬字計)，只是近似。
沒有問題時結束碼為 0，否則為 1。
"""

import argparse
import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET

import tokens
from textwidth import width

FONT_SIZES = {v["size"] for v in tokens.F.values()}
SUP_SIZES = {round(s * tokens.SUP_RATIO, 2) for s in FONT_SIZES}
TITLE_SIZE = tokens.F["title"]["size"]
MAX_WIDTH = 840  # 圖寬上限：design-principles/references/style.md「尺寸」
TITLE_MAX_EM = 13  # 標題寬度上限 (em)：design-principles/references/principles.md 的標題 12 字，留一點給英數空白
MIN_CONTRAST = 4.5
COLOR_ATTRS = ("fill", "stroke", "stop-color", "color")
LINE_TOKENS = ("guide", "line", "line-strong")  # 線與框的角色，不當方塊填色
INHERITED = (
    "font-size",
    "font-weight",
    "font-family",
    "text-anchor",
    "fill",
    "fill-opacity",
)  # 子元素覆寫；opacity 逐層相乘


HEX = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")
TOKEN_WORD = re.compile(r"(?<![\w-])([a-z]+(?:-soft)?)(?![\w-])")
NAME_WORD = re.compile(r"(?<![\w-])([a-z]+(?:-[a-z0-9]+)*)(?![\w-])")  # 含 bg-muted 這類中性 token 名
# 程式碼呼叫：識別字緊接括號，參數只有識別字、以逗號分隔 (size()、f(x, y))；
# 呼叫後緊接中文 (size()讀到) 不算中文字緊接括號
ARG = r"[\w.*&\[\]\"'+-]+"
CODE_CALL = re.compile(rf"[A-Za-z_][\w.:>-]*\((?:{ARG}(?:,\s*{ARG})*)?\)")


def hex_color(v):
    """#rgb / #rrggbb → 小寫 #rrggbb；其他 (none、url(...)) → None。"""
    v = (v or "").strip().lower()
    if not HEX.fullmatch(v):
        return None
    return "#" + "".join(ch * 2 for ch in v[1:]) if len(v) == 4 else v


def rgb(c):
    return [int(c[i : i + 2], 16) for i in (1, 3, 5)]


def blend(top, alpha, base):
    """把不透明度 alpha 的 top 疊在 base 上，回傳合成後的顏色。"""
    return "#" + "".join(
        f"{round(t * alpha + b * (1 - alpha)):02x}" for t, b in zip(rgb(top), rgb(base))
    )


def contrast(a, b):
    def lum(c):
        v = [x / 255 for x in rgb(c)]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]

    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def num(v, default=0.0):
    try:
        return float(re.sub(r"[a-z%]+$", "", str(v)))
    except (TypeError, ValueError):
        return default


def is_cjk(ch):
    """中日韓文字 (不含全形標點)。"""
    return (
        bool(ch)
        and unicodedata.category(ch) == "Lo"
        and unicodedata.east_asian_width(ch) == "W"
    )


def attrs(el):
    """屬性，併入 style="a:b; c:d"。"""
    d = dict(el.attrib)
    for part in d.pop("style", "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            d[k.strip()] = v.strip()
    return d


def local(tag):
    return tag.rsplit("}", 1)[-1]


def entry_hues(value, mode):
    """登記內容裡用到的色調 token (色碼換成對應的色調 token)。"""
    hues = set(tokens.HUES) | {h + "-soft" for h in tokens.HUES}
    found = {w for w in TOKEN_WORD.findall(value) if w in hues}
    for c in HEX.findall(value):
        found |= set(tokens.names_for(mode, hex_color(c))) & hues
    return found


def entry_family(value, mode):
    """同主題一致比對的鍵：色調家族 (去掉 -soft)；沒有色調時是中性 token；都沒有時是整段內容。"""
    hues = entry_hues(value, mode)
    if hues:
        return frozenset(h.removesuffix("-soft") for h in hues)
    pal = tokens.palette(mode)
    found = {w for w in NAME_WORD.findall(value) if w in pal}
    for c in HEX.findall(value):
        found |= set(tokens.names_for(mode, hex_color(c)))
    return frozenset(found) or value


def dash_key(v):
    return tuple(num(x) for x in v.replace(",", " ").split())


def token_issues(root):
    """虛線、線寬、rect 圓角不是 token 值的地方，同一個值合併成一條。"""
    dashes = {dash_key(v): k for k, v in tokens.DASH.items()}
    strokes = {float(v) for v in tokens.S.values()}
    radii = {float(v) for v in tokens.R.values()}
    found = {}  # (種類, 值) → 處數
    for el in root.iter():
        tag = local(el.tag)
        if tag in ("desc", "title", "metadata"):
            continue
        a = attrs(el)
        d = a.get("stroke-dasharray", "none").strip()
        if d != "none" and any(dash_key(d)) and dash_key(d) not in dashes:
            found[("dash", d)] = found.get(("dash", d), 0) + 1
        w = a.get("stroke-width")
        if w is not None and num(w, -1) != 0 and num(w, -1) not in strokes:
            found[("stroke", w)] = found.get(("stroke", w), 0) + 1
        if tag == "rect":
            for k in ("rx", "ry"):
                r = a.get(k)
                if r is not None and r != "auto" and num(r, -1) != 0 and num(r, -1) not in radii:
                    found[(k, r)] = found.get((k, r), 0) + 1
    fmt = lambda d: "、".join(f"{k} {v:g}" if not isinstance(v, str) else f"{k} {v}" for k, v in d.items())
    msg = {
        "dash": f"不是 tokens 的 dash ({fmt(tokens.DASH)})",
        "stroke": f"不是 tokens 的 stroke ({fmt(tokens.S)})",
        "rx": f"不是 tokens 的 radius ({fmt(tokens.R)})",
        "ry": f"不是 tokens 的 radius ({fmt(tokens.R)})",
    }
    label = {"dash": "虛線 stroke-dasharray", "stroke": "線寬 stroke-width", "rx": "圓角 rx", "ry": "圓角 ry"}
    return [f"{label[k]}=\"{v}\" ({n} 處) {msg[k]}" for (k, v), n in sorted(found.items())]


def parse_desc(root, pal):
    """回傳 (主題, {登記項: 內容}, 登記的顏色)。"""
    for el in root.iter():
        if local(el.tag) == "desc" and el.text:
            text = el.text.strip()
            m = re.search(r"主題[：:]\s*([^)）\n]+)", text)
            topic = m.group(1).strip() if m else None
            entries = {}
            for line in text.splitlines()[1:]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    entries[k.strip()] = " ".join(v.split())
            colors = {hex_color(c) for c in HEX.findall(text)}
            colors |= {pal[w] for w in TOKEN_WORD.findall(text) if w in pal}
            return topic, entries, colors
    return None, {}, set()


def paren_issues(s):
    """括號規則；s 為一段文字 (空白已收合)。"""
    issues = []
    if "（" in s or "）" in s:
        issues.append("括號用半形 ()，不用全形")
    s = CODE_CALL.sub(lambda m: "x" * len(m.group()), s)  # 程式碼呼叫不檢查
    outer = inner = False
    for i, ch in enumerate(s):
        prev, nxt = s[i - 1] if i else "", s[i + 1 : i + 2]
        if ch == "(":
            outer |= is_cjk(prev)
            inner |= nxt == " "
        elif ch == ")":
            outer |= is_cjk(nxt)
            inner |= prev == " "
    if outer:
        issues.append("中文字和括號之間要空一格")
    if inner:
        issues.append("括號內側不加空格")
    return issues


def collect(root):
    """依繪製順序回傳 (文字, 方塊, 用到的顏色)；文字、方塊都是 dict，seq 為繪製順序。"""
    texts, rects, colors = [], [], set()
    bold = lambda w: num(w, 400) >= 600 or w == "bold"

    def walk(el, inh):
        a = attrs(el)
        inh = {
            **inh,
            **{k: a[k] for k in INHERITED if k in a},
            "opacity": inh["opacity"] * num(a.get("opacity"), 1.0),
        }
        tag = local(el.tag)
        if tag in ("desc", "title", "metadata"):
            return
        colors.update(filter(None, (hex_color(a.get(k)) for k in COLOR_ATTRS)))
        seq = len(rects) + len(texts)
        if tag == "rect":
            alpha = num(inh.get("fill-opacity"), 1.0) * inh["opacity"]
            rects.append(
                {
                    "x": num(a.get("x")),
                    "y": num(a.get("y")),
                    "w": num(a.get("width")),
                    "h": num(a.get("height")),
                    "fill": hex_color(inh.get("fill")),
                    "alpha": max(0.0, min(1.0, alpha)),
                    "seq": seq,
                }
            )
        elif tag == "text":
            # 各段 (字串, 字級, 粗體)，含 <tspan> 的局部字級
            size = num(inh["font-size"], 16)
            mono = tokens.is_mono(inh.get("font-family"))
            segs = (
                [(el.text, size, bold(inh["font-weight"]))]
                if el.text and el.text.strip()
                else []
            )
            for child in el:
                if local(child.tag) == "tspan" and child.text:
                    ca = attrs(child)
                    colors.update(filter(None, (hex_color(ca.get(k)) for k in COLOR_ATTRS)))
                    segs.append(
                        (
                            child.text,
                            num(ca.get("font-size"), size),
                            bold(ca.get("font-weight", inh["font-weight"])),
                        )
                    )
                if child.tail and child.tail.strip():
                    segs.append((child.tail, size, bold(inh["font-weight"])))
            if segs:
                w = sum(width(*s, mono=mono) for s in segs)
                x, y = num(a.get("x")), num(a.get("y"))
                x0 = x - {"middle": w / 2, "end": w}.get(inh["text-anchor"], 0)
                texts.append(
                    {
                        "label": " ".join("".join(el.itertext()).split()),
                        "fill": hex_color(inh.get("fill")),
                        "x0": x0,
                        "x1": x0 + w,
                        "w": w,
                        "y0": y - 0.88 * size,
                        "y1": y + 0.12 * size,
                        "size": size,
                        "sub_sizes": {s[1] for s in segs[1:]} - {size},
                        "seq": seq,
                    }
                )
            return  # tspan 已在上面處理
        for child in el:
            walk(child, inh)

    walk(
        root,
        {
            "font-size": "16",
            "font-weight": "400",
            "text-anchor": "start",
            "opacity": 1.0,
        },
    )
    return texts, rects, colors


def detect_mode(card_fill, colors):
    """卡片底色屬於哪一套；都不是時取用到的顏色較多落在其中的那套。"""
    for mode in tokens.MODES:
        pal = tokens.palette(mode)
        if card_fill in {pal[k] for k in tokens.NEUTRAL_BG}:
            return mode, True
    hits = {m: len(colors & set(tokens.palette(m).values())) for m in tokens.MODES}
    return max(hits, key=hits.get), False


def allowed_text(base_names):
    """底色 (token 名集合) 上可用的字色 token；None 表示不限 (只看對比)。"""
    if base_names & set(tokens.NEUTRAL_BG):
        ok = {"ink", "ink-2", "muted"}
        if base_names & set(tokens.SURFACES):
            ok |= set(tokens.HUES)
        return ok, "中性底"
    for n in base_names:
        if n.endswith("-soft") and n[:-5] in tokens.HUES:
            return {"ink", "ink-2", n[:-5]}, f"淡色 {n}"
    if base_names & (set(tokens.HUES) | {"muted", "ink"}):
        return {"on-tone"}, "實色"
    return None, ""


def unsupported(root):
    """class、data-、<style>、transform 各出現幾次。"""
    found = {}
    for el in root.iter():
        names = [local(k) for k in attrs(el)]
        kinds = ["<style>"] if local(el.tag) == "style" else []
        kinds += ["class" for n in names if n == "class"]
        kinds += ["data-" for n in names if n.startswith("data-")]
        kinds += ["transform" for n in names if n.lower().endswith("transform")]
        for k in kinds:
            found[k] = found.get(k, 0) + 1
    return found


def check_file(path, with_mode=False):
    """回傳 (主題, 登記內容, 問題清單)；with_mode 時再加上亮暗。"""
    issues = []
    root = ET.parse(path).getroot()
    for k, n in unsupported(root).items():
        issues.append(f"不支援的寫法 {k} ({n} 處)：改成元素屬性")
    vb = [num(v) for v in root.get("viewBox", f"0 0 {MAX_WIDTH} 360").replace(",", " ").split()]
    ox, card_w = vb[0], vb[2]  # viewBox 的原點 x 與寬
    shown_w = num(root.get("width"), card_w)
    if max(card_w, shown_w) > MAX_WIDTH:
        issues.append(f"圖寬 {max(card_w, shown_w):g} 超過上限 {MAX_WIDTH}：調寬度、換排法或拆圖")
    texts, rects, colors = collect(root)
    is_card = lambda r: r["x"] <= ox + 2 and r["w"] >= card_w - 4
    cards = [r for r in rects if is_card(r)]
    card_fill = cards[0]["fill"] if cards else None
    mode, card_ok = detect_mode(card_fill, colors)
    pal = tokens.palette(mode)
    name_of = lambda c: set(tokens.names_for(mode, c))
    topic, entries, registered = parse_desc(root, pal)
    add = lambda msg, t, n=24: issues.append(f"{msg}：「{t['label'][:n]}」")

    if not card_ok:
        issues.append(f"卡片底色 {card_fill} 不是 tokens 的中性底 (依其他顏色判斷為 {mode})")
    card = card_fill if card_ok else pal["bg-soft"]

    for t in texts:
        # 上標字級 (所屬字號 × sup-ratio) 只用在 <tspan>
        bad = sorted(
            {t["size"]} - FONT_SIZES
            | {s for s in t["sub_sizes"] if s not in FONT_SIZES and round(s, 2) not in SUP_SIZES}
        )
        if bad:
            add(f"字級 {', '.join(f'{s:g}' for s in bad)} 不在 tokens 的圖字號內", t)
    for t in texts:
        if t["size"] == TITLE_SIZE and t["w"] > TITLE_MAX_EM * TITLE_SIZE:
            add(f"標題過長 (約 {t['w'] / TITLE_SIZE:.0f} 字寬)", t, None)
    hue_hex = {pal[h] for h in tokens.HUES} | {pal[h + "-soft"] for h in tokens.HUES}
    for c in sorted(colors):
        if c not in pal.values():
            issues.append(f"顏色 {c} 不是 tokens 的 {mode} 色")
        elif c in hue_hex and c not in registered:
            issues.append(f"顏色 {c} ({'/'.join(sorted(name_of(c)))}) 沒有登記在 <desc>")
    for t in texts:  # 8 是圓角與字寬估算的誤差，不是邊距規定
        if t["x0"] < ox + 8 or t["x1"] > ox + card_w - 8:
            add("文字超出卡片", t)

    inner = [r for r in rects if not is_card(r)]
    line_fills = {}  # 方塊用線的 token 當填色：色碼 → 幾個
    for r in inner:
        names = name_of(r["fill"]) if r["fill"] and r["alpha"] > 0 else set()
        if names and names <= set(LINE_TOKENS):
            line_fills[r["fill"]] = line_fills.get(r["fill"], 0) + 1
    for c, n in sorted(line_fills.items()):
        issues.append(
            f"方塊填色 {c} ({'/'.join(sorted(name_of(c)))}，{n} 處) 是線的顏色：中性實色用 muted，淺的中性用 bg、bg-muted、bg-deep"
        )

    # 框內文字：包住文字中心點的框 (卡片本身除外)
    for t in texts:
        cx, cy = (t["x0"] + t["x1"]) / 2, (t["y0"] + t["y1"]) / 2
        hits = [
            r
            for r in inner
            if r["x"] <= cx <= r["x"] + r["w"] and r["y"] <= cy <= r["y"] + r["h"]
        ]
        if hits:  # 寬度對照最小的框 (含只有外框的框)
            rw = min(hits, key=lambda r: r["w"] * r["h"])["w"]
            if t["w"] > rw:  # 留白多寡由看圖判斷，這裡只查超出
                add(
                    f"框內文字溢出 ({t['w']:.0f} / 框寬 {rw:.0f})",
                    t,
                )
        base = bg = card
        for r in hits:  # rects 已依繪製順序
            if r["fill"] and r["alpha"] > 0 and r["seq"] < t["seq"]:
                bg = r["fill"] if r["alpha"] >= 1 else blend(r["fill"], r["alpha"], bg)
                base = r["fill"] if r["alpha"] >= 1 else base
        shown = base if bg == base else f"{base} 疊色後 {bg}"
        if not t["fill"]:
            add("沒有指定字色", t)
            continue
        ok, kind = allowed_text(name_of(base))
        tname = name_of(t["fill"])
        if ok is not None and not (tname & ok):
            add(
                f"{kind} {shown} 上的字只能用 {'、'.join(sorted(ok))} (目前 {'/'.join(sorted(tname)) or t['fill']})",
                t,
            )
        elif contrast(t["fill"], bg) < MIN_CONTRAST:
            add(
                f"字色 {t['fill']} 對底色 {shown} 對比不足 ({contrast(t['fill'], bg):.2f}，至少 {MIN_CONTRAST})",
                t,
            )

    for i, a in enumerate(texts):
        for b in texts[i + 1 :]:
            if (
                a["x0"] < b["x1"]
                and b["x0"] < a["x1"]
                and a["y0"] < b["y1"]
                and b["y0"] < a["y1"]
            ):
                issues.append(f"文字重疊：「{a['label'][:16]}」與「{b['label'][:16]}」")
    for t in texts:
        for msg in paren_issues(t["label"]):
            add(msg, t)
    issues += token_issues(root)
    if with_mode:
        return topic, entries, issues, mode
    return topic, entries, issues


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("svg", nargs="+", help="要檢查的 SVG；同主題的圖一起給才會比對登記")
    paths = ap.parse_args().svg
    topics, failed = {}, False
    for p in paths:
        try:
            topic, entries, issues, mode = check_file(p, with_mode=True)
        except (OSError, ET.ParseError) as e:
            print(f"✗ {p}\n  - 讀不到或不是 SVG：{e}")
            failed = True
            continue
        if topic:
            topics.setdefault(topic, []).append((p, entries, mode))
        failed |= bool(issues)
        print(f"{'✗' if issues else '✓'} {p}")
        for i in issues:
            print(f"  - {i}")

    # 同主題登記一致：只比對同名的項目的色調家族，某張圖沒有該項不算錯
    for topic, items in topics.items():
        for k in sorted(set().union(*(e for _, e, _m in items))):
            families = {}  # 家族 → {內容: [檔名]}
            for p, e, m in items:
                if k in e:
                    fam = families.setdefault(entry_family(e[k], m), {})
                    fam.setdefault(e[k], []).append(os.path.basename(p))
            if len(families) > 1:
                failed = True
                print(f"✗ 主題「{topic}」的登記不一致：{k}")
                for values in families.values():
                    for v, files in values.items():
                        print(f"  - {v}：{', '.join(files)}")
        failed |= hue_conflicts(topic, items)
    sys.exit(1 if failed else 0)


def hue_conflicts(topic, items):
    """同主題色調一義：同一個色調 token 在兩張圖登記給的項目沒有交集時列出。"""
    uses = {}  # 色調 token → [(檔名, {項目})]
    for p, entries, mode in items:
        per = {}
        for k, v in entries.items():
            for h in entry_hues(v, mode):
                per.setdefault(h, set()).add(k)
        for h, names in per.items():
            uses.setdefault(h, []).append((os.path.basename(p), names))
    bad = False
    for h, rows in sorted(uses.items()):
        for i, (fa, na) in enumerate(rows):
            clash = [(fb, nb) for fb, nb in rows[i + 1 :] if not (na & nb)]
            if clash:
                bad = True
                print(f"✗ 主題「{topic}」裡 {h} 代表不同的意思：")
                print(f"  - {'、'.join(sorted(na))}：{fa}")
                for fb, nb in clash:
                    print(f"  - {'、'.join(sorted(nb))}：{fb}")
                break
    return bad


if __name__ == "__main__":
    main()
