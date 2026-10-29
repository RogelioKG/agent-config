---
name: explainer shell
description: Integration notes for the explainer page shell in assets/. Read only when changing the shell.
---

# 外殼

實作檔案：

- `assets/explainer.js`：外殼，載入 Vue、marked，注入樣式與元件
- `assets/explainer.css`
    - 外殼的別名與元件樣式
    - 間距、寬度等外殼特有的數值只寫在這裡
- `assets/page.html`：頁面樣板。頁面只含內容與設定，透過 `../_explainer/explainer.js` 載入外殼
- `assets/index.html`：索引頁樣板

## 設計規則 → design-principles

頁面本身的色彩、字型、字號、圓角、線寬、間距、控制項狀態、動態都照 design-principles，本檔不重述：

- `design-principles/assets/tokens.json`：唯一的數值來源。`scripts/build_index.py` 用 `design-principles/scripts/css.py` 產生 `<根目錄>/_explainer/tokens.css`，外殼在 `explainer.css` 之前載入它
- `design-principles/references/style.md` (下稱 style.md)：底色與深度、線、字型、字號角色 (`type.page`)、字色、控制項狀態、頁面本身 (連結、導覽、目前位置、焦點)、間距 (文件版面)、尺寸、動態。改外殼的長相時讀

本檔只寫這個頁面特有的：外殼的別名、各元素用哪個 token 角色、元件的行為、圖的嵌入。

## 外殼的別名

`explainer.css` 的 `:root` 只放外殼自己的名字，都接到 token，不另寫數值：

| 外殼的名字 | token | 用途 |
| --- | --- | --- |
| `--ex-sans`、`--ex-mono` | `sans`、`mono` | 內文與標題、機器的文字 |
| `--link` | 照 style.md「頁面本身 (連結、導覽、目前位置、焦點)」的行內連結 | 正文連結、名詞回看的「看前提頁」、索引頁的「用到 / 被用到」 |
| `--code-bg` | `muted` 的淡疊色 | 行內 code 的底 |

其餘直接用 token 的名字 (`bg`、`bg-soft`、`bg-muted`、`bg-deep`、`line`、`line-strong`、`guide`、`ink`、`ink-2`、`muted`、`shadow`、`scrim`)；字號用 `--fs-page-<角色>` 與同角色的 `--lh-…`、`--fw-…`、`--ls-…`。

## 版面

- 兩欄
    - 左欄導覽、中間內容欄
    - 窄螢幕時單欄，左欄改由 header 的選單按鈕開下拉選單
- 內容欄的寬照 style.md「尺寸」；留寬度給巢狀縮排
- 巢狀
    - h2 的內容不縮排
    - h3 以下的小節，標題左側的溝放收合箭頭，內容縮排同樣寬，和標題文字對齊
    - 每個可收合區塊的內容左側一條 `guide` 引導線；滑鼠移到標題上時，該層的線變 `line-strong`
- 垂直節奏照 style.md「間距」的文件版面
- header 固定在頂端；所有 `[id]` 留出 header 高度的 `scroll-margin-top`，跳轉時不會被蓋住

## 字號角色

| 元素 | `type.page` 的角色 |
| --- | --- |
| 頁面標題 h1 (只出現一次) | `display` |
| h2 / h3 / h4 以下 | `headline` / `subhead` / `minor` |
| 內文、編號步驟的標題 (粗體、`ink`) | `body` |
| 頁首 meta、表格、自我檢查答案、揭曉按鈕、麵包屑 | `meta` |
| 左欄的樹與目錄、popover、追問路徑、頁尾「回到上一層」、待補的圖 | `label` |
| 狀態標籤、目錄的 h3、圖說、code block 標題列、頁尾卡片的小標 | `caption` |
| 程式碼區塊 | `code` |

- 行內 code
    - `mono`，比所在文字小一級，不加框，只有極淡的 `--code-bg` 底
    - 連結裡的行內 code 跟連結同色
