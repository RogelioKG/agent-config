---
name: "interactive-diagram"
description: "The user's interactive diagram style: a standalone page embedded with an iframe. Use when explicitly named (e.g. /interactive-diagram), or when another skill asks for an interactive diagram; never for other chart, dashboard, or diagram requests."
---

# 互動式圖解

讓讀者親手操作一個機制：改這裡，那裡立刻跟著變，幾秒內懂一件事。互動只為了解釋因果，不為了好看。成品是一個獨立的頁面 (index.html、style.css、script.js)，不用 build，任何能放 iframe 的地方都能嵌；嵌入的介面 (檔案、高度、主題訊息、外部指定概念色、佔位圖) 寫在 `references/embed.md`。

## 流程

1. **檢查點** (主對話)：回覆以下四項後停下等確認
    - 一件事：讀者看完要懂的那一件事，寫成一句結論 (會原樣放進圖裡)
    - 類型：參數探索、過程步進、比較，或哪兩型的組合，一行理由 (見 `references/layouts.md`)
    - 概念與顏色：要上色的概念 (最多 4 個)，各用哪個色 (預設色票，或外部指定的色值)
    - 存到：`<圖的資料夾>/index.html`；資料夾由嵌入它的一方決定，沒指定時是 `<嵌入它的文件所在資料夾>/<圖名>/` (圖名英文 kebab-case)
2. **製作**：核可後另開一個 agent，任務說明用 `references/brief.md`；無法另開時主對話自己照它做
3. **交付** (主對話)：做圖的 agent 回報 check.py OK 後，在背景用預設瀏覽器開啟嵌入它的頁面或 index.html；回覆路徑，有無法驗證的地方各補一行

其他 skill 要圖時，由它提供結論句、概念與顏色、存到 (與嵌入處；類型可以留給做圖者)，略過檢查點，直接用 `references/brief.md` 交辦；補佔位圖也用它，交給誰由要圖的一方決定。

任務說明只給必要條件；版面、互動方式、情境 (以及沒給的類型) 由做圖者照 `references/layouts.md` 決定，回報時列出關鍵的設計取捨。只有結論句有疑義、或需要拿不到的資料時才停下回報。

## 原則

1. **一件事**：先寫下那一句結論，再設計。結論放在讀者視線的入口 (標題之下)，或貼著它說明的東西，不放在操作之後；控制項和畫面都為這句服務，和它無關的參數、視圖不放。
2. **版面階層**：一個先看到的入口，其餘依重要性退後；不平等是設計出來的，每塊都一樣重就沒有入口 (出處：FT、Refactoring UI)。
3. **一個概念一個顏色**：同一個概念從控制項 (圓點、滑桿的 thumb)、圖上的線、到文字裡的關鍵字都用同一色；衍生的東西用來源的顏色 (am-fm 的 AM 包絡線用訊息的顏色畫虛線，表示「這就是訊息」)。軸、格線、底色等不是概念的東西只用中性灰。同時上色的概念最多 4 個，再多表示一張圖講太多。
4. **因果看得見**：一動控制項，受影響的地方立刻變；衍生的數值 (m、β) 標在它影響的那張圖旁，不集中到別處。越界的情況 (過調變、載波太慢) 用徽章就地標出，不擋操作。
5. **通用設計原則**：參考 static-diagram skill 的 `references/principles.md`，互動圖另外：
    - 主角：會變的東西對比最高，文字裡也比標籤重要
    - 文字層級：三到四級、共用一組 scale (預設字級見 `references/build.md`)，大小、粗細、明暗、位置合力拉開；同一級在整張圖同一個樣式 (出處：Refactoring UI)
    - 收納：解釋性的文字依序選：① 改用圖形表達 (圖示、記號、箭頭、前後對照、就地的徽章；能拖曳、點擊的東西靠游標形狀與外觀示意，不寫操作說明) → ② 只在相關時出現 (跟著目前的步驟、選中的元素) → ③ 收起來，點開才看 → ④ 附註，是最後手段
    - 解碼：就地標示，不用圖例，是 principles.md 圖例規則的例外 (見 8)
6. **乾淨**：分組靠留白；同時可見的區塊少；先問能不能不放、再問能不能小一點；會變的內容在固定位置換，周圍不重排 (出處：Tufte data-ink)。
7. **控制與參照**：控制列在邊緣、固定、面積小，其下不放內容；規則是參照物，放旁邊，只高亮目前適用的那條。
8. **直接標示**：名稱和數值寫在圖形旁，不用圖例；單位和比例尺寫出來 (「畫面寬 = 1 秒」)；縮放過的量要說 (「真實電台在 kHz~MHz，這裡按比例縮小」)；範圍用半形 `~`，不用全形 `～`。
9. **誠實**：數字由程式算出，不手寫。拿不到真實資料的數字可以用示意值，直接用、不標示 (見 `references/build.md`「示意值」)；簡化會誤導時加一句「簡化：實際上…」。
10. **儀表板質感**：預設風格是卡片、1px 框、圓角 pill 按鈕，框只給真的需要分組的地方，其餘靠留白；內文與標題用 Public Sans + Noto Sans TC，數字用 JetBrains Mono (tabular)。預設深色，跟著系統或嵌入頁的主題切換亮暗 (`references/embed.md`)。
11. **塞滿 iframe**：整頁就是圖，寬高跟著 iframe 走，不出現捲軸；可伸縮的區域吸收多出或不足的高度。
12. **不用 build**：資料夾裡只有 index.html、style.css、script.js 三個檔 (和 CodePen 匯出的格式相同)，直接開就能用；預設不引用函式庫，資料寫在 script.js (`file://` 不能 fetch)。
13. **無障礙**：`prefers-reduced-motion` 時預設暫停 (仍可手動播放)；每個控制項有名稱；canvas、SVG 有 aria-label；分頁、開關、步驟用對應的 aria 屬性；鍵盤操作得到；顏色不是唯一的線索 (每條線旁也有名字)；兩種主題的文字對比都至少 4.5:1。

## 參考檔：需要時才讀

- 圖的設計原則可參考 static-diagram skill
    - `references/principles.md`：圖的通用設計原則，設計時讀
- `references/layouts.md`：從問題推出版面 (三型、組合、做完後的版面檢查)。決定類型與版面時讀
- `references/build.md`：檔案、底座、主題、尺寸、繪圖、互動、驗收。動手做時讀
- `references/embed.md`：對外介面 (檔案、iframe 與高度、主題訊息、外部指定概念色、佔位圖)。要嵌入或要先放佔位圖時讀
- `references/brief.md`：製作與補圖的任務說明範本。交辦時讀
- `references/examples/am-fm/`：完成的例子 (AM / FM 調變)，參數探索型為主、AM 與 FM 並列比較。三個檔在 `src/`；只參考質感與原則，不照抄版面
- `assets/base.css`、`assets/base.js`：底座 (不含版面)，貼在每張圖 style.css、script.js 的開頭，內容見 `references/build.md`「底座」
- `scripts/check.py`：機械檢查 (`python3 scripts/check.py <圖>/index.html [--shot out.png]`)，說明在 `references/build.md`「驗收」
- `scripts/pack.py`：打包成只含三個檔的 zip，託管用，見 `references/embed.md`「託管」
- `scripts/placeholder.py`：建立與辨認佔位圖，見 `references/embed.md`「佔位圖」
