# Security review / 資安審查
基準 commit: ada8000cf08300c374ad1c5dff62b6da3354c6e5。目標：單使用者、Windows 本機 POC、合成或經授權去識別化資料。非公開服務、非企業正式資安平台。

## Findings / 修正
| ID | Severity (contextual) | Evidence | Remediation |
|---|---|---|---|
| SEC-01 | Medium | requirements 允許 Streamlit <1.54.0；Windows SSRF / NTLM credential exposure CVE-2026-33682 | 最低 1.54.0；本機須重新安裝並驗證實際版本 |
| SEC-02 | Medium | CSV parser 接受任意額外欄位、推斷 ID 型別、無欄數/單格/控制字元限制 | UTF-8 strict schema、禁止重複/額外欄位、10 MiB/100000 rows/256 chars、保留 ID 字串 |
| SEC-03 | Medium | CSV formula escaping 未涵蓋全形字元，內建表格匯出可繞過自訂匯出 | NFKC 判斷、前置單引號、QUOTE_ALL、自訂與表格顯示共用 neutralization |
| SEC-04 | Low | 計數特徵無合理上限、錯誤訊息可能顯示原始內容 | 計數上限 100000、通用 UI 錯誤提示、隱藏未捕捉例外細節 |
| SEC-05 | Low | 公開 repo 未排除 CSV、日誌及本機資料 | gitignore 防止一般誤提交；不可視為 DLP |
| SEC-06 | Low | CORS/XSRF 依賴預設 | 明確啟用，保留 loopback |

## 保留控制與架構
未發現自有程式中的 SQL、shell、任意程式執行、外部 URL 下載、上傳檔名寫檔或不安全 HTML 渲染。無需增加 DB、登入機制或服務；但無 Authentication/Authorization，因此禁止將此版本部署到不可信網路。固定合成模型不以使用者上傳資料重新訓練。無硬編碼密碼並不等於已掃描歷史或工作站。

## 驗證與維運
在專案目錄執行：
```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade -r requirements.txt
.\.venv\Scripts\python.exe -m pip show streamlit
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip install pip-audit
.\.venv\Scripts\python.exe -m pip_audit --strict
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```
另開 PowerShell: Get-NetTCPConnection -LocalPort 8501 -State Listen；確認 LocalAddress 為 127.0.0.1。不要公開 port 或使用隧道。以非管理員執行，僅使用合成/授權去識別化資料。依賴掃描需連線且須依公司政策；實際環境依賴版本、Windows 網路、UI、滲透測試仍待驗證。CSV 公式防護不是所有 spreadsheet 工作流程的保證，勿啟用外部連結或將不可信 CSV 存回 Excel 再開啟。

## References
- https://github.com/streamlit/streamlit/security/advisories/GHSA-7p48-42j8-8846
- https://docs.streamlit.io/develop/api-reference/configuration/config.toml
- https://wstg.owasp.org/latest/11-Injection/20-CSV_Injection/
- https://github.com/pypa/pip-audit

## Local verification evidence
Python 3.13.5 development container: 41 pytest cases passed (11 existing + 30 security cases), 1.98 s. Core files and existing test files were reconstructed from reviewed source and their Git blob hashes matched the remote. The corrected security test file expected blob SHA is 43ba22303cb49ccf9e6adf3b8068428b89bc46c5. Test scope: input schema, UTF-8, malformed rows, max file bytes, 100000/100001 row boundaries, numeric bounds, identifiers, formula neutralization, existing raw-log and model regression. No Streamlit installation or network access in test container; dependency vulnerability scan, browser/Excel integration, Windows runtime, network exposure and penetration testing remain unverified. No claim of complete security or zero vulnerabilities.

## v0.3.0 scope change
新增固定 loopback Log Server 和 Reporter；原 v0.2.0 的測試證據不能推論新 API 安全性。新增 token、Host 檢查、嚴格 JSON、大小限制及 socket timeout。詳細威脅邊界、啟動及驗收見 [LOG_SERVER.md](LOG_SERVER.md)。Dashboard 仍未具備身份驗證；禁止對外部署，新增整合測試待執行驗證。