- 次方用 `<sup>`，大小是 `sup-ratio`
- 字型從 Google Fonts 載入 `font.sans`、`font.mono` 的前幾套與 `font.weights` 的字重

## 表面

- 文件底 `bg`；程式碼區塊、自我檢查答案是 `bg-soft`；code block 標題列是 `bg-muted`
- header 用 `bg` 加一條下框線
- 浮起的只有窄螢幕的下拉選單與名詞回看的 popover (`shadow`)；下拉選單打開時，下方蓋一層 `scrim`
- focus：所有可聚焦的元素共用一條全域規則 (style.md「控制項狀態」)，不個別調整

## 元件

### 收合
h3 以下的小節，以及帶有縮排內容的編號步驟，都是原生 `<details open>`，預設展開；點整個標題 (summary) 就能收合 / 展開。
- **箭頭**
    - chevron icon，展開朝下、收合朝右
    - 平常隱藏，滑鼠移到標題上或鍵盤 focus 時才出現，收合狀態下常駐。沒有 hover 的裝置箭頭常駐但較淡
- **小節**：收合的小節之間間距收緊，全部收合時讀起來像目錄
- **編號步驟**
    - 編號就是把手，標題後面接一個小箭頭
    - 引導線在編號下方
- **只剩標題**
    - 全部收合只收合 h3 以下
    - 寫作規則要求所有內容都放在 h2 > h3 之下 (見 `references/page/page-format.md`)，所以收合後頁面只剩 h2 與 h3 標題
- **全部收合 / 全部展開**
    - header 右側的圖示按鈕
    - 任何一處展開時名稱是「全部收合」，全部收合時是「全部展開」。頁面沒有可收合的地方時不出現
- **自動展開**：點左側目錄、頁內錨點連結、或網址帶 `#id` 進來時，目標外層所有收合的區塊先展開再捲動。summary 裡的名詞回看不會觸發收合

