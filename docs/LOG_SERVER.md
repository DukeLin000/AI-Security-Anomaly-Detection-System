# Log Server + Reporter｜POC v0.3.0

## 1. 目標與假設
將人工匯入 CSV 的主要流程改為服務間資料串接。尚未提供企業 Log Server 或 Reporter 的產品與 API 規格，因此以 Python 自建本機模擬服務，既有 CSV 保留為離線相容模式。Reporter 為本專案的資料取得與分析模組，不代表特定商用產品。

## 2. Data Flow
~~~mermaid
flowchart TD
    A[模擬登入事件或授權來源] --> B[Log Server]
    B -->|GET JSON snapshot| C[Reporter]
    C --> D[Feature Engineering]
    D --> E[Rule Engine + Isolation Forest]
    E --> F[Risk Assessment]
    F --> G[Dashboard]
    F --> H[Local report export]
~~~
Log Server 啟動時建立合成事件 snapshot，經授權來源可用 PUT 原子取代整批資料。Reporter 同步拉取，不需人工匯入 CSV；Dashboard 按重新取得按鈕可更新資料。CLI Reporter 可獨立執行。這是批次 snapshot 串接，不是即時串流、永久日誌庫或自動背景排程。

## 3. API Contract
固定 loopback：127.0.0.1:8765。
| Method | Path | 說明 |
|---|---|---|
| GET | /v1/login-logs | 讀取目前 JSON 陣列 |
| PUT | /v1/login-logs | 驗證整批 JSON，再取代 snapshot（204） |
Header: Authorization: Bearer <LOG_SERVER_TOKEN>。PUT 必須提供 application/json 及 Content-Length。401 未授權、400 格式錯誤、404 路徑不存在、413 大小超限、415 媒體類型錯誤。
JSON 陣列每列欄位：timestamp（帶時區）、account、source_ip、device_id、status（success/failure），可選 label（整批一致、0/1）。最大 10 MiB、100000 筆，每文字欄位最多 256 字元。無重複/額外欄位。PUT 不做 append；同一 payload 重送不增加筆數。服務重啟後恢復合成資料，沒有持久化及跨批次歷史。

## 4. Windows 啟動方式
請先完成 INSTALLATION.md 的環境安裝。在同一個 PowerShell、專案根目錄：
~~~powershell
$env:LOG_SERVER_TOKEN = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
Start-Process -FilePath (Resolve-Path .\.venv\Scripts\python.exe).Path -ArgumentList @("log_server.py") -WorkingDirectory (Get-Location).Path
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~
子程序繼承目前環境變數。Log Server 啟動視窗保留，Streamlit 開啟 http://127.0.0.1:8501。選擇 Log Server 模式後按重新取得。若啟動競態造成首次讀取失敗，待服務就緒後重按。停止時在兩個服務終端分別 Ctrl+C，並在原 PowerShell 執行 Remove-Item Env:LOG_SERVER_TOKEN。

獨立 Reporter（原 PowerShell 停止 Streamlit 後仍保有 token，且 Log Server 尚在執行）：
~~~powershell
.\.venv\Scripts\python.exe reporter.py
.\.venv\Scripts\python.exe reporter.py --export
~~~
--export 產生 exports/log_report.csv（已被 gitignore 排除，可能包含敏感資料，不可直接分享）。若開另一個終端，不會自動繼承 token；應由同一父程序啟動，不要將 token 寫入 Repo。

## 5. 安全邊界
固定 loopback、不接受使用者指定 URL、不跟隨 redirect、不透過 proxy、Bearer token 環境變數、常數時間比較、Host 檢查、限制 request/response 大小及 timeout、嚴格 schema、原子 snapshot。僅單使用者本機 POC；HTTP 無 TLS、無 RBAC、無持久化及完整稽核；不能抵禦本機惡意程序或保證零漏洞。HTTPServer 不適用正式企業部署；timeout 是 socket 操作限制，非整體 deadline。不得公開 port 或跨主機傳輸。正式串接須取得企業授權、定義來源身分與資料合約，使用 TLS、分離讀寫權限、可靠存儲、批次游標、限流及稽核。

## 6. 驗收
~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
Get-NetTCPConnection -LocalPort 8501,8765 -State Listen
~~~
新增測試涵蓋授權、未授權寫入、無效 JSON、時間戳、原子取代、重送及 Reporter 分析。瀏覽器確認 Log Server 模式、重取、離線 CSV 及停止服務錯誤提示。新測試與 Windows UI 需實際執行，不能沿用 v0.2.0 的通過數宣稱本版通過。
