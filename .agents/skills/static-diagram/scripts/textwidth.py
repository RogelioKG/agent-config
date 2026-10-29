#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""估算文字寬度 (SVG 單位)，用來計算座標、避免文字溢出或互相重疊。

命令列：uv run scripts/textwidth.py <字級> <regular|bold|mono> <文字>
        uv run scripts/textwidth.py 15 bold "Cylinder：選一個半徑"
Python： sys.path.insert(0, "<skill>/scripts"); from textwidth import width
         width("文字", 14, bold=True)
         width("0x1c40", 13, mono=True)

依字元分類套固定字寬 (em) 相加，不讀字型檔：
- 全形 (East Asian Width 為 W、F) 1 em；sans 另把非 ASCII 的 A (→、…、× 等，各字型寬窄不一) 也算 1 em。
- 半形：mono 一律 MONO_ADVANCE；sans 依 SANS 分類，bold 乘 BOLD。
sans 的分類值以 Noto Sans CJK TC 實測校準，校準字串都估得偏寬 (英數典型約 +5%、最多約 +16%，中文相同)。
讀者的字型可能更寬，防溢出的上限見 design-principles/references/style.md「防溢出」。
"""

import argparse
import sys
import unicodedata

MONO_ADVANCE = 0.6  # 等寬字的半形字寬 (em)：JetBrains Mono、Noto Sans Mono 都是 600/1000
SANS = (
    (" ijlI|.,:;'", 0.30),  # 窄
    ("ftr-!/\\()[]{}", 0.40),  # 次窄
    ("mwMW%@", 0.95),  # 寬
    ("ABCDEFGHJKLNOPQRSTUVXYZ&", 0.65),  # 其餘大寫
)
SANS_DEFAULT = 0.58  # 其餘小寫、數字與符號
BOLD = 1.07  # bold 的半形字寬倍數 (全形不變)


def _em(c, bold, mono):
    eaw = unicodedata.east_asian_width(c)
    if eaw in "WF" or (not mono and eaw == "A" and not c.isascii()):
        return 1.0
    if mono:
        return MONO_ADVANCE
    em = next((v for chars, v in SANS if c in chars), SANS_DEFAULT)
    return em * BOLD if bold else em


def width(text, size, bold=False, mono=False):
    return sum(_em(c, bold, mono) for c in text) * float(size)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("size", type=float, help="字級 (px)")
    ap.add_argument("style", choices=("regular", "bold", "mono"), help="字重或字族")
    ap.add_argument("text", nargs="+", help="要量的文字 (多個參數以空白相接)")
    a = ap.parse_args()
    print(round(width(" ".join(a.text), a.size, a.style == "bold", a.style == "mono"), 1))


if __name__ == "__main__":
    main()
