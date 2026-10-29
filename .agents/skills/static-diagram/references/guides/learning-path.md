# 學習路徑畫法

使用者指明要畫學習路徑 (學習順序、先修關係、roadmap) 時用。SKILL.md 與 `references/principles.md` 的規則全部照用，這裡只寫學習路徑專屬的部分。

## 這種圖回答的問題

「X 該按什麼順序學」。畫成 DAG：箭頭由前置指向後續，越往下越晚學；**同一列的節點彼此沒有依賴，可任意順序學**。副標用一句話交代這兩條讀法，例：`Arrows point to the next topic · topics in the same row can be learned in any order`。

## 拆節點

- **一個節點一個概念**：名稱不寫成「A 與 B 與 C」；幾乎不可分的才合併，而且通常放進細項 (例：tasklets 寫在 Softirqs 的細項)。
- **細項一行**：2～3 個關鍵字，用 ` · ` 分隔，是這個節點要掌握的具體東西 (函式、資料結構、術語)。細項是節點的組成 (共同區域＝屬於)，不是說明，所以放在節點內。
- **拆到依賴說得清楚**：主題前半和後半依賴不同的東西就拆成兩個節點 (例：記憶體拆成 Page Allocator (只需要鎖) 與 Page Faults (需要行程與位址空間))。
- **預設全英文**：技術名詞多半是英文，字寬也好預估；使用者指定其他語言時照辦。

## 依賴

- **只畫真正的前置**：學 B 時會直接用到 A。逐條自問「為什麼 B 需要 A」，說不出具體理由就刪。
- **遇到環就切片**：拆成「只依賴前面」與「需要後面」兩個節點；或先學介面、後學實作，把還沒學的概念當黑盒子，只記它的契約。
- **不畫間接依賴**：能由其他路徑推得的邊省略。
- **匯流點**：兩個以上的前置一起通往三個以上的後續 (每個前置都連到每個後續) 時，用一個匯流點收攏，避免交錯的平行線。
- **葉節點可往下放**：沒有後續的節點不必擠在最早能學的那一列；用 `minlen` 往下移以縮減寬度。

## 樣式

- **色調代表主題領域，不代表階段**：同領域的節點散在不同深度，讀者正好看出主題被切片。類別最多 7 個，圖例在底部；有匯流點時圖例多一項 `Shared prerequisites`。
- **節點**：156×46、圓角 8；底色是強調色 20% 混入卡片底，外框 1.5px 強調色。名稱 14 粗體、細項 12。
- **箭頭** `#6b7480`、1.4px；匯流點是同色小圓點。
- **建議強調色** (深色底上可讀；名稱只是預設，意義依主題登記)：

  | 強調色 | 建議用途 |
  |---|---|
  | `#8b95a7` slate | 主題之外的先備基礎 |
  | `#f28fad` rose | 工具、開發環境 |
  | `#f2b84b` amber | 領域 1 |
  | `#a78bfa` violet | 領域 2 |
  | `#60a5fa` sky | 領域 3 |
  | `#34d399` emerald | 領域 4 |
  | `#f7826b` coral | 領域 5 |

## 工具：`scripts/learning_path.py`

需要系統裝有 graphviz (`dot` 指令)。

```bash
uv run scripts/learning_path.py spec.json fig.svg               # 自動搜尋版面
uv run scripts/learning_path.py spec.json fig.svg --save-order  # 並把挑到的版面寫回 spec
```

腳本做的事：

1. 用 dot 排版，所以同列節點一定互不依賴。
2. spec 沒有 `order` 時，隨機嘗試多種節點宣告順序，依「穿過或貼近無關節點的線最少 → 交叉最少 → 寬度最小」挑版面，且不超出卡片內容區。
3. 輸出整理過的 SVG (色彩登記自動寫進 `<desc>`)，再用 `check.py` 檢查並印出問題 (名稱或細項超出框寬上限等)。

spec 格式 (完整範例：`references/examples/linux-kernel-roadmap/roadmap.json`)：

```json
{
  "topic": "Linux Kernel Roadmap",
  "title": "Linux Kernel Roadmap",
  "subtitle": "Arrows point to the next topic · topics in the same row can be learned in any order",
  "categories": [{"key": "mem", "label": "Memory", "accent": "#60a5fa"}],
  "nodes": {"PAGE": {"name": "Page Allocator", "detail": "buddy · zones · GFP", "cat": "mem"}},
  "edges": [["SPIN", "PAGE"]],
  "junctions": [{"from": ["ARCH", "IDIOM"], "to": ["EXC", "SYSC", "IRQ", "ATOM"]}],
  "same_rank": [["EXC", "SYSC", "IRQ", "ATOM"]],
  "minlen": [["VFS", "NS", 3]],
  "order": ["..."]
}
```

版面不理想時：

- **太寬**：葉節點用 `minlen` 往下移，或減少同列節點。
- **該並排的兄弟節點被拆散**：放進 `same_rank`。
- **線穿過節點或交叉太多**：換 `--seed` 或加大 `--trials` 再試。
- **固定目前版面**：加 `--save-order`，之後只改文字時版面不變。

## 輸出結構

腳本輸出已整理成固定結構，手動修改時維持：

- 依序分區並加註解：`desc` → `defs` → 卡片與標題 → 依賴箭頭 → 匯流點 → 節點外框 → 節點文字 → 圖例。
- 共用屬性提到群組上：箭頭的線色與粗細、每個類別的填色與外框、名稱與細項的字級和顏色。
- 座標取整數；每條箭頭行尾註解「A → B」，每個外框註解節點名稱；節點與文字依閱讀順序 (上到下、左到右) 排列。

## 流程

1. 列出節點、細項與依賴，逐條確認依賴理由，寫成 spec.json。
2. 執行 `learning_path.py`，處理它印出的警告；「穿過或貼近無關節點的線」要是 0 (格式塔的連接原則)，不是 0 就照上面的方式調 spec。
3. 照 SKILL.md「流程」檢查；擁擠處確認箭頭沒壓到節點。
4. SVG 和 spec 同名 (`fig.svg`、`fig.json`)，一起放在筆記旁；之後增刪節點或依賴時改 spec 重畫，不手改座標。
