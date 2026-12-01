import pandas as pd
import pytest
from src.data import generate_data, validate
from src.detection import train, detect, evaluate, rules

def test_invalid_input():
    with pytest.raises(ValueError):
        validate(pd.DataFrame({"unknown": [1]}))
    x = generate_data(100)
    x.loc[0, "failed_attempts"] = -1
    with pytest.raises(ValueError):
        validate(x)

def test_rule_boundary():
    x = pd.DataFrame({"failed_attempts": [4, 5], "distinct_ips": [1, 1],
                      "new_device": [0, 0], "off_hours": [0, 0]})
    assert rules(validate(x)).any(axis=1).tolist() == [False, True]

def test_end_to_end():
    ref = generate_data(500, 42)
    test = generate_data(500, 43)
    result = detect(train(ref[ref.label == 0]), test)
    assert len(result) == len(test)
    assert (result.hybrid_alert >= result.rule_alert).all()
    assert (result.hybrid_alert >= result.ai_alert).all()
    metrics = evaluate(result)
    assert len(metrics) == 3
    assert metrics.f1.between(0, 1).all()

def test_no_labels():
    x = generate_data(100)
    x["label"] = 0
    with pytest.raises(ValueError):
        evaluate(x)
