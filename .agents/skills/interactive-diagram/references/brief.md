# 製作與補圖的任務說明範本

把 `<…>` 填好，分隔線以下當任務說明，交給做圖的 agent；補佔位圖時也用這份。修改同一張圖時接續同一個 agent，只送使用者的原話。

---

interactive-diagram：<圖名>

## 使用者原話
<依時間列出，不改寫；由其他 skill 要圖時，附上那份文件裡和這張圖有關的原話>

## 規格
只有以下條件；版面、互動方式、用什麼情境舉例由你照 layouts.md 決定。
- 一件事：<讀者看完要懂的那一句結論>
- 類型 (選填)：<參數探索 / 過程步進 / 比較 / 組合，與一行理由；沒定就寫「由你決定」>
- 概念與顏色：<每個概念一行：名稱、預設色票名 (c1 ~ c4)，或指定色值 (暗 / 亮)>
- 存到：<圖的 index.html 路徑>；那裡現在是佔位圖時直接覆寫

## 位置
- skill 目錄：<interactive-diagram 的目錄> (下稱 `<skill>`)
- 嵌入處：<嵌入它的文件路徑、iframe 所在位置與目前的高度；沒有寫「無」>
- 材料：<這張圖要正確呈現的內容來源：路徑、連結、章節，或嵌入文件中的段落；沒有寫「無」>
- 截圖放：<暫存目錄>

## 做法
1. 讀 `<skill>/SKILL.md` 的「原則」、`<skill>/references/layouts.md`、`<skill>/references/build.md`；給了指定色值時再讀 `<skill>/references/embed.md` 的「概念色」一節。嵌入高度的約定：iframe 高度 = 圖的 `body` min-height (check.py 印出的「嵌入高度」)
2. 先寫下 layouts.md 三個問題的答案，從答案推版面；`<skill>/references/examples/` 只參考質感，不照抄版面。類型沒定時自己選，給了但走不通時可以改，都在回報寫理由
3. 把 `<skill>/assets/base.css`、`<skill>/assets/base.js` 貼在 style.css、script.js 開頭，再寫這張圖；指定色值時某個主題對比不夠，維持色值，把那段字移到對比夠的底上或改用 `--text`。拿不到的數字用示意值 (build.md「示意值」)
4. 資料夾裡只留 index.html、style.css、script.js
5. 跑 `python3 <skill>/scripts/check.py <index.html> --shot <截圖>`，修到 OK (不能再有佔位圖提示)；看截圖照 layouts.md 的「版面檢查」再看一次
6. 嵌入處的 iframe 高度小於 check.py 印出的嵌入高度時，回報需要的高度，不改嵌入的文件

## 停止條件
只有這兩種情況停下回報：結論句有疑義 (和材料矛盾、或畫面上做不出它說的事)，或需要的資料拿不到、又不能用示意值。其餘的設計問題自己決定，寫進回報的取捨。

## 回報
只回幾行：
- index.html 路徑、嵌入高度、check.py 結果、截圖路徑
- 三個問題的答案，各一行
- 類型與關鍵的設計取捨 (版面、互動、情境、用了哪些示意值)，各一行
- 無法驗證的數字或行為
