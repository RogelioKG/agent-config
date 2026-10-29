# 樹、前提頁與索引

範圍大到要拆頁、開前提頁、刪除主題、寫根目錄設定時讀。

## 兩種關係

| 關係 | 意思 | 放在哪 | 讀者怎麼走 |
| --- | --- | --- | --- |
| 深入 | 子節點是父節點的一部分 (page fault ⊂ virtual memory) | 同一個主題資料夾，列在 `_tree.js` | 側邊欄的主題樹、麵包屑、頁尾上一層 / 上一個 / 下一個分支 |
| 前提 | 讀懂本頁之前要先懂的概念 (virtual memory ⇢ process) | 自己一個主題資料夾，和其他主題並列 | `assumes` 的連結、名詞彈出框的「看前提頁」、頁首的追問路徑 |

```
<根目錄>/
├ index.html  _explainer/       build_index.py 產生與同步，不手改
├ explainer.json                選用：根目錄設定 (見「根目錄設定」)
├ _diagram/static/  interactive/ 所有主題共用的圖 (references/page/figures.md「圖檔的位置與命名」)
├ kernel/_tree.js  kernel.html  virtual-memory.html
└ process/process.html          前提頁 (單頁主題不需要 _tree.js)
```

## 樹

- 何時用：系統由幾塊獨立部分組成，而且各塊都要展開很多層、一頁放不下
- 在檢查點的「範圍」寫出要拆成哪幾頁
- 根節點用「拆解」角度
    - 每一塊一個部分，只講為什麼存在、對外的契約、和誰互動
    - 各塊共同依賴的前提可先佔一個部分
- 子節點是完整的一頁科普；`assumes` 寫父節點中它的契約，兄弟之間只引用對方的契約
- 讀完根節點再決定先展開哪支
- `_tree.js` 是這棵樹唯一的定義 (key 加引號的 JSON)；沒有 `href` 的節點顯示為未展開，寫好一頁就補上它的 `href`：

```js
window.EX_TREE = [
  { "t": "kernel", "href": "kernel.html", "d": 0 },
  { "t": "syscall", "d": 1 },
  { "t": "virtual memory", "href": "virtual-memory.html", "d": 1 },
  { "t": "page fault", "d": 2 }
];
```

- 根節點頁面列出各塊時，每一塊前面用方塊 emoji 標狀態：寫好的 `✅ [virtual memory](virtual-memory.html)`，還沒寫的 `⬜ page fault`
- 其他地方提到還沒寫的頁，同樣在名稱前加 ⬜
- 狀態只標已寫、未寫兩種；可以跳過的頁在根節點的內文交代

## 前提頁

- 何時開：讀者卡在一個更基礎的概念上，而且它本身要展開很多步 (幾句講得完就補進原頁)
- 先在根目錄找是否已有這個主題，有就直接連，不重寫
- 原頁改兩處，入口才會出現在讀者卡住的地方：

```js
assumes: ['程式用位址讀寫 RAM', { t: 'process', href: '../process/process.html' }],
terms: { 'process': { def: '執行中的程式', href: '../process/process.html' } },
```

- 前提不能成環：前提頁若需要回頭引用原頁的概念，只引用契約當黑盒子，不再連回去
- 追問路徑由外殼處理 (連結帶著路徑參數)，不必手寫

## 索引與刪除

- 每次新增、刪除頁面或改了前提連結，都執行 `uv run <skill>/scripts/build_index.py <根目錄>`
- 使用者刪掉主題資料夾後也要重跑；仍連著它的頁面要在回覆中列出

## 根目錄設定

整個根目錄只設定一次，寫在 `<根目錄>/explainer.json`，每個欄位都選用；改完重跑 build_index.py 才生效：

```json
{ "name": "Explain Kernel", "repo": "https://github.com/<owner>/<repo>", "branch": "main", "path": "explain" }
```

- **名稱** `name`：索引的標題，也是麵包屑第一項的文字；省略時是 All Topics
- **編輯此頁**：每頁 header 右側的編輯按鈕，連到 GitHub 編輯該頁的網址 (不是協作者的人按下會自動 fork、開 PR)
    - `repo`：上游 repo 的網址，照維護者給的寫，不從 `git remote` 推 (fork 的 remote 指向 fork)
    - `branch`：預設 `main`
    - `path`：根目錄在 repo 裡的路徑，根目錄就是 repo 根時省略
    - 每頁的連結是 `<repo>/edit/<branch>/<path>/<主題>/<頁面>.html`
    - 沒有 `repo` 時不顯示按鈕
