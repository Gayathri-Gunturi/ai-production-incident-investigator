import pandas as pd
from app.services.incident_detector import IncidentDetector


def _make_df(events):
    """
    events: list of (seconds_offset, service, is_anomaly, is_error,
    is_server_error, response_time_ms, status_code, message)
    """
    base = pd.Timestamp("2026-01-01 09:00:00")
    return pd.DataFrame(
        {
            "timestamp": [base + pd.Timedelta(seconds=e[0]) for e in events],
            "service": [e[1] for e in events],
            "level": ["ERROR" if e[3] else "INFO" for e in events],
            "message": [e[7] for e in events],
            "response_time_ms": [e[5] for e in events],
            "status_code": [e[6] for e in events],
            "endpoint": ["/x"] * len(events),
            "is_error": [e[3] for e in events],
            "is_slow_request": [e[5] > 1000 for e in events],
            "is_server_error": [e[4] for e in events],
            "is_anomaly": [e[2] for e in events],
        }
    )


def test_close_events_are_grouped_into_one_incident():
    events = [
        (0, "Database Service", True, True, True, 4800, 500, "db timeout"),
        (5, "Database Service", True, True, True, 5000, 500, "connection pool exhausted"),
        (10, "API Gateway", True, True, True, 5200, 500, "upstream db error"),
    ]
    df = _make_df(events)

    incidents = IncidentDetector().detect(df)

    assert len(incidents) == 1
    assert incidents[0]["event_count"] == 3
    assert set(incidents[0]["affected_services"]) == {"Database Service", "API Gateway"}


def test_distant_events_become_separate_incidents():
    events = [
        (0, "Database Service", True, True, True, 4800, 500, "db timeout"),
        (5, "Database Service", True, True, True, 5000, 500, "db timeout"),
        (500, "Payment Service", True, True, True, 4200, 502, "gateway timeout"),
        (505, "Payment Service", True, True, True, 4400, 502, "gateway timeout"),
    ]
    df = _make_df(events)

    incidents = IncidentDetector().detect(df)

    assert len(incidents) == 2


def test_single_isolated_anomaly_is_not_an_incident():
    events = [(0, "API Gateway", True, False, False, 4800, 200, "slow request")]
    df = _make_df(events)

    incidents = IncidentDetector().detect(df)

    assert len(incidents) == 0


def test_non_anomalous_events_are_ignored():
    events = [
        (0, "API Gateway", False, False, False, 100, 200, "ok"),
        (5, "API Gateway", False, False, False, 110, 200, "ok"),
    ]
    df = _make_df(events)

    incidents = IncidentDetector().detect(df)

    assert len(incidents) == 0
