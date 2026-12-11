---
name: explainer shell
description: Docus 式的閱讀頁，內容是照知識結構巢狀展開、可收合的推導
colors:
  canvas: "#ffffff"
  canvas-soft: "#f8fafc"
  canvas-muted: "#f1f5f9"
  hairline: "#e2e8f0"
  hairline-strong: "#cbd5e1"
  ink: "#0f172a"
  ink-secondary: "#334155"
  muted: "#64748b"
  emerald: "#047857"
  emerald-mark: "#10b981"
  emerald-soft: "#ecfdf5"
  emerald-line: "#a7f3d0"
  amber-cost: "#b45309"
  amber-mark: "#f59e0b"
  amber-soft: "#fffbeb"
  tone-1: "#2563eb"
  tone-1-soft: "#eff6ff"
  tone-2: "#7c3aed"
  tone-2-soft: "#f5f3ff"
  tone-3: "#be185d"
  tone-3-soft: "#fdf2f8"
  tone-4: "#0e7490"
  tone-4-soft: "#ecfeff"
  canvas-dark: "#020617"
  canvas-soft-dark: "#0a1122"
  canvas-muted-dark: "#111a2e"
  hairline-dark: "#1e293b"
  hairline-strong-dark: "#334155"
  ink-dark: "#e2e8f0"
  ink-secondary-dark: "#cbd5e1"
  muted-dark: "#94a3b8"
  emerald-dark: "#34d399"
  emerald-mark-dark: "#34d399"
  emerald-soft-dark: "rgb(52 211 153 / 0.1)"
  emerald-line-dark: "rgb(52 211 153 / 0.35)"
  amber-cost-dark: "#fbbf24"
  amber-mark-dark: "#f59e0b"
  amber-soft-dark: "rgb(251 191 36 / 0.08)"
  tone-1-dark: "#60a5fa"
  tone-1-soft-dark: "rgb(96 165 250 / 0.12)"
  tone-2-dark: "#a78bfa"
  tone-2-soft-dark: "rgb(167 139 250 / 0.12)"
  tone-3-dark: "#f472b6"
  tone-3-soft-dark: "rgb(244 114 182 / 0.12)"
  tone-4-dark: "#22d3ee"
  tone-4-soft-dark: "rgb(34 211 238 / 0.1)"
  code-ink: "color-mix(in oklab, #0f172a 40%, #047857)"
  code-wash: "rgb(100 116 139 / 0.07)"
  guide: "#e9eef4"
  code-ink-dark: "color-mix(in oklab, #e2e8f0 40%, #34d399)"
  code-wash-dark: "rgb(148 163 184 / 0.08)"
  guide-dark: "#172033"
  scrim: "rgb(15 23 42 / 0.3)"
  scrim-dark: "rgb(0 0 0 / 0.6)"
typography:
  display-mobile:
    fontFamily: "Public Sans, Noto Sans TC, system-ui, sans-serif"
    fontSize: "30px"
    fontWeight: 700
    lineHeight: 1.25
  index:
    fontFamily: "Public Sans, Noto Sans TC, system-ui, sans-serif"
    fontSize: "12.5px"
    fontWeight: 400
    lineHeight: 1.45
  display:
    fontFamily: "Public Sans, Noto Sans TC, PingFang TC, Microsoft JhengHei, system-ui, sans-serif"
    fontSize: "36px"
    fontWeight: 700
    lineHeight: 1.25
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Public Sans, Noto Sans TC, system-ui, sans-serif"
    fontSize: "26px"
    fontWeight: 700
    lineHeight: 1.35
    letterSpacing: "-0.015em"
  title-sub:
    fontFamily: "Public Sans, Noto Sans TC, system-ui, sans-serif"
    fontSize: "20px"
    fontWeight: 700
    lineHeight: 1.45
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Public Sans, Noto Sans TC, PingFang TC, Microsoft JhengHei, system-ui, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.85
  meta:
    fontFamily: "Public Sans, Noto Sans TC, system-ui, sans-serif"
    fontSize: "15.5px"
    fontWeight: 400
    lineHeight: 1.7
  label:
    fontFamily: "Public Sans, Noto Sans TC, system-ui, sans-serif"
    fontSize: "14.5px"
    fontWeight: 400
    lineHeight: 1.45
  caption:
    fontFamily: "Public Sans, Noto Sans TC, system-ui, sans-serif"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.5
  code:
    fontFamily: "JetBrains Mono, Noto Sans TC, ui-monospace, SFMono-Regular, Menlo, monospace"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.65
  figure-label:
    fontFamily: "Public Sans, Noto Sans TC, system-ui, sans-serif"
    fontSize: "13.5px"
    fontWeight: 500
  figure-small:
    fontFamily: "Public Sans, Noto Sans TC, system-ui, sans-serif"
    fontSize: "11.5px"
    fontWeight: 400
  figure-mono:
    fontFamily: "JetBrains Mono, Noto Sans TC, ui-monospace, monospace"
    fontSize: "11.5px"
    fontWeight: 400
rounded:
  segment: "3px"
  focus: "4px"
  chip: "5px"
  sm: "6px"
  md: "8px"
  lg: "10px"
  xl: "12px"
  panel: "14px"
  full: "999px"
spacing:
  gutter: "32px"
  gutter-mobile: "16px"
  column-gap: "56px"
  content-max: "880px"
  section-gap: "64px"
  nest-indent: "1.5em"
  nest-indent-mobile: "1em"
  block-gap: "18px"
  header: "60px"