### 程式碼區塊
- `bg-soft` 底、`line` 框，放不下時橫向捲動
- **標題列**：fence 的資訊字串在語言之後的文字 (```` ```c mm/memory.c follow_pte() ````) 變成上方的標題列，`bg-muted` 底、mono `muted`，和下方程式碼接成一塊
- **上色**
    - 依 fence 的語言用 Shiki 非同步上色，亮暗主題各一套
    - 載入前或 CDN 失敗時是純文字

### 數學式
- KaTeX 由 jsdelivr 載入，只有內容含 `$…$` / `$$…$$` 時才載入；載入前或 CDN 失敗時顯示原始 TeX 文字
- 顏色跟內文；獨立式 (`.ex-math-d`) 單獨成塊，過寬時自己橫向捲動，不撐開版面；解析失敗的片段以中性的波浪底線標出
- 程式碼區塊與行內 code 內的 `$` 不處理；`\$` 是字面的 `$`

### 揭曉 (選用)
讀者先想、按下才看答案。
- **按鈕**
    - `line-strong` 框、`bg` 底、`ink` 粗體字，左邊是眼睛 icon。預設文字「想好了，揭曉」
    - hover 照 style.md「控制項狀態」
- **展開**：按鈕消失，內容以 `ex-rise` 出現

### 名詞回看
- **第一次出現**：粗體 `ink`，定義寫在同一句裡，沒有互動
- **之後出現**
    - 下方 `muted` 點線，`cursor: help`，可 tab 聚焦。hover 或 focus 時，上方浮出 popover (`bg` 底、`line` 框、`shadow`)
    - 第一行是粗體的名詞，下面是定義。popover 外包一層透明橋接 (`ex-pop-wrap`)，滑鼠可以移進 popover 而不讓它消失
- **有前提頁的名詞**：第一次出現就有 popover，定義下方多一行「看前提頁」連結加右箭頭 icon，連結帶著追問路徑
    - Tab 會進到「看前提頁」，焦點離開名詞與 popover 才關閉；名詞可用 Enter 或空白鍵開關
    - 結構：外層 `ex-term-wrap` (負責 hover 與焦點) 包著兩個兄弟，名詞本身 (`role="button"`、`aria-expanded`、`aria-controls` 指向 popover) 與 popover
    - 因為 popover 裡有連結，不標 `role="tooltip"`；沒有連結時才是 tooltip，名詞改用 `aria-describedby` 指向它

### 內文圖
`<ex-fig of="圖名" at="n" />` 顯示 static-diagram 產生的 SVG (圖名怎麼對到檔案見 `references/page/figures.md`「靜態圖」)。
- **主題**：亮暗兩個檔都以 `<img>` 放進頁面，CSS 依 `<html class="dark">` 只顯示一個，讀者切換主題時立刻換
- **容器** (`.ex-fig`)
    - 不畫框與底 (SVG 自帶卡片)
    - 圖置中，最大寬度是 SVG 自己的寬，放不下時等比縮小。圖說 `caption` 角色 `muted`，置中在圖下方
- **待補的圖**：圖檔載入失敗時，原位顯示 `bg-soft` 底、`line-strong` 虛線框的方塊：「待補的圖」、`alt` (沒有就用 `caption`)、圖名與步數
- 「這一步新出現什麼」畫在 SVG 裡；外殼不加動畫

### 嵌入的互動圖
interactive-diagram 做的獨立頁面，頁面上的寫法見 `references/page/figures.md`「互動圖」。
- **容器** (`.ex-prose iframe`)
    - 外殼照 `interactive-diagram/references/embed.md`「iframe 與高度」的嵌入片段套上外觀 (CSS 與延遲載入；延遲載入在「檢查參數」的兩種模式下不加)，寬度上限與置中和內文圖相同
    - 寫頁時只給 `src`、`title` 與高度
- **表面**：圖頁自己畫卡片 (style.md「底色與深度」的嵌進文件的獨立頁面)，外框不另加底色與框，和靜態圖的卡片在同一頁一致
- **主題**：外殼在每個 iframe `load` 時、以及 `<html>` 的 class 改變 (亮暗切換) 時，照 `interactive-diagram/references/embed.md`「主題訊息」把主題送進去

### 自我檢查題
- **題目卡**
    - `line` 框
    - 題號 `muted` tabular，題目粗體
- **按鈕**：揭曉按鈕的小號，文字「看推理路徑」
- **答案**：`bg-soft` 底，以 `ex-rise` 出現

### 導覽 (header、左欄、下拉選單)
照 style.md「頁面本身 (連結、導覽、目前位置、焦點)」：導覽列表只有目前位置用 `emerald`，其餘不用色調。
- **Header**
    - 左邊是麵包屑
        - 第一項固定是索引的名稱 (`explainer.json` 的 `name`，預設 All Topics)，連到 `../index.html`
        - 祖先 `ink-2` 連結，hover 變 `ink`
        - 目前頁粗體 `ink`，空間不夠時只有它以省略號截斷
        - 分隔是 `line-strong` 的 chevron
        - 窄螢幕只留上一層與目前頁
    - 右邊一組圖示按鈕，依序是編輯此頁、全部收合 / 全部展開、亮暗切換。無框、`muted` icon，hover 照 style.md「控制項狀態」；icon 都是 inline SVG，名稱寫在 `aria-label` 與 `title`
- **編輯此頁**
    - 方框加筆的 icon，連到 GitHub 編輯本頁的網址，開新分頁
    - 網址是根目錄設定的前綴 (`window.EX_SITE.edit`，見「索引」) 接上 `<主題>/<頁面>.html`。沒有設定時不出現
    - 索引頁沒有
- **左欄**
    - 由上而下是「主題樹」(樹狀 icon)、「本頁進度」(清單 icon)，以 `line` 分隔線隔開；回索引走麵包屑第一項
    - 沒有 `_tree.js` 的頁面沒有「主題樹」
    - 兩個區塊小標是 `muted` 的按鈕，hover 變 `ink` 加 `bg-muted` 底
    - 區塊小標整列是按鈕，最右邊一個 chevron；點了收合 / 展開該區塊，預設展開。狀態存在 `localStorage` (`ex-nav-fold`)，左欄與下拉選單共用，換頁沿用
- **主題樹**：巢狀清單，項目 `ink-2`，前面一個 icon
    - 寫好的節點：文件 icon (`muted`)
    - 目前節點：文件 icon 與文字都是 `emerald`，文字粗體
    - 未展開的節點：虛線圓圈 (`line-strong`) 加 `muted` 文字，`title` 寫「Not yet expanded」
    - 子層左側一條 `line` 導引線
- **本頁進度**
    - 預設只列 h2
    - 目前讀到的那一節 (目前小節是它或它底下的 h3) 才展開其下的 h3
    - 換節
        - 新的 h3 清單以高度展開並淡入、舊的同時收起
        - 收起的清單設 `inert`
    - 軌道
        - 左側一條連續的線 (SVG)，h3 那段往右縮、換層處以斜線相接
        - 內縮距離與斜線長度依清單展開的比例縮放 (收起時拉直，不折返)，線只往下走。還沒讀到的部分 `line`，從頂端到目前小節的底是 35% 的 `emerald`，目前小節那一段 `emerald`
        - 目前小節改變時兩段沿線滑動。不加圓點等額外標記
    - 文字：還沒讀到 `muted`、讀過 `ink-2`、目前小節所屬的 h2 `ink`、目前小節粗體 `emerald`；hover `ink`
    - 目前小節
        - 收合區塊裡看不到的標題不算
        - 捲到頁底時，最後一個已進入畫面的標題算目前小節
- **下拉選單 (窄螢幕)**
    - header 的選單按鈕打開，內容與左欄相同
    - `bg` 底、`line` 框、`shadow`，以 `ex-rise` 出現。下方 `scrim` 點擊或按 Esc 關閉，點了連結也會關閉
    - 視窗放寬到左欄出現時自動關閉

### 頁尾 (上一層 / 上一個 / 下一個分支)
- 兩欄格線
- **回到上一層**：獨佔一列、靠左的小連結，向上箭頭 icon 加「回到上一層：<父節點>」，`ink-2`，hover `ink`
- **上一個 / 下一個分支**：兄弟節點中最近一個寫好的
    - `line` 框的卡片，第一行 `muted` 的「上一個分支」或「下一個分支」，第二行頁名 `ink`；hover 照 style.md「控制項狀態」
    - 上一個固定在第一欄、下一個固定在第二欄並靠右；窄螢幕改成單欄、都靠左

### 頁首
由上而下：追問路徑 (有才出現)、標題列 (h1 與狀態標籤)、meta，最後是一條 `line`。全部靠內容欄的左緣對齊，沒有底色與外框。
- **標題列**
    - h1 是行內元素，狀態標籤緊接在標題最後一行的後面
    - 放不下時標籤整顆移到下一行
- **meta**
    - 「假設你已懂 / 這次怎麼走 / 動手環境」，各自有設定才出現
    - 窄螢幕時 dt / dd 改成上下排列

### 狀態標籤 (選用)
來自頁面設定的 `status` (格式見 `references/page/page-format.md`)；沒設就不出現。
- **外觀**
    - 膠囊 (`pill`)、`bg-soft` 底、`line` 框
    - `ink-2` 文字，前面一個 `muted` icon，只用中性色
- **種類**：`draft` 草稿 (筆)、`wip` 施工中 (扳手)、`stale` 可能過時 (逆時針的時鐘)
- **說明**：`note` 寫在 `title` (滑鼠提示，此時游標是 `help`) 與標籤內的 `sr-only` 文字，畫面上不顯示

### 追問路徑
- 只在從前提連結進來時出現，放在頁面標題上方。左邊是返回 icon (`muted`)，接著一路走來的頁名 (`ink-2` 連結，hover `ink` 加底線)，以 `line-strong` chevron 分隔，最後是本頁粗體 `ink`
- 路徑放在網址的 `trail` 參數 (`[{ t, p }]`，`p` 是 `主題資料夾/頁面.html`)；點路徑上的某一層時，會帶著那一層自己的路徑回去

### 索引
- **產生**：`assets/index.html` 是樣板，`scripts/build_index.py <根目錄>` 把主題資料 (JSON) 填進去，寫到根目錄的 `index.html`
    - 腳本同時把 `assets/explainer.js` 與 `explainer.css` 同步到根目錄的 `_explainer/`、產生 `_explainer/tokens.css`
    - 根目錄的 `explainer.json` (格式見 `references/forest.md`「根目錄設定」) 轉成 `_explainer/site.js` (`window.EX_SITE = { name: '<索引的名稱>', edit: '<編輯網址的前綴>' }`，沒設定的欄位省略)，外殼選擇性載入
- **資料的來源**
    - 根目錄底下每個資料夾 (`_`、`.` 開頭的除外) 是一個主題，其中含 `explainer({` 的 `*.html` 是頁面
    - 主題的根頁是 `<主題>/<主題>.html`，沒有就取檔名排序的第一頁
    - 卡片的開頭一段取根頁內容裡第一個不是標題、`:::` 區塊、HTML、程式碼、清單或表格的段落 (最多 140 字)
    - 「用到」取各頁 `explainer({...})` 設定裡 `href: '../<其他主題>/…'` 的前提連結
- **版面**
    - 沒有 header
    - 標題是索引的名稱 (`display`)，與亮暗切換同一列
    - 下方一行 `muted` 的統計「N 個主題 · M 頁」，不寫介面說明
    - 卡片自動填滿欄數。依最近修改時間排序
- **卡片**：`line` 框、`container` 圓角
    - 主題名稱粗體 (連到主題的根頁)、根頁的開頭一段 (最多 3 行) `ink-2`
    - 底部一列 `muted` 的頁數與「用到 / 被用到」(行內連結，跳到對應的卡片)；被跳到的卡片框變 `muted`

### 動態與 reduced-motion
- 照 style.md「動態」與 tokens 的 `motion`。外殼用到的
    - `ex-rise` (揭曉、自我檢查答案、下拉選單)
    - 收合箭頭、揭曉按鈕、本頁進度的軌道與清單的過渡
- **reduced-motion**：`prefers-reduced-motion: reduce` 時取消平滑捲動、所有動畫與 transition 歸零

### 檢查參數
- `?reveal`：展開所有揭曉，並在 `<html>` 加上 `ex-static`，關掉所有動畫與過渡，iframe 不延遲載入 (畫面外的也載入)。截圖時已是最終樣子
    - 整頁截圖要看到互動圖時，先把視窗高度設成頁面高度再截：瀏覽器不繪製視窗外的 iframe
- `?check` (自我檢查)：外殼展開所有區塊、檢查渲染問題 (區塊未關、未知的元件、`<ex-fig>` 的寫法、terms、錨點)，收集頁面連到的本機檔案，把結果寫進 `<html data-ex-check>`
    - `scripts/check.py` 以 headless 瀏覽器讀出，再自己檢查連結與靜態圖的 SVG 檔，印成報告 (`uv run scripts/check.py <頁面> [...]`)，要先跑 build_index.py
    - 它不判斷內容與結構；只有它報不出的視覺問題才截圖

## 該做與不做

- 所有顏色、字號都用 token (CSS 裡的 `var(--ink)`、`var(--fs-page-body)`)，讓亮暗兩組同時成立
- 新增動畫時，同時加進 `prefers-reduced-motion` 區塊，並確認 `?reveal` 下 (`ex-static`) 不會動
- 改完用 `?reveal` 在寬、中、窄三種視窗各截一張圖，亮暗都看；收合狀態也看一次
- 不在外殼裡寫死色碼或字號；要新的值先加進 design-principles 的 tokens
- 不在頁面裡畫圖；圖來自 static-diagram 與 interactive-diagram (`references/page/figures.md`)
