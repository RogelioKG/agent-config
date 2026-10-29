# Infographic 形式目錄

畫圖前先問：**這張圖要回答的問題，是什麼形狀？**形狀決定形式；方塊加箭頭只是其中一種，只適合「誰接到誰、因果怎麼傳」。

## 依問題選形式

| 問題的形狀 | 形式 | 畫法 | 例 |
| --- | --- | --- | --- |
| 東西在空間裡怎麼排 | 配置條、記憶體地圖、封包格式 | `<ex-layout>` | 32 bit 位址切成 10 / 10 / 12 |
| 多大、差多少 | 比例長條、刻度 | `<ex-bars>` | 表從 16 GiB → 4 MiB → 12 KiB |
| 花多少時間、先後與長短 | 時間條 | `<ex-timeline>` | TLB hit 與 miss 各花多少 ns |
| 幾個方案在多個面向上的比較 | 對照矩陣 | `<ex-matrix>` | 4 KiB vs 2 MiB page |
| 誰接到誰、因果怎麼傳 | 方塊 + 箭頭流程 | 自畫圖 | 一次記憶體存取經過哪些換算 |
| 狀態怎麼變 | 狀態機，或每一步一張小圖 | 自畫圖：圓角方塊是狀態，箭頭上寫觸發事件；逐步變化用 `at` | TCP 連線的狀態 |
| 隨某個量怎麼變 | 曲線、小倍數 (同一張小圖改一個參數並排) | 自畫圖，或互動元件加滑桿 | TLB 命中率隨陣列大小下降 |
| 誰包含誰 | 巢狀框、treemap | 自畫圖：外框包內框，面積可以表示大小 | 位址空間 ⊃ 區 ⊃ page ⊃ byte |
| 一層疊一層、誰在誰上面 | 分層堆疊 | 自畫圖：橫向長條由上往下排，介面畫成層與層之間的細帶 | 網路協定堆疊 |
| 兩個東西互為鏡像、前後對照 | 左右並排 (before / after) | 兩欄並排，同一個位置放對應的東西 | 有 cache 與沒 cache |

- 一個問題只用一種形式；同一頁可以有好幾種形式，各自回答不同的問題

## 規則

圖的通用設計原則參考 static-diagram skill 的 `references/principles.md`，以下是本頁的圖另外的規則與例外。

- **比例要誠實**：長條與時間條的長度必須和數值成比例；差距大到看不見時用對數刻度，並在圖說寫明
- **顏色有意義**：同一頁的圖共用一套色調 (同一個色號指同一個東西)；代價、壞的選項用 `cost`，好的結果用 `accent`，背景或基準用 `neutral`；只用 class，不寫色碼
- **示意值直接用**：不是精確量測的數字 (例：RAM 約 100 ns) 照用，不標示「示意值」；簡化會誤導時，加一句「簡化：實際上…」
- **數字和文字一致**：圖上的每個數字都要和文字一致，倍數交給元件計算，不要手寫
- **不做裝飾**：說不出這張圖回答什麼問題，就不畫；文字跟得上的地方不畫
- 例外
    - 逐步顯示：外殼固定的外觀 (`fresh(n)` 的 emerald 外框、`dim`) 全站意義相同，不在圖上解碼

## 內建元件

資料寫在設定的 `data` 裡，內容中用一行 `<ex-xxx of="鍵" />` 引用 (自成一行，前後空一行)。

### `<ex-bars>`：比例長條

```js
data: {
  tableSize: {
    scale: 'log',          // 'log' 或省略 (線性)
    ratios: true,          // 在相鄰兩列之間標出 ÷ / × 倍數
    rows: [
      { label: '每個位址記一筆', value: 16 * 2 ** 30, display: '16 GiB', tone: 'cost' },
      { label: '以 page 為單位', value: 4 * 2 ** 20, display: '4 MiB', tone: 'neutral' },
      { label: '分兩層', value: 12 * 2 ** 10, display: '12 KiB', tone: 'accent' },
    ],
    caption: '每個 process 一張表的大小',
  },
}
```

### `<ex-layout>`：配置條、位元欄位

```js
data: {
  addr: {
    unit: 'bit',           // 每格的單位
    order: 'msb',          // 'msb'：左邊是最高位 (位元欄位)；'lsb'：左邊是最低位 (記憶體地圖)
    segments: [
      { len: 10, label: '目錄 index', value: '0x000', tone: 'f1' },
      { len: 10, label: '第二層 index', value: '0x001', tone: 'f2' },
      { len: 12, label: '塊內位置', value: '0x234', tone: 'neutral' },
    ],
    caption: '32-bit virtual address 0x00001234',
  },
}
```

每段自動標出位元範圍 (例：31 – 22) 與長度。

### `<ex-timeline>`：時間條

```js
data: {
  access: {
    unit: 'ns',
    rows: [
      { label: 'TLB hit', segments: [{ len: 1, label: '查 TLB', tone: 'f4' }, { len: 100, label: '讀資料', tone: 'neutral' }] },
      { label: 'TLB miss', segments: [
        { len: 1, label: '查 TLB', tone: 'f4' },
        { len: 100, label: '讀 page table (RAM)', tone: 'cost' },
        { len: 100, label: '讀 page table (RAM)', tone: 'cost' },
        { len: 100, label: '讀資料', tone: 'neutral' },
      ] },
    ],
    caption: '讀一次 RAM 約 100 ns、查 TLB 約 1 ns',
  },
}
```