components:
  icon-button:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    rounded: "{rounded.md}"
    size: "36px"
  code-caption:
    backgroundColor: "{colors.canvas-muted}"
    textColor: "{colors.muted}"
    typography: "{typography.code}"
    padding: "7px 18px"
  reveal-button:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.emerald}"
    rounded: "{rounded.md}"
    padding: "8px 14px"
  reveal-button-hover:
    backgroundColor: "{colors.emerald-soft}"
    textColor: "{colors.emerald}"
  tree-item:
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.sm}"
    padding: "5px 10px"
  tree-item-current:
    backgroundColor: "{colors.emerald-soft}"
    textColor: "{colors.emerald}"
    rounded: "{rounded.sm}"
    padding: "5px 10px"
  chip-pending:
    textColor: "{colors.muted}"
    rounded: "{rounded.chip}"
    padding: "4px 6px"
  toc-link:
    textColor: "{colors.muted}"
    padding: "5px 10px 5px 14px"
  toc-link-active:
    textColor: "{colors.emerald}"
    padding: "5px 10px 5px 14px"
  quiz-card:
    backgroundColor: "{colors.canvas}"
    rounded: "{rounded.xl}"
    padding: "18px 20px"
  quiz-answer:
    backgroundColor: "{colors.canvas-soft}"
    rounded: "{rounded.md}"
    padding: "14px 16px"
  status-chip:
    backgroundColor: "{colors.canvas-soft}"
    textColor: "{colors.ink-secondary}"
    typography: "{typography.caption}"
    rounded: "{rounded.full}"
    padding: "0 10px 0 8px"
    height: "26px"
  surround-link:
    textColor: "{colors.ink}"
    rounded: "{rounded.xl}"
    padding: "16px 18px"
  term-popover:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.lg}"
    padding: "10px 12px"
    width: "max-content"
  code-inline:
    backgroundColor: "{colors.code-wash}"
    textColor: "{colors.code-ink}"
    typography: "{typography.code}"
    rounded: "{rounded.focus}"
    padding: "0.08em 0.3em"
  code-block:
    backgroundColor: "{colors.canvas-soft}"
    typography: "{typography.code}"
    rounded: "{rounded.lg}"
    padding: "14px 18px"
  interactive-widget:
    backgroundColor: "{colors.canvas-soft}"
    rounded: "{rounded.xl}"
    padding: "16px"
  widget-input:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink}"
    typography: "{typography.code}"
    rounded: "{rounded.sm}"
    padding: "4px 10px"
---

# Design System: explainer shell

自我檢查：網址加 `?check` 時，外殼展開所有區塊、檢查渲染問題與圖中文字的重疊，把結果寫進 `<html data-ex-check>`；`scripts/check.py` 以 headless 瀏覽器讀出並印成報告 (`python3 scripts/check.py <頁面> [...]`)，要先跑 build_index.py。它不判斷內容與結構。

實作檔案：`assets/explainer.js` (外殼：載入 Vue、marked、Tailwind，注入樣式與元件；code block 依 fence 的語言用 Shiki 非同步上色，深淺主題各一套)、`assets/explainer.css` (token 與元件樣式)、`assets/page.html` (頁面樣板)、`assets/index.html` (索引頁樣板)。頁面只含內容與設定，透過 `../_explainer/explainer.js` 載入外殼；圖放在根目錄的 `_diagram/` (`static/` 自畫圖與圖片、`interactive/` 互動圖，所有主題共用)，自畫圖由外殼依正文的 `<ex-fig>` 載入；樹讀自同資料夾的 `_tree.js`。

## Overview

**Creative North Star: "The Foldable Derivation"**

這是一張 Docus 式的技術文件頁：白底 (暗色是 slate-950)、slate 中性色、1px hairline、8 ~ 12px 圓角、Public Sans 配 Noto Sans TC。內容照知識本身的結構巢狀展開：h2 是主要部分，h3 以下的小節與帶有細節的編號步驟都能收合，每深一層縮排 1.5em，左側掛一條淡淡的引導線 (像編輯器的縮排線)，看得出段落歸屬。全部收合時，頁面就是這份推導的大綱；展開任何一處，細節就在原地。

密度是長文閱讀的密度：17px 內文、1.85 行高、880px 的內容欄 (留寬度給巢狀縮排)。畫面上的顏色幾乎都是 slate；emerald 只標「你現在在哪、新出現的是什麼、正確結果」，amber 只標「哪裡出問題、代價是什麼」，f1 ~ f4 四種色調只出現在圖與互動元件裡，代表這一頁的實體。表面是平的，深度只靠 canvas / canvas-soft / canvas-muted 三層底色和 hairline 區分；陰影只給浮在內容上面的東西。

動效只有一種意思：圖中新出現的部分淡入、方塊輕微放大、線從頭畫到尾；揭曉的內容往上浮 6px 出現；收合箭頭旋轉。沒有裝飾性的動畫。

**Key Characteristics:**
- Docus 的兩欄閱讀版面：左欄導覽、中間 880px 內容欄
- h3 以下每層可收合，預設展開；header 右側有「全部收合 / 全部展開」；目錄點擊會展開目標
- 原始碼原地擷取，code block 上方標檔案路徑與函式名
- 圖插在內文，同一個樣板可以畫成不同步驟的狀態
- 一個 emerald 重點色、一個 amber 代價色、四個只在圖裡出現的類別色調
- 平面、hairline、三層底色；陰影只給下拉選單與名詞回看
- 亮暗兩組 token，同名替換，元件與圖不寫死顏色

## Colors

