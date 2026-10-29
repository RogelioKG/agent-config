#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""從 assets/tokens.json 產生 CSS custom property。

用法：uv run scripts/css.py [選項]

選項：
- --light 選擇器：亮色與共用變數寫在這裡 (預設 `:root`)
- --dark 選擇器：暗色寫在這裡 (預設 `.dark`)；可傳選擇器清單 (例：`:root[data-theme="dark"]`)
- --media：另外輸出 `@media (prefers-color-scheme: dark)` 區塊
- --media-selector 選擇器：media 區塊裡套暗色的選擇器 (預設同 --light；例：`:root:not([data-theme="light"])`)
- --prefix 前綴：加在每個變數名前 (例：`dp-` → `--dp-ink`)
- --rem：字號以 rem 輸出 (1rem = 16px)
- --numbered：另外把圖的四個字號角色依序輸出成 `--fs-1` ~ `--fs-4` (title、label、text、note)
- --tokens 路徑：tokens.json 的位置

輸出的變數 (以下省略前綴)：
- 顏色、效果：`--<token>`，亮暗各一組
- 字型：`--sans`、`--mono`、`--num` (數字讀數的字族)、`--num-weight`
- 字號：`--fs-<figure|page>-<角色>`，另有 `--fw-…` (字重)、`--lh-…` (行高)、`--ls-…` (字距)、`--ff-…` (字族，只有指定時)、`--fs-…-narrow`
- 上標比例 `--sup-ratio`；圓角 `--radius-<名>`；線寬 `--stroke-<名>`
- 虛線樣式 `--dash-<名>`：線段與間隙的長度，不帶單位 (例：`--dash-dashed: 4 3`)，給 SVG 的 `stroke-dasharray`
- 狀態 `--disabled-opacity`；動態 `--ease-<名>`、`--dur-<名>` (s)、`--pop-from-scale`、`--rise-distance`、`--dim-opacity`
色碼與數值只寫在 tokens.json；要用的一方由本腳本產生，不手抄。
"""

import argparse
import json
from pathlib import Path


def font(names):
    return ", ".join(f'"{n}"' if " " in n else n for n in names)


def block(selector, lines, indent=""):
    body = "".join(f"{indent}  {ln}\n" for ln in lines)
    return f"{indent}{selector} {{\n{body}{indent}}}\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--light", default=":root")
    p.add_argument("--dark", default=".dark")
    p.add_argument("--media", action="store_true")
    p.add_argument("--media-selector")
    p.add_argument("--prefix", default="")
    p.add_argument("--rem", action="store_true")
    p.add_argument("--numbered", action="store_true")
    p.add_argument("--tokens", default=Path(__file__).resolve().parent.parent / "assets/tokens.json")
    a = p.parse_args()
    t = json.loads(Path(a.tokens).read_text())
    pre = "--" + a.prefix

    def size(px):
        return f"{px / 16:g}rem" if a.rem else f"{px:g}px"

    def themed(mode):
        out = [f"{pre}{k}: {v[mode]};" for k, v in t["color"].items()]
        out += [f"{pre}{k}: {v[mode]};" for k, v in t["effect"].items()]
        out.append(f"color-scheme: {mode};")
        return out

    f = t["font"]
    shared = [
        f"{pre}sans: {font(f['sans'])};",
        f"{pre}mono: {font(f['mono'])};",
        f"{pre}num: var({pre}{f['num']['family']});",
        f"{pre}num-weight: {f['num']['weight']};",
    ]
    for group in ("figure", "page"):
        for role, v in t["type"][group].items():
            key = f"{group}-{role}"
            shared.append(f"{pre}fs-{key}: {size(v['size'])};")
            if "size-narrow" in v:
                shared.append(f"{pre}fs-{key}-narrow: {size(v['size-narrow'])};")
            shared.append(f"{pre}fw-{key}: {v['weight']};")
            if "line-height" in v:
                shared.append(f"{pre}lh-{key}: {v['line-height']};")
            if "letter-spacing" in v:
                shared.append(f"{pre}ls-{key}: {v['letter-spacing']};")
            if "family" in v:
                shared.append(f"{pre}ff-{key}: var({pre}{v['family']});")
    if a.numbered:
        for i, role in enumerate(("title", "label", "text", "note"), 1):
            shared.append(f"{pre}fs-{i}: var({pre}fs-figure-{role});")
    shared.append(f"{pre}sup-ratio: {t['type']['sup-ratio']};")
    shared += [f"{pre}radius-{k}: {v}px;" for k, v in t["radius"].items()]
    shared += [f"{pre}stroke-{k}: {v}px;" for k, v in t["stroke"].items()]
    shared += [f"{pre}dash-{k}: {v};" for k, v in t["dash"].items()]
    shared += [f"{pre}{k}: {v};" for k, v in t["state"].items()]
    m = t["motion"]
    shared += [f"{pre}{k}: {m[k]};" for k in ("ease-enter", "ease-draw")]
    shared += [f"{pre}dur-{k}: {v}s;" for k, v in m["duration"].items()]
    shared += [
        f"{pre}pop-from-scale: {m['pop-from-scale']};",
        f"{pre}rise-distance: {m['rise-distance']}px;",
        f"{pre}dim-opacity: {m['dim-opacity']};",
    ]

    print(block(a.light, shared + themed("light")))
    print(block(a.dark, themed("dark")))
    if a.media:
        inner = block(a.media_selector or a.light, themed("dark"), indent="  ")
        print("@media (prefers-color-scheme: dark) {\n" + inner + "}\n")


if __name__ == "__main__":
    main()
