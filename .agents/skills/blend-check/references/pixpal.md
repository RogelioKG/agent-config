# ImphenziaPixPal

色票圖 128×128 格，每個面的 UV 縮成一點，落在一格裡取色。只檢查用了 PixPal 材質的面。

| 代號 | 中文 | 說明 |
|---|---|---|
| `uv-stretched` | UV 沒分離 | 連在一起的 UV 跨到好幾格，顏色會混雜。整個零件都沒有正常的面可以參考時是 Error |
| `uv-gradient` | UV 沒分離，整片在漸層區 | 可能刻意用漸層 (TREE、WOOD、ROCK、BUSH、ICE) |
| `uv-outside` | UV 超出色票圖 | |
| `no-uv` | 沒有 UV | |
| `texture-path` | 貼圖路徑失效 | 找不到貼圖時是 Error。`right_inside` 是原本的專案：blend 檔只是被移出來，放回原位就正常 |

- `zones` 是 UV 拉到哪一區，報告時寫出來
    - `scroll`：閃光區，色票圖右側標 SCROLL 的欄位，會隨時間捲動，面會閃爍
    - `glow`：發光區，面會發光
- UV 縮成一點落在這兩區是特地選的顏色，不是問題。
- 修復：UV 縮到一格中心，顏色取同一個零件裡相鄰的正常面。

報告範例：UV 沒分離，拉到閃光區 (船底 12 面)

## 貼圖

- 摘要說找不到貼圖時，用 `--textures` 指定專案目錄重跑 `check`，腳本會在裡面找。
- 有 `right_inside`
    - 檢查完直接修 (`--do *:texture-path`)，和看圖同時進行，不用問，也不列進報告的表格。告訴使用者 `DIR/fixed` 裡的檔案可以直接打開看。
    - 路徑改成這台電腦的絕對路徑，原本的路徑記在檔案裡，收尾時用 `restore` 改回。
- 沒有 `right_inside`：路徑本來就是錯的，修復時改成相對於原檔位置的路徑，收尾不改回。

## 展示

- 閃爍要在遊戲引擎裡看。
- 貼圖路徑失效時，指到 `report.json` 的 `textures`。
