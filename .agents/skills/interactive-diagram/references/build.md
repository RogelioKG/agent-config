# 製作

## 檔案

```
<圖名>/
  index.html
  style.css    開頭貼 assets/base.css
  script.js    開頭貼 assets/base.js
```

- 資料夾裡只有這三個檔，和 CodePen 新版編輯器匯出的格式相同 (`references/examples/am-fm/src/`)；多出任何檔案 check.py 都會報錯。每張圖自給自足，不引用資料夾外的本機檔案 (`references/embed.md`)。
- index.html：`<html lang="zh-Hant">`、`<meta charset>`、`<meta name="viewport">`、`<title>`、`<link rel="stylesheet" href="./style.css">`，`<script src="./script.js">` 放在 `<body>` 最後。
- 腳本不寫註解，說明寫在這份文件。

## 底座

`assets/base.css` 與 `assets/base.js` 只提供不影響版面的部分：亮暗色票、撐滿 iframe、控制項外觀、主題、canvas 與動畫工具、reduced-motion。`assets/skeleton.html` 裡貼了同一份底座，改底座時一起改。版面 (誰在上、誰在旁、幾欄) 每張圖自己從 `references/layouts.md` 推。

### 色票 (base.css)

| token | 用途 | 暗 | 亮 |
| --- | --- | --- | --- |
| `--bg` | 頁面底色 | `#121826` | `#eef2f6` |
| `--card`、`--card-2` | 卡片、卡片裡再一層 (圖的底、按鈕) | `#1a2232`、`#212b3e` | `#ffffff`、`#f6f8fb` |
| `--line` | 1px 框、軸、滑桿軌道 | `#2c3850` | `#d5dce6` |
| `--text`、`--muted` | 主要文字、次要文字與刻度 | `#e8ecf4`、`#8f9ab0` | `#0f172a`、`#5b6578` |
| `--c1` ~ `--c4` | 概念色 (藍、紫、粉、青) | `#60a5fa` `#a78bfa` `#f472b6` `#22d3ee` | `#2563eb` `#7c3aed` `#be185d` `#0e7490` |
| `--good`、`--bad` | 正確的結果、代價與錯誤 | `#34d399`、`#fbbf24` | `#047857`、`#b45309` |
| `--on-tone` | 填色按鈕、徽章上的字 | `#121826` | `#ffffff` |
| `--sans`、`--num` | 內文與標題字型、數字字型 | | |
| `--fs-1` ~ `--fs-4` | 預設字級 scale，相鄰差約 1.2 倍以上：標題 (1.25rem)、名稱與數值與結論 (1rem)、說明與控制項 (0.8rem)、附註與徽章 (0.66rem)；文字盡量取這四級，要別的尺寸從它們換算 (check.py 會提示不在 scale 上的字級) | | |

- 暗色是預設；亮色寫在 `:root[data-theme="light"]`，還沒設定主題時跟著 `prefers-color-scheme: light`。
- 在 style.css 用概念命名別名，之後只用別名：`--msg: var(--c3);`。外部指定色值時 (`references/embed.md`「概念色」)，別名直接寫色值，`:root` 寫暗色、`:root[data-theme="light"]` 寫亮色。
- `--good` / `--bad` 只表示好壞；有用到時，概念色避開同色相。
- 對比：文字色、概念色在兩種主題的三層底上都至少 4.5:1，可以直接當文字色 (大字 3:1)。
- 不在 CSS 或 JS 寫色碼；canvas 用 `token('--msg')` 讀。

### 元件外觀 (base.css)

