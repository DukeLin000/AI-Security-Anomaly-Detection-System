import pandas as pd
import pytest
from src.raw_logs import aggregate_logs, generate_raw
from src.detection import train, detect, evaluate
from src.export import safe_csv

def fixture():
    return pd.DataFrame([
        ["2026-01-01T00:00:00Z", "A", "192.0.2.1", "D1", "success", 0],
        ["2026-01-01T00:10:00Z", "A", "192.0.2.2", "D2", "failure", 1],
        ["2026-01-01T00:15:00Z", "A", "192.0.2.2", "D2", "success", 0],
        ["2026-01-01T00:16:00Z", "A", "192.0.2.2", "D2", "success", 0],
    ], columns=["timestamp", "account", "source_ip", "device_id", "status", "label"])

def test_window_and_prior_history():
    out = aggregate_logs(fixture().iloc[::-1])
    assert out.failed_attempts.tolist() == [1, 0]
    assert out.distinct_ips.tolist() == [2, 1]
    assert out.event_count.tolist() == [2, 2]
    assert out.new_device.tolist() == [1, 1]
    assert out.off_hours.tolist() == [0, 0]
    assert out.label.tolist() == [1, 0]

def test_no_future_history():
    x = fixture().iloc[1:].copy()
    assert aggregate_logs(x).new_device.tolist() == [0, 0]

@pytest.mark.parametrize("col,value", [("timestamp", "2026-01-01 00:00:00"),
                                       ("status", "unknown"), ("label", 2)])
def test_invalid_raw(col, value):
    x = fixture()
    x.loc[0, col] = value
    with pytest.raises(ValueError):
        aggregate_logs(x)

def test_raw_pipeline():
    ref = aggregate_logs(generate_raw(500, 42))
    test = aggregate_logs(generate_raw(500, 43))
    result = detect(train(ref[ref.label == 0]), test)
    assert len(result) == 500
    assert result.risk_score.between(0, 100).all()
    assert len(evaluate(result)) == 3

def test_csv_formula():
    assert "'=1+1" in safe_csv(pd.DataFrame({"account": ["=1+1"]})).decode("utf-8-sig")
