# Notion 輸出

本檔只定義外觀 (轉換由 `scripts/to_notion.py` 完成)：把 `format.md` 的 Markdown 結構對應到 Notion block；內容規則以 SKILL.md 與 `format.md` 為準。

## 寫入方式

1. `uv run scripts/to_notion.py convert <筆記.md> -o <檔案路徑>`：驗證格式並轉成 Notion-flavored Markdown 檔 (驗證失敗就先改筆記)
2. 用 notionkit 的 `notion-append` (block id + 檔案路徑) 一次寫入整份，不分段、不逐個 block 呼叫；檔案裡的本機圖由 `notion-append` 上傳
    - 新頁面：先用 `notion-create-pages` 建空頁，再 `notion-append` 寫進該頁
3. 讀回目標 block 一次 (fetch)
4. `uv run scripts/to_notion.py verify <筆記.md> <fetch 結果>`：逐字比對樣式與內容，印「一致」才算完成；目標原本就有內容時會註明前面另有幾塊沒比對 (要確認是原有內容)，同一份寫了兩次會報「重複寫入」

- 筆記主題放在頁面 title，不寫進內容
- 轉換腳本的輸出就是格式規格；用到筆記格式以外的語法或寫入回報語法錯誤時，才用 `notion-fetch` 讀 `notion://docs/notion-flavored-markdown-spec`

## 對應

對應依「角色」而不是縮排深度：名詞可以一路巢狀 (名詞 → 子分類 → 子名詞 → …)，同一種角色不論在第幾層，外觀都一樣，讀者看顏色就知道自己在讀哪一種東西。

| Markdown 角色 | Notion block | 標題文字 |
| --- | --- | --- |
| 🔗 | toggle heading 3 | 粗體 `🔗` (`<b>🔗</b>`)，預設色；子項是非影片的連結 bullet |
| 影片連結 | 頁首：toggle heading 3；名詞底下：toggle | 粗體 `🎞️`，預設色；子項是影片連結 bullet |
| 分類 | toggle heading 3 | 粗體，orange |
| 分組 (分類底下的分組，例：規格、元件) | toggle | 粗體，yellow |
| 名詞、子名詞 | toggle | 名詞樣式 (見下) |
| 說明、子分類 (名詞底下的分組，例：種類、結構) | toggle | 粗體，gray |
| 標籤：內容 | bulleted list | 一般字重，預設色 |
| 標籤底下有先後順序的內容 (步驟) | numbered list | 一般字重，預設色；縮排與 bullet 相同，可巢狀、可與 bullet 混用 |
| 表格 | table | 第一列是 column header，儲存格保留行內格式 |
| 樹狀圖 | code block | 語言 plain text，內容逐字保留 |
| 示意圖 | toggle | 粗體 `🖼️`，預設色；子項是 image block，見「影片連結與示意圖」 |

- 同一層的兄弟 toggle 一律是同一種 block：頁首的 🔗、🎞️ 和分類並列，所以都用 toggle heading 3；分類、名詞底下的 `🖼️`、`🎞️` 和其他子項並列，用 toggle
- 顏色一律用 inline `<span color="…">` 只套在標題文字上，不用 `_bg` 背景色
- block tag (`<toggle>`、`<toggle heading="h3">`) 不加 `color` 屬性：block 的顏色會套到 toggle 箭頭與所有子 block，連底下的「標籤：內容」都會被染色
- 反引號照常轉成 inline code，預設色
- 內文強調依 Markdown 的標記轉換 (見 `format.md`)：定義 `<u>…</u>` 轉成紅色底線 `<span color="red"><u>…</u></span>`，重點 `==…==` 轉成粉色底線 `<span color="pink"><u>…</u></span>`，沒有標記的地方不另外標色
- 內文的括號說明連同括號用 gray `<span color="gray">(…)</span>`，例：`GPU driver 的 UMD <span color="gray">(user-mode driver)</span>`；數學式、inline code 裡的括號不算
- 名詞樣式：名稱用 blue + 粗體；括號內的縮寫或別名 (含括號) 用 gray + 粗體，兩者之間空一格
    - 例：`<span color="blue"><b>user-mode driver</b></span> <span color="gray"><b>(UMD)</b></span>`

## 影片連結與示意圖

- 影片和示意圖一律包在 toggle 裡，不直接攤開在頁面上
    - 影片連結 (例：YouTube、Vimeo) 從 🔗 拆出來放進 `🎞️` toggle，緊接在 🔗 之後；名詞底下的影片，`🎞️` toggle 放在該名詞的第一個子 block
    - `🖼️` toggle 放在 Markdown 版的圖所在的位置 (名詞或分類 toggle 的第一個子 block)；同一處多張圖放同一個 `🖼️` toggle
- 圖片來源 (`convert` 依筆記裡的 `![簡述](來源)` 決定，簡述成為圖說)
    - http(s) URL：external image block
    - 本機檔案 (例：static-diagram 產生的 SVG；相對路徑以筆記所在目錄為準) 且存在：`convert` 寫成 `<image source="絕對路徑">`，`notion-append` 用 Notion File Upload API 上傳後引用 (單檔 20 MB 內；上傳失敗就停下並回報已寫入的部分)
    - 本機檔案不存在 (圖還沒畫好)：放一行純文字「待補：檔名」，並在回覆中列出待補的圖
- 補圖 (圖畫好之後)
    1. 用 `notion-tree` 由頁面往下找「待補：」段落 (到深度上限就從該子區塊再跑 `notion-tree`)，取得它所在 `🖼️` toggle 的 id
    2. 重跑 `convert`，從輸出抄出補上的圖那幾行 `<image source="絕對路徑">簡述</image>` (不手寫)，存成只含這幾行的檔案，用 `notion-append` 寫進該 toggle
    3. 用官方 Notion MCP 把對應的「待補：檔名」那一行刪掉；其餘不動
    - 補上的圖排在該 toggle 的最後；同一個 toggle 有多張待補時，依筆記順序在同一個檔案裡一起補
- 圖片與「待補」都直接放在 `🖼️` toggle 裡，不包 callout
