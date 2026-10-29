# 製作

## 檔案

```
<圖名>/
  index.html
  style.css    開頭貼 assets/base.css
  script.js    開頭貼 assets/base.js
```

- 資料夾裡只有這三個檔，和 CodePen 新版編輯器匯出的格式相同 (`references/examples/am-fm/src/`)。
- 每張圖自給自足，不引用資料夾外的本機檔案。
- 預設不引用函式庫，資料寫在 script.js (`file://` 不能 fetch)。
- index.html：`<html lang="zh-Hant">`、`<meta charset>`、`<meta name="viewport">`、`<title>`、`<link rel="stylesheet" href="./style.css">`，`<script src="./script.js">` 放在 `<body>` 最後。
- style.css、script.js 不寫註解 (底座的 begin / end 標記除外)，說明寫在這份文件。

## 底座

`assets/base.css` 與 `assets/base.js` 只提供不影響版面的部分：token 變數、撐滿 iframe、頁面卡片、控制項外觀、主題、canvas 與動畫工具、reduced-motion。

- 兩個檔從 `base.css:begin` / `base.js:begin` 到對應的 `end` 標記整段貼進 style.css、script.js 開頭，標記一起貼。
- base.css 的 token 段 (`tokens:begin` ~ `tokens:end`) 由 `scripts/sync_base.py` 從 `design-principles/assets/tokens.json` 產生，不手改。token 段以外的部分改了以後也跑它，換進貼了底座的檔案。
- `design-principles/assets/tokens.json` 改了以後跑 `uv run scripts/sync_base.py`：重產 token 段，再把新底座換進 `assets/skeleton.html`、`references/examples/` 與命令列給的檔案 (例：既有圖的 style.css、script.js)。`--check` 只列出過期的檔。

### 變數 (base.css)

- design-principles 的 token 都是 CSS 變數，命名見 `design-principles/scripts/css.py` 的說明 (例：`--blue-soft`)。
- 字號用 `--fs-1` ~ `--fs-4` (依序等於 `--fs-figure-title`、`-label`、`-text`、`-note`)，其餘用 token 名。
- 亮色寫在 `:root`，暗色在 `[data-theme="dark"]`；還沒設定主題時跟著 `prefers-color-scheme`。
- 在 style.css 用概念命名別名，之後只用別名：`--msg: var(--pink);`。外部指定色值時 (`references/embed.md`「概念色」)，別名直接寫色值，`:root` 寫亮色、`:root[data-theme="dark"]` 寫暗色。
- 不在 CSS 或 JS 寫色碼與數值；canvas 用 `token('--msg')` 讀。

### 頁面與元件 (base.css)

外觀照 `design-principles/references/style.md` (頁面照「底色與深度」，元件照「控制項狀態」與「控制項的圖示與大小」)，底座已畫好，圖只用下列名稱與屬性。

- 頁面：`html`、`body` 已是那張卡片 (底色、框、圓角)。
- `h1`：圖的標題
- `button`：`aria-pressed="true"` 時填滿 `--tone`，`:disabled` 時停用
- `button[data-icon]`：圖示按鈕，和文字按鈕同高的正圓 (圖示見「工具」的 `icon()`)
- `.seg`：分段切換 (視圖分頁、情況切換)，裡面的 button 用 `aria-selected` 或 `aria-pressed`
- `input[type="range"]`：滑桿，thumb 用 `--tone`；整條高 24px，就是它的可點範圍
- `.dot`：概念色圓點，用 `--tone` 換色
- `.badge`：越界徽章 (預設 `--amber`)，用 `--tone` 換色
- `output`、`.num`：數字讀數
- `.concl`：結論句
- `.cap`：一行說明文字
- `:focus-visible`：focus 外框，圖裡不覆寫
- `--tone` 寫在元素上：`<input type="range" style="--tone: var(--msg)">`，或在 style.css 用 class 設定

### 工具 (base.js)

下列名稱是底座的全域名稱，圖裡不再宣告同名的變數。

- `REDUCED`：使用者是否要求減少動態
- `theme()`：目前的主題 (`"dark"` 或 `"light"`)。主題改變時 document 發出 `themechange` 事件
- `token(name)`：讀 CSS 變數
- `stroke(role)`：讀 `--stroke-<role>` 成數字，canvas 的 `lineWidth` 用它
- `fitCanvas(canvas)`：依顯示大小與 devicePixelRatio 設定 canvas，回傳 `{ ctx, w, h }` (CSS px)。大小為 0 時 (在收合的區塊裡) 回傳 `null`，繪圖函式遇到 `null` 直接 return
- `onRedraw(fn)`：body 大小改變、字型載入完成、主題改變時呼叫 `fn` (同一格只呼叫一次)
- `ICONS`、`icon(el, name, label)`：圖示。
    - `name` 是 `play`、`pause`、`prev`、`next`、`reset`、`sound`、`mute`，畫成 `el` 的內容 (內嵌 SVG，`currentColor`、`--stroke-line`)，並設 `data-icon`。
    - 有 `label` 時設成 `aria-label`。狀態切換時用同一個呼叫換圖示與名稱。
    - HTML 裡寫了 `data-icon="<name>"` 的元素，載入時自動畫上。
