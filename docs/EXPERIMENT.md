# 實驗紀錄與驗證
## 重現步驟
1. 安裝 requirements.txt。
2. 執行 python -m pytest -q。
3. 執行 python experiment.py --mode raw。
4. 執行 python experiment.py --mode summary。
5. 啟動 Dashboard、下載範例 CSV、重新匯入並核對事件筆數。
記錄 Python、pandas、scikit-learn 版本、commit、輸出及測試日期。

## 實測結果（待實際執行填寫）
| 模式 / 方法 | Precision | Recall | F1 | FPR | TP | FP | TN | FN |
|---|---|---|---|---|---|---|---|---|
| raw / rule | — | — | — | — | — | — | — | — |
| raw / ai | — | — | — | — | — | — | — | — |
| raw / hybrid | — | — | — | — | — | — | — | — |
| summary / rule | — | — | — | — | — | — | — | — |
| summary / ai | — | — | — | — | — | — | — | — |
| summary / hybrid | — | — | — | — | — | — | — | — |

## 研究問題
混合 OR 融合是否提高 Recall？是否同時增加 FPR？若規則優於模型，應檢查資料生成偏差與模型門檻，不應捏造改進。未來可使用獨立校準集比較門檻，最終測試集保留不調參。

## 手動驗收
- [ ] Raw Log 模式啟動、下載並重匯範例。
- [ ] 舊版 summary CSV 可讀取。
- [ ] 不合法時間戳或欄位顯示錯誤。
- [ ] 帳號搜尋與風險篩選有效。
- [ ] CSV 匯出與實驗指標一致。
- [ ] 無標籤資料不顯示準確率。