- `.card`：卡片 (底色、框、12px 圓角)；內距由圖自己定
- `button`：pill 按鈕；`aria-pressed="true"` 時填滿 `--tone` (沒設是 `--text`)；`:disabled` 變淡
- `.seg`：分段切換 (視圖分頁、情況切換)，裡面的 button 用 `aria-selected` 或 `aria-pressed`
- `input[type="range"]`：細軌道，thumb 用 `--tone`
- `.dot`：概念色圓點；`.badge`：越界徽章 (預設 `--bad`)；兩者都用 `--tone` 換色
- `output`、`.num`：數字字型、tabular
- `.concl`：結論句 (`--fs-2`、粗體、主要文字色)
- `.cap`：一行說明文字 (比例說明；`--fs-3`、次要色)
- `--tone` 寫在元素上：`<input type="range" style="--tone: var(--msg)">`，或在 style.css 用 class 設定

### 工具 (base.js)

- `REDUCED`：使用者是否要求減少動態
- `theme()`：目前的主題 (`"dark"` 或 `"light"`)；主題改變時 document 發出 `themechange` 事件
- `token(name)`：讀 CSS 變數
- `fitCanvas(canvas)`：依顯示大小與 devicePixelRatio 設定 canvas，回傳 `{ ctx, w, h }` (CSS px)；大小為 0 時 (在收合的區塊裡) 回傳 `null`，繪圖函式遇到 `null` 直接 return
- `onRedraw(fn)`：body 大小改變、字型載入完成、主題改變時呼叫 `fn` (同一格只呼叫一次)
- `animate(frame, { playing, onChange })`：每格呼叫 `frame(dt, t)`；回傳 `{ playing, play(), pause(), toggle() }`。預設 `playing = !REDUCED`；iframe 捲出畫面或分頁隱藏時自動停，回來再接續；`onChange(playing)` 用來同步播放鍵的文字和 `aria-pressed`

## 主題

- base.js 處理主題：預設跟隨系統，收到嵌入頁的主題訊息後改用指定的 (格式見 `references/embed.md`)，設在 `<html data-theme>`。
- SVG、DOM 的顏色直接用 CSS 變數 (`fill: var(--msg)`)，主題一換自動跟著變。
- canvas 畫上去就固定了：顏色在每次重畫時用 `token()` 讀，不在開頭存一份；把重畫函式交給 `onRedraw`，主題改變時就會重畫。動畫中的圖下一格自然會讀到新色。
- 兩種主題都要看：check.py 兩種都測，`--shot` 上排暗色、下排亮色。

## 尺寸：塞滿 iframe

- base.css 已把 `html, body` 設成 100% 高、`overflow: hidden`；body 的 padding、排版由圖自己寫。
- `body { min-height: <H>px }`：圖在 360px 寬時仍完整放得下的最小高度。它就是嵌入時給 iframe 的高度 (`references/embed.md`)，check.py 也用它測試。一般在 360 ~ 560 之間。
- 用 flex 或 grid 排：固定的部分 (控制項、標題、結論) 是 auto，主角 `flex: 1; min-height: 0` (grid 用 `minmax(0, 1fr)`)，吸收多出或不足的高度。
- canvas 放進 `position: relative` 的容器，`position: absolute; inset: 0; width: 100%; height: 100%`；用 `onRedraw` 重畫。
- iframe 裡的 media query 量的是 iframe 的寬度，可以直接用來處理窄版：控制項用 `repeat(auto-fit, minmax(…, 1fr))` 換行，窄時藏次要文字、縮小標籤欄。
- 寬度由宿主決定，一般文件的內容欄約 830 ~ 880px，手機約 340 ~ 360px；兩端都要成立。

## 繪圖

- **canvas**：連續曲線、大量的點、每格都要重畫的東西 (am-fm 的波形)。文字盡量放在 canvas 外的 DOM；必須畫在 canvas 上時用 `--num` 的字型，字型載入後重畫 (onRedraw 已處理)。
- **SVG 或 DOM**：有結構的圖 (方塊、箭頭、表格、位元欄)、要一步步出現、要能聚焦或 hover 的東西。文字用 DOM 排，才會正確換行。
- 所有畫面從同一份 state 畫出來：輸入 → 更新 state → `derive()` 算出衍生量 → 重畫。不在事件處理裡直接改畫面的一部分。
- 有意疊在圖上的 DOM 標籤 (例：標在曲線上的數值) 加 `data-overlay`，check.py 的重疊檢查會略過它。

