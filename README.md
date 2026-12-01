# AI Security Anomaly Detection System

AI 資安異常登入偵測系統 — Python research-oriented POC v0.3.0.

- [Log Server 與 Reporter 串接指南](docs/LOG_SERVER.md)
- [環境安裝與操作指南（Windows）](docs/INSTALLATION.md)
- [資安審查與維運](docs/SECURITY_REVIEW.md)
- [POC 技術規格書](docs/POC.md)
- [實驗紀錄與驗收](docs/EXPERIMENT.md)
- [開發 Roadmap](docs/ROADMAP.md)

## Run locally (Python 3.11 or 3.12)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
.\.venv\Scripts\python.exe experiment.py
.\.venv\Scripts\python.exe -m pytest -q
```

On Linux/macOS replace the interpreter with .venv/bin/python.

## Log Server mode (default)
Start the authenticated local Log Server and Streamlit from the same parent PowerShell as described in [LOG_SERVER.md](docs/LOG_SERVER.md). Offline CSV remains available. Reporter reads a bounded JSON snapshot; no external server is integrated yet.

## Architecture

Local Log Server → Reporter → raw login events; offline CSV/synthetic data also supported → 15-minute feature engineering; alternatively account-window summaries or CSV → validation → rules and Isolation Forest → severity and evaluation → Streamlit dashboard / CSV export.

CSV required columns: failed_attempts (integer count), distinct_ips (integer >=1), new_device (0/1), off_hours (0/1). Optional account, timestamp and label (0/1 for evaluation). Each row represents an already aggregated account window; raw log mode also accepts timestamp, account, source_ip, device_id, status, and optional label. See the POC specification for details.

Rules flag >=5 failures, >=3 IPs, or new device combined with off-hours. The model is trained on synthetic normal windows (seed 42); independent synthetic test windows use seed 43. The hybrid is OR fusion. High severity means both methods flag an event. The anomaly score is a signed model margin, not a probability.

## Evaluation

Run experiment.py --mode raw or experiment.py --mode summary to calculate actual precision, recall, F1, false positive rate and confusion counts. No performance claims are made in advance. Synthetic labels and feature distributions are artificial and may favor the selected rules. The model's assumed 5% contamination is a design choice; it is not an observed attack prevalence. External CSV results are illustrative because the reference model is synthetic. No production monitoring or automated account blocking.

## Admissions portfolio

This is an AI-assisted starter POC. The applicant should independently run it, modify the rules/features, explain the algorithm, report measured results and disclose AI assistance and personal contributions. Do not upload real corporate logs, personal information or credentials to this public repository.

## Limitations

No persistent database, Dashboard authentication, cloud deployment, cross-batch history or production validation. Log Server API has a local bearer token only. Local-only UI, 100,000 row limit. Anomaly alerts do not establish malicious activity.

## Security boundary
Use only on localhost; do not expose this local-only POC. CSV uploads must match the documented schema exactly (UTF-8, max 10 MiB, 100000 rows, 256 characters per cell, no duplicate or additional columns). See the security review for dependency audit and Windows verification steps.
