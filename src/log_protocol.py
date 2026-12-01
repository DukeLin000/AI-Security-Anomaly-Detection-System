"""Local Log Server API contract; no external URLs or credentials in source."""
import json
import os
import re
import pandas as pd
from src.raw_logs import RAW_COLUMNS, MAX_ROWS, aggregate_logs

HOST = "127.0.0.1"
PORT = 8765
PATH = "/v1/login-logs"
MAX_BYTES = 10 * 1024 * 1024
TIMEOUT = 5

def get_token():
    token = os.environ.get("LOG_SERVER_TOKEN", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", token):
        raise ValueError("Set LOG_SERVER_TOKEN to a random 32–128 character ASCII token.")
    return token

def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate JSON key")
        obj[key] = value
    return obj

def decode_snapshot(payload):
    if not payload or len(payload) > MAX_BYTES:
        raise ValueError("Invalid snapshot size")
    try:
        rows = json.loads(payload.decode("utf-8"), object_pairs_hook=unique_object)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ValueError("Invalid JSON snapshot") from exc
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
        raise ValueError("Expected 1–100000 events")
    required = set(RAW_COLUMNS)
    if not isinstance(rows[0], dict):
        raise ValueError("Expected event objects")
    has_label = "label" in rows[0]
    expected = required | ({"label"} if has_label else set())
    for row in rows:
        if not isinstance(row, dict) or set(row) != expected:
            raise ValueError("Invalid event schema")
        for field in RAW_COLUMNS:
            value = row[field]
            if (not isinstance(value, str) or not value.strip() or len(value) > 256
                    or any(ord(ch) < 32 or ord(ch) == 127 for ch in value)):
                raise ValueError("Invalid event text")
        if row["status"] not in {"success", "failure"}:
            raise ValueError("Invalid status")
        if has_label and (type(row["label"]) is not int or row["label"] not in (0, 1)):
            raise ValueError("Invalid label")
    return pd.DataFrame(rows, columns=RAW_COLUMNS + (["label"] if has_label else []))

def encode_snapshot(frame):
    payload = frame.to_json(orient="records", date_format="iso", force_ascii=False).encode("utf-8")
    decode_snapshot(payload)
    return payload

def validate_snapshot(payload):
    frame = decode_snapshot(payload)
    aggregate_logs(frame)  # also validates timestamps, time windows and feature ranges
    return frame
