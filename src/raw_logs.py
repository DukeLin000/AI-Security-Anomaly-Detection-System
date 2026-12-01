"""Batch feature engineering for authorized authentication logs."""
import numpy as np
import pandas as pd
from src.data import validate

RAW_COLUMNS = ["timestamp", "account", "source_ip", "device_id", "status"]
MAX_ROWS = 100_000

def generate_raw(n_windows=1000, seed=43):
    """Synthetic events only; n_windows is not the raw row count."""
    if not 100 <= n_windows <= 10000:
        raise ValueError("Expected 100–10000 windows")
    rng = np.random.default_rng(seed)
    rows = []
    start = pd.Timestamp("2026-01-01T00:00:00Z")
    for i in range(n_windows):
        account = f"USER_{i % 25:03d}"
        anomalous = i >= 25 and rng.random() < 0.08
        t = start + pd.Timedelta(minutes=15*i)
        count = int(rng.integers(5, 10) if anomalous else rng.integers(1, 4))
        for j in range(count):
            rows.append({
                "timestamp": t + pd.Timedelta(seconds=j*30),
                "account": account,
                "source_ip": f"192.0.2.{(i+j)%250+1}" if anomalous else f"192.0.2.{i%25+1}",
                "device_id": f"NEW_{i}" if anomalous else f"DEVICE_{i%25}",
                "status": "failure" if anomalous or (j > 0 and rng.random() < .1) else "success",
                "label": int(anomalous),
            })
    return pd.DataFrame(rows)

def aggregate_logs(logs):
    """Use fixed 15-minute UTC windows and strictly earlier successes for device history."""
    if logs.empty or len(logs) > MAX_ROWS:
        raise ValueError("Expected 1–100000 raw rows")
    missing = set(RAW_COLUMNS) - set(logs.columns)
    if missing:
        raise ValueError(f"Missing raw columns: {sorted(missing)}")
    columns = RAW_COLUMNS + (["label"] if "label" in logs else [])
    x = logs[columns].copy()
    if x.isna().any().any():
        raise ValueError("Raw log fields cannot be empty")
    stamp = x.timestamp.astype(str).str.strip()
    if not stamp.str.contains(r"(?:Z|[+-]\d{2}:?\d{2})$", regex=True).all():
        raise ValueError("Timestamps must include an explicit UTC offset")
    x["timestamp"] = pd.to_datetime(stamp, utc=True, format="mixed", errors="raise")
    for col in ["account", "source_ip", "device_id", "status"]:
        x[col] = x[col].astype(str).str.strip()
        if (x[col].str.len() == 0).any() or (x[col].str.len() > 256).any():
            raise ValueError(f"Invalid {col}: expected 1–256 characters")
    x["status"] = x.status.str.lower()
    if not x.status.isin(["success", "failure"]).all():
        raise ValueError("Status must be success or failure")
    if "label" in x:
        x["label"] = pd.to_numeric(x.label, errors="raise")
        if not x.label.isin([0, 1]).all():
            raise ValueError("Labels must be binary")
    # A first observed account is a cold start, not a new-device alert.
    # Strict comparison avoids using later or simultaneous successes.
    success = x[x.status == "success"]
    account_first = success.groupby("account").timestamp.min()
    device_first = success.groupby(["account", "device_id"]).timestamp.min()
    x = x.join(account_first.rename("first_account"), on="account")
    x = x.join(device_first.rename("first_device"), on=["account", "device_id"])
    x["new_device"] = ((x.first_account < x.timestamp) &
                       (x.first_device.isna() | (x.first_device >= x.timestamp))).astype(int)
    hour = x.timestamp.dt.tz_convert("Asia/Taipei").dt.hour
    x["off_hours"] = ((hour < 8) | (hour >= 18)).astype(int)
    x["failed"] = (x.status == "failure").astype(int)
    x["window"] = x.timestamp.dt.floor("15min")
    aggregations = dict(failed_attempts=("failed", "sum"),
                        distinct_ips=("source_ip", "nunique"),
                        new_device=("new_device", "max"),
                        off_hours=("off_hours", "max"),
                        event_count=("status", "size"))
    if "label" in x:
        aggregations["label"] = ("label", "max")
    result = (x.groupby(["account", "window"], sort=True).agg(**aggregations)
              .reset_index().rename(columns={"window": "timestamp"})
              .sort_values(["timestamp", "account"]).reset_index(drop=True))
    validate(result)
    return result
