# AI Security Anomaly Detection System｜環境安裝與操作指南

適用版本：POC v0.3.0（Log Server / Reporter）。主要環境：Windows 10/11、PowerShell、Python 3.11 或 3.12。以下假設使用一般使用者權限，不需要系統管理員權限。IntelliJ IDEA 或 PyCharm 為選用工具；也可只使用 PowerShell。

## 1. 安裝開發工具

| 工具 | 建議 | 官方下載 |
|---|---|---|
| Python | 3.11 或 3.12，選擇仍受維護的修補版本 | https://www.python.org/downloads/ |
| Git | Git for Windows | https://git-scm.com/download/win |
| IDE（選用） | IntelliJ IDEA（須具備 Python 支援）或 PyCharm | https://www.jetbrains.com/idea/ 、https://www.jetbrains.com/pycharm/ |
| 瀏覽器 | Edge / Chrome | 使用已更新的版本 |

Python 安裝時若有 Add python.exe to PATH 選項，可勾選；若使用 Python Launcher，亦可透過 py 指定版本。Git 安裝完成後重新開啟 PowerShell。公司電腦須先遵守軟體安裝、代理伺服器與資安政策，不要繞過公司限制。

驗證：
~~~powershell
py -0p
py -3.12 --version
git --version
~~~

若使用 Python 3.11，後續所有 py -3.12 改為 py -3.11。若未安裝 py Launcher，先執行 python --version 確認為所需版本，再以 python -m venv 建立環境。Python 或 Git 找不到時，重新開啟終端並確認 PATH 或安裝狀態。

## 2. 下載專案

首次下載才執行以下步驟。已 Clone 的使用者直接前往第 9 節，不要在既有專案內再 Clone 一次。

~~~powershell
Set-Location $HOME
git clone --branch feature/python-poc https://github.com/DukeLin000/AI-Security-Anomaly-Detection-System.git
Set-Location AI-Security-Anomaly-Detection-System
git branch --show-current
git log -1 --oneline
~~~

目前開發版本位於 feature/python-poc，並非 main。確認專案根目錄包含 app.py、requirements.txt、src、tests、docs 與 .streamlit/config.toml。

## 3. 建立 Python 虛擬環境

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip --version
~~~

虛擬環境將此專案的套件與系統 Python 隔離。不必啟用 Activate.ps1，直接使用 .venv 內的 python.exe 即可，因此不需要更改 PowerShell Execution Policy。

若既有 .venv 已使用正確版本，無須重新建立。

## 4. 安裝相依套件

~~~powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install --upgrade -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pip show streamlit
~~~

| 套件 | 用途 |
|---|---|
| NumPy | 數值運算與合成資料 |
| Pandas | CSV 資料及特徵處理 |
| scikit-learn | Isolation Forest 與模型評估 |
| Streamlit | 本機網站操作介面 |
| pytest | 自動化測試 |
| tzdata | Windows 時區資料支援 |

以 requirements.txt 為實際版本約束。Streamlit 必須至少為 1.54.0，這只是已知特定漏洞的修補下限，不表示所有版本均無漏洞。套件安裝需要連線；請使用官方或企業核准的套件來源，勿關閉 TLS 驗證。版本範圍不是完整 lockfile，不保證不同時間安裝出完全相同的環境。

## 5. IDE 設定（選用）

1. 在 IntelliJ IDEA 或 PyCharm 選擇 Open，開啟本專案根目錄。
2. 若 IDE 提供 Python Interpreter / Python SDK 設定，選擇 Existing Environment，指向專案根目錄下的 .venv\Scripts\python.exe。
3. 開啟 IDE 的 Terminal，確認工作目錄為專案根目錄。
4. 使用本文件的 PowerShell 指令執行，不需依賴 IDE 自動啟用虛擬環境。

各 IDE 版本及 Python 支援可能不同；若 IntelliJ IDEA 不提供 Python Interpreter 設定，可使用 PyCharm 或直接透過 PowerShell 執行。

## 6. 執行測試與模型實驗

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe experiment.py --mode raw
.\.venv\Scripts\python.exe experiment.py --mode summary
~~~

目前資安修補基準版本記錄 41 項測試通過；請以自己的實際輸出為準。模型實驗比較 Rule-Based、Isolation Forest 與 Hybrid，輸出 Precision、Recall、F1、FPR 及 TP/FP/TN/FN。資料為合成資料，不代表真實企業偵測效能。

相關文件：[實驗紀錄](EXPERIMENT.md)、[資安審查](SECURITY_REVIEW.md)。

## 7. 啟動網站

最新版預設使用 Log Server 模式，請先依 [LOG_SERVER.md](LOG_SERVER.md) 啟動本機 Log Server，並在相同父 PowerShell 環境中啟動 Streamlit。若只使用離線 CSV 或合成資料，可直接啟動網站後切換模式。

~~~powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~

專案已設定 .streamlit/config.toml，預設為 127.0.0.1:8501、headless 模式、關閉使用行為統計。使用瀏覽器手動開啟 http://127.0.0.1:8501 。

首次啟動若出現 Welcome to Streamlit / Email:，直接按 Enter 跳過即可；不必提供 Email。執行期間請保留 Terminal，停止網站請按 Ctrl+C。

