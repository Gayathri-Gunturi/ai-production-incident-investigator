import pandas as pd
from app.services.anomaly_detector import AnomalyDetector


def _make_df(rows):
    """rows: list of (response_time_ms, status_code, is_error, message)"""
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=len(rows), freq="s"),
            "service": ["API Gateway"] * len(rows),
            "level": ["INFO"] * len(rows),
            "message": [r[3] for r in rows],
            "response_time_ms": [r[0] for r in rows],
            "status_code": [r[1] for r in rows],
            "endpoint": ["/x"] * len(rows),
            "is_error": [r[2] for r in rows],
            "is_slow_request": [r[0] > 1000 for r in rows],
            "is_server_error": [r[1] >= 500 for r in rows],
        }
    )


def test_high_response_time_is_flagged_anomalous():
    rows = [(100, 200, False, "ok")] * 20 + [(4800, 200, False, "slow request")]
    df = _make_df(rows)

    result = AnomalyDetector().detect(df)
    slow_row = result.iloc[-1]

    assert bool(slow_row["is_anomaly"]) is True
    assert "higher than" in slow_row["anomaly_reason"]


def test_server_error_is_flagged_anomalous_with_reason():
    rows = [(100, 200, False, "ok")] * 20 + [(150, 500, True, "db timeout")]
    df = _make_df(rows)

    result = AnomalyDetector().detect(df)
    error_row = result.iloc[-1]

    assert bool(error_row["is_anomaly"]) is True
    assert "500" in error_row["anomaly_reason"]


def test_normal_traffic_is_not_flagged():
    rows = [(110, 200, False, "ok"), (95, 200, False, "ok"), (130, 200, False, "ok")] * 10
    df = _make_df(rows)

    result = AnomalyDetector().detect(df)

    # Normal, low-variance traffic should have few or no anomalies flagged.
    assert result["is_anomaly"].sum() <= 2


def test_small_dataset_falls_back_to_rules_only():
    rows = [(100, 200, False, "ok"), (5200, 500, True, "db timeout")]
    df = _make_df(rows)

    result = AnomalyDetector().detect(df)

    assert bool(result.iloc[1]["is_anomaly"]) is True
