# 圖

放圖、放佔位圖、補圖時讀。何時需要圖見 `writing.md`「圖」。

## 分工

- 靜態圖：static-diagram 產生的 SVG
- 互動圖 (讀者要動手才看得懂)：interactive-diagram 的獨立頁面，用 iframe 嵌入。只在動態圖模式 (`references/page/brief.md`) 做
- 圖的形式、畫法與配色由做圖的一方照它的 skill 決定；頁面只管圖放在哪、怎麼嵌、還沒畫時的佔位與 brief

## 圖檔的位置與命名

圖不放在主題資料夾，放在根目錄的 `_diagram/`，所有主題共用：

```text
<根目錄>/_diagram/
├── static/      靜態圖的 SVG、brief、產生它的原始檔，與現成的圖片 (.gif、.png …)；扁平，不分主題與頁面
└── interactive/ 互動圖 <圖名>/index.html …；扁平，不分主題與頁面
```

- 頁面在 `<根目錄>/<主題>/` 下，所以直接寫的路徑一律往上一層：`../_diagram/…`
- 圖名用英文 kebab-case，說出這張圖畫的是什麼 (例：`gerstner-phase`)，不用步驟編號、題號、`final` 這類只說明位置的字
- 圖名全域唯一：建檔前先確認 `_diagram/` 底下沒有同名的圖。已經有時，是同一張圖就直接重用，不是就換名
    - 重用別的主題的靜態圖時，它的配色登記要和本主題的相容 (`design-principles/references/style.md`「2. 同主題一致性」)；不相容就另存新名，用本主題的 topic 重產
- 改既有的圖之前先反查 `uv run <skill>/scripts/page.py users <圖名>`
    - 有別頁在用時，改完對那些頁一起跑 check.py
    - 別頁不該跟著變就另存新名，只改本頁的引用
- 拿掉引用後沒有頁面再用的圖要刪掉；check.py 會把沒有頁面引用的檔列為警告

## 靜態圖

- 圖名就是 static-diagram 輸出的檔名前綴 (spec 的 `name`)。外殼照 `static-diagram/SKILL.md`「檔案格式與輸出」的檔名，在 `_diagram/static/` 找這個圖名的檔，依頁面的亮暗主題顯示對應的一張，讀者切換主題時跟著換
- 放在哪、怎麼引用照本檔，不用 static-diagram「檔案格式與輸出」裡「放哪」「在文件裡引用」的預設
- 正文
    - 只有一步：`<ex-fig of="<圖名>" />`
    - 分步：`<ex-fig of="<圖名>" at="<N>" />`，每一步放在講那一步的段落旁，同一張圖放好幾次，各寫自己的 `at`
- `caption="…"` 加圖說，只補圖上沒有的那一句；`alt="…"` 給螢幕閱讀器與佔位圖，省略時用 `caption`
- 外殼以 SVG 自己的寬為最大顯示寬度並置中，超過內容欄 (h3 以下還要扣巢狀縮排) 時等比縮小，字跟著變小。圖寬上限照 `design-principles/references/style.md`「尺寸」
- 產生圖用的原始檔 (例：spec) 也放 `_diagram/static/`，檔名同圖名，改圖時從它重產
- check.py 檢查每個 `<ex-fig>` 指到的檔都在：兩種主題都有、分步的每一步都有、`at` 對得上單步或分步

### 佔位與 brief

圖還沒畫時：

1. 照常寫 `<ex-fig>`，分步的圖每一步都放，並寫 `alt`
2. `uv run <skill>/scripts/page.py brief <頁面> <圖名>` 建立 `_diagram/static/<圖名>.brief.md`，填完各欄。brief 只寫內容，長相交給畫圖的一方
3. 外殼在圖的位置顯示「待補的圖」與 `alt`；check.py 把它列為「待補」，不算錯誤
4. 畫好後刪掉 brief (check.py 會提醒)

### 交給 static-diagram

補靜態圖沿用寫頁的 context (`SKILL.md`「流程」)：照 `static-diagram/references/brief.md` 填好任務說明，一次列出這頁所有待補的圖，再交給寫頁的同一個 context 照它畫 (範本開頭寫了沿用既有 context 時怎麼用)。各欄的意思見它的「各欄的意思」，explainer 這邊填的值：

- 主題：explainer 的主題資料夾名 (一個主題資料夾的圖都同主題)
- `<輸出資料夾>/<name>`：`<根目錄>/_diagram/static/<圖名>`
- 問題、步數：寫「見參考資料的 `<圖名>.brief.md`」
- 同主題舊圖：`uv run <skill>/scripts/page.py figs <根目錄>/<主題>/*.html` 列出的已畫好的靜態圖，只留 `<desc>` 的主題是本主題的 (重用自別的主題的不列)
- 參考資料：每張圖的 brief (`<根目錄>/_diagram/static/<圖名>.brief.md`)，與 brief 裡數字的出處

配色沿用同主題舊圖的登記 (`design-principles/references/style.md`「2. 同主題一致性」)。

## 互動圖

只在動態圖模式做。動態圖模式只放佔位圖，正式圖等之後補圖時再做；這時只做三件事：

1. 照 `interactive-diagram/references/embed.md`「佔位圖」在 `<根目錄>/_diagram/interactive/<圖名>/` 建立佔位圖，不讀、不改產出的檔案
2. 在那一節放 iframe，`src` 寫 `../_diagram/interactive/<圖名>/index.html`，再給 `title` 與高度 (`style="height:<預估正式圖的高度>px"`)。外觀由外殼照 embed.md「iframe 與高度」的嵌入片段處理，頁面上不寫
    - 清單標「替換」的拿掉原本的靜態圖 (`<ex-fig>` 那行；圖檔用 `page.py users` 確認沒有別頁在用才刪)
    - 「並存」的保留原圖，iframe 放在它旁邊
3. 回報 (見 `<skill>/references/page/brief.md`「回報」的動態圖那行)

- 概念色照 embed.md「概念色」的寫法，沿用同主題靜態圖的登記 (`design-principles/references/style.md`「2. 同主題一致性」)
- 外殼會把頁面的亮暗主題送給 iframe；check.py 會檢查 iframe 的檔案存在，還是佔位圖的列為「待補」，不算錯誤

### 交給 interactive-diagram

任務說明用 `interactive-diagram/references/brief.md`，一張一份。explainer 這邊給：

- 放佔位圖時那張圖的回報 (結論句、概念與色調、iframe 所在的頁面、小節與高度)
- 存到：`<根目錄>/_diagram/interactive/<圖名>/index.html`
- 材料：頁面那一節，與數字來自原始材料時的出處

補好後確認頁面上 iframe 的高度不小於圖要的高度：用 `interactive-diagram/scripts/check.py` 對頁面檢查 (用法見 embed.md「iframe 與高度」)。

## 現成的圖片

動畫 gif、外部來源的圖寫 `<img src="../_diagram/static/<檔名>" alt="…">`；檔案不存在時 check.py 會報。
