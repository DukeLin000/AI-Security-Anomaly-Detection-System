import pandas as pd
import streamlit as st
from src.data import generate_data, FEATURES
from src.detection import train, detect, evaluate

st.set_page_config(page_title="AI Security Monitor", layout="wide")
st.title("AI Security Monitor | 登入異常偵測")
st.caption("POC — synthetic reference data; alerts require human review.")
with st.sidebar:
    n = st.slider("Synthetic test rows", 100, 10000, 1000, 100)
    upload = st.file_uploader("Optional CSV (aggregated login windows)", type=["csv"])
    st.write("Required columns:", ", ".join(FEATURES))

@st.cache_resource
def reference_model():
    reference = generate_data(3000, seed=42)
    return train(reference[reference.label == 0])

try:
    if upload is not None:
        if upload.size > 10 * 1024 * 1024:
            raise ValueError("CSV limit: 10 MB")
        events = pd.read_csv(upload, nrows=100001)
    else:
        events = generate_data(n, seed=43)
    results = detect(reference_model(), events)
except (ValueError, TypeError, pd.errors.ParserError) as exc:
    st.error(str(exc))
    st.stop()

a, b, c, d = st.columns(4)
a.metric("Events", len(results))
b.metric("Rule alerts", int(results.rule_alert.sum()))
c.metric("AI alerts", int(results.ai_alert.sum()))
d.metric("High severity", int((results.severity == "High").sum()))
st.bar_chart(results.severity.value_counts())
st.subheader("Detected events")
only = st.checkbox("Alerts only", value=True)
view = results[results.hybrid_alert == 1] if only else results
st.dataframe(view.sort_values("anomaly_score", ascending=False), use_container_width=True)
# Neutralize spreadsheet formula prefixes in exported strings.
export = view.copy()
for col in export.select_dtypes(include=["object", "string"]):
    export[col] = export[col].map(lambda v: "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v)
export.columns = ["'" + str(c) if str(c).lstrip().startswith(("=", "+", "-", "@")) else str(c) for c in export.columns]
st.download_button("Export CSV", export.to_csv(index=False).encode("utf-8-sig"),
                   "security_events.csv", "text/csv")
if "label" in results:
    st.subheader("Method comparison (ground truth required)")
    try:
        metrics = evaluate(results)
        st.dataframe(metrics, use_container_width=True)
        st.bar_chart(metrics.set_index("method")[["precision", "recall", "f1"]])
    except ValueError as exc:
        st.warning(str(exc))
