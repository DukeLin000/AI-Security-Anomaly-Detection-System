# AI 資安異常登入偵測系統｜POC 技術規格書
版本：v0.3.0

主流程已新增本機 Log Server → Reporter → 特徵工程 → AI 偵測；CSV 與合成資料仍為離線模式。API、權限及部署邊界見 [LOG_SERVER.md](LOG_SERVER.md)。

## 1. 背景與目標
企業登入日誌量大，人工逐筆判斷不易。本 POC 以 Python 實作規則及無監督異常偵測，提供可重現的比較實驗，作為 AI 與資安研究及程式能力展示。不進行自動封鎖或真實攻擊。

## 2. 範圍與需求
- FR01：產生合成登入事件或上傳 CSV，限制 10 MB、100,000 筆。
- FR02：驗證欄位、時間及狀態；每帳號每 15 分鐘固定時間窗聚合。
- FR03：以規則、Isolation Forest 分別偵測，再進行 OR 融合。
- FR04：顯示風險分級、風險排序、每日趨勢、帳號及等級篩選。
- FR05：匯出篩選結果及含標籤資料的實驗指標。
- NFR01：本機執行、可重現資料與模型、避免公開真實日誌。
- NFR02：錯誤輸入顯示訊息，不以缺失資料默默填補。
- 不含持久化資料庫、即時串流、Dashboard 身份驗證、企業 SIEM 整合或自動處置；Log Server API 使用本機 Bearer token。

## 3. 架構
```mermaid
flowchart TD
    L[Log Server] --> R[Reporter]
    R --> B[資料驗證]
    A[合成或 CSV 登入 Log] --> B
    B --> C[15 分鐘特徵聚合]
    S[既有特徵 CSV] --> D[特徵驗證]
    C --> D
    D --> E[規則引擎]
    D --> F[Isolation Forest]
    E --> G[混合警示與排序]
    F --> G
    G --> H[Streamlit Dashboard]
    G --> I[模型評估與 CSV]
```
同步單體批次處理，模型參考資料與測試資料使用不同亂數種子。模組責任：data.py 管理特徵格式；raw_logs.py 管理事件聚合；detection.py 管理偵測與實驗；export.py 管理匯出；app.py 管理 UI。

## 4. 資料合約
上傳須為 UTF-8 CSV，僅允許以下必要及選填欄位，不接受重複/額外欄、控制字元或單格超過 256 字元。計數特徵上限 100000。詳見 [資安審查](SECURITY_REVIEW.md)。
原始 CSV：
| 欄位 | 說明 |
|---|---|
| timestamp | ISO 8601，必須有時區偏移 |
| account | 帳號識別字串 |
| source_ip | 來源識別字串；此版不驗證 IP 位址語法 |
| device_id | 裝置識別字串 |
| status | success / failure |
| label | 選填 0/1；僅用於評估 |
每個固定 UTC 時窗及帳號產生 failed_attempts（失敗次數）、distinct_ips（不同來源數）、new_device（曾成功登入帳號首次遇到未見成功裝置）、off_hours（台灣時間 08:00–18:00 以外）、event_count。標籤為窗口內最大標籤。冷啟動帳號不判定陌生裝置；僅使用嚴格早於當前事件的成功紀錄，不使用未來事件。重複事件不自動去除，歷史範圍僅為該批次。

既有彙整 CSV 可直接使用四個 FEATURES 欄位，另可提供 account、timestamp、label。兩種模式使用各自合成參考資料。

## 5. 模型與風險
規則：失敗 >=5、來源 >=3、陌生裝置且非工作時段。Isolation Forest：100 棵樹、contamination=0.05、seed=42，僅用合成正常視窗訓練。模型分數為負 decision_function，不是機率。Hybrid = Rule OR AI。Normal = 無警示，Review = 單方警示，High = 雙方警示。排序分數 = 25 × (命中規則數 + AI 警示)，範圍 0–100；固定權重非校準風險。

## 6. 研究方法
執行 python experiment.py --mode raw 或 --mode summary，比較 Precision、Recall、F1、FPR、TP/FP/TN/FN。訓練 seed=42、測試 seed=43；評估標籤不納入特徵。兩類資料生成器皆為合成資料，分布與規則相關，不能推論真實場域效果。尚未進行獨立真實資料驗證或門檻最佳化。不要引用未驗證數字；開發環境實測結果見 docs/EXPERIMENT.md；申請者應獨立重現。

## 7. 驗收與風險
測試正常、無效輸入、規則邊界、時間窗邊界、未來資料洩漏、模型流程及 CSV 公式前綴。使用 python -m pytest -q。UI 需實際啟動確認。批次模式無法維護跨批次裝置歷史；固定時間窗可能漏掉跨界事件。合成模型可能對真實資料產生分布偏移。匯出僅做基本公式前綴防護，仍應以安全工具檢視。不得將公開 Repo 當企業正式環境。

## 8. 備審與個人貢獻
申請者應自行執行、閱讀、修改、測試並記錄成果；據實說明 AI 輔助範圍。建議展示 CSV 匯入、規則與模型差異、誤判案例、實驗指標及後續研究假設。此文件不代表校方已接受程式能力證明。