## 示意值

- 拿不到真實資料、或真實數字只會分散注意力時，可以用示意值 (例：RAM 約 100 ns)。數字仍由程式算出，彼此一致。
- 示意值不標示：不加圖例、不加特殊樣式、不寫「示意值」字樣。

## 互動

- **控制項**：名稱、目前值 (`<output>`，含單位)、概念色圓點寫在一起；值改變時同時更新 output。
  - `<label>` 裡同時有 `<output>` 與 `<input>` 時，label 會綁到排在前面的 output，input 反而沒有名稱 (am-fm 就是這樣)；input 要另外加 `aria-label`，或 label 用 `for` 指定。
  - 範圍包含有教學意義的極端；step 讓讀者停得在整數或代表值。
- **衍生量**：集中在一個 `derive()` 計算；越界條件 (m > 1) 也在這裡判斷，顯示或隱藏徽章。
- **步進**：上一步、下一步按鈕在頭尾時 `disabled`；鍵盤 ← → 也能走 (焦點不在輸入框時)；步驟說明的容器加 `aria-live="polite"`。
- **分頁、切換**：`role="tablist"` / `tab` / `tabpanel` 加 `aria-selected`、`aria-controls`；開關用 `aria-pressed`。切換後呼叫重畫 (原本隱藏的 canvas 大小是 0)。
- **動畫**：只有本身在變的量才動；用 `animate()`，附暫停鍵。
- **聲音等其他感官**：選配，只在能加深那一件事時做 (am-fm 的「AM 的感覺」)；預設關閉，使用者按下才發聲 (瀏覽器也禁止自動播放)。

## 無障礙

清單見 SKILL.md「原則」13，補充：

- 只有圖示的按鈕加 `aria-label`。
- canvas、SVG 的 `aria-label` 寫它畫的是什麼 (「AM 波形」)；純裝飾的加 `aria-hidden="true"`。
- focus ring 用 base.css 的 `:focus-visible`，不要拿掉。
- 文字對比的限制見「色票」。

## 驗收

1. `python3 <skill>/scripts/check.py <圖>/index.html --shot <暫存目錄>/<圖名>.png`，修到 OK。它用 headless 瀏覽器 (brave、chromium 等) 開圖，檢查：
    - 資料夾裡只有 index.html、style.css、script.js (佔位圖只有 index.html)，index.html 引用 `./style.css`、`./script.js`，不引用資料夾外的檔案
    - index.html 引用的本機檔案存在、沒有 JS 錯誤
    - `body` 有 min-height (印出的「嵌入高度」就是它)
    - 在 880 × H、360 × H、880 × 1.5H 三種大小、暗亮兩種主題下：內容不超出 iframe、元素不超出畫面、文字沒被截斷、文字和其他元素 (文字、canvas、控制項) 沒有重疊、DOM 文字對比夠 (canvas 裡的字要自己看)
    - 送主題訊息後 `<html data-theme>` 跟著變、兩種主題的底色不同
    - `<html lang>`、`<title>`、控制項的名稱、canvas 與 SVG 的 aria-label
    - `prefers-reduced-motion` 時畫面不會自己動
    - 寬度可用 `--widths 880,360` 改，高度可用 `--height` 指定
    - 字級不屬於 `--fs-1` ~ `--fs-4` 換算值時，印一行「提示」列出 (不算錯誤、不影響結果)
    - 檔案還是佔位圖時印一行提示 (不算錯誤)
2. 看截圖 (880 與 360 並排，上排暗色、下排亮色)：那一句結論一眼找得到、顏色從控制項到圖到文字對得上、窄版沒有擠壓。照 `references/layouts.md` 的「版面檢查」再看一次。
3. 手動：每個控制項拉到兩端，極端值不破圖、徽章出現在對的地方；用 Tab 走一遍所有控制項。
