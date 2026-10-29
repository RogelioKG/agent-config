# 手畫

沒有產生器的形式用 Python 自己排版、產生 SVG。完整的例子：`references/examples/hand-drawn/address-flow.py`。

## 步驟

1. 照 design-principles 決定形式與編碼表 (哪些外觀代表什麼)，再動手。
2. 寫一支 uv script，`sys.path` 加 `<skill>/scripts` 後 import `chart` (要用 token 數值時再 import `tokens`)；main 開頭 `sys.stdout.reconfigure(encoding="utf-8")` (stderr 同理)，Windows 才印得出檢查結果。
3. 算版面：寫成 `layout(step)`，回傳含圖寬 `"W"` 的 dict。
   - 方塊大小、欄位置、列距寫成腳本開頭的常數。
   - 文字寬用 `chart.tw` 或 `textwidth.width` 量，用來定方塊大小與避讓；置中照 `SKILL.md`「技術備忘」(`Canvas.text` 傳 `anchor="middle"`)。
   - 標題、圖例、畫布高用 `chart.head`、`chart.legend_lines`、`chart.foot` 算，不自己定標題位置與邊距。
4. 畫：寫成 `render(geo, step, mode)`，建一個 `chart.Canvas(mode, W, H)`，依序呼叫 open → markers → head → 線 → 方塊 → 文字 → legend → notes → close (方塊蓋住線頭、文字最後)。
5. 輸出：`chart.run(name, steps, outdir, layout, render, hint)` 寫出每一步 × 亮暗並自檢，之後照 `SKILL.md`「檢查」渲染目視。

## Canvas

能畫什麼、參數與回傳值見 `scripts/chart.py` 開頭的 docstring，實作不必讀。內建圖形沒有的形狀用 `a()` 直接寫 SVG，顏色從 `cv.c[<token 名>]` 取。

## 分步

- `render` 依 `step` 畫出這一步；檔名由 `chart.run` 依步數決定。
- 這一步新出現的元素外加 `ring`。外圈也是編碼，要登記與解碼 (`design-principles/references/style.md`「動態」的逐步顯示)：
  - `<desc>` 加一行 `chart.NEW_DESC`。
  - 第 2 步起，legend 加 `("ring", "emerald", chart.NEW_LABEL)`。已登記為慣例時照 style.md 省略這項。
- 這一步淡化的元素包在 `<g opacity="…">` 裡，值用 `tokens.DIM`。
