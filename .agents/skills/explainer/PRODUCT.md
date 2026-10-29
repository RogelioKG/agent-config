# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

- 從 `file://` 開啟的靜態 HTML：不 build、不用 TypeScript、不 fetch
- 頁面是短檔 (樣板 `assets/page.html`)，只含 Markdown 內容與 `explainer({...})` 設定，以 `<script src="../_explainer/explainer.js">` 載入共用外殼
- 外殼 (`assets/explainer.js`、`assets/explainer.css`) 從 CDN 載入 Vue 3 與 marked，由 `scripts/build_index.py` 同步到 `<根目錄>/_explainer/`
    - 同一支腳本從 design-principles 的 tokens 產生 `<根目錄>/_explainer/tokens.css`，並重產 `<根目錄>/index.html` (索引)
- 外殼不畫圖：靜態圖是 static-diagram 的 SVG，動態圖是以 iframe 嵌入的 interactive-diagram 頁面，都放在 `<根目錄>/_diagram/`
- 每棵樹只在 `<根目錄>/<主題>/_tree.js` 定義一次，以 script 標籤載入

## Users

skill 的擁有者，面對陌生、龐大系統 (計算機、電子或科學) 的工程師。想徹底懂它的核心，每一步都跟得上，篇幅以此為準。頁面通常讀一兩次，之後整理成個人筆記，可能就刪掉。

## Product Purpose

把一個系統重新推導成沒有邏輯跳躍的路徑，讓讀者讀完能用它推理 (以頁尾的自我檢查題驗證)。內容照知識本身的結構，巢狀不限層數。

## Positioning

和一般文件不同：

- 每個元件都以一個明確問題的答案登場
- 陌生的函式與 struct 在用到之前原地介紹 (簽名、參數、回傳值)
- 原始碼在講到的地方擷取，讀者不必跳到別處
- 圖放在它支援的文字旁，狀態每變一次一張小圖
- 大系統是一棵頁面樹，以各部分承諾的契約相連

## Operating Context

在本機預設的桌面瀏覽器開啟 (`file://`)。能正確渲染就交付，讀者要求時才查核。讀者卡住、展開某個分支、或樹上新增子頁時，原地修改。

## Capabilities and Constraints

- 能力
    - 巢狀小節 (h2、h3、更深的標題、編號步驟)，h3 以下可收合；全部收合 / 全部展開，收合後的頁面讀起來像大綱
    - 會展開目標的目錄
    - 樹的導覽 (麵包屑、子頁連結、✅ / ⬜ 狀態標記)
    - 帶標題的程式碼擷取
    - 選用的揭曉
    - 內文圖：顯示指定的步驟、跟著頁面主題，畫好之前顯示佔位
    - 名詞回看 (第一次之後，滑鼠移上去顯示定義)
    - 頁尾的自我檢查題，答案藏起來，打開是推理路徑
    - 互動圖：只在每張都回答一個明確問題時放
- 內容是中文行文夾英文術語；長篇技術閱讀，含程式碼、位址與數字
- 必須能從 `file://` 運作：不 fetch 本機檔案
- 外殼與每頁的程式碼要省 token

## Product Principles

1. 不跳步勝過好看。
2. 互動只為了解釋機制而存在。
3. 張力來自因果，不靠裝飾。
4. 抽象不能洩漏。

## Accessibility & Inclusion

亮暗兩種模式。揭曉與互動圖可用鍵盤操作。動畫遵守 `prefers-reduced-motion`。
