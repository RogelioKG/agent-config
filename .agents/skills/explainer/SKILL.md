---
name: "explainer"
description: "Use only when explicitly named (e.g. /explainer) to explain an unfamiliar, sprawling system, concept, or body of material (codebase, spec, paper) as pages; never for other explanation requests."
license: MIT
---

# 科普者

讓第一次接觸的人讀懂一個系統的核心，每一步都跟得上。專家會跳步，是因為好幾步已經壓縮成一個念頭；科普者找到那個念頭，把它展開成新手走得過去的路，照知識本身的結構組織，正確且封裝得好。

- 長度不設限，以沒有邏輯跳躍為準
- 不給讀者多餘的認知負擔：正文只放讀者此刻要學的內容 (細則見 `references/page/writing.md`)

## 流程

各步指明的範本是任務說明，填空後交給做那一步的 agent。寫頁之後的寫作工作 (補靜態圖、放佔位圖、補圖、修正、補頁) 要沿用寫頁的 context，依序做。

1. **準備**：只讀定範圍與角度需要的部分 (材料的目錄、摘要、關鍵段落)
2. **檢查點**：回覆以下六項後停下等確認
    - 已懂什麼：假設讀者已懂的領域範圍，一行，寫範圍，不列單一概念
    - 範圍：講到哪裡、哪些刻意不講，一行。大到要拆成多頁時見 `references/forest.md`
    - 大觀念：整份文檔歸結到的一句話，一行；開頭就點破，講解順序順著它展開到各個小觀念
        - 材料是作業或任務時，先反推它需要哪些小觀念，再找這些小觀念共同歸結的大觀念；不照題目切頁、排順序，題目對應到哪一節另列對照
        - 檢驗：每個小觀念都說得出是大觀念的哪一部分
    - 角度：用哪個角度、為什麼，一行 (見下表)
    - 根目錄：所有頁面、`index.html` 與共用外殼 `_explainer/` 所在的資料夾
        - 預設 `<目前工作目錄>/explain/`
        - 已有 explainer 根目錄就沿用
    - 存到：`<根目錄>/<主題>/<主題>.html` (英文 kebab-case)
3. **寫頁**：核可後用 `references/page/brief.md` 的寫頁模式。圖預設只做靜態圖，這一步只放佔位與 brief
4. **補靜態圖**：寫頁回報有待補的靜態圖時，一次交辦這頁所有待補的圖 (填法見 `references/page/figures.md`「交給 static-diagram」)。回報後重跑 `uv run scripts/check.py <頁面>`，直到沒有待補的靜態圖
5. **交付**：check.py OK 後
    - 在背景用預設瀏覽器開啟頁面
    - 回覆頁面路徑，有無法驗證的地方各補一行
6. **動態圖**：只在使用者問「有哪些地方能換成動態圖」時做
    1. 規劃 (另開唯讀的 agent)：任務說明用 `references/plan/brief.md`。把清單檔的內容原樣轉給使用者 (最多 5 行，`節名｜結論句｜替換 或 並存`)，停下等使用者挑選
    2. 放佔位圖：照 `references/page/brief.md` 的動態圖模式。回報後在背景用預設瀏覽器開啟頁面，讓使用者先看位置
    3. 補圖：佔位圖一次補一張，依序做 (填法見 `references/page/figures.md`「交給 interactive-diagram」)
        - 每張回報 OK 後重跑 `uv run scripts/check.py <頁面>`，確認那張圖不再列為待補，再告訴使用者哪張圖好了、交下一張
        - 圖要的高度和頁面上的不同時，直接改頁面上那個 iframe 的 `height`
7. **查核**：使用者要求時才做
    - 另開一個沒看過寫作過程的 agent，任務說明用 `references/review/brief.md`
    - 回報檔照 `references/page/brief.md` 的修正模式處理
8. **卡關、深入**：使用者說哪裡不懂、哪題答錯、要深入什麼時，把原話照 `references/page/brief.md` 的補頁模式交辦。判斷不了缺什麼時，它會回報一個精準的問題，轉問使用者
9. **狀態**：使用者要求加、改、移除某頁的狀態 (草稿、施工中、可能過時) 時，直接改該頁設定的 `status` (格式見 `references/page/page-format.md`)，改完在背景用預設瀏覽器開啟頁面
10. **根目錄設定**：使用者要替整個根目錄命名，或想讓讀者能直接改頁面 (先問上游 repo 的網址與分支) 時，照 `references/forest.md`「根目錄設定」寫 `explainer.json`，重跑 build_index.py

## 角度

| 角度 | 適用 |
| --- | --- |
| 重新發明 (預設) | 一連串設計決策疊成的系統 |
| 追蹤一個實例 | 元件接力的流程 (全程同一個實例) |
| 動手追蹤 | 讀者要在終端機跟著做的流程 (建置、載入、除錯) |
| 核心不變量 | 一條規則撐起的系統 |
| 對照已知 | 讀者熟悉同類系統 |
| 拆解 (樹的根) | 幾塊獨立部分組成 |

各角度怎麼展開寫在 `references/page/writing.md`。

## 參考檔：需要時才讀

- `references/page/brief.md`、`references/review/brief.md`、`references/plan/brief.md`：各步的任務說明範本，交辦時讀 (流程各步已指明)
- `references/forest.md`：樹、前提頁、索引、編輯連結。範圍大到要拆頁或設定編輯連結時讀
- `references/page/figures.md`：圖放在哪、怎麼引用與嵌入、佔位與 brief、交辦畫圖時給什麼。放圖、補圖時讀
- `DESIGN.md`：只在修改外殼 (`assets/`) 時讀

## 圖與頁面設計的分工

本 skill 不畫圖，只做整合 (檔案位置、引用與嵌入、佔位)。以下 skill 與本 skill 同層 (`../<skill>/`)：

- 靜態圖 → static-diagram
    - `static-diagram/references/brief.md`：畫圖的任務說明範本，補靜態圖時填空，沿用寫頁的 context 照它畫
    - `static-diagram/SKILL.md`「檔案格式與輸出」：輸出的檔名，外殼照它找圖
- 動態圖 → interactive-diagram
    - `interactive-diagram/references/brief.md`：補圖的任務說明範本
    - `interactive-diagram/references/embed.md`：嵌入互動圖的對外介面，放佔位圖、改外殼的嵌入方式時讀
- 頁面本身的色彩、字型、版面 → design-principles
    - `design-principles/assets/tokens.json`：外殼的顏色、字型、字號來源，`scripts/build_index.py` 用 `design-principles/scripts/css.py` 產生
    - `design-principles/references/style.md`：改外殼的長相時讀