- `animate(frame, { playing, button, onChange })`：每格呼叫 `frame(dt, t)`，回傳 `{ playing, play(), pause(), toggle() }`
    - 預設 `playing = !REDUCED`
    - iframe 捲出畫面或分頁隱藏時自動停，回來再接續
    - `button`：播放鍵。綁好點擊，播放中畫 `pause`、名稱「暫停」，暫停中畫 `play`、名稱「播放」
    - `onChange(playing)`：播放狀態改變時要一起做的事 (例：聲音跟著停)

## 主題

- base.js 處理主題：預設跟隨系統，收到嵌入頁的主題訊息後改用指定的 (格式見 `references/embed.md`)，設在 `<html data-theme>`。
- SVG、DOM 的顏色直接用 CSS 變數 (`fill: var(--msg)`)，主題一換自動跟著變。
- canvas 畫上去就固定了。
    - 顏色在每次重畫時用 `token()` 讀，不在開頭存一份。
    - 把重畫函式交給 `onRedraw`，主題改變時就會重畫。動畫中的圖下一格自然會讀到新色。
- 亮暗兩種都要成立。

## 尺寸：塞滿 iframe

- base.css 已把 `html, body` 設成 100% 高、`overflow: hidden`，框畫在 body 上 (`box-sizing: border-box`，min-height 含框)；body 的 padding、排版由圖自己寫。
- `body { min-height: <H>px }`：圖在 360px 寬時仍完整放得下的最小高度。它就是嵌入時給 iframe 的高度 (`references/embed.md`「iframe 與高度」)，check.py 也用它測試。一般在 360 ~ 560 之間。
- iframe 比 H 矮時，底部會被 `overflow: hidden` 切掉。
- 用 flex 或 grid 排：固定的部分 (控制項、標題、結論) 是 auto，主角 `flex: 1; min-height: 0` (grid 用 `minmax(0, 1fr)`)，吸收多出或不足的高度。
- canvas 放進 `position: relative` 的容器，`position: absolute; inset: 0; width: 100%; height: 100%`；用 `onRedraw` 重畫。
- iframe 裡的 media query 量的是 iframe 的寬度，可以直接用來處理窄版：控制項用 `repeat(auto-fit, minmax(…, 1fr))` 換行。
- 主體圖：canvas (`aria-hidden`、`data-overlay` 的除外) 都算，SVG 或 DOM 畫的主體在畫面本身加 `data-plot` (不包住控制項與文字區塊)。窄版的高度要求見 `design-principles/references/forms/interactive.md`「版面檢查」，實作上依序：
    1. 標籤欄在 media query 裡縮窄，再改成一欄、標籤排在圖上方。
    2. 次要文字 (例：可收合的說明) 在 media query 裡 `display: none`。
    3. 加大 `body` 的 min-height。它也是寬版的高度，主角在寬版跟著變高。
- 寬度由宿主決定，最寬與最窄照 `design-principles/references/style.md`「尺寸」，兩端都要成立。

## 繪圖

- **canvas**：連續曲線、大量的點、每格都要重畫的東西 (am-fm 的波形)。
    - 文字盡量放在 canvas 外的 DOM。
    - 必須畫在 canvas 上時用 `--num` 的字型，字型載入後重畫 (onRedraw 已處理)。
- **SVG 或 DOM**：有結構的圖 (方塊、箭頭、表格、位元欄)、要一步步出現、要能聚焦或 hover 的東西。文字用 DOM 排，才會正確換行、窄版也維持字號。
- 連線要接在 DOM 元素之間時，用一層 `position: absolute` 的 SVG 疊在上面，在 `onRedraw` 與狀態改變時依元素的 `getBoundingClientRect()` 重畫。
- 所有畫面從同一份 state 畫出來：輸入 → 更新 state → `derive()` 算出衍生量 → 重畫。不在事件處理裡直接改畫面的一部分。
- 有意疊在圖上的元素 (標在曲線上的數值、連線用的 SVG) 加 `data-overlay`，check.py 的重疊檢查會略過它。

## 互動

- **控制項**：名稱、目前值 (`<output>`，含單位)、概念色圓點寫在一起。
  - 值改變時同時更新 output。
  - `<label>` 裡同時有 `<output>` 與 `<input>` 時，label 會綁到排在前面的 output，input 反而沒有名稱 (am-fm 就是這樣)；input 要另外加 `aria-label`，或 label 用 `for` 指定。
