---
name: "blend-check"
description: "Check Blender models (blend and fbx files) for defects, grade them, fix what a script can fix, and show problems in Blender. Use whenever the user asks to check, review, or accept blend / fbx files, or to fix or show a problem from such a check."
license: MIT
---

# 檢查 blend 檔、fbx 檔

## 等級

模型的等級取最重的一級。

| 等級 | 意思 |
|---|---|
| Error | 腳本修不了，要手動修 |
| Exception | 腳本修得了 |
| Warning | 可能是刻意的，要使用者確認 |
| Pass | 沒有問題 |

## 腳本

`uv run scripts/run.py <指令>`，其他參數看 `scripts/` 該檔開頭。`OUT` 放暫存目錄。

| 指令 | 用途 |
|---|---|
| `check DIR --out OUT` | 檢查整個目錄並出圖，唯讀。使用者說了貼圖在哪個專案時加 `--textures 專案目錄` |
| `fix OUT/report.json --out DIR/fixed` | 修復到另一個目錄，並重新檢查、比對差異、出顏色對照圖，不用另外驗證。用 `--all` 或 `--do <模型>:<問題>` (可重複，模型可寫 `*`) 選要修的 |
| `show OUT/report.json <模型>:<問題>` | 在 Blender 視窗展示問題，開的是複本 |
| `restore DIR/fixed` | 把貼圖路徑改回原本的，直接寫回檔案 |

修過的模型改用 `OUT/fixed/report.json`，才會接續 `DIR/fixed` 裡的版本。

## 流程

1. **檢查**：摘要標 `PixPal` 時，先讀 `references/pixpal.md`。
2. **看圖**：全部的圖一次讀完。
    - `OUT/<模型>_<問題>.png`：認出問題在哪個部位。
    - `OUT/<模型>.png`：找腳本查不出的外觀問題，例如面忽大忽小、顏色切出細長的色塊、開口大的零件整塊法線反向。一律是 Warning，每個模型最多三題，只提正常使用時看得出來的。
3. **報告**：印在對話裡，停下來等使用者回覆。使用者說是刻意的或不用修，該項算 Pass。
4. **修復**：使用者選的項目放在同一個指令，修完給一張新表。
    - 全修是 `--all` 加上確認是誤放的 Warning (`--do`)。等級是 Error 的模型會跳過，使用者指名才修。
    - 有對照圖就打開給使用者看，看過才算 Pass。
5. **收尾**：貼圖路徑改成絕對路徑的，問要不要改回。要改就請使用者先存檔、關掉檔案，再執行 `restore`。

## 報告

| 模型 | 三角面 | Error | Exception | Warning |
|---|---|---|---|---|
| Boat | 3,548 | | 法線反向 (船底 12 面) | 船舷破口 8 條、確認子物件 Oar |
| Tree | 1,204 | | | |

- 由重到輕，Pass 的模型也列。
- 用問題的中文名稱，同一種問題合併，括號寫部位和數量。
- 三角面只供參考，不分級、不評論多寡。
- 表格下面寫：每個 Warning 你認為是刻意還是誤放和理由、哪些模型只有 blend 檔、專案規範查了沒有。

## 問題

位置 (`left`、`front`…) 以模型自己為準，正面是 −Y。

| 代號 | 中文 | 說明 |
|---|---|---|
| `open-edges` | 破口 | `closable` 是合併重疊頂點就會消失的邊數，其餘要手動補面。`torn` 是接縫兩側跟著不同骨頭的位置數，做動作時會裂開，報告要寫出來 |
| `buried` | 零件埋在身體裡 | 從形狀、位置、左右對稱推測原本是什麼 (例：眼睛後方成對的板子是鰓蓋)，讓使用者選刪除 (腳本) 或往外移 (手動)，選了刪除才修 |
| `self-cross` | 零件穿過自己 | 不同零件互相插入是正常做法 |
| `overlap` | 面貼在一起重疊 | |
| `bent-ngons` | 五邊以上的面彎折 | |
| `flipped`、`zero-faces`、`duplicate-faces` | 法線反向、零面積面、重複面 | |
| `no-binding`、`no-weights` | 網格沒綁到骨架、頂點沒有權重 | |
| `transform` | Transform 沒套用 | 有骨架時，套用後要檢查動作 |
| `misdelivered` | 誤交付的物件 | 不屬於模型，卻在 fbx 檔或標成 Asset 的 Collection 裡。修復只移出 Collection |
| `children` | 確認子物件 | 確認名稱；`not_in_fbx` 可能是漏放 |
| `linked` | 殘留 Link | |
| `no-blend`、`fbx-differs` | 缺 blend 檔、blend 和 fbx 不一致 | 以 blend 檔為準，重新匯出 fbx 檔 |

## 展示 (說了才做)

- 有位置的問題用 `show`。看一眼輸出的截圖，告訴使用者每一格是什麼部位、問題在哪。
- 沒有位置的問題 (fbx 不一致、外觀問題) 自己寫腳本，兩個並排，用 `show BLEND SCRIPT.py` 執行。寫法參考 `scripts/show.py`：用 `bpy.app.timers` 延遲執行，操作包在 `bpy.context.temp_override` 裡。

## 專案規範 (說了才查)

1. 讀專案文檔，列出和 blend 檔、fbx 檔有關的規則。沒給專案就用目前所在的，都沒有就問。
2. 文檔有匯出設定時，寫成 JSON 用 `--fbx-export` 傳給 `check`、`fix`，修復時才會一起輸出 fbx 檔。
3. 寫臨時腳本比對 `report.json` 的 `facts`，缺的資料才另外開 Blender 量，照 `run.py` 開頭的說明隔離外掛目錄。
4. 修法寫成臨時腳本，用 `fix --run` 傳入。
5. 報告寫明哪些規則查不了。
