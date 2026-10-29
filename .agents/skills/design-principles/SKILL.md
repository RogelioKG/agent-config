---
name: "design-principles"
description: "Use when explicitly named (e.g. /design-principles), or when deciding how a diagram, figure, or document page should look: choosing an infographic form, layout, colour, type, or the light/dark palette."
license: MIT
---

# 設計原則

圖與文件版面共用的設計、美學與 infographic 原則，以及亮暗兩套色票。只講看起來該怎樣、為什麼，不講怎麼產出。

## 參考檔

- `references/principles.md`：目標、格式塔、編碼、文字、內容，與交付前清單。每張圖都照它
- `references/style.md`：色票角色、版面數值、元件與頁面、動態，與同主題一致性。決定長相時讀
- `references/forms/`：各形式專屬的規則。`principles.md` 與 `style.md` 全部照用，這些檔只寫該形式多出來的部分
    - `catalog.md`：依問題的形狀選形式，與各形式的畫法。動手前讀
    - `memory-layout.md`：bit 欄位、暫存器、descriptor、struct 排列、table 展開。畫這類圖時讀
    - `interactive.md`：讀者要動手才看得懂時，互動的原則、從問題推出版面與佔位圖。做互動圖時讀

### 優先順序

- 形式檔 (`references/forms/`) 的條文優先於 `principles.md` 與 `style.md` 的通則；推翻通則的條文會寫明推翻哪一條。
- 通則之間，格式塔 (`principles.md`「1. 格式塔」) 優先於其他規則。

## 色票與工具

- `assets/tokens.json`：色彩、效果、字型、字號、圓角、線寬、虛線、狀態、動態參數的唯一來源。文件只用 token 名指稱
- `scripts/css.py`：產生 CSS custom property (`uv run scripts/css.py --help`)
- `scripts/contrast.py`：檢查兩套色票的文字對比 (含行內連結)、focus 對比與色調可辨度
- `scripts/preview.py`：產生亮暗並排的預覽頁 (色票、對比、字號、示意小圖)，輸出路徑由參數指定
- 改 `tokens.json` 後跑 `contrast.py` (修到 OK) 和 `preview.py` (目視確認)
