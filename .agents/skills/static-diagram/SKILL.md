---
name: "static-diagram"
description: "Use only when explicitly named (e.g. /static-diagram) to produce static infographic SVG files; never for other diagram requests."
license: MIT
---

# 靜態 Infographic SVG

成品是獨立的 SVG 檔，每一步亮暗各一張。本 skill 只管媒介：檔案格式、怎麼產出、檢查與輸出。

## 設計邏輯 → design-principles

設計規則讀 `../design-principles/SKILL.md` 與它列的參考檔。本 skill 點名的：

- `design-principles/references/forms/catalog.md`：選形式
- `design-principles/references/forms/memory-layout.md`：`memory_layout.py` 照它畫
- `design-principles/assets/tokens.json`：產生器與 check.py 讀的色彩與數值

## 選產出方式

依 `design-principles/references/forms/catalog.md` 選好形式後，有產生器就用產生器，沒有才手畫。

| 形式 | 產生器 |
|---|---|
| memory layout：bit 視角、struct、指標 | `scripts/memory_layout.py` |
| 目錄樹 | `scripts/dir_tree.py` |
| 時序圖 | `scripts/sequence.py` |
| 其他形式 | 手畫 (`references/hand-drawn.md`) |

- 指令一律 `uv run scripts/<產生器>.py spec.json OUTDIR`。spec 格式見 `uv run scripts/<產生器>.py --help`。
- `memory_layout.py` 沒有逐 bit 值、拆段重組、table 與展開、版本差異：要畫這些時手畫。
- 手畫的流程、`chart.Canvas` 能畫什麼與範例，見 `references/hand-drawn.md`。
- 新增產生器：
  - 時機：同一種形式要手畫第二次時，改寫成產生器。
  - 讀 spec 與排版，提供 `layout(step)` 與 `render(geo, step, mode)`，交給 `chart.run` 輸出。介面見 `scripts/chart.py` 開頭的 docstring。
  - 數值從 `scripts/tokens.py` 取；卡片、標題、圖例、圖底用 `chart` 的。這種形式自己的間距 (列距、縮排等) 寫在產生器裡。
  - 寫完加進上表，並在 `references/examples/` 放一份範例 (spec 與亮暗 SVG)，列進「範例」的表。

## spec

- 同主題的圖用同一個 `topic` 與同一份 `meanings` (`dir_tree.py` 是 `tags`)。主題的範圍見 `design-principles/references/style.md`「2. 同主題一致性」。
- spec (手畫時是腳本) 和輸出放一起；改圖時改它重產，不手改 SVG。

## 檔案格式與輸出

- 一張圖一個獨立 SVG，顏色直接寫 token 的色碼。
- 寬 (viewBox 與 width) 不超過 `design-principles/references/style.md`「尺寸」的上限，check.py 會查。
- 不用 `class`、`data-` 屬性、`<style>` 與 `transform` (check.py 會查)。
- `<desc>` 是 `design-principles/references/style.md`「2. 同主題一致性」的色彩登記。
  - 第一行 `palette (色彩登記，主題：<主題>)`，之後每行 `<項目>: <這張圖用到的 token 名…>` (例：`base: blue / blue-soft`)。
  - 用 token 名登記，亮暗兩張內容相同。
- 檔名：每一步亮暗各一張。
  - 只有一步：`<name>.<light|dark>.svg`
  - 兩步以上：`<name>.step<N>.<light|dark>.svg` (N 從 1 起)
- 放哪：使用者或交辦的一方指定的資料夾。沒有指定時放在要引用它的文件旁。
- 在文件裡引用。
  - 文件會跟著讀者的主題切換時，兩張一起用，依主題選一張。Markdown 與 HTML 用 `<picture>`：

    ```html
    <picture>
      <source srcset="<name>.dark.svg" media="(prefers-color-scheme: dark)">
      <img src="<name>.light.svg" alt="<這張圖回答的問題>">
    </picture>
    ```

  - 只有一種底色的地方 (不支援 `<picture>`、列印) 擇一引用 (`![<這張圖回答的問題>](<name>.light.svg)`)，選和底色相同的那套。
  - 文件有自己的引用方式時照文件的。

## 檢查

1. `uv run scripts/check.py a.svg …`，修到結束碼 0。產生器寫完每張會自動跑。
   - 只查對錯沒有爭議的項目，檢查項目、判定方式與限制見 `--help`。
   - 同主題的圖一起列進來才會比對配色登記。
2. `uv run scripts/render.py a.svg …` 渲染 PNG 目視，亮暗都看；看的項目是 `design-principles/references/principles.md`「5. 交付前清單」。參數 (局部放大、拼圖比對) 見 `--help`。

## 技術備忘

- Unicode 上標常缺字 → `<tspan dy="-6">`，字號是所屬字號 × `sup-ratio` (check.py 只在 `<tspan>` 允許這個字級)。
- tokens 的字型缺字 (例：`⋮`) → 用圖形畫。
- 腳本要在 Windows、Linux、macOS 都能跑：只依賴 uv 與有三平台 wheel 的套件，不呼叫系統指令。
- 置中的文字用 `text-anchor="middle"`，x 給中心點。
- render.py 用本機已裝的字型預覽，和讀者的不同；mono 文字含中文時整段 (含英數) 換成同一個能顯示中文的字型，屬於預覽誤差。

## 交辦

畫圖交辦出去時，任務說明用 `references/brief.md` 填空。

## 範例

`references/examples/<資料夾>/`：每個資料夾是一份 spec (或手畫腳本) 和它產生的亮暗 SVG。配色只屬該例的主題。

| 資料夾 | 產生方式 | 內容 |
|---|---|---|
| `memory-layout-struct/` | `memory_layout.py` (byte 視角，手排) | 兩個 thread 與 fork 出的 process 共用哪些結構，2 步 |
| `memory-layout-bit/` | `memory_layout.py` (bit 視角) | IA-32e IDT gate descriptor 的 128 bits |
| `dir-tree/` | `dir_tree.py` | 小專案目錄，4 步 (全貌、focus、add、add＋focus) |
| `sequence/` | `sequence.py` | 兩顆 CPU 同時 `counter++`，3 步，含同一列的訊息、活動框、`par` 區塊框 |
| `hand-drawn/` | 手畫 (`address-flow.py`，用 `chart.Canvas`) | 方塊 + 箭頭流程，含分支與箭頭圖例 |