所有列共用同一個時間比例，列尾自動加總；同一種工作用同一個 `label`，圖例才不會重複。

### `<ex-matrix>`：對照矩陣

```js
data: {
  pageSize: {
    cols: ['4 KiB page', '2 MiB page'],
    rows: [
      { k: '不必換算的低位元', v: ['12 bit', '21 bit'] },
      { k: 'TLB 每筆涵蓋', v: ['4 KiB', { t: '2 MiB', tone: 'good' }] },
      { k: '只用一點點時的浪費', v: ['少', { t: '最多浪費將近 2 MiB', tone: 'bad' }] },
    ],
  },
}
```

儲存格可以是字串，或 `{ t, tone: 'good' | 'bad' }`。矩陣適合三列以上的比較；只有兩三個數字時，直接寫在文字裡。

### `tone` 的值

`neutral` (預設)、`accent`、`cost`、`f1` ~ `f4`。

## 圖檔的位置與命名

圖不放在主題資料夾，放在根目錄的 `_diagram/`，所有主題共用：

```text
<根目錄>/_diagram/
├── static/      自畫圖 <圖名>.js 與圖片 (.svg、.gif、.png …)，扁平，不分主題與頁面
└── interactive/ 互動圖 <圖名>/index.html …，扁平，不分主題與頁面
```

- 頁面在 `<根目錄>/<主題>/` 下，所以一律往上一層引用：自畫圖寫 `<ex-fig of="<圖名>" />` (外殼載入 `../_diagram/static/<圖名>.js`)；圖片寫 `<img src="../_diagram/static/<檔名>" alt="…">`；互動圖寫 `<iframe src="../_diagram/interactive/<圖名>/index.html" …>`
- 圖名用英文 kebab-case，說出這張圖畫的是什麼 (例：`gerstner-phase`、`beer-lambert-falloff`)；不用步驟編號、題號、`final`、`chk1` 這類只說明位置的字
- 圖名全域唯一：建檔前先確認 `_diagram/` 底下沒有同名的圖；已經有時，是同一張圖就直接重用，不是就換名
- 改既有的圖之前先反查 `python3 <skill>/scripts/page.py users <圖名>`：有別頁在用時，改完對那些頁一起跑 check.py；別頁不該跟著變就另存新名，只改本頁的引用
- 拿掉引用後沒有頁面再用的圖要刪掉；check.py 會把沒有頁面引用的圖列為警告

## 自畫圖

每張圖一個檔 `_diagram/static/<圖名>.js`，不寫進頁面 HTML。內文用 `<ex-fig of="圖名" at="n" />` 放在需要它的段落旁，外殼自動載入對應的檔；同一個樣板可以放好幾次，各畫不同步驟的狀態。

```js
explainer.fig('page-table-walk', /* html */ `
<svg viewBox="0 0 440 120" aria-label="這張圖回答的問題">
  <g class="ex-in" :class="{ 'is-new': fresh(1) }">…第 1 步就有的部分…</g>
  <g v-if="on(2)" class="ex-in" :class="{ 'is-new': fresh(2) }">…第 2 步新增的部分…</g>
</svg>`)
```

- 檔名與 `explainer.fig` 的第一個參數都是圖名；`/* html */` 保留 (讓編輯器把字串當 HTML 上色)
- 檔案不存在或圖名不符時，check.py 會報錯

- `on(n)`：已到第 n 步；`fresh(n)`：正好是第 n 步 (新增的部分以 emerald 外框標出)；不再是主角的部分加 `dim`
- class：`box`、`band`、`ln arrow`、`t` / `t-b` / `t-s` / `t-m`、`c1` ~ `c4` (一種色調一種東西)、`cost` / `cost-ln` / `t-cost`；不寫色碼
- viewBox 的寬就是最大顯示寬度 (px)，不超過 840
- 先畫容器、再畫線、最後畫方塊 (方塊蓋住穿過的線)

## 互動圖

只在動態圖模式 (`references/page/brief.md`) 做，每項照下面處理：

- 一兩個輸入、結果一行看得完：直接寫設定的 `components`，跟著頁面的亮暗主題
- 其他：做成 interactive-diagram 的獨立頁面。動態圖模式只放佔位圖，正式圖等之後補圖時再做；這時只做三件事：
    1. 照 interactive-diagram 的 `references/embed.md` 在 `<根目錄>/_diagram/interactive/<圖名>/` 建立佔位圖，不讀、不改產出的檔案；圖名照上面「圖檔的位置與命名」
    2. 在那一節放 iframe，只給高度 (預估正式圖要多高，一般 360 ~ 520)：`<iframe src="../_diagram/interactive/<圖名>/index.html" title="<這張圖回答的問題>" style="height:460px"></iframe>`。清單標「替換」的拿掉原本的靜態圖 (`<ex-…/>` 那行；沒有其他地方用到的 `data` 項目一併刪除，圖檔用 `page.py users` 確認沒有別頁在用才刪)；「並存」的保留原圖，iframe 放在它旁邊
    3. 回報 (見 `<skill>/references/page/brief.md`「回報」的動態圖那行)
- 圖裡的概念沿用本頁的色調：頁面概念色 f1 ~ f4 依序對應 embed.md 的前四個色票
- 外殼會把頁面的亮暗主題送給 iframe；check.py 會檢查 iframe 的檔案存在，還是佔位圖的列為「待補」，不算錯誤
