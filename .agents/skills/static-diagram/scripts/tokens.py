"""設計數值的唯一來源：讀 design-principles/assets/tokens.json，給 chart、產生器與 check.py 共用。

用法 (Python)：sys.path.insert(0, "<skill>/scripts"); from tokens import F, R, S, …
- palette("light") → {token 名: 色碼}；names_for(mode, 色碼) → token 名
- F：圖的字號角色 {"title" | "label" | "text" | "note": {"size", "weight"}}
- R、S：radius、stroke 的 token 值；DASH {"dashed", "dotted"}：stroke-dasharray 值 (dotted 配 stroke-linecap="round")
- SANS、MONO：SVG font-family 屬性值；NUM：數字的字型設定
- DIM：淡化的不透明度 (motion.dim-opacity)
- HUES、SUP_RATIO、MODES
- RING、FIT：不在 tokens.json 的數值，出處寫在定義旁
- ring_radius(rx, gap) → 外加在圓角 rx 的元素外、相距 gap 的外圈用的圓角 (radius token)

tokens.json 的位置由本 skill 資料夾推得：`../design-principles/assets/tokens.json`。
環境變數 DESIGN_TOKENS 可指定其他路徑。本檔不寫色碼；數值只有 RING、FIT 兩個。
"""

import json
import os
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
PATH = Path(
    os.environ.get("DESIGN_TOKENS")
    or SKILL_DIR.parent / "design-principles" / "assets" / "tokens.json"
)
if not PATH.is_file():
    raise SystemExit(f"找不到 tokens.json：{PATH} (需要 design-principles skill，或設定 DESIGN_TOKENS)")

T = json.loads(PATH.read_text(encoding="utf-8"))
MODES = ("light", "dark")
HUES = list(T["hues"])
F = T["type"]["figure"]
SUP_RATIO = T["type"]["sup-ratio"]
R = T["radius"]
S = T["stroke"]
DASH = T["dash"]
DIM = T["motion"]["dim-opacity"]
NUM = T["font"]["num"]

RING = 3  # 這一步新增的外圈離元素的距離 (style.md「動態」只定外框用 emphasis 線寬，距離由本 skill 定)
# 固定寬的框裡，文字最多佔框寬的比例：style.md「防溢出」的 90%，再留一點給估算偏差。
FIT = 0.88

NEUTRAL_BG = ("bg-page", "bg", "bg-soft", "bg-muted", "bg-deep")  # 中性的底色 (免登記)
SURFACES = ("bg-page", "bg", "bg-soft", "bg-muted")  # 色調可當字色的底


def palette(mode):
    """{token 名: 色碼 (小寫)}。"""
    return {k: v[mode].lower() for k, v in T["color"].items()}


def names_for(mode, hex_color):
    """色碼對應的所有 token 名。"""
    return [k for k, v in palette(mode).items() if v == hex_color]


def ring_radius(rx, gap):
    """最接近同心圓角 rx + gap 的 radius token (等距取大的)；膠囊仍是 pill。"""
    if rx >= R["pill"]:
        return R["pill"]
    want = rx + gap
    return min((v for k, v in R.items() if k != "pill"), key=lambda v: (abs(v - want), -v))


def font_family(kind):
    """SVG font-family 屬性值 (內層用單引號)。"""
    names = T["font"][kind]
    return ", ".join(f"'{n}'" if " " in n else n for n in names)


def is_mono(family):
    """font-family 屬性值的第一個字族是否為 tokens 的 mono。"""
    first = (family or "").split(",")[0].strip().strip("'\"")
    return first == T["font"]["mono"][0]


SANS, MONO = font_family("sans"), font_family("mono")
