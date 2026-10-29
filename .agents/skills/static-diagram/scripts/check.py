#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""檢查 SVG 是否符合 SKILL.md 的規則，列出需要修正的地方。

用法：uv run scripts/check.py a.svg [b.svg ...]

檢查項目見 SKILL.md「3. 流程」第 2 步，數值對應下方常數。實作上的判定：
- 底色：文字之前最後畫的不透明填色方塊 (沒有就是卡片底)；只有外框的框、圖樣不算。
  之後疊上的半透明疊色不改底色，只在算對比時和底色合成。
- 括號：英數字緊接括號分不出是程式碼呼叫還是說明，不檢查，交給目視。
- 文字範圍以 textwidth.py 估算，只是近似。
沒有問題時結束碼為 0，否則為 1。
"""

import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET

from textwidth import width

# 與 SKILL.md 同步
FONT_SIZES = {9, 11, 12, 13, 14, 15, 16, 20}
TITLE_SIZE = 20
TITLE_MAX_EM = 13  # 標題寬度上限 (em)：references/principles.md 的標題字數，留一點給英數空白
FIT_RATIO = 0.9  # 框內文字寬度上限 (防溢出)
MIN_CONTRAST = 4.5
CARD, BORDER = "#1f2329", "#343a44"
MAIN_TEXT, SUB_TEXT, NOTE_TEXT, BOX_TEXT = "#ece8de", "#c9ced6", "#98a0ab", "#ffffff"
NOTE_FILLS = {"#2c313a"}  # 灰字可放的中性灰底 (另加卡片底)
BASE_COLORS = {
    CARD,
    BORDER,
    MAIN_TEXT,
    SUB_TEXT,
    NOTE_TEXT,
    BOX_TEXT,
    "#2c313a",
    "#3a404b",
    "#5c6470",
    "#6b7480",
}  # 免登記：卡片、文字色、中性灰
COLOR_ATTRS = ("fill", "stroke", "stop-color", "color")
INHERITED = (
    "font-size",
    "font-weight",
    "text-anchor",
    "fill",
    "fill-opacity",
)  # 子元素覆寫；opacity 逐層相乘

HEX = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")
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
        v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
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


def parse_desc(root):
    """回傳 (主題, {登記項: 內容}, 登記的顏色)。"""
    for el in root.iter():
        if local(el.tag) == "desc" and el.text:
            text = el.text.strip()
            m = re.search(r"主題[：:]\s*([^)）\n]+)", text)
            topic = m.group(1).strip() if m else None
            if topic and set(topic) <= {"_"}:  # 範本的空白欄
                topic = None
            entries = {}
            for line in text.splitlines()[1:]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    entries[k.strip()] = " ".join(v.split())
            return topic, entries, {hex_color(c) for c in HEX.findall(text)}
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
    bold = lambda w: w in ("700", "bold")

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
            segs = (
                [(el.text, size, bold(inh["font-weight"]))]
                if el.text and el.text.strip()
                else []
            )
            for child in el:
                if local(child.tag) == "tspan" and child.text:
                    ca = attrs(child)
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
                w = sum(width(*s) for s in segs)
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
                        "sizes": {size} | {s[1] for s in segs},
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


def check_file(path):
    """回傳 (主題, 登記內容, 問題清單)。"""
    issues = []
    root = ET.parse(path).getroot()
    card_w = num(root.get("viewBox", "0 0 900 360").split()[2])
    topic, entries, registered = parse_desc(root)
    texts, rects, colors = collect(root)
    add = lambda msg, t, n=24: issues.append(f"{msg}：「{t['label'][:n]}」")

    for t in texts:
        bad = sorted(s for s in t["sizes"] if s not in FONT_SIZES)
        if bad:
            add(f"字級 {', '.join(f'{s:g}' for s in bad)} 不在階層內", t)
    for t in texts:
        if t["size"] == TITLE_SIZE and t["w"] > TITLE_MAX_EM * TITLE_SIZE:
            add(f"標題過長 (約 {t['w'] / TITLE_SIZE:.0f} 字寬)", t, None)
    for c in sorted(colors - BASE_COLORS - registered):
        issues.append(f"顏色 {c} 沒有登記在 <desc>")
    for t in texts:  # 8 是圓角與字寬估算的誤差，不是邊距規定
        if t["x0"] < 8 or t["x1"] > card_w - 8:
            add("文字超出卡片", t)

    # 框內文字：包住文字中心點的框 (卡片本身除外)
    inner = [r for r in rects if not (r["x"] <= 2 and r["w"] >= card_w - 4)]
    for t in texts:
        cx, cy = (t["x0"] + t["x1"]) / 2, (t["y0"] + t["y1"]) / 2
        hits = [
            r
            for r in inner
            if r["x"] <= cx <= r["x"] + r["w"] and r["y"] <= cy <= r["y"] + r["h"]
        ]
        if hits:  # 寬度對照最小的框 (含只有外框的框)
            rw = min(hits, key=lambda r: r["w"] * r["h"])["w"]
            if t["w"] > rw * FIT_RATIO:
                add(
                    f"框內文字可能溢出 ({t['w']:.0f} / 框寬 {rw:.0f}，上限 {FIT_RATIO:.0%})",
                    t,
                )
        base = bg = CARD
        for r in hits:  # rects 已依繪製順序
            if r["fill"] and r["alpha"] > 0 and r["seq"] < t["seq"]:
                bg = r["fill"] if r["alpha"] >= 1 else blend(r["fill"], r["alpha"], bg)
                base = r["fill"] if r["alpha"] >= 1 else base
        shown = base if bg == base else f"{base} 疊色後 {bg}"
        if t["fill"] == NOTE_TEXT and base != CARD and base not in NOTE_FILLS:
            add(
                f"灰字只能放在卡片底或 {'、'.join(sorted(NOTE_FILLS))} 上 (目前底色 {shown})",
                t,
            )
        elif t["fill"] != NOTE_TEXT and base != CARD and t["fill"] != BOX_TEXT:
            add(
                f"方塊內的字要用白色 {BOX_TEXT} (目前 {t['fill'] or '未指定'}，底色 {shown})",
                t,
            )
        elif t["fill"] and contrast(t["fill"], bg) < MIN_CONTRAST:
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
    return topic, entries, issues


def main():
    paths = sys.argv[1:]
    if not paths:
        print(__doc__)
        sys.exit(2)
    topics, failed = {}, False
    for p in paths:
        topic, entries, issues = check_file(p)
        if topic:
            topics.setdefault(topic, []).append((p, entries))
        failed |= bool(issues)
        print(f"{'✗' if issues else '✓'} {p}")
        for i in issues:
            print(f"  - {i}")

    # 同主題登記一致
    for topic, items in topics.items():
        for k in sorted(set().union(*(e for _, e in items))):
            values = {}
            for p, e in items:
                values.setdefault(e.get(k, "(未登記)"), []).append(os.path.basename(p))
            if len(values) > 1:
                failed = True
                print(f"✗ 主題「{topic}」的登記不一致：{k}")
                for v, files in values.items():
                    print(f"  - {v}：{', '.join(files)}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
