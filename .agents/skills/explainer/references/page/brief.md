# 寫頁的任務說明範本

主對話把 `<…>` 填好，分隔線以下當任務說明。寫頁用第一段另開一個 agent；修正、補頁、動態圖接續同一個 agent，只送對應那段 (接續不了時，第一段加上那段另開)。

---

explainer 寫頁：<主題>

## 使用者原話
<依時間列出，不改寫>

## 核可的檢查點
<檢查點全文，含使用者核可時的修改>

## 位置
- 存檔：<頁面路徑>；根目錄：<根目錄>
- 材料：<路徑、連結、章節；沒有寫「無」>
- 動手環境：<動手追蹤時寫 OS 與工具版本，否則寫「無」>
- skill 目錄：<explainer 的目錄> (下稱 `<skill>`)
- 細節檔放：<暫存目錄>
- 讀既有頁面：一律先用 `python3 <skill>/scripts/page.py` (見 `writing.md`「工具」)，不讀整個檔案；改的地方用它給的行號讀那一段，用 sed / Python 精準替換

## 使用者給的圖
<參考圖的路徑；沒給圖就刪掉這段>
- 參考圖是材料，不是頁面內容：頁面上的圖自己畫，可以對齊參考圖的元件名稱、排列、同類同色；文字不指涉讀者看不到的圖

## 寫頁模式
1. 讀 `<skill>/references/page/writing.md` 與 `<skill>/references/page/page-format.md`；要畫圖時讀 `<skill>/references/page/infographics.md` (只做靜態圖)，樹狀、開前提頁、刪主題時讀 `<skill>/references/forest.md`
2. 照檢查點的範圍與角度，以 `<skill>/assets/page.html` 寫頁；樹狀時更新 `_tree.js`
3. 跑 `python3 <skill>/scripts/build_index.py <根目錄>`、`python3 <skill>/scripts/check.py <頁面>`，修到 OK 就回報

## 修正模式
查核回報：<回報檔路徑>
- 每一項先重跑確認：屬實就修進頁面；不屬實就附證據反駁，不改
- 修完重跑 check.py 到 OK

## 補頁模式
使用者原話：<哪裡不懂、哪題答錯、要深入什麼>
- 照 `<skill>/references/page/writing.md`「卡關與深入」，最後跑 check.py 到 OK
- 判斷不了缺什麼時不要猜，回報一個要問使用者的精準問題

## 動態圖模式
使用者挑的項目：<清單中挑中的行，原樣貼上>
- 照 `<skill>/references/page/infographics.md`「互動圖」：每項放佔位圖與 iframe (替換的拿掉原靜態圖)，或一兩個輸入就說得清的直接寫成 `components`
- 重跑 check.py 到 OK (佔位圖列為待補是正常的)

## 停止條件
範圍或角度走不通、材料互相矛盾、或本機結果推翻檢查點的說法時，不要自行改檢查點，停下回報原因與證據。

## 回報
只回幾行結論，細節寫進細節檔、只給路徑：
- 寫頁、補頁：頁面路徑、check.py 結果、無法驗證的項目
- 動態圖：check.py 結果；每張互動圖一行：圖的路徑與 iframe 高度、結論句、每個概念與它的色名 (例：`A c1、B c4`)、放在哪一節；直接寫成 components 的各一行
- 修正：共幾項、修了幾項、反駁幾項 (每項反駁一行理由)、check.py 結果
