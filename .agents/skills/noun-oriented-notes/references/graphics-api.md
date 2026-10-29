- 🔗
    - https://youtu.be/HIGaO5QP75k
    - https://youtu.be/uNPtAhLterY
    - https://youtu.be/x7_LSjWe2rc
    - https://youtu.be/3OYNerkxI-U
    - https://youtu.be/6ZraACggaBU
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
            - **實例**
                
                | graphics API | 制定者 | 種類 | 平台 | high-level shading language | IR |
                | --- | --- | --- | --- | --- | --- |
                | OpenGL | Khronos | high-level | Windows、Linux | GLSL | 無 (通常直接收 GLSL) |
                | D3D9 ~ D3D11 | Microsoft | high-level | Windows、Xbox | HLSL | DXBC 等 |
                | D3D12 | Microsoft | low-level | Windows、Xbox | HLSL | DXIL |
                | Vulkan | Khronos | low-level | Windows、Linux、Android | 不指定 (常用 HLSL、GLSL) | SPIR-V |
                | Metal | Apple | low-level | Apple 各平台 | MSL | AIR |
                
            - **演變**
                
                ![driver、engine、game 的工作量轉移](graphics-api-history.svg)
                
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
    - **元件**
        - **application**
            - **說明**
                - 定義
                    - 呼叫 graphics API 的程式 (例：遊戲、建模工具)
                    - 執行時是一個 process
                - 提供者：application 開發者
                - 職責
                    - 準備資源與 shader，錄製並提交 command
                    - 實際呼叫 graphics API 的是其中的 renderer
        - **runtime**
            - **說明**
                - 定義：graphics API 制定者附上的薄層 (Vulkan 稱為 loader)
                - 提供者：graphics API 制定者
                - 職責：把 application 的呼叫轉交給 UMD
                - 範例：`d3d12.dll` (D3D12)、`vulkan-1.dll` (Vulkan)
        - **GPU driver**
            - **說明**
                - 定義：graphics API 的實作
                - 提供者：GPU 廠商或開源社群
                - 職責：往上實作 graphics API，往下遵守 driver model
            - **結構**
                - **user-mode driver (UMD)**
                    - **說明**
                        - 定義：載入在 application 的 process 中的部分
                        - 職責：實作 graphics API、把 command 轉成 hardware command、把 shader 的 IR 編譯成 GPU ISA
                - **kernel-mode driver (KMD)**
                    - **說明**
                        - 定義：在 kernel 中的部分
                        - 職責：操作硬體 (例：設定 GPU 的 page table、把 hardware command 送進 GPU)
            - **種類**
                - **proprietary driver**
                    - **說明**
                        - 定義：閉源的 UMD + KMD，整包安裝
                        - 維護：GPU 廠商
                        - 範例
                            - NVIDIA、AMD、Intel 的 Windows driver
                            - NVIDIA 的 Linux 官方 driver
                - **open-source driver**
                    - **說明**
                        - 定義
                            - 開源的 UMD + KMD
                            - UMD 在 Mesa 專案中，KMD 在 Linux kernel 中
                        - 維護：GPU 廠商、Valve 與社群
                        - 範例：RADV + `amdgpu` (AMD)、ANV + `xe` (Intel)
        - **graphics subsystem**
            - **說明**
                - 定義：OS kernel 中統籌 GPU 的部分
                - 提供者：OS 廠商
                - 職責
                    - 多個 process 共用 GPU 時的仲裁 (VRAM 管理、GPU scheduling)
                    - 和 KMD 的分工依 driver model 而異
                - 範例：`dxgkrnl.sys` (Windows)、DRM core (Linux)
        - **GPU**
            - **說明**
                - 定義：執行 hardware command 與 shader 的硬體
                - 提供者：GPU 廠商
                - 職責
                    - 依 rendering pipeline 處理 draw call
                    - 以 GPU ISA 執行 shader
