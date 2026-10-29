# 對外介面

互動圖是獨立的頁面，不依賴任何宿主。嵌入它的一方 (下稱宿主) 只需要照這份介面：檔案放哪、iframe 怎麼寫、要不要送主題、要不要指定概念色、圖還沒好時先放什麼。

## 檔案

```
<圖的資料夾>/          (= <放在哪>/<圖名>/)
  index.html
  style.css
  script.js
```

- 圖名英文 kebab-case。資料夾放在哪由宿主決定；宿主沒有自己的規則時，放在宿主文件所在的資料夾。
- 宿主用從宿主文件到 `<圖的資料夾>/index.html` 的相對路徑嵌入。
- 資料夾裡只有這三個檔 (CodePen 匯出的格式)，index.html 以 `./style.css`、`./script.js` 引用，不引用資料夾外的檔案；搬走或託管都不會斷。

## iframe 與高度

```html
<iframe src="<圖的資料夾>/index.html" title="<這張圖回答的問題>" loading="lazy" style="display:block;width:100%;height:<H>px;border:0;border-radius:12px"></iframe>
```

- 寬度 100%，圖要在 360 ~ 880px 寬之間都成立。
- 高度 H = 圖的 `body` min-height，`check.py` 會印出「嵌入高度」。可以更高 (圖會伸縮填滿)，不能更矮。
- `title` 寫這張圖回答的問題；圖裡已經有一句結論，宿主不必另加圖說。
- 宿主所在的區塊收合時 iframe 大小是 0，展開後圖會自己重畫。

## 主題訊息

- 圖預設跟隨 `prefers-color-scheme`，設定在 `<html data-theme="dark | light">`。
- 宿主可以送訊息指定主題；收到第一則之後，圖就只聽宿主的，不再跟系統：

  ```js
  iframe.contentWindow.postMessage({ type: "theme", theme: "dark" }, "*");
  ```

  `theme` 是 `"dark"` 或 `"light"`；圖只接受來自 `window.parent` 的訊息。
- 宿主要在 iframe 每次 `load` 時送一次，自己的主題改變時再對每個 iframe 送一次。
- 不送訊息的宿主，只有在它自己也跟隨系統主題時才會一致。例：Notion 不會送，Notion 設成「跟隨系統」時才和圖一致。

## 概念色

宿主在 `references/brief.md` 的「概念與顏色」與佔位圖的 `--concept` 用同一種寫法，每個概念給一個顏色：

- 色票名：`c1` ~ `c4` (藍、紫、粉、青)、`good` (綠，正確的結果)、`bad` (琥珀，代價與錯誤)，亮暗各一組，色值見 `references/build.md`「色票」
- 色值：暗色、亮色各一，要讓圖的顏色對上宿主頁面時用 (例：`訊息：#60a5fa / #2563eb`)
    - 做圖的人把它寫進 style.css 的概念別名 (`:root` 與 `:root[data-theme="light"]` 各一)
    - 兩種主題的文字對比都要過 check.py；某個主題不夠時維持色值，那段字改放到對比夠的底上或改用 `--text`
- 沒給顏色時用預設色票，由做圖的人分配

## 佔位圖

圖還沒做好、宿主想先交付時，先放佔位圖；之後做圖的人直接覆寫同一個路徑，宿主的 iframe 那行不用改。宿主只透過 `scripts/placeholder.py` 建立與辨認佔位圖，不讀、不改它產出的檔案。

- 建立：`python3 <skill>/scripts/placeholder.py new <圖的資料夾> --title <標題> --takeaway <結論句> [--concept <名稱>=<顏色> ...]`
    - 產出 `<圖的資料夾>/index.html`，資料夾裡只有它
    - 標題顯示在左上，結論句顯示在底部「這張圖要講」
    - `--concept` 每個概念一個，依序給，最多 4 個；顏色照上面「概念色」，寫成 `c1` 或 `#60a5fa/#2563eb`
    - 資料夾裡已經是佔位圖時覆寫 (重跑就能改字)；已有正式的圖或其他檔案時拒絕
- 辨認：`python3 <skill>/scripts/placeholder.py detect <圖的 index.html 或資料夾> ...` 照輸入原樣印出其中還是佔位圖的，每行一個；正式的圖與不存在的路徑不印
    - 宿主的檢查工具用它把佔位圖列為待補；覆寫成正式的圖後就不再列出
    - `check.py` 遇到佔位圖會提示
- iframe 高度照正式圖預計的高度給；佔位圖的 min-height 是 260px，更高時會填滿
- 佔位圖是「軌道網格」：淡淡的網格上，幾顆概念色的粒子沿軌道緩慢滑行，經過交叉點時短暫亮起。輪廓中性，不暗示正式圖的版面；亮度與速度克制、不搶正文；iframe 捲出畫面時暫停；reduced-motion 時是靜態構圖。支援上面的主題訊息。

## 託管

只吃網址的平台 (例：Notion 的 Embed 區塊) 不能嵌本機檔案 (上傳 .html 只會變成附件)，要先把圖託管到公開網址，再貼網址。區塊高度可以拖拉時，拉到不小於嵌入高度。

- 託管用 CodePen。
- 打包：`python3 scripts/pack.py <圖的資料夾> [輸出路徑]`，確認三個檔齊全、沒有多餘檔案、不是佔位圖後，輸出 `<圖名>.zip` (預設在目前目錄)，zip 裡只有 index.html、style.css、script.js，沒有上層資料夾。
- 新版 CodePen 能不能直接上傳這個 zip 還沒驗證；不能的話，把三個檔的內容分別貼進 HTML / CSS / JS 三格 (HTML 那格只貼 `<body>` 裡的內容)。
- 上傳步驟待第一次實際操作後補上。
