"""Bounded CSV ingestion for the two supported schemas."""
import csv
import io
import pandas as pd
from src.data import FEATURES, validate
from src.raw_logs import RAW_COLUMNS, MAX_ROWS

MAX_BYTES = 10 * 1024 * 1024
MAX_CELL = 256

def load_csv(payload: bytes, raw: bool) -> pd.DataFrame:
    if not payload or len(payload) > MAX_BYTES:
        raise ValueError("CSV must be between 1 byte and 10 MB")
    required = RAW_COLUMNS if raw else FEATURES
    optional = {"label"} if raw else {"account", "timestamp", "label"}
    allowed = set(required) | optional
    try:
        reader = csv.reader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
        header = next(reader, [])
        if (len(header) > len(allowed) or len(set(header)) != len(header)
                or not set(required) <= set(header) or not set(header) <= allowed):
            raise ValueError("CSV columns must match the selected schema, without duplicates")
        rows = []
        for row in reader:
            if len(rows) >= MAX_ROWS:
                raise ValueError("CSV exceeds 100000 rows")
            if len(row) != len(header) or any(
                    len(cell) > MAX_CELL or any(ord(ch) < 32 or ord(ch) == 127 for ch in cell)
                    for cell in row):
                raise ValueError("Invalid CSV row width, cell length or control character")
            rows.append(row)
    except (UnicodeError, csv.Error) as exc:
        raise ValueError("Invalid UTF-8 CSV syntax") from exc
    if not rows:
        raise ValueError("CSV must contain at least one data row")
    frame = pd.DataFrame(rows, columns=header)
    if "label" in frame:
        if not frame.label.isin(["0", "1"]).all():
            raise ValueError("Labels must be 0 or 1")
        frame["label"] = frame.label.astype(int)
    if not raw:
        numeric = validate(frame)
        frame[FEATURES] = numeric
    return frame