slate 中性色為主體，emerald 與 amber 各管一件事，四個類別色調只在圖與互動元件裡使用。每個 token 都有亮暗兩個值 (frontmatter 裡 `-dark` 結尾的是暗色)，在 `assets/explainer.css` 中以 CSS custom property 定義於 `:root` 與 `.dark`，名稱如下：`--bg`、`--bg-soft`、`--bg-muted`、`--line`、`--line-strong`、`--ink`、`--ink-2`、`--muted`、`--accent`、`--accent-mark`、`--accent-soft`、`--accent-line`、`--cost`、`--cost-mark`、`--cost-soft`、`--f1` ~ `--f4` 與各自的 `-soft`。暗色的 soft 系列是半透明的 rgb()，疊在深底上自然變暗。

### Primary
- **Emerald** (emerald / `--accent`)：文字用的重點色。左欄目前頁面與目前小節、揭曉按鈕的文字、連結、focus ring、互動元件裡「算出來的正確結果」(例：`physical address = 0x00005234`)。
- **Emerald Mark** (emerald-mark / `--accent-mark`)：非文字的重點色。圖中 `is-new` 的外框與箭頭、目錄的作用中邊線。focus ring 用文字用的 `--accent`，因為 emerald-mark 在白底上對比不到 3:1。
- **Emerald Wash** (emerald-soft / `--accent-soft`) 與 **Emerald Line** (emerald-line / `--accent-line`)：作用中元件的底色、目錄讀過的軌道；文字選取的底色用 emerald-line。

### Secondary
- **Cost Amber** (amber-cost / `--cost`)：圖裡的 `t-cost` 註記、互動元件裡的錯誤或「表裡沒有這一筆」、對照矩陣的壞選項。
- **Amber Mark** (amber-mark / `--cost-mark`)：圖中 `cost` 方塊外框、`cost-ln` 線與箭頭。
- **Amber Wash** (amber-soft / `--cost-soft`)：圖中 `cost` 方塊的填色。

### Tertiary
- **Figure Tones f1 ~ f4** (tone-1 blue、tone-2 violet、tone-3 pink、tone-4 cyan，各有 soft 填色)：只用在圖 (`c1` ~ `c4`)、內建圖的 `tone` 與互動元件 (`bg-f1-soft text-f1` 等)。一種色調代表這一頁的一個實體 (例：c1 = process A、c2 = process B、c4 = 快取)。

### Neutral
- **Canvas** (canvas / `--bg`)：頁面底色、header、圖裡 `box` 的填色、按鈕的底。
- **Soft Canvas** (canvas-soft / `--bg-soft`)：圖與內建圖的容器、程式碼區塊、互動元件容器、自我檢查題的答案。
- **Muted Canvas** (canvas-muted / `--bg-muted`)：hover 底色、code block 的標題列、圖中 `band` 區域的填色。
- **Hairline** (hairline / `--line`)：所有 1px 分隔線與元件框。
- **Strong Hairline** (hairline-strong / `--line-strong`)：需要再明確一點的框 (揭曉按鈕、輸入框)、圖中 `box` 與 `ln` 的線、預設箭頭、列表符號、捲軸。
- **Ink** (ink / `--ink`)：標題與內文。**Ink Secondary** (ink-secondary / `--ink-2`)：meta 內容、左欄樹、popover 內文、blockquote。**Muted** (muted / `--muted`)：dt、次要說明、收合箭頭、code block 標題、ol 的編號、圖的 `t-s`。

### Named Rules
**The One Emerald Rule.** emerald 只回答「現在在哪、新出現的是什麼、正確結果是什麼」。不拿來裝飾標題、不當類別色、不當成功以外的狀態色。

**The Amber Means Cost Rule.** amber 只標代價、衝突與失敗：圖中的衝突、`t-cost` 註記、互動元件的錯誤訊息。一個元素是琥珀色，讀者就該知道那裡有問題要解決。

**The One Tone One Thing Rule.** f1 ~ f4 是類別色，同一頁內一種色調只代表一個實體，所有圖與互動元件共用同一套對應。色調不出現在圖與互動元件以外的地方。

## Typography

**Display Font:** Public Sans (中文 fallback Noto Sans TC，再退到 PingFang TC、Microsoft JhengHei、system-ui)
**Body Font:** 同上，一套 sans 撐全部的標題與內文
**Label/Mono Font:** JetBrains Mono (中文 fallback Noto Sans TC)，只用於程式碼、位址、數值資料

**Character:** Public Sans 中性、偏寬，和 Noto Sans TC 的字重與字面高度接近，中英混排時不跳。等寬字只在「機器的文字」出現，讀起來就知道那是可以照打的值。

字型從 Google Fonts 載入：Public Sans 400/500/600/700、Noto Sans TC 400/500/600/700、JetBrains Mono 400/500。Tailwind 的 `font-sans` 與 `font-mono` 對應到這兩組。

### Hierarchy
- **Display** (700, 36px，640px 以下 30px, 1.25, -0.02em)：頁面標題 h1，只出現一次。
- **Headline** (700, 26px, 1.35, -0.015em)：主要部分 h2，上方留 64px。
- **Title Sub** (700, 20px, 1.45, -0.01em)：h3；h4 以下 600, 17px, 1.5。編號步驟的標題 (summary) 是內文字級 17px 加 600、ink，比 h3 小一級，讓層級一眼可辨。h2 (Headline) 是 26px。
- **Body** (400, 17px, 1.85)：內文；內容欄最寬 880px。粗體 600。
- **Meta** (400, 15.5px, 1.7)：「假設你已懂 / 這次怎麼走 / 動手環境」 (動手環境只在設定了 `env` 時出現)；自我檢查答案與表格用 15 ~ 15.5px。
- **Label** (400, 14.5px, 1.45)：左欄的樹與目錄；左欄小標題 12.5px 600；標題後的狀態標籤 13px 500。
- **Caption** (13.5px)：上一層 / 下一個分支的小字、圖說 13px。
- **Code** (JetBrains Mono, 13.5px, 1.65)：程式碼區塊；標題列 12.5px；行內 code 是 0.84em，不加框，只有極淡的 code-wash 底 (`--code-bg`) 與略帶綠色的 code-ink 文字 (`--code-ink`，ink 混一點 accent 綠)，4px 圓角；連結裡的行內 code 跟連結同色。code block 不受影響。
- **Figure** (圖 SVG 內)：`t` 13.5px 500、`t-b` 13.5px 600、`t-s` 11.5px muted、`t-m` 11.5px mono、`t-cost` 11.5px 600 amber。

