import numpy as np
import pandas as pd

FEATURES = ["failed_attempts", "distinct_ips", "new_device", "off_hours"]

def generate_data(n=1000, seed=42):
    """Generate synthetic, independent account-window summaries."""
    if not 100 <= n <= 100000:
        raise ValueError("n must be between 100 and 100000")
    rng = np.random.default_rng(seed)
    y = rng.random(n) < 0.08
    df = pd.DataFrame({
        "account": [f"USER_{i % 100:03d}" for i in range(n)],
        "timestamp": pd.date_range("2026-01-01", periods=n, freq="15min", tz="UTC"),
        "failed_attempts": rng.poisson(np.where(y, 5, 0.5)),
        "distinct_ips": 1 + rng.poisson(np.where(y, 2, 0.15)),
        "new_device": rng.binomial(1, np.where(y, 0.65, 0.08)),
        "off_hours": rng.binomial(1, np.where(y, 0.65, 0.15)),
        "label": y.astype(int),
    })
    return df

def validate(df):
    if df.empty or len(df) > 100000:
        raise ValueError("Expected 1–100000 rows")
    missing = set(FEATURES) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    x = df[FEATURES].apply(pd.to_numeric, errors="raise")
    if not np.isfinite(x.to_numpy()).all() or (x < 0).any().any():
        raise ValueError("Features must be finite and non-negative")
    if (x[["failed_attempts", "distinct_ips"]] > 100000).any().any():
        raise ValueError("Counts cannot exceed 100000")
    if (x % 1 != 0).any().any() or (x.distinct_ips < 1).any():
        raise ValueError("Expected integer counts and at least one IP")
    if not x[["new_device", "off_hours"]].isin([0, 1]).all().all():
        raise ValueError("Binary features must be 0 or 1")
    return x
