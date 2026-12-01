import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix
from src.data import validate

def rules(x):
    flags = pd.DataFrame({
        "Repeated failures": x.failed_attempts >= 5,
        "Multiple IPs": x.distinct_ips >= 3,
        "New device off-hours": (x.new_device == 1) & (x.off_hours == 1),
    }, index=x.index)
    return flags

def train(reference):
    return IsolationForest(n_estimators=100, contamination=0.05,
                           random_state=42, n_jobs=1).fit(validate(reference))

def detect(model, events):
    x = validate(events)
    flags = rules(x)
    result = events.copy()
    result["rule_alert"] = flags.any(axis=1).astype(int)
    result["ai_alert"] = (model.predict(x) == -1).astype(int)
    result["anomaly_score"] = -model.decision_function(x)
    result["hybrid_alert"] = (result.rule_alert | result.ai_alert).astype(int)
    result["risk_score"] = 25 * (flags.sum(axis=1) + result.ai_alert)
    result["severity"] = (result.rule_alert + result.ai_alert).map(
        {0: "Normal", 1: "Review", 2: "High"})
    result["rule_reasons"] = flags.apply(
        lambda row: ", ".join(row.index[row]) or "None", axis=1)
    return result

def evaluate(result):
    y = pd.to_numeric(result["label"], errors="raise")
    if not y.isin([0, 1]).all() or y.nunique() != 2:
        raise ValueError("Evaluation requires both binary ground-truth classes")
    rows = []
    for name in ["rule", "ai", "hybrid"]:
        p = result[name + "_alert"]
        tn, fp, fn, tp = confusion_matrix(y, p, labels=[0, 1]).ravel()
        rows.append({"method": name, "precision": precision_score(y, p, zero_division=0),
                     "recall": recall_score(y, p, zero_division=0),
                     "f1": f1_score(y, p, zero_division=0),
                     "false_positive_rate": fp / (fp + tn),
                     "tp": int(tp), "fp": int(fp), "tn": int(tn), "fn": int(fn)})
    return pd.DataFrame(rows)
