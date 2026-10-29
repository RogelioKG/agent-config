#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["cairosvg", "pillow"]
# ///
"""把 SVG 渲染成 PNG 以便目視檢查。

用法：
  uv run scripts/render.py a.svg [b.svg ...] [--scale 1.5] [--crop x0,y0,x1,y1] [--sheet out.png] [--outdir DIR]

- PNG 一律寫到 --outdir (預設是系統暫存目錄下的 svg-preview/)，不會留在筆記資料夾。
- 預覽時把字型換成容器內有的 'Noto Sans CJK TC'；交付的 SVG 不會被修改。
- --crop 以 SVG 座標裁切 (自動乘上 scale)，用來放大檢查擁擠處。
- --sheet 把多張圖直向拼成一張縮圖，用來比對跨圖用色是否一致。
"""
import argparse
import os
import re
import tempfile

import cairosvg
from PIL import Image


def render(path, scale, outdir):
    svg = open(path, encoding="utf-8").read()
    svg = re.sub(r'font-family="[^"]*"', "font-family=\"'Noto Sans CJK TC',sans-serif\"", svg)
    out = os.path.join(outdir, os.path.splitext(os.path.basename(path))[0] + ".png")
    cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=out, scale=scale)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--scale", type=float, default=1.5)
    ap.add_argument("--crop")
    ap.add_argument("--sheet", help="拼圖的檔名，寫在 outdir 內")
    ap.add_argument("--outdir", default=os.path.join(tempfile.gettempdir(), "svg-preview"))
    a = ap.parse_args()

    os.makedirs(a.outdir, exist_ok=True)
    outs = [render(f, a.scale, a.outdir) for f in a.files]
    print(*outs, sep="\n")
    if a.crop:
        box = [int(float(v) * a.scale) for v in a.crop.split(",")]
        for o in outs:
            c = os.path.splitext(o)[0] + "-crop.png"
            Image.open(o).crop(box).save(c)
            print(c)
    if a.sheet:
        ims = [Image.open(o) for o in outs]
        w, h = max(i.width for i in ims), sum(i.height + 20 for i in ims)
        sheet = Image.new("RGB", (w, h), "white")
        y = 0
        for i in ims:
            sheet.paste(i, (0, y))
            y += i.height + 20
        sheet_path = os.path.join(a.outdir, os.path.basename(a.sheet))
        sheet.resize((w // 2, h // 2)).save(sheet_path)
        print(sheet_path)


if __name__ == "__main__":
    main()
