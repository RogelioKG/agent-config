#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["resvg-py", "pillow"]
# ///
"""把 SVG 渲染成 PNG 以便目視檢查 (resvg，用系統已裝的字型)。

用法：
  uv run scripts/render.py a.svg [b.svg ...] [--scale 1.5] [--crop x0,y0,x1,y1] [--sheet out.png] [--outdir DIR]

- PNG 一律寫到 --outdir (預設是系統暫存目錄下的 svg-preview/)，不會留在 SVG 旁。
- 預覽時把 font-family 裡的泛用名 (sans-serif、monospace 等) 在原位置換成 PREVIEW_FALLBACK (各平台常見的字型)，字族順序與讀者相同；
  交付的 SVG 不會被修改。
- --crop 以 SVG 座標裁切 (自動乘上 scale)，用來放大檢查擁擠處。
- --sheet 把多張圖直向拼成一張縮圖，用來比對跨圖用色是否一致。
"""
import argparse
import os
import re
import sys
import tempfile

import resvg_py
from PIL import Image

# resvg 把泛用名只對應到固定的 Arial、Courier New，沒裝就不畫字：
# 泛用名在原位置換成各平台常見的字型，字族順序與讀者的瀏覽器相同
PREVIEW_FALLBACK = {
    "sans": ["Noto Sans CJK TC", "Source Han Sans TC", "Microsoft JhengHei", "PingFang TC", "WenQuanYi Micro Hei", "DejaVu Sans"],
    "mono": ["Noto Sans Mono", "DejaVu Sans Mono", "Liberation Mono", "Consolas", "Menlo", "Courier New"],
}
GENERIC = {"sans-serif": "sans", "system-ui": "sans", "monospace": "mono", "ui-monospace": "mono"}


def preview_font(m):
    families = []
    for n in (n.strip().strip("'\"") for n in m.group(1).split(",")):
        families += [f for f in PREVIEW_FALLBACK.get(GENERIC.get(n), [n]) if f not in families]
    return 'font-family="' + ", ".join(f"'{n}'" for n in families) + '"'


def render(path, scale, outdir):
    svg = open(path, encoding="utf-8").read()
    svg = re.sub(r'font-family="([^"]*)"', preview_font, svg)
    out = os.path.join(outdir, os.path.splitext(os.path.basename(path))[0] + ".png")
    with open(out, "wb") as f:
        f.write(bytes(resvg_py.svg_to_bytes(svg_string=svg, zoom=scale)))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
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