- **衍生量**：集中在一個 `derive()` 計算，越界條件也在這裡判斷，顯示或隱藏徽章。
- **圖示或文字**：哪些按鈕用圖示照 `design-principles/references/style.md`「控制項的圖示與大小」，圖示用 `icon()` 畫。
- **步進**。
  - 上一步、下一步、重來用 `prev`、`next`、`reset`；上一步、下一步在頭尾時 `disabled`。
  - 鍵盤 ← → 也能走 (焦點不在輸入框時)。
  - 步驟說明的容器加 `aria-live="polite"`。
- **hover 連動**：同時綁 `pointerenter` 與 `focus`，元素加 `tabindex="0"`，鍵盤也拿得到。
- **分頁、切換**。
  - 分頁用 `role="tablist"` / `tab` / `tabpanel`，加 `aria-selected`、`aria-controls`。
  - 文字的開關用 `aria-pressed`。圖示按鈕靠換圖示表示狀態，不加 `aria-pressed`。
  - 切換後呼叫重畫 (原本隱藏的 canvas 大小是 0)。
- **動畫**：用 `animate()`，播放鍵交給 `button`。
- **聲音**。
  - 用 Web Audio。`AudioContext` 在使用者按下後才建立或 resume (瀏覽器禁止自動播放)。例：am-fm 的「AM 的感覺」。
  - 聲音開關：有聲時 `icon(btn, "sound", "靜音")`，靜音時 `icon(btn, "mute", "開啟聲音")`。

## 無障礙

要求見 `design-principles/references/forms/interactive.md`「原則」的無障礙，這裡只寫實作。

- 圖示按鈕的名稱用 `icon()` 的 `label` 設成 `aria-label`，寫按下去會做的事。
- 可點範圍：底座的按鈕、分頁、滑桿已有 24 × 24 以上。自己做的可點元素 (`summary`、可點的 DOM 元素) 用 padding 補到 24 × 24。
- canvas、SVG 的 `aria-label` 寫它畫的是什麼 (「AM 波形」)；純裝飾的加 `aria-hidden="true"`。
- reduced-motion：`animate()` 預設暫停，base.css 取消 CSS 動畫與過渡。

## 驗收

1. `uv run <skill>/scripts/check.py <圖>/index.html --shot <暫存目錄>/<圖名>.png`，修到 OK。它用 headless 瀏覽器 (brave、chromium 等) 開圖，檢查：
    - 資料夾裡只有 index.html、style.css、script.js (佔位圖只有 index.html)，index.html 引用 `./style.css`、`./script.js`，不引用資料夾外的檔案
    - index.html 引用的本機檔案存在、沒有 JS 錯誤
    - `body` 有 min-height (印出的「嵌入高度」就是它)
    - 在 840 × H、360 × H、840 × 1.5H 三種大小、暗亮兩種主題、每個分頁 (`role="tab"` 逐一點開) 下：
        - 內容不超出 iframe、元素不超出畫面、文字沒被截斷、文字和其他元素 (文字、canvas、控制項) 沒有重疊、DOM 文字對比夠 (canvas 裡的字要自己看)
        - 主體圖 (canvas、`data-plot`) 從上緣到下緣至少佔 iframe 高的 40%，每張至少 48px。沒有主體圖時印一行提示
        - 可點元素 (button、input、select、summary、`role="tab"` 等) 至少 24 × 24px
    - 送主題訊息後 `<html data-theme>` 跟著變、兩種主題的底色不同
    - `<html lang>`、`<title>`、控制項的名稱、canvas 與 SVG 的 aria-label
    - `prefers-reduced-motion` 時畫面不會自己動
    - 寬度可用 `--widths 840,360` 改，高度可用 `--height` 指定
    - 給了 `--host <嵌入的文件>` 時，文件裡指向這張圖的 iframe 高度不能小於 H
    - 分頁以外，之後才出現的內容 (步進的後面幾步、切換後的情況) 用 `--run` 先執行一段 JS 再檢查 (例：`--run 'go(5)'`)，每個要看的狀態各跑一次
    - 字號不在 `--fs-1` ~ `--fs-4` 上時，印一行「提示」列出 (不算錯誤)
    - 檔案還是佔位圖時印一行提示 (不算錯誤)
2. 看截圖 (840 與 360 並排，上排暗色、下排亮色)：照 `design-principles/references/principles.md`「5. 交付前清單」與 `design-principles/references/forms/interactive.md`「版面檢查」各看一次。
3. 手動。
    - 每個控制項拉到兩端，極端值不破圖、徽章出現在對的地方。
    - 步進走到頭尾。
    - 用 Tab 走一遍所有控制項。
