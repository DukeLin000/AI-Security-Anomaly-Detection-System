import csv
import unicodedata

def neutralize_cell(value):
    """Neutralize formula-like text before display or spreadsheet export."""
    if not isinstance(value, str):
        return value
    normalized = unicodedata.normalize("NFKC", value)
    if (normalized.lstrip().startswith(("=", "+", "-", "@"))
            or normalized.startswith(("\t", "\r", "\n"))):
        return "'" + value
    return value

def safe_frame(frame):
    result = frame.copy()
    for col in result.select_dtypes(include=["object", "string"]):
        result[col] = result[col].map(neutralize_cell)
    result.columns = [neutralize_cell(str(col)) for col in result.columns]
    return result

def safe_csv(frame):
    return safe_frame(frame).to_csv(index=False, quoting=csv.QUOTE_ALL).encode("utf-8-sig")