### Named Rules
**The Machine Text Rule.** JetBrains Mono 只給程式碼、位址、位元、檔案路徑、可以照打的數值。內文裡的「16 GiB」、「2<sup>32</sup>」仍然用 sans；次方用 `<sup>`。

**The Tabular Numbers Rule.** 會排成一列比較的數字 (自我檢查題號、ol 的 marker) 一律 `font-variant-numeric: tabular-nums`。

字重只用 400、500、600、700 四階；不要用沒有載入的中間值。

## Layout

兩欄 Docus 版面，最寬 1520px、置中，左右 gutter 32px (640px 以下 16px)。header 固定在頂端，高 60px；左欄 sticky 在 header 下方。所有 `[id]` 有 84px 的 `scroll-margin-top`，跳轉時不會被 header 蓋住。

- **1280px 以上**：左欄 232px (索引連結、主題樹、本頁目錄)、內容欄 (最寬 880px，置中)；欄距 56px。header 的選單按鈕隱藏。
- **1280px 以下**：單欄，左欄收起，改由 header 的選單按鈕開下拉選單。
- **640px 以下**：h3 以下小節的縮排從 1.5em 變 1em (引導線位置不變)。
- **560px 以下**：頁首 meta 的 dt / dd 從兩欄 (6.5em + 1fr) 變成上下排列。

**巢狀縮排**：h2 的內容不縮排；h3 以下的小節，標題左側 1.5em 放收合箭頭，內容縮排同樣的 1.5em，和標題文字對齊；清單每層縮排 1.5em。

**引導線**：每個可收合區塊的內容左側一條 1px 的 guide 線 (`--guide`，比 hairline 更淡)。小節的線在箭頭正下方 (左 0.52em)，編號步驟的線在編號下方 (內容往左 0.9em 起算)；滑鼠移到標題上時，該層的線變 hairline-strong。

垂直節奏：段落、列表、表格、程式碼區塊下方 18 ~ 20px；h2 上方 64px；h3 小節上方 40px (巢狀時 30px)、標題下方 14px；編號步驟上下 10 / 14px；頁首區塊下方 28px 再加一條 hairline；頁尾的上一層 / 下一個分支上方 72px。內容欄上方 44px、下方 120px。

## Elevation & Depth

系統是平的。深度靠三層底色 (canvas → canvas-soft → canvas-muted) 和 1px hairline 表達：圖的容器、程式碼區塊、互動元件是 canvas-soft，裡面的方塊再回到 canvas，看起來像放在淺灰托盤上的白色元件。header 用 canvas 底加一條下框線，不用陰影也不用模糊。

### Shadow Vocabulary
- **Float** (`box-shadow: 0 8px 24px -8px rgb(15 23 42 / 0.18)`，暗色 `0 8px 24px -8px rgb(0 0 0 / 0.6)`；`--shadow`)：只給浮在內容上面、會遮住內容的東西：窄螢幕的導覽下拉選單、名詞回看的 popover。

下拉選單打開時，下方加一層 scrim (亮色 `rgb(15 23 42 / 0.3)`、暗色 `rgb(0 0 0 / 0.6)`)，從 header 下緣開始蓋。

### Named Rules
**The Float-Only Shadow Rule.** 靜止在版面裡的表面一律沒有陰影；只有暫時浮起、蓋在內容上的元素才用 `--shadow`。

## Shapes

圓角落在 6 ~ 12px，越大的容器越圓 (行內 code 例外，4px)：樹的項目、圖裡的小格子 6px；按鈕、圖示按鈕、自我檢查答案 8px；程式碼區塊、popover、圖裡的主要方塊 10px；下拉選單、自我檢查題、頁尾連結、圖與內建圖的容器、互動元件 12px。focus ring 4px。狀態標籤是膠囊 (999px)。

所有框線都是 1px hairline。灰色 `4 3` 虛線只用在圖裡的 `band` 區域 (一個包住別的東西的層，例：MMU)。

圖的圓角跟著同一套比例：外框容器 `rx="12"`、主要方塊 `rx="10"`、次要方塊 `rx="8"`、表格格子 `rx="6"`。

## Components

