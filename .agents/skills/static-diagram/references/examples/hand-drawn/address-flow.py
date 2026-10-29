#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""手畫範例：方塊 + 箭頭流程，用 chart.Canvas 畫，輸出亮暗兩張到本資料夾。

用法：uv run references/examples/hand-drawn/address-flow.py [OUTDIR]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import chart  # noqa: E402

SPEC = {
    "name": "address-flow",
    "topic": "手畫範例",
    "title": "位址怎麼換成實體位址",
    "subtitle": "TLB miss 時才走 page table",
}
MEANINGS = [("hit 的路", "blue"), ("miss 的路 (多花時間)", "amber")]
W = 640
BOX_W, BOX_H = 120, 44
COL = [40, 260, 480]  # 三欄方塊的左緣：左右邊距 = chart.MARGIN
ROW_GAP = 64  # 兩列方塊之間 (留給箭頭與標籤)


def layout(_step):
    ty, sub, top = chart.head(SPEC, W)
    r1 = top + 8
    r2 = r1 + BOX_H + ROW_GAP
    legend = [("arrow", hue, label) for label, hue in MEANINGS]  # 圖例樣本和實物同形：箭頭
    ly, _, H = chart.foot(r2 + BOX_H, len(chart.legend_lines(legend, W)), [])
    return {"W": W, "H": H, "ty": ty, "sub": sub, "r1": r1, "r2": r2, "legend": legend, "ly": ly}


def render(g, _step, mode):
    r1, r2 = g["r1"], g["r2"]
    cv = chart.Canvas(mode, W, g["H"])
    cv.open([f"palette (色彩登記，主題：{SPEC['topic']})"] + [f"{label}: {hue}" for label, hue in MEANINGS])
    cv.markers(["line-strong"] + [hue for _, hue in MEANINGS])
    cv.head(SPEC, g["ty"], g["sub"])

    mid1, mid2 = r1 + BOX_H / 2, r2 + BOX_H / 2
    tlb_cx = COL[1] + BOX_W / 2
    # 線先畫，方塊蓋住線頭 (design-principles/references/style.md「形狀與線寬」的疊放順序)
    cv.line([(COL[0] + BOX_W, mid1), (COL[1], mid1)], arrow=True)
    cv.line([(COL[1] + BOX_W, mid1), (COL[2], mid1)], "blue", arrow=True)
    cv.line([(tlb_cx, r1 + BOX_H), (tlb_cx, r2)], "amber", arrow=True)
    walk_x = COL[2] + BOX_W / 2
    cv.line([(COL[1] + BOX_W, mid2), (walk_x, mid2), (walk_x, r1 + BOX_H)], "amber", arrow=True)

    for x, y, name in [(COL[0], r1, "虛擬位址"), (COL[1], r1, "TLB"), (COL[2], r1, "實體位址"), (COL[1], r2, "page table")]:
        cv.rect(x, y, BOX_W, BOX_H, fill="bg", stroke="line-strong")
        cv.text(x + BOX_W / 2, chart.mid_baseline(y + BOX_H / 2, "label"), name, "label", "ink", anchor="middle")

    # 連線標籤只寫關係，用箭頭的色
    cv.text(COL[1] + BOX_W + 12, mid1 - 8, "hit", "text", "blue")
    cv.text(tlb_cx + 8, (r1 + BOX_H + r2) / 2 + 4, "miss", "text", "amber")
    cv.text(COL[1] + BOX_W + 12, mid2 - 8, "walk", "text", "amber")

    cv.legend(g["legend"], W, g["ly"])
    return cv.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    outdir = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent
    sys.exit(1 if chart.run(SPEC["name"], 1, outdir, layout, render, "縮小 COL 的欄距或 BOX_W") else 0)


if __name__ == "__main__":
    main()
