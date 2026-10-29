---
name: "noun-oriented-notes"
description: "The user's noun-oriented study-note style (Markdown, plus its Notion layout). Use only when explicitly named (e.g. /noun-oriented-notes); never for other note requests."
license: MIT
---

# 名詞導向筆記

每個條目都是一個名詞：讀者想查某個名詞時，能直接找到它，並在底下讀到關於它的一切。但筆記不只是名詞的集合，整份筆記要以宏觀角度講述這些名詞如何協作：名詞是索引，故事是骨架。

## 格式與輸出

- 動筆前必讀 `references/format.md`：Markdown 結構與書寫細節
- 預設存成 `.md` 檔；寫進 Notion 時外觀依 `references/notion.md` (只撰寫 Markdown 時不必讀)，內容規則不變
- Markdown 轉 Notion 用 `scripts/to_notion.py` (`convert` 驗證並轉換、`verify` 比對寫入結果，用法見 `references/notion.md`)
- 已完成的 Markdown 筆記要轉進 Notion 時，只做格式轉換，不重寫內容 (除非使用者另外要求)

## 原則

### 1. 敘事：先決定故事線，再決定名詞

- 動筆前先寫出筆記要回答的 2 ~ 4 個問題；分類就是故事的章節，依問題的順序排列
    - 例：graphics API 筆記 → 架構 (誰提供哪一層) → 渲染 (shader 怎麼變成 GPU ISA) → 跨平台 (換平台時換掉哪幾層)
- 每條內容都問：拿掉它，故事會斷嗎？不會就刪。瑣碎的細節不是鉅細靡遺，而是敘事的失敗；細節開始過度複雜時就停，那就是抽象的邊界
    - 常見該刪的：DLL 檔名、各家命名對照表、工具清單、版本年份、和主線無關的軼事
    - 例：各 API 的 DLL 檔名全刪，只留跨平台故事需要的 `d3d12.dll` (被替身取代的對象)
- 細節要放在對的層級：真正重要的獨立成一個名詞，其餘併成一條說明或刪除

### 2. 分類：兄弟層級必須是同一種東西

- 每個標題都是名詞，關於它的特性、比較、注意事項都寫在它底下，一件事只寫一次
    - 不用「注意」「A vs B」「觸發規則」這類主題式標題，例：「注意：shader 該放 IR 還是 source code」→ 併進 shader 的說明「發佈：遊戲包附上 IR…」
- 同一層的兄弟標題必須同類
    - 概念與實例不並列：compatibility layer 和 Wine 不能是兄弟，Wine 應放在 compatibility layer → 種類
    - 不同性質的東西分開：規格 (graphics API、driver model) 和元件 (GPU driver、GPU) 各成一組
    - 不要大雜燴分類：「基礎」底下同時放架構、命令、資料結構，就是沒有分類
- 分類要說得出「依什麼分」，但依據只用來檢查分類，不寫進標題：GPU driver 依授權分成 proprietary / open-source，而不是把整套 driver、UMD 集合 (Mesa)、KMD 並列
- 兄弟名詞的子分類盡量一致；某個兄弟需要特別多的子分類時，先檢查它是不是放錯了層級

### 3. 句式：同組兄弟用同一套標籤

- 同組兄弟的說明用相同的標籤、相同的順序，讓讀者橫向對照時，同一個位置講的是同一件事
    - 性質相同、只是分在不同分組的名詞，也用同一套標籤
    - 結論分成幾種情形時，每個兄弟都列同一組情形、同一順序，某種情形不存在也寫出來 (寫「無」)，讓缺項本身成為對照點；例：判別法一律列 converge / diverge / 無結論
- 標籤依名詞性質選擇，且要反映本質 (規格只能「制定」，程式才是「提供」)：

    | 名詞性質 | 標籤 |
    | --- | --- |
    | 規格 | 定義 / 制定者 / 實作者 / 規範內容 |
    | 元件、程式 | 定義 / 提供者 / 職責 / 範例 |
    | 類型 (互相對照) | 定義 / 優點 / 缺點 / 範例 |
    | 方案 (機制比較) | 定義 / 分工 / 路徑 |
    | 步驟 | 轉換 / 執行者 / 時機 |
    | 實例 (產品、專案) | 定義 / 組成 / 平台，或 定義 / 維護 / 範例 |

- 對照組用同一份項目清單，只換主詞；優缺點拆成兩條，互為鏡像
    - 例：high-level API「…都由 GPU driver 代管」vs low-level API「…都由 application 管理」，一方的缺點正是另一方的優點
- 括號裡只放同一種資訊：「RADV (AMD 的 Vulkan driver)、ANV (Intel 的 Vulkan driver)」，不要其中一個多塞「Steam Deck 使用」

### 4. 用詞：英文術語、全篇統一

- 技術名詞用英文，不硬翻成中文 (例：vertex 不寫頂點、cache 不寫快取、command 不寫命令)
- 同一個概念全篇只用一個詞 (例：只用 application，不混用 app、應用程式；只用 GPU ISA，不混用機器碼)；容易誤解或同名不同物時，在說明加一條「用詞：」(例：「用詞：Direct3D 簡寫為 D3D」)
- 意思相近但不同的詞要分清楚 (例：hardware command 是給 GPU 前端的命令，instruction 是 shader core 執行的指令)

### 5. 表格、樹狀圖、示意圖