- **渲染**
    - **rendering pipeline**
        - **說明**
            - 定義
                - GPU 把 triangle 轉成畫面 pixel 的一連串 stage
                - 每個 draw call 走一遍
            - 組成：programmable stage (行為由 shader 決定)、fixed-function stage (由硬體固定執行，只能調參數)
        - **結構**
            
            ![rendering pipeline](graphics-api-pipeline.svg)
            
    - **shader**
        - **說明**
            - 定義：在 GPU 上大量平行執行的程式 (例：每個 vertex、每個 fragment 各跑一次)
            - 職責
                - 決定 programmable stage 的行為
                - compute shader 則不經過 rendering pipeline，做一般運算
            - 發佈
                - 遊戲包附上 IR，玩家端只需做 runtime compilation (OpenGL 例外，直接附 GLSL source code)
                - 支援多個 graphics API 的遊戲各附一份 IR (例：同一份 HLSL 編成 DXIL 與 SPIR-V，啟動時讓玩家選 D3D12 或 Vulkan)
        - **格式**
            - **high-level shading language**
                - **說明**
                    - 定義：開發者撰寫的 shader source code，語法近似 C
                    - 制定者：graphics API 制定者
                    - 範例：HLSL (D3D)、GLSL (OpenGL)、MSL (Metal)
            - **intermediate representation (IR)**
                - **說明**
                    - 定義：與 GPU 型號無關的 bytecode
                    - 制定者：graphics API 制定者
                    - 範例：DXBC (D3D11)、DXIL (D3D12)、SPIR-V (Vulkan)、AIR (Metal)
            - **GPU ISA**
                - **說明**
                    - 定義
                        - GPU 實際執行的機器碼
                        - 隨 GPU 型號與 driver 版本而異
                    - 制定者：GPU 廠商
                    - 範例：SASS (NVIDIA)、RDNA ISA (AMD)
        - **編譯**
            
            ![shader 的兩段編譯](graphics-api-shader-compilation.svg)
            
            - **offline compilation**
                - **說明**
                    - 轉換：high-level shading language → IR
                    - 執行者：shader compiler (例：DXC、glslang)
                    - 時機：開發時，在開發者電腦上
            - **runtime compilation**
                - **說明**
                    - 轉換：IR → GPU ISA
                    - 執行者：GPU driver 的 UMD
                    - 時機：建立 PSO 時，在玩家電腦上
    - **pipeline state object (PSO)**
        - **說明**
            - 定義
                - 把一條 rendering pipeline 的設定 (各 stage 的 shader + fixed-function state) 打包成的 API object
                - 建立後不可修改，application 只持有 handle
            - 編譯：建立 PSO 時進行 runtime compilation (fixed-function state 也會影響產生的 GPU ISA)
            - 卡頓：遊戲中第一次用到才建立 → 畫面瞬間卡住 (shader compilation stutter)
            - 對策：載入時預先建立 (「正在編譯 shader」畫面)，並存成 PSO cache 供下次直接載入
            - 失效：GPU ISA 綁定 GPU 型號與 driver 版本 → 換 GPU 或更新 driver 後 PSO cache 失效，需重新編譯
- **跨平台**
    
    ![Proton 換掉了哪幾層](graphics-api-proton.svg)
    
    - **translation layer**
        - **說明**
            - 定義：把 graphics API A 的呼叫轉成 graphics API B 的 layer
            - 做法：多半偽裝成 graphics API A 的 runtime (同名、同介面，例：`d3d12.dll`)，application 不必修改
            - 範圍：API 呼叫，以及 shader 的 IR (例：DXIL → SPIR-V)
        - **種類**
            
            | translation layer | graphics API | 用於 |
            | --- | --- | --- |
            | DXVK | D3D8 ~ D3D11 → Vulkan | Proton |
            | VKD3D-Proton | D3D12 → Vulkan | Proton |
            | wined3d | D3D11 以前 → OpenGL | Wine |
            | D3DMetal | D3D11、D3D12 → Metal | Game Porting Toolkit |
            | MoltenVK | Vulkan → Metal | macOS 上的 Vulkan application |
            
            ![shader 的轉譯路線](graphics-api-shader-translation.svg)
            
    - **compatibility layer**
        - **說明**
            - 定義：讓 Windows 執行檔在其他 OS 上執行的 layer
            - 做法
                - 偽裝成 Windows 的系統 DLL (同名、同介面，例：`kernel32.dll`)，內部改呼叫該 OS 的 system call
                - 不模擬 CPU
            - 範圍
                - Windows API (檔案、視窗、thread…)
                - graphics API 交給 translation layer
        - **種類**
            - **Wine**
                - **說明**
                    - 定義：開源的 compatibility layer
                    - 組成：Win32 DLL 替身 + wined3d
                    - 平台：Linux、macOS
            - **Proton**
                - **說明**
                    - 定義：Valve 基於 Wine 的發行版，讓 Steam 上的 Windows 遊戲直接在 Linux 執行
                    - 組成：Wine + DXVK + VKD3D-Proton
                    - 平台：Linux (例：SteamOS)
            - **Game Porting Toolkit**
                - **說明**
                    - 定義：Apple 基於 Wine 的工具，讓開發者在 Mac 上試跑 Windows 遊戲、評估移植
                    - 組成：Wine + D3DMetal
                    - 平台：macOS
