#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""檢查 assets/tokens.json 亮暗兩套色票的對比與色調可辨度。

用法：uv run scripts/contrast.py [tokens.json] [--all]
(其他腳本可 import 本檔的 checks()、failed() 重用結果)

必過 (不過則結束碼 1)：
- 文字色 (ink、ink-2、muted) 在所有中性底 (bg-page、bg、bg-soft、bg-muted、bg-deep) 上 ≥ 4.5
- ink、ink-2 在每個色調的 soft 上 ≥ 4.5 (淡色方塊裡的字)
- 每個色調當文字色，在可放色調字的底 (bg-page、bg、bg-soft、bg-muted) 與自己的 soft 上 ≥ 4.5
- on-tone 在每個色調的實色、muted、ink 上 ≥ 4.5 (實色方塊、選中控制項裡的字)
- 行內連結 (emerald) 在頁面與卡片的底 (bg-page、bg、bg-soft、bg-muted) 上 ≥ 4.5
- focus 外框 (ink) 在所有中性底上 ≥ 3 (非文字)
- 色調兩兩的 CIEDE2000 色差 ≥ MIN_DE (類別色彼此可辨)
參考 (只印出)：線對底的對比、色調 soft 與 bg-soft 的色差、muted 在 soft 上的對比、行內連結與正文 (ink) 的對比 (不夠 3 時連結靠底線分辨)。
--all 印出每一組數值，否則只印不過的與摘要。
"""

import argparse
import json
import math
import sys
from pathlib import Path

MIN_TEXT = 4.5
MIN_UI = 3.0
MIN_DE = 17.0  # 六個色調都要達 AA 文字深度時，相鄰色相 (blue、violet、cyan) 可達的範圍
NEUTRALS = ("bg-page", "bg", "bg-soft", "bg-muted", "bg-deep")
SURFACES = ("bg-page", "bg", "bg-soft", "bg-muted")  # 可放色調字的底
FOCUS = "ink"
LINK = "emerald"  # style.md「頁面本身」的連結色
TEXTS = ("ink", "ink-2", "muted")


def rgb(c):
    return [int(c[i : i + 2], 16) / 255 for i in (1, 3, 5)]


def linear(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def luminance(c):
    r, g, b = (linear(v) for v in rgb(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def lab(c):
    r, g, b = (linear(v) for v in rgb(c))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > (6 / 29) ** 3 else t / (3 * (6 / 29) ** 2) + 4 / 29

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def de2000(c1, c2):
    L1, a1, b1 = lab(c1)
    L2, a2, b2 = lab(c2)
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cb**7 / (Cb**7 + 25**7)))
    a1p, a2p = a1 * (1 + G), a2 * (1 + G)
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360
    h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    if C1p * C2p == 0:
        dhp = 0.0
    else:
        dhp = h2p - h1p
        if dhp > 180:
            dhp -= 360
        elif dhp < -180:
            dhp += 360
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    if C1p * C2p == 0:
        hbp = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        hbp = (h1p + h2p) / 2
    else:
        hbp = (h1p + h2p + 360) / 2 if h1p + h2p < 360 else (h1p + h2p - 360) / 2
    T = (
        1
        - 0.17 * math.cos(math.radians(hbp - 30))
        + 0.24 * math.cos(math.radians(2 * hbp))
        + 0.32 * math.cos(math.radians(3 * hbp + 6))
        - 0.20 * math.cos(math.radians(4 * hbp - 63))
    )
    dTheta = 30 * math.exp(-(((hbp - 275) / 25) ** 2))
    Rc = 2 * math.sqrt(Cbp**7 / (Cbp**7 + 25**7))
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / math.sqrt(20 + (Lbp - 50) ** 2)
    Sc = 1 + 0.045 * Cbp
    Sh = 1 + 0.015 * Cbp * T
    Rt = -math.sin(math.radians(2 * dTheta)) * Rc
    return math.sqrt(
        (dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh)
    )


def checks(colors, hues, mode):
    """回傳一套色票的檢查結果 [(必過?, 說明, 數值, 門檻)]；門檻 None 表示只供參考。"""
    c = {k: v[mode] for k, v in colors.items()}
    out = []
    for t in TEXTS:
        for s in NEUTRALS:
            out.append((True, f"{t} on {s}", ratio(c[t], c[s]), MIN_TEXT))
    for h in hues:
        soft = f"{h}-soft"
        for t in ("ink", "ink-2"):
            out.append((True, f"{t} on {soft}", ratio(c[t], c[soft]), MIN_TEXT))
        for s in (*SURFACES, soft):
            out.append((True, f"{h} on {s}", ratio(c[h], c[s]), MIN_TEXT))
        out.append((True, f"on-tone on {h}", ratio(c["on-tone"], c[h]), MIN_TEXT))
    for f in ("muted", "ink"):
        out.append((True, f"on-tone on {f}", ratio(c["on-tone"], c[f]), MIN_TEXT))
    for s in SURFACES:
        out.append((True, f"link ({LINK}) on {s}", ratio(c[LINK], c[s]), MIN_TEXT))
    for s in NEUTRALS:
        out.append((True, f"focus ({FOCUS}) on {s}", ratio(c[FOCUS], c[s]), MIN_UI))
    for i, a in enumerate(hues):
        for b in hues[i + 1 :]:
            out.append((True, f"ΔE {a} / {b}", de2000(c[a], c[b]), MIN_DE))
    for ln in ("guide", "line", "line-strong"):
        out.append((False, f"{ln} on bg-soft", ratio(c[ln], c["bg-soft"]), None))
    for h in hues:
        out.append((False, f"ΔE {h}-soft / bg-soft", de2000(c[f"{h}-soft"], c["bg-soft"]), None))
        out.append((False, f"muted on {h}-soft", ratio(c["muted"], c[f"{h}-soft"]), None))
    out.append((False, f"link ({LINK}) vs ink", ratio(c[LINK], c["ink"]), None))
    return out


def failed(result):
    return [x for x in result if x[0] and x[2] < x[3]]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tokens", nargs="?", default=Path(__file__).resolve().parent.parent / "assets/tokens.json", help="tokens.json 的位置")
    ap.add_argument("--all", action="store_true", help="印出每一組數值")
    a = ap.parse_args()
    show_all = a.all
    path = Path(a.tokens)
    tokens = json.loads(path.read_text())
    total_bad = 0

    for mode in ("light", "dark"):
        result = checks(tokens["color"], tokens["hues"], mode)
        bad = failed(result)
        total_bad += len(bad)
        hard = [x for x in result if x[0]]
        worst_text = min((x for x in hard if x[3] == MIN_TEXT), key=lambda x: x[2])
        worst_de = min((x for x in hard if x[1].startswith("ΔE")), key=lambda x: x[2])
        print(f"== {mode}: {len(hard) - len(bad)}/{len(hard)} 通過")
        print(f"   最低文字對比 {worst_text[2]:.2f} ({worst_text[1]})；最小色調色差 ΔE {worst_de[2]:.1f} ({worst_de[1]})")
        for req, name, val, th in result:
            if (req and val < th) or show_all:
                tag = "FAIL" if req and val < th else ("ok  " if req else "info")
                print(f"   {tag} {name}: {val:.2f}" + (f" (≥ {th})" if th else ""))

    print("OK" if total_bad == 0 else f"{total_bad} 項未通過")
    sys.exit(1 if total_bad else 0)


if __name__ == "__main__":
    main()
