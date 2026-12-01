def safe_csv(frame):
    """Neutralize spreadsheet formula-like strings for local CSV export."""
    def escape(value):
        if isinstance(value, str) and (value.lstrip().startswith(("=", "+", "-", "@"))
                                      or value.startswith(("\t", "\r", "\n"))):
            return "'" + value
        return value
    result = frame.copy()
    for col in result.select_dtypes(include=["object", "string"]):
        result[col] = result[col].map(escape)
    result.columns = [escape(str(col)) for col in result.columns]
    return result.to_csv(index=False).encode("utf-8-sig")
