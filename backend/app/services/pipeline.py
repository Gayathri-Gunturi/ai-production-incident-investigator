"""
Pipeline orchestrator.

Runs the full sequence from Sections 5-11 of the spec over a cleaned
DataFrame of log events:

    anomaly detection -> incident detection -> timeline ->
    severity -> root cause -> remediation

This is intentionally a thin coordinator - all the real logic lives
in the individual service modules, which stay independently testable
and independently explainable.
"""

import pandas as pd

from app.services.anomaly_detector import AnomalyDetector
from app.services.incident_detector import IncidentDetector
from app.services.timeline import TimelineBuilder
from app.services.severity import SeverityClassifier
from app.services.root_cause import RootCauseAnalyzer
from app.services.remediation import RemediationEngine


def run_pipeline(df: pd.DataFrame):
    """
    Returns (df_with_anomalies, investigated_incidents) where
    investigated_incidents is a list of dicts combining the incident,
    its timeline, severity, root cause, and remediation.
    """
    anomaly_detector = AnomalyDetector()
    incident_detector = IncidentDetector()
    timeline_builder = TimelineBuilder()
    severity_classifier = SeverityClassifier()
    root_cause_analyzer = RootCauseAnalyzer()
    remediation_engine = RemediationEngine()

    df = anomaly_detector.detect(df)
    incidents = incident_detector.detect(df)

    investigated = []
    for incident in incidents:
        severity_result = severity_classifier.classify(incident)
        root_cause_result = root_cause_analyzer.analyze(df, incident)
        remediation_result = remediation_engine.suggest(root_cause_result["category"])
        timeline = timeline_builder.build(df, incident)

        investigated.append(
            {
                "incident": incident,
                "severity": severity_result,
                "root_cause": root_cause_result,
                "remediation": remediation_result,
                "timeline": timeline,
            }
        )

    return df, investigated
