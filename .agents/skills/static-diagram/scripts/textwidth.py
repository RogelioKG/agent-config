#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""量測文字寬度 (SVG 單位)，用來計算座標、避免文字溢出或互相重疊。

命令列：uv run scripts/textwidth.py 15 bold "Cylinder：選一個半徑"
Python： sys.path.insert(0, "<skill>/scripts"); from textwidth import width
         width("文字", 14, bold=True)  (呼叫端的 dependencies 要列 pillow)

量測用的是容器內的 Noto Sans CJK TC；讀者的字型可能較寬，防溢出的上限見 SKILL.md。
"""

import functools
import subprocess
import sys

from PIL import ImageFont

FAMILY = "Noto Sans CJK TC"


@functools.cache
def _font(bold):
    """以 100px 載入，量測時依字級等比換算，非整數字級也能量。"""
    path = subprocess.run(
        ["fc-match", "-f", "%{file}", FAMILY + (":bold" if bold else "")],
        capture_output=True,
        text=True,
    ).stdout
    if path.endswith(".ttc"):
        # .ttc 內含多個語系 (JP、KR、SC、TC…)，依名稱找出 TC，不寫死索引
        for i in range(16):
            try:
                f = ImageFont.truetype(path, 100, index=i)
            except OSError:
                break
            if f.getname()[0] == FAMILY:
                return f
    return ImageFont.truetype(path, 100)


def width(text, size, bold=False):
    return _font(bold).getlength(text) * float(size) / 100


if __name__ == "__main__":
    size, weight, text = float(sys.argv[1]), sys.argv[2], " ".join(sys.argv[3:])
    print(round(width(text, size, weight == "bold"), 1))