### Fold (收合)
h3 以下的小節，以及帶有縮排內容的編號步驟，都是原生 `<details open>`，預設展開。
- **箭頭平常隱藏**：滑鼠移到標題上或鍵盤 focus 時才淡入 (.15s)；收合狀態下箭頭常駐，讓讀者知道這裡被收起來了。沒有 hover 的裝置 (觸控，`@media (hover: none)`) 箭頭常駐但只有 0.45 不透明度，收合時恢復 1。點標題本身 (整個 summary) 就能收合 / 展開。
- **箭頭**：stroke 2.5 的 chevron-down icon (CSS mask，以 background-color 上色)，展開朝下、收合轉 -90° 朝右，.2s 旋轉；展開時 muted、收合時 ink-secondary、hover 變 ink。
- **小節**：`<summary>` 裡放標題本身；左側 1.5em 的溝裡是 18px 的箭頭，垂直置中於 h3 第一行 (h4 以下 17px)。收合的小節上方只留 24px，連續收合的小節之間 6px，全部收合時讀起來像目錄；展開時恢復 40px。內容縮排 1.5em，和標題文字對齊，左側掛引導線。
- **編號步驟**：編號就是把手；標題 600 ink，後面接一個 15px 的箭頭，展開朝下、收合朝右。內容的縮排來自清單本身的 1.5em，引導線在編號下方。
- **只剩標題**：全部收合只收合 h3 以下；寫作規則要求所有內容都放在 h2 > h3 之下 (見 `references/page/page-format.md`)，所以收合後頁面只剩 h2 與 h3 標題。
- **全部收合 / 全部展開**：header 右側的圖示按鈕 (見「Navigation」)，icon 是相向 (收合) 或相背 (展開) 的兩個 chevron；任何一處展開時名稱是「全部收合」，全部收合時是「全部展開」，寫在 `aria-label` 與 `title`。頁面沒有可收合的地方時不出現。
- **自動展開**：點左側目錄、頁內錨點連結、或網址帶 `#id` 進來時，目標外層所有收合的區塊先展開再捲動。summary 裡的名詞回看不會觸發收合。

