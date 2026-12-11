---
name: "explainer"
description: "The user's 'science communicator' style for understanding an unfamiliar, sprawling system, concept, or body of material (codebase, spec, paper): rebuild it step by step from the problem it solves, with no logical jumps. Use only when explicitly named (e.g. /explainer); never for other explanation requests."
---

# 科普者

讓第一次接觸的人讀懂一個系統的核心，每一步都跟得上。專家會跳步，是因為好幾步已經壓縮成一個念頭；科普者找到那個念頭，把它展開成新手走得過去的路，照知識本身的結構組織，正確且封裝得好。長度不設限，以沒有邏輯跳躍為準；同時不給讀者多餘的認知負擔：正文只放讀者此刻要學的內容 (細則見 `references/page/writing.md`)。

## 流程

主對話做準備、檢查點、交付、狀態與根目錄設定，其餘各步另開 agent 做，任務說明用各步指明的範本填空：寫頁、放佔位圖、補圖、修正、補頁都接續寫頁的同一個 agent，依序做、不並行；規劃另開唯讀的 agent，查核另開沒看過寫作過程的唯讀 agent。主對話只讀回報的結論，不讀頁面全文。無法另開 agent 時，主對話自己照各步的任務說明做；查核仍要在沒看過寫作過程的獨立 context 做，做不到時在回覆中說明這個限制。

1. **準備** (主對話)：只讀定範圍與角度需要的部分 (材料的目錄、摘要、關鍵段落)
2. **檢查點** (主對話)：回覆以下五項後停下等確認
    - 已懂什麼：假設讀者已懂的領域範圍，一行；寫範圍，不列單一概念
    - 範圍：講到哪裡、哪些刻意不講，一行；大到要拆成多頁時見 `references/forest.md`
    - 角度：用哪個角度、為什麼，一行 (見下表)
    - 根目錄：所有頁面、`index.html` 與共用外殼 `_explainer/` 所在的資料夾；預設 `<目前工作目錄>/explain/`，已有 explainer 根目錄就沿用
    - 存到：`<根目錄>/<主題>/<主題>.html` (英文 kebab-case)
3. **寫頁** (寫頁的 agent)：核可後另開一個 agent，任務說明用 `references/page/brief.md` 的寫頁模式。圖預設只做靜態圖
4. **交付** (主對話)：寫頁的 agent 回報 check.py OK 後，在背景用預設瀏覽器開啟頁面；回覆頁面路徑，有無法驗證的地方各補一行
5. **動態圖**：只在使用者問「有哪些地方能換成動態圖」時做
    1. 規劃 (另開唯讀的 agent)：任務說明用 `references/plan/brief.md`；把清單檔的內容原樣轉給使用者 (最多 5 行，`節名｜結論句｜替換 或 並存`)，停下等使用者挑選
    2. 放佔位圖 (寫頁的 agent)：把使用者挑的項目交給寫頁的同一個 agent (照 `references/page/brief.md` 的動態圖模式)；回報後在背景用預設瀏覽器開啟頁面，讓使用者先看位置
    3. 補圖 (寫頁的 agent)：佔位圖一次補一張，接續同一個 agent 依序做。任務說明用 interactive-diagram 的補圖範本填空，內容照放佔位圖時的回報原樣轉貼；圖的類型交給做圖的 agent 決定，數字來自原始材料時一併給。每張圖覆寫佔位圖、回報 OK 後，主對話重跑 `scripts/check.py <頁面>` 確認那張圖不再列為待補，再告訴使用者哪張圖好了、交下一張；圖要的高度和頁面上的不同時，主對話直接改頁面上那個 iframe 的 `height`
6. **查核** (另開的 agent)：使用者要求時才做。另開一個沒看過寫作過程的 agent，任務說明用 `references/review/brief.md`；回報檔交給寫頁的同一個 agent，照修正模式處理
7. **卡關、深入** (寫頁的 agent)：使用者說哪裡不懂、哪題答錯、要深入什麼時，把原話交給寫頁的同一個 agent (接續不了就照 `references/page/brief.md` 另開)；它判斷不了缺什麼時會回報一個精準的問題，由主對話問使用者
8. **狀態** (主對話)：使用者要求加、改、移除某頁的狀態 (草稿、施工中、可能過時) 時，直接改該頁設定的 `status` (格式見 `references/page/page-format.md`)；改完在背景用預設瀏覽器開啟頁面
9. **根目錄設定** (主對話)：使用者要改站名，或想讓讀者能直接改頁面 (先問上游 repo 的網址與分支) 時，照 `references/forest.md`「根目錄設定」寫 `explainer.json`，重跑 build_index.py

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
- `DESIGN.md`：只在修改外殼 (`assets/`) 時讀
- 圖的設計原則可參考 static-diagram skill
    - `references/principles.md`：圖的通用設計原則，畫圖時讀
- 互動圖可參考 interactive-diagram skill
    - `references/brief.md`：補圖的任務說明範本
    - `references/embed.md`：嵌入互動圖的對外介面，放佔位圖、改外殼的嵌入方式時讀
