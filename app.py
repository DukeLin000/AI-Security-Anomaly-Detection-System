import pandas as pd
import streamlit as st
from src.data import generate_data, FEATURES
from src.raw_logs import generate_raw, aggregate_logs, RAW_COLUMNS
from src.detection import train, detect, evaluate
from src.export import safe_csv, safe_frame
from src.csv_input import load_csv
from src.reporter import fetch_snapshot, analyze_snapshot

st.set_page_config(page_title="AI Security Monitor", layout="wide")
st.title("AI Security Monitor | 登入異常偵測")
st.caption("POC v0.3.0｜合成資料模型，所有警示須人工複核")
with st.sidebar:
    st.header("資料來源")
    mode = st.radio("資料來源模式", ["Log Server", "原始登入 Log", "彙整後特徵"])
    connected = mode == "Log Server"
    raw = mode != "彙整後特徵"
    if connected:
        st.caption("Reporter → 127.0.0.1:8765（本機）")
        refresh = st.button("重新取得 Log Server 資料")
    else:
        n = st.slider("模擬分析視窗數", 100, 10000, 1000, 100)
        upload = st.file_uploader("選擇 CSV（選用）", type=["csv"])
        st.write("必要欄位：", ", ".join(RAW_COLUMNS if raw else FEATURES))
        template = generate_raw(100, 43) if raw else generate_data(100, 43)
        st.download_button("下載範例 CSV", safe_csv(template), "sample_logs.csv", "text/csv")
    st.caption("請勿上傳真實公司資料至公開服務。")

@st.cache_resource
def reference_model(raw_mode):
    reference = (aggregate_logs(generate_raw(3000, seed=42))
                 if raw_mode else generate_data(3000, seed=42))
    return train(reference[reference.label == 0])

try:
    if connected:
        if refresh or "log_snapshot" not in st.session_state:
            st.session_state.pop("log_snapshot", None)
            st.session_state["log_snapshot"] = fetch_snapshot()
        source = st.session_state["log_snapshot"]
    elif upload is not None:
        if upload.size > 10 * 1024 * 1024:
            raise ValueError("CSV limit: 10 MB")
        source = load_csv(upload.getvalue(), raw)
    else:
        source = generate_raw(n, seed=43) if raw else generate_data(n, seed=43)
    results = (analyze_snapshot(source, reference_model(True)) if raw
               else detect(reference_model(False), source))
    if connected:
        st.info("Log Server snapshot 已取得；按重新取得更新，不是即時串流。")
except (ValueError, TypeError, OverflowError, pd.errors.ParserError):
    if connected:
        st.session_state.pop("log_snapshot", None)
        st.error("Log Server 取得或分析失敗，請確認服務已啟動及 LOG_SERVER_TOKEN 設定一致，再按重新取得。")
    else:
        st.error("資料格式不符或超過限制。請下載範例並檢查欄位、時間戳及數值。")
    st.stop()

a, b, c, d, e = st.columns(5)
a.metric("輸入資料筆數", len(source))
b.metric("分析視窗", len(results))
c.metric("規則警示", int(results.rule_alert.sum()))
d.metric("AI 警示", int(results.ai_alert.sum()))
e.metric("高風險", int((results.severity == "High").sum()))
overview, details, research = st.tabs(["監控總覽", "事件明細", "模型實驗"])
with overview:
    st.subheader("風險分布")
    st.bar_chart(results.severity.value_counts().reindex(["Normal", "Review", "High"], fill_value=0))
    if "timestamp" in results:
        times = pd.to_datetime(results.timestamp, errors="coerce", utc=True, format="mixed")
        timeline = results.assign(day=times.dt.floor("D")).dropna(subset=["day"])
        if not timeline.empty:
            st.subheader("每日偵測趨勢（UTC）")
            st.line_chart(timeline.groupby("day")[["rule_alert", "ai_alert", "hybrid_alert"]].sum())
    st.caption("風險分數是固定權重的排序分數，並非攻擊機率。")
with details:
    selected = st.multiselect("風險等級", ["Normal", "Review", "High"], default=["Review", "High"])
    view = results[results.severity.isin(selected)]
    if "account" in view:
        query = st.text_input("搜尋帳號（選用）")
        if query:
            view = view[view.account.astype(str).str.contains(query, case=False, regex=False)]
    view = view.sort_values(["risk_score", "anomaly_score"], ascending=False)
    st.dataframe(safe_frame(view), use_container_width=True)
    st.download_button("匯出篩選結果", safe_csv(view), "security_events.csv", "text/csv")
with research:
    st.subheader("偵測方法比較")
    if "label" not in results:
        st.info("需提供 0/1 真實標籤才可計算模型指標。")
    else:
        try:
            metrics = evaluate(results)
            st.dataframe(metrics, use_container_width=True)
            st.bar_chart(metrics.set_index("method")[["precision", "recall", "f1"]])
            st.download_button("匯出實驗指標", safe_csv(metrics), "metrics.csv", "text/csv")
        except ValueError:
            st.warning("評估需包含正常與異常兩種有效標籤。")
    st.caption("合成資料不代表真實攻擊分布；不可據此宣稱正式環境準確率。")
