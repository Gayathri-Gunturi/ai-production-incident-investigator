import pandas as pd
from app.services.root_cause import RootCauseAnalyzer
from app.services.severity import SeverityClassifier


def _make_incident_df(events):
    """events: list of (service, response_time_ms, status_code, is_error, is_server_error, message)"""
    base = pd.Timestamp("2026-01-01 09:00:00")
    df = pd.DataFrame(
        {
            "timestamp": [base + pd.Timedelta(seconds=i * 5) for i in range(len(events))],
            "service": [e[0] for e in events],
            "level": ["ERROR" if e[3] else "INFO" for e in events],
            "message": [e[5] for e in events],
            "response_time_ms": [e[1] for e in events],
            "status_code": [e[2] for e in events],
            "endpoint": ["/x"] * len(events),
            "is_error": [e[3] for e in events],
            "is_slow_request": [e[1] > 1000 for e in events],
            "is_server_error": [e[4] for e in events],
        }
    )
    incident = {
        "affected_services": list(dict.fromkeys(e[0] for e in events)),
        "event_count": len(events),
        "error_count": sum(1 for e in events if e[3]),
        "event_indices": list(df.index),
        "duration_seconds": 60,
    }
    return df, incident


def test_database_root_cause_is_detected():
    events = [
        ("Database Service", 4800, 500, True, True, "database connection timeout"),
        ("Database Service", 5000, 500, True, True, "connection pool exhausted"),
        ("API Gateway", 5200, 500, True, True, "upstream database error"),
    ]
    df, incident = _make_incident_df(events)

    result = RootCauseAnalyzer().analyze(df, incident)

    assert result["category"] == "database"
    assert "database" in result["likely_root_cause"].lower()
    assert result["confidence"] > 50


def test_authentication_root_cause_is_detected():
    events = [
        ("Authentication Service", 380, 401, True, False, "invalid token signature"),
        ("Authentication Service", 400, 401, True, False, "token validation failed"),
        ("Authentication Service", 340, 403, True, False, "access forbidden"),
    ]
    df, incident = _make_incident_df(events)

    result = RootCauseAnalyzer().analyze(df, incident)

    assert result["category"] == "authentication"


def test_unclear_pattern_falls_back_to_unknown():
    events = [
        ("User Service", 130, 200, False, False, "handled request successfully"),
        ("User Service", 140, 200, False, False, "handled request successfully"),
    ]
    df, incident = _make_incident_df(events)

    result = RootCauseAnalyzer().analyze(df, incident)

    assert result["category"] == "unknown"


def test_severity_p1_for_multi_service_high_error_rate():
    incident = {
        "affected_services": ["Database Service", "API Gateway"],
        "event_count": 10,
        "error_count": 9,
        "duration_seconds": 120,
    }
    result = SeverityClassifier().classify(incident)
    assert result["severity"] == "P1"


def test_severity_p4_for_minor_anomaly():
    incident = {
        "affected_services": ["API Gateway"],
        "event_count": 2,
        "error_count": 0,
        "duration_seconds": 30,
    }
    result = SeverityClassifier().classify(incident)
    assert result["severity"] == "P4"
