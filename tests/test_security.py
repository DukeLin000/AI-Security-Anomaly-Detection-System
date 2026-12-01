import csv
import io
import pandas as pd
import pytest
from src.csv_input import load_csv
from src.export import safe_csv, safe_frame
from src.data import validate

HEADER = "failed_attempts,distinct_ips,new_device,off_hours"
@pytest.mark.parametrize("payload", [
    b"",
    b"\xff",
    (HEADER + ",account,account\n0,1,0,0,A,B").encode(),
    (HEADER + ",unexpected\n0,1,0,0,extra").encode(),
    (HEADER + "\n0,1,0,0,extra").encode(),
    (HEADER + "\n0,1,0").encode(),
    (HEADER + '\n0,1,0,"0').encode(),
    (HEADER + ",account\n0,1,0,0," + "a"*257).encode(),
    (HEADER + ",account\n0,1,0,0,A\x00").encode(),
    (HEADER + ",label\n0,1,0,0,2").encode(),
    (HEADER + "\n100001,1,0,0").encode(),
    (HEADER + "\n" + "0,1,0,0\n"*100001).encode(),
])
def test_reject_bad_csv(payload):
    with pytest.raises(ValueError):
        load_csv(payload, raw=False)

def test_summary_preserves_identifiers():
    frame = load_csv((HEADER + ",account,label\n0,1,0,0,0001,0").encode(), False)
    assert frame.account.iloc[0] == "0001"
    assert frame.failed_attempts.iloc[0] == 0
    assert frame.label.iloc[0] == 0

def test_raw_preserves_identifiers():
    payload = b"timestamp,account,source_ip,device_id,status\n2026-01-01T00:00:00Z,0001,192.0.2.1,0002,success"
    frame = load_csv(payload, True)
    assert frame.account.iloc[0] == "0001"
    assert frame.device_id.iloc[0] == "0002"

@pytest.mark.parametrize("value", ["=1+1", "+1", "-1", "@x", "＝1+1", "＋1", "－1", "＠x", "  =1", "\ttext", "\ntext", "\rtext"])
def test_formula_neutralization(value):
    frame = pd.DataFrame({"account": [value]})
    assert safe_frame(frame).account.iloc[0] == "'" + value
    rows = list(csv.reader(io.StringIO(safe_csv(frame).decode("utf-8-sig"))))
    assert rows[1][0] == "'" + value

def test_normal_values_unchanged():
    frame = pd.DataFrame({"account": ["USER_001"], "score": [-0.5]})
    assert safe_frame(frame).equals(frame)

def test_numeric_upper_bound():
    with pytest.raises(ValueError):
        validate(pd.DataFrame([[100001, 1, 0, 0]], columns=HEADER.split(",")))


def test_file_byte_limit():
    with pytest.raises(ValueError, match="10 MB"):
        load_csv(b"x" * (10 * 1024 * 1024 + 1), False)

def test_row_limit_boundary():
    payload = (HEADER + "\n" + "0,1,0,0\n" * 100000).encode()
    assert len(load_csv(payload, False)) == 100000
    with pytest.raises(ValueError, match="100000 rows"):
        load_csv(payload + b"0,1,0,0\n", False)
