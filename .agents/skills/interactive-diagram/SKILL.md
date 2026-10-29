---
name: "interactive-diagram"
description: "Use when an interactive diagram is requested (a standalone page the reader operates, embedded with an iframe), or when explicitly named (e.g. /interactive-diagram); never for other chart, dashboard, or diagram requests."
license: MIT
---

# 互動式圖解

成品是一個獨立的頁面 (index.html、style.css、script.js)，不用 build，任何能放 iframe 的地方都能嵌。本 skill 只管媒介的實作與交付。

## 設計邏輯 → design-principles

設計、美學與 infographic 的規則都在 design-principles skill (與本 skill 同層的 `../design-principles/`)：

- `design-principles/references/forms/interactive.md`：互動圖的原則與版面。決定類型與版面時讀
- `design-principles/references/principles.md`：每張圖都照的通則與交付前清單
- `design-principles/references/style.md`：決定長相時讀
- `design-principles/references/forms/catalog.md`：選形式、或圖裡要用其他形式時讀
- `design-principles/assets/tokens.json`：色彩與數值的來源，本 skill 的底座由它產生

## 流程

1. **檢查點**：回覆以下四項後停下等確認
    - 一件事：讀者看完要懂的那一句結論 (會原樣放進圖裡)
    - 類型：`design-principles/references/forms/interactive.md`「從問題推出版面」的哪一型或組合，一行理由
    - 概念與顏色：要上色的概念 (上限照 `design-principles/references/forms/interactive.md`「原則」)，各用哪個色 (寫法見 `references/embed.md`「概念色」)
    - 存到：`<圖的資料夾>/index.html` (位置見 `references/embed.md`「檔案」)
2. **製作**：核可後另開一個沒看過討論的 agent，任務說明用 `references/brief.md`。無法另開時自己照它做
3. **交付**：做圖的一方回報 check.py OK 後
    - 在背景用預設瀏覽器開啟嵌入它的頁面或 index.html
    - 回覆路徑，無法驗證的地方各補一行

需求已給齊結論句、概念與顏色、存到時，略過檢查點，直接用 `references/brief.md` 交辦；補佔位圖也一樣。

## 參考檔：需要時才讀

- `references/build.md`：動手做時讀
- `references/embed.md`：對外介面。要嵌入或要先放佔位圖時讀
- `references/brief.md`：製作與補圖的任務說明範本。交辦時讀
- `references/examples/am-fm/`：完成的例子 (AM / FM 調變)，三個檔在 `src/`
- `assets/base.css`、`assets/base.js`：底座 (不含版面)
- `assets/skeleton.html`：佔位圖的範本，由 `scripts/placeholder.py` 使用
- `scripts/check.py`：機械檢查，見 `references/build.md`「驗收」
- `scripts/sync_base.py`：重新產生底座的 token 段，並換進貼了底座的檔案，見 `references/build.md`「底座」
- `scripts/pack.py`：打包成只含三個檔的 zip，見 `references/embed.md`「託管」
- `scripts/placeholder.py`：建立與辨認佔位圖，見 `references/embed.md`「佔位圖」