- 表格只用於「多項目 × 多屬性」；能用一條規則說清楚就不列表格
- 結構用樹狀圖 (`├─ │ └─`)，節點名稱用英文，中文只放在括號說明中
- 文字難以表達的關係 (分層、流程、轉換路線、演變) 用示意圖，交給 static-diagram skill 繪製；一張圖回答一個問題
- 這次沒有要繪圖時，先放 `![簡述](檔名.svg)` 佔位，並在回覆中列出待畫的圖，每張一行：
    - `檔名.svg`：要回答的問題 → 依附的名詞或分類 (不依附筆記的圖寫「獨立」)
- 示意圖放在它說明的名詞底下；概覽多個子名詞的圖，放在分類層級，緊接在分類標題之後
- 圖、表格、文字各寫各的，不重複 (例：轉譯路線圖負責 shader 格式，表格只留 API 與用途)
- 舊筆記的附圖要重新規劃呈現方式，但保留使用者原本直覺的分組方法

### 6. 內容正確、列舉完整

- 改寫時發現原筆記的錯誤要修正，並在回覆中告訴使用者改了什麼、為什麼
- 查不到依據的說法不寫進筆記，在回覆中說明
- 會隨時間變化的現況 (產品支援、最新規格) 先查證再寫

## 撰寫流程

新寫與改寫都依這個流程。

1. 寫出筆記要回答的問題，決定分類 (章節) 與順序；新寫時邊查資料邊形成這些問題，改寫時先從舊筆記抽出名詞與分組當素材
2. 列出所有名詞並歸類；逐層檢查兄弟是否同類，不同類就再分一層
3. 故事線檢查點：把要回答的問題、分類順序、名詞樹 (只列標題) 交給使用者確認，確認後才往下寫；短筆記或使用者說「直接寫」時可跳過
4. 為每一組兄弟選定標籤
5. 撰寫說明；每一條都過一次「拿掉會讓故事斷掉嗎」
6. 規劃示意圖 (原則 5)
7. 交付前檢查：先跑 `scripts/to_notion.py convert` 的驗證 (全形括號、全形斜線、分號串接、定義標記)，再逐項判斷：
    - 兄弟是否同類
    - 標籤與順序是否一致
    - 有沒有混用的詞或硬翻的術語
    - 標題括號是否只有縮寫與別名
    - 有沒有同一件事寫兩次 (含圖與文字之間)
    - 有沒有讓故事失焦的細節

## 範例

以下節錄自 graphics API 筆記「架構」分類的「規格」。完整筆記見 `references/graphics-api.md`，示意圖檔案省略。

````markdown
- **架構**
    
    ![graphics stack：誰提供哪一層](graphics-api-stack.svg)
    
    - **規格**
        - **graphics API**
            - **說明**
                - 定義：<u>application 操作 GPU 的介面規格</u>
                - 制定者：graphics API 制定者 (Microsoft、Khronos、Apple)
                - 實作者：GPU driver 的 UMD
                - 規範內容：裝置查詢、資源管理、pipeline 設定、resource binding、command 錄製與提交、同步、presentation
                - 用詞：Direct3D 簡寫為 D3D
            - **種類**
                - **high-level API (implicit API)**
                    - **說明**
                        - 定義：記憶體配置、CPU 與 GPU 的同步、pipeline state、command 錄製，都由 GPU driver 代管 (在 draw call 當下做 state validation、自行產生 command)
                        - 優點：好寫
                        - 缺點：GPU driver (主要是 UMD) 的 CPU overhead 高、難以在多個 thread 錄製 command
                        - 範例：OpenGL、D3D9 ~ D3D11
                - **low-level API (explicit API)**
                    - **說明**
                        - 定義：記憶體配置、CPU 與 GPU 的同步、pipeline state、command 錄製，都由 application 管理 (pipeline state 預先打包成 PSO、command 錄進 command buffer)
                        - 優點：GPU driver 的 CPU overhead 低、可在多個 thread 錄製 command、效能可預測
                        - 缺點：難寫
                        - 範例：D3D12、Vulkan、Metal
        - **driver model**
            - **說明**
                - 定義：GPU driver 接進 OS 的介面規格
                - 制定者：OS 廠商 (Microsoft、Linux 社群、Apple)
                - 實作者：GPU driver 與 graphics subsystem
                - 規範內容：UMD、KMD 要提供的介面，以及 VRAM 管理、GPU scheduling 的分工
            - **種類**
                - **Windows Display Driver Model (WDDM)**
                    - **說明**
                        - 定義
                            - Windows 的 driver model
                            - OS 端是 `dxgkrnl.sys`
                        - 分工：VRAM 管理、GPU scheduling 由 `dxgkrnl.sys` 負責，KMD 只負責操作硬體 → ==KMD 的範圍較小==
                        - 路徑
                            - UMD 經 `dxgkrnl.sys` 呼叫 KMD
                            - 不只 D3D，Vulkan、OpenGL 也走這條路
                - **Direct Rendering Manager (DRM)**
                    - **說明**
                        - 定義
                            - Linux 的 driver model
                            - OS 端是 DRM core
                        - 分工：VRAM 管理、GPU scheduling 由 KMD 負責，DRM core 只提供共用元件 → KMD 的範圍較大
                        - 路徑：UMD 發 ioctl，經 DRM core 分派給 KMD
````

範例中值得注意的地方：

- 概覽圖同時說明底下所有名詞，所以放在分類層級
- 規格都用 定義 / 制定者 / 實作者 / 規範內容
- high-level / low-level API 用同一份管理項目清單，只換主詞；優缺點互為鏡像
- WDDM / DRM 用 定義 / 分工 / 路徑 平行比較，細節 (例：TTM、`drm_sched`、`libdrm`) 停在抽象邊界外