### Code Block (程式碼區塊)
- canvas-soft 底、hairline 框、10px 圓角、內距 14px 18px，13.5px mono；放不下時橫向捲動。
- **標題列**：fence 的資訊字串在語言之後的文字 (```` ```c mm/memory.c follow_pte() ````) 變成上方的標題列：canvas-muted 底、hairline 框、上方 10px 圓角，12.5px mono muted，和下方程式碼接成一塊。

### Math (數學式)
- KaTeX 0.19.1 由 jsdelivr 載入，只有內容含 `$…$` / `$$…$$` 時才載入 (CSS 與 JS)；載入前或 CDN 失敗時顯示原始 TeX 文字。
- 顏色跟內文 (`inherit`)，亮暗主題不另設；獨立式 (`.ex-math-d`) 單獨成塊、上下 8px / 20px，過寬時自己橫向捲動，不撐開版面；解析失敗的片段用 `--cost` 色顯示原文。
- 程式碼區塊與行內 code 內的 `$` 不處理；`\$` 是字面的 `$`。

### Reveal (揭曉，選用)
讀者先想、按下才看答案。
- **按鈕**：8px 圓角、hairline-strong 框、canvas 底、emerald 文字 15px 600，左邊是 16px 的眼睛 icon (inline SVG，stroke 2)。預設文字「想好了，揭曉」。
- **Hover**：emerald-soft 底、emerald-mark 框 (.2s)。
- **展開**：按鈕消失，內容以 `ex-rise` (.45s，往上 6px 淡入) 出現。

### Term Recall (名詞回看)
- **第一次出現**：600 粗體 ink，定義寫在同一句裡，沒有互動。
- **之後出現**：下方 1px muted 點線，`cursor: help`，可 tab 聚焦。hover 或 focus 時，上方浮出 popover：canvas 底、hairline 框、10px 圓角、`--shadow`、最寬 300px、14px / 1.6；第一行是 600 的名詞，下面是定義。popover 外包一層 8px 的透明橋接 (`ex-pop-wrap`)，滑鼠可以移進 popover 而不讓它消失。
- **有前提頁的名詞**：第一次出現就有 popover；因為裡面有連結，popover 不標 `role="tooltip"`；結構是外層 `ex-term-wrap` (負責 hover 與焦點) 包著兩個兄弟：名詞本身 (`role="button"`、`aria-expanded`、`aria-controls` 指向 popover，Enter 或空白鍵開關) 與 popover；沒有連結時名詞改用 `aria-describedby` 指向 tooltip。Tab 會進到「看前提頁」，焦點離開名詞與 popover 才關閉。定義下方多一行 600 emerald 的「看前提頁」加 14px 右箭頭 icon，連結帶著追問路徑。

### Inline Figure (內文圖)
`<根目錄>/_diagram/static/<圖名>.js` 裡的 SVG 樣板 (`explainer.fig('圖名', /* html */ \`…\`)`，每張圖一個檔，不寫進頁面 HTML)，內文用 `<ex-fig of="圖名" at="n" />` 放在需要它的段落旁；同一個樣板可以放好幾次，各畫不同步驟的狀態。
- **容器**：和內建圖相同 (`.ex-ig`)：canvas-soft 底、hairline 框、12px 圓角、內距 16px 18px；圖說 13px muted。SVG 置中，最大寬度等於 viewBox 的寬 (px)，窄螢幕等比縮小。
- **形狀**：`box` (canvas 填色、hairline-strong 1.25 線)；`band` (canvas-muted 填色、`4 3` 虛線，常和 `box` 一起寫成 `class="band box"`)。
- **色調**：在 `box` 上加 `c1` ~ `c4`，變成 tone soft 填色加 tone 線；`cost` 是 amber-soft 填色加 amber-mark 線，用在衝突與代價。
- **線**：`ln` (hairline-strong 1.4)；`ln arrow` 自動帶箭頭；`ln cost-ln` 與 `ln arrow cost-ln` 是琥珀色的線與箭頭。箭頭 marker (`#ex-arrow`、`#ex-arrow-new`、`#ex-arrow-cost`) 由外殼提供，不要自己定義。
- **文字**：`t` 一般、`t-b` 粗體 (方塊的名稱)、`t-s` 次要說明、`t-m` 等寬 (位址、數值)、`t-cost` 代價註記。
- **狀態**：樣板可用 `step`、`final`、`on(n)` (已到第 n 步)、`fresh(n)` (正好是第 n 步；省略 `at` 的最終狀態時為 false)。新增的群組寫 `<g v-if="on(n)" class="ex-in" :class="{ 'is-new': fresh(n) }">`：出現時淡入、方塊從 0.94 放大、線從頭畫到尾；正好在這一步時方塊外框變 emerald-mark 1.75、線與箭頭變 emerald。不再是主角的部分加 `dim` (opacity 0.4，.4s 過渡)。
- **畫法**：先畫外框容器，再畫線，最後畫方塊 (方塊蓋住穿過它的線)；文字不壓在線或框上。方塊內文字左縮 12 ~ 14px；46px 高的方塊，`t-b` 基線在框頂 +20、`t-m` 在 +37。

### Interactive Widget (互動元件)
以 Vue 3 options API 寫在 `components`，只在機制有參數可調時做；樣式用 Tailwind v4 (browser build) 加外殼的 token class。
- **可用的 token class**：底色 `bg-bg`、`bg-soft`、`bg-muted-bg`、`bg-accent`、`bg-cost`、`bg-line-strong`、`bg-f1-soft` ~ `bg-f4-soft`；文字 `text-ink`、`text-ink-2`、`text-muted`、`text-accent`、`text-cost`、`text-f1` ~ `text-f4`；框 `border-line`、`border-line-strong`；字型 `font-sans`、`font-mono`。亮暗自動切換。
- **注意**：`muted` 是灰色文字色，表面要用 `bg-muted-bg`，`bg-muted` 會變成一塊深灰。`accent-mark`、`accent-line`、`cost-mark` 沒有接到 Tailwind，元件裡沒有 `border-accent-mark` 這類 class。
- **容器**：`my-5 rounded-xl border border-line bg-soft p-4`，內文 15px 或 `text-sm`。
- **輸入框**：`rounded-md border border-line-strong bg-bg px-2.5 py-1 font-mono text-sm text-ink`，focus 用全域的 focus ring。
- **區隔與說明**：區塊之間 `mt-4 border-t border-line pt-3`；標籤 `text-sm text-muted` 或 `text-xs text-muted`；圖說 `<figcaption class="mt-2 text-xs text-muted">`。
- **顏色語意**：分段或類別用 `bg-fN-soft text-fN`，和圖的 cN 同一個實體；正確結果 `text-accent`；錯誤與「沒有這一筆」`text-cost`；長條圖中的壞選項 `bg-cost`、好結果 `bg-accent`、中間值 `bg-line-strong`。
- **窄螢幕**：用 `max-sm:` 把多欄改成單欄 (例：`max-sm:grid-cols-1`)。

### Embedded Diagram (嵌入的互動圖)
interactive-diagram 做的獨立頁面，放在 `<根目錄>/_diagram/interactive/<圖名>/`，在內文寫 `<iframe src="../_diagram/interactive/圖名/index.html" title="…" style="height:460px">`。
- **容器** (`.ex-prose iframe`)：block、滿寬、無邊框、12px 圓角、上下 20px，預設高 420px、底色 canvas-soft (載入前)；寫頁時只給高度。
- **主題**：外殼在每個 iframe `load` 時、以及 `<html>` 的 class 改變 (亮暗切換) 時，照 interactive-diagram `references/embed.md`「主題訊息」把主題送進去。
- **顏色**：圖的概念色用頁面 f1 ~ f4 對應的色票名指定 (`references/page/infographics.md`「互動圖」)，同一個實體和自畫圖同色。

### Built-in Infographics (`ex-bars`、`ex-layout`、`ex-timeline`、`ex-matrix`)
- **共同容器** (`.ex-ig`)：canvas-soft 底、hairline 框、12px 圓角、內距 16px 18px、14px；圖說 13px muted，上方 12px。資料來自頁面設定的 `data[鍵]`，用法見 `references/page/infographics.md`。
- **色調**：`tone` 為 neutral (hairline-strong / canvas-muted)、accent、cost、f1 ~ f4，各自提供 `--tone`、`--tone-soft`、`--tone-ink`。
- **ex-bars**：每列兩欄 (標籤 minmax(7em, 34%) / 長條)，長條 12px 高、膠囊、實色 `--tone`，最長一條佔 72%，後面接 13px mono 數值與 12.5px muted 的倍數。對數刻度時最短一條仍保有可見長度，圖說自動加「長度採對數刻度」。
- **ex-layout**：一條橫向配置條，段與段間隔 2px，每段 `--tone-soft` 底加 1px `--tone` 內框、6px 圓角，由上而下是位元範圍 (11.5px mono muted)、值 (14px mono `--tone-ink`)、名稱 (13px ink-secondary)、長度 (12.5px muted)；寬度與長度成比例。
- **ex-timeline**：每列兩欄 (標籤 / 時間軌)，所有列共用同一個比例，最長一列佔 78%；軌道 16px 高，段與段間隔 2px、3px 圓角、實色 `--tone`，太短的段至少 3px；列尾 13px mono 總和；下方自動產生圖例 (10px 色塊加名稱)。
- **ex-matrix**：表格，表頭 600 ink、列標題 500 ink-secondary、儲存格 ink，列間 hairline；`good` 是 emerald 600、`bad` 是 amber-cost 600。
- **560px 以下**：長條與時間條的標籤移到上方；配置條可以換行。
- **放在其他表面裡時** (自我檢查答案)：不畫自己的框與底色，只留內容與列線，避免卡片套卡片。

### Self-check Question (自我檢查題)
- **題目卡**：hairline 框、12px 圓角、內距 18px 20px，卡與卡之間 14px；題號 muted tabular，題目 600。
- **按鈕**：揭曉按鈕的小號 (14px、6px 12px)，文字「看推理路徑」。
- **答案**：canvas-soft 底、8px 圓角、內距 14px 16px、15.5px，以 `ex-rise` 出現。

### Navigation (header、左欄、下拉選單)
- **Header**：60px、canvas 底、下方 hairline。左邊是麵包屑 (15px；第一項是站名 (`_explainer/site.js` 的 `window.EX_SITE.title`，沒設定時是「All Topics」)，連到 `../index.html`；祖先 muted 連結，hover 變 ink；目前頁 600 ink，空間不夠時只有它以省略號截斷；分隔是 14px hairline-strong 的 chevron；640px 以下只留上一層與目前頁，上一層最寬 7em)，右邊一組圖示按鈕，間距 2px，依序是編輯此頁、全部收合 / 全部展開、亮暗切換。圖示按鈕 36px、8px 圓角、無框，muted icon，hover 變 ink 加 canvas-muted 底；icon 都是 inline SVG、stroke 2、18px；只有 icon，名稱寫在 `aria-label` 與 `title`。
- **編輯此頁**：方框加筆的 icon，連到 GitHub 編輯本頁的網址，開新分頁；網址是根目錄設定的前綴 (`_explainer/site.js` 的 `window.EX_SITE.edit`，見「Index」) 接上 `<主題>/<頁面>.html`。沒有設定時不出現；索引頁沒有。
- **索引連結**：左欄最上方，15px 的四格 icon 加站名 (同麵包屑第一項)，14px muted，hover ink 加 canvas-muted 底；下方一條 hairline 分隔線。
- **區塊小標**：左欄分成兩個區塊，各有一個 12.5px 600 muted 的小標，前面 14px icon：「主題樹」(樹狀 icon) 與「本頁進度」(清單 icon)；兩個區塊之間一條 hairline 分隔線。沒有 `_tree.js` 的頁面只有「本頁進度」。
- **主題樹**：巢狀清單，項目 14.5px、6px 圓角、ink-secondary，前面一個 15px icon：寫好的節點是文件 icon (muted)，目前節點是文件 icon (emerald) 加 600 ink 文字，未展開的節點是虛線圓圈 (hairline-strong) 加 muted 文字並以 `title` 寫「Not yet expanded」。子層左縮 17px，左側一條 hairline 導引線。
- **本頁進度**：預設只列 h2；目前讀到的那一節 (目前小節是它或它底下的 h3) 才展開其下的 h3。每一項左側一條 2px 軌道；h2 14px、h3 13.5px (左縮到 26px)。還沒讀到：muted 文字、hairline 軌道；讀過：ink-secondary 文字、emerald-line 軌道；目前 h3 所屬的 h2：ink 文字；目前小節：emerald 600 文字、emerald-mark 軌道。收合區塊裡看不到的標題不算；捲到頁底時，最後一個已進入畫面的標題算目前小節。點擊會展開目標再捲過去。
- **下拉選單 (1280px 以下)**：header 的選單按鈕打開，內容與左欄相同。固定在左上 (top 68px、left 16px)，寬 min(340px, 100vw − 32px)，canvas 底、hairline 框、12px 圓角、`--shadow`，以 `ex-rise` (.3s) 出現；下方 scrim 點擊或按 Esc 關閉，點了連結也會關閉。

### Surround (上一層 / 上一個 / 下一個分支)
- 頁尾，上方 72px，兩欄格線。
- **回到上一層**：獨佔一列、靠左的小連結：15px 向上箭頭 icon 加「回到上一層：<父節點>」，14.5px muted，hover ink。
- **上一個 / 下一個分支**：兄弟節點中最近一個寫好的；hairline 框、12px 圓角、內距 16px 18px 的卡片，第一行 13.5px muted 的「上一個分支」或「下一個分支」，第二行頁名 ink。上一個固定在第一欄、下一個固定在第二欄並靠右。hover 時框變 emerald-mark。
- **640px 以下**：卡片改成單欄、都靠左。

### Page Head (頁首)
由上而下：追問路徑 (有才出現)、標題列 (h1 與狀態標籤)、meta，最後是下方 28px 的 hairline。全部靠內容欄的左緣對齊，沒有底色與外框；沒有追問路徑時 h1 就是內容欄的第一個元素。
- **標題列**：h1 是行內元素，狀態標籤緊接在標題最後一行的後面；標題換行或窄螢幕放不下時，標籤整顆移到下一行。標題列下方 20px。

### Status Chip (狀態標籤，選用)
來自頁面設定的 `status` (格式見 `references/page/page-format.md`)；沒設就不出現。
- **外觀**：膠囊，高 26px、內距 0 10px 0 8px、canvas-soft 底、hairline 框、無陰影；13px 500 ink-secondary 文字，前面 14px 的 muted icon，間距 5px；和標題相隔 12px，垂直置中於標題那一行。
- **種類**：`draft` 草稿 (筆)、`wip` 施工中 (扳手)、`stale` 可能過時 (逆時針的時鐘)；文字固定 2 ~ 4 字，只用中性色。
- **說明**：`note` 寫在 `title` (滑鼠提示，此時游標是 `help`) 與標籤內的 `sr-only` 文字，畫面上不顯示。

### Trail (追問路徑)
- 只在從前提連結進來時出現，放在頁面標題上方，下方 18px。不放文字小標：左邊是 15px 的返回 icon (muted)，接著一路走來的頁名 (14px muted 連結，hover ink 加底線)，以 14px hairline-strong chevron 分隔，最後是本頁 ink-secondary。
- 路徑放在網址的 `trail` 參數 (`[{ t, p }]`，`p` 是 `主題資料夾/頁面.html`)，點路徑上的某一層時，會帶著那一層自己的路徑回去。

### Index
- `assets/index.html` 是樣板，`scripts/build_index.py <根目錄>` 把主題資料 (JSON) 填進去，寫到根目錄的 `index.html`。樹讀自主題資料夾的 `_tree.js` (`window.EX_TREE = [JSON]`)，節點有 `href` 且檔案存在才算已寫好。腳本同時把 `assets/explainer.js` 與 `explainer.css` 同步到根目錄的 `_explainer/`，並把根目錄的 `explainer.json` (格式見 `references/forest.md`「根目錄設定」) 轉成 `_explainer/site.js` (`window.EX_SITE = { title: '<站名>', edit: '<編輯網址的前綴>' }`，沒設定的項目省略，都沒有時是 `{}`)，外殼選擇性載入；有站名時也換掉樣板裡的標題。
- 資料的來源：根目錄底下每個資料夾 (`_`、`.` 開頭的除外) 是一個主題，其中含 `explainer({` 的 `*.html` 是頁面；主題的根頁是 `<主題>/<主題>.html`，沒有就取檔名排序的第一頁；卡片的開頭一段取根頁內容裡第一個不是標題、`:::` 區塊、HTML、程式碼、清單或表格的段落 (最多 140 字)；「用到」取各頁 `explainer({...})` 設定裡 `href: '../<其他主題>/…'` 的前提連結。
- 版面：沒有 header；內容最寬 1120px，上方 56px；標題是站名 (沒設定時是「All Topics」)，36px 700，與亮暗切換同一列 (切換靠右)；下方一行 15.5px muted 的統計「N 個主題 · M 頁」，不寫介面說明；卡片以 `repeat(auto-fill, minmax(320px, 1fr))` 排列、間距 16px。
- 卡片：hairline 框、12px 圓角、內距 20px 22px；主題名稱 19px 600 (連到主題的根頁)、根頁的開頭一段 (這頁要解決的問題，最多 3 行) 15px ink-secondary、這棵樹的其他頁面 (上方 hairline 分隔，14px，寫好的是 emerald 文件 icon 加 emerald 連結 (hover 底線)，未展開的是虛線圓圈加 muted，每深一層左縮 16px)、底部一列 13.5px muted 的頁數與「用到 / 被用到」(emerald 連結，跳到對應的卡片，被跳到的卡片框變 emerald-mark)。依最近修改時間排序。

### Motion 與 reduced-motion
- **曲線**：出現類用 `cubic-bezier(.16, 1, .3, 1)`；畫線用 `cubic-bezier(.65, 0, .35, 1)`。
- **動畫**：`ex-in` 淡入 .55s；`ex-pop` 方塊從 0.94 放大 .6s；`ex-draw` 線從頭畫到尾 .9s；`ex-rise` 往上 6px 淡入 (揭曉與自我檢查答案 .45s、下拉選單 .3s)。過渡：收合箭頭 .2s、揭曉按鈕 .2s、`dim` .4s。
- **reduced-motion**：`prefers-reduced-motion: reduce` 時取消平滑捲動、所有動畫與 transition 歸零。新增的動畫要一併加進這個區塊。

### 檢查參數
- `?reveal`：展開所有揭曉，並在 `<html>` 加上 `ex-static`，關掉所有動畫與過渡，截圖時已是最終樣子。
- `?check`：自我檢查 (見開頭)，`scripts/check.py` 使用；只有它報不出的視覺問題才截圖。

## Do's and Don'ts

### Do:
- **Do** 所有顏色都用外殼的 token (CSS 裡的 `var(--ink)`、圖的 class、元件的 `text-ink` 等 Tailwind class)，讓亮暗兩組同時成立。
- **Do** 圖中新增的部分一律寫成 `ex-in` 加 `is-new: fresh(n)`，退到背景的寫 `dim`；讓「這一步新出現什麼」只靠外殼的 emerald 外框表達；箭頭 marker 與出現動畫都用外殼提供的，不在圖裡自己定義。
- **Do** 同一頁裡 c1 ~ c4 與 f1 ~ f4 的對應保持一致：同一個實體在每張圖和互動元件裡是同一個色調。
- **Do** 改外殼時保持三層底色加 1px hairline 的平面結構，新增的浮動元素才用 `--shadow`。
- **Do** 新增動畫時，同時加進 `prefers-reduced-motion` 區塊，並確認 `?reveal` 下 (`ex-static`) 不會動。
- **Do** 改完用 `?reveal` 在 1440、1100、390 寬各截一張圖，亮暗都看；收合狀態也看一次。

### Don't:
- **Don't** 在圖或元件裡寫死色碼 (`fill="#2563eb"`、`text-blue-600`)；它們在暗色會壞掉，也會破壞色調的語意。
- **Don't** 把 emerald 當成類別色或裝飾色。
- **Don't** 把 amber 用在代價、衝突、錯誤以外的地方 (例：提示、強調、「注意」)。
- **Don't** 讓 f1 ~ f4 出現在圖與互動元件以外的地方 (標題、內文強調、導覽)。
- **Don't** 用 JetBrains Mono 排內文或標題；等寬字只給程式碼、路徑、位址與資料值。
- **Don't** 用 `bg-muted` 當淺灰底；淺灰底是 `bg-muted-bg` 或 `bg-soft`。