另開 PowerShell 驗證監聽位址：
~~~powershell
Get-NetTCPConnection -LocalPort 8501 -State Listen |
    Select-Object LocalAddress, LocalPort, OwningProcess
~~~
確認只有預期的本機監聽位址 127.0.0.1。若出現 0.0.0.0 或其他非本機位址，停止服務並檢查設定。此版本未提供身份驗證與權限控管，不得開放至公開網路或透過 tunnel 對外提供服務。

## 8. 網站基本操作

1. 左側預設為「Log Server」，透過 Reporter 取得資料；也可選擇離線「原始登入 Log」或「彙整後特徵」。
2. 調整模擬分析視窗數；未上傳 CSV 時自動使用合成資料。
3. 在「監控總覽」查看風險分布、規則與 AI 警示及每日趨勢。
4. 在「事件明細」依帳號及風險分級篩選，必要時匯出 CSV。
5. 在「模型實驗」查看三種方法的比較；需提供正常及異常兩類有效標籤。
6. 可下載範例 CSV，再重新上傳確認匯入功能正常。

### CSV 格式

原始 Log 必填欄位：
~~~csv
timestamp,account,source_ip,device_id,status,label
2026-01-01T00:00:00Z,USER_001,192.0.2.1,DEVICE_1,success,0
2026-01-01T00:10:00Z,USER_001,192.0.2.2,DEVICE_2,failure,1
~~~

彙整特徵格式：
~~~csv
failed_attempts,distinct_ips,new_device,off_hours,label
0,1,0,0,0
5,3,1,1,1
~~~

label 為選填；原始 timestamp 須明確包含時區。彙整格式亦可提供 account、timestamp。上傳僅接受指定欄位、UTF-8 CSV，最大 10 MiB、100,000 筆、每格 256 字元；不接受額外或重複欄位。上述例子為最小格式示意，不是可靠模型評估資料集。請使用網站提供的完整合成範例。

## 9. 已下載專案的日常更新

先停止正在執行的 Streamlit，再於既有專案根目錄執行：

~~~powershell
git status
git fetch origin
git switch feature/python-poc
git pull --ff-only origin feature/python-poc
git log -1 --oneline
.\.venv\Scripts\python.exe -m pip install --upgrade -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
~~~

如果本地尚未建立 feature/python-poc，且 git fetch 已成功，可用 git switch --track origin/feature/python-poc。若 git status 顯示本地修改，請先檢查並保留個人實作；若 --ff-only 失敗，先檢視分支差異，不要直接 reset --hard 或強制覆蓋。測試通過後重新執行第 7 節（Log Server 亦需重新啟動）。

## 10. 常見錯誤排除

| 現象 | 處理方式 |
|---|---|
| python 或 py 找不到 | 確認安裝與 PATH；重新開啟 Terminal |
| git 找不到 | 安裝 Git for Windows，重新開啟 Terminal |
| No module named streamlit | 使用 .venv 的 python.exe 重新安裝 requirements.txt |
| File does not exist: app.py | 確認目前目錄及 Git 分支 |
| Welcome to Streamlit / Email: | 按 Enter 跳過 |
| 網站未自動開啟 | headless 模式正常，手動輸入 localhost 網址 |
| Port 8501 already in use | 確認是否為自己先前啟動的服務，停止該服務；或指定另一個本機 port |
| CSV 格式不符 | 下載該模式的範例，核對欄位、編碼、時間戳及資料限制 |
| pip 安裝失敗 | 檢查 Python 版本、網路、企業代理與核准套件來源 |
| PowerShell 禁止 Activate.ps1 | 使用 .venv\Scripts\python.exe，不更改執行政策 |

替代 port：
~~~powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502
~~~
此時開啟 http://127.0.0.1:8502，並以 8502 驗證監聽位址。

## 11. 資安與驗收

- [ ] Python、Git、虛擬環境及套件安裝完成。
- [ ] pip check 無相依性衝突。
- [ ] pytest 測試通過。
- [ ] Raw / Summary 實驗可重現。
- [ ] 網站僅在本機監聽。
- [ ] 合成 CSV 可下載及重新匯入。
- [ ] 不合法 CSV 被拒絕。
- [ ] 無真實企業日誌、個資、憑證或密碼被提交至公開 Repository。
- [ ] 已依公司政策完成依賴漏洞掃描。

選用的依賴漏洞掃描（須有核准網路連線）：
~~~powershell
.\.venv\Scripts\python.exe -m pip install pip-audit
.\.venv\Scripts\python.exe -m pip_audit --strict
~~~

pip check 只檢查相依性相容，不等於安全掃描。pip-audit 也僅能識別其資料來源已知的漏洞，不能保證零漏洞。完整瀏覽器、Windows 執行環境與滲透測試仍需另行驗證。

## 12. 備審成果留存

建議申請者親自完成安裝、操作、實驗與程式修改，記錄 Git commit、Python/套件版本、測試輸出及去識別化畫面。據實說明 AI 輔助範圍及個人貢獻；不要將他人或 AI 產出的程式直接宣稱為本人獨立成果。

本文件與 [POC 規格書](POC.md)、[實驗紀錄](EXPERIMENT.md)、[資安審查](SECURITY_REVIEW.md)、[Roadmap](ROADMAP.md) 配合使用。指令依目前程式碼與設定撰寫，尚未在使用者 Windows 主機實際驗證。
