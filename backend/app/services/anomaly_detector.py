"""
Anomaly detection.

Two complementary techniques are used, deliberately kept separate
and simple so each can be explained independently:

1. Isolation Forest (scikit-learn) - unsupervised ML model trained
   on numeric request features (response_time_ms, status_code,
   is_error). It isolates points that are "few and different" from
   the bulk of normal traffic. This is the project's core ML
   component.

2. Rule-based checks - simple, explainable thresholds (e.g. "response
   time > 1000ms", "status code >= 500") that catch obvious problems
   even when the ML model's score is borderline, and provide a
   human-readable reason.

Both results are combined: an event is flagged as an anomaly if
EITHER the model or the rules say so. The rules also generate the
"anomaly_reason" text shown in the UI.
"""

import pandas as pd
from sklearn.ensemble import IsolationForest

RESPONSE_TIME_ANOMALY_THRESHOLD_MS = 1000
SERVER_ERROR_STATUS_MIN = 500
CLIENT_ERROR_STATUS_MIN = 400

# Fraction of events we expect to be anomalous. This is a modeling
# assumption (not measured from real traffic) and is easy to explain
# as a starting point / tunable hyperparameter.
CONTAMINATION = 0.08


class AnomalyDetector:
    def __init__(self, contamination: float = CONTAMINATION, random_state: int = 42):
        self.model = IsolationForest(
            contamination=contamination,
            random_state=random_state,
            n_estimators=100,
        )

    def _build_features(self, df: pd.DataFrame) -> pd.DataFrame:
        features = pd.DataFrame(
            {
                "response_time_ms": df["response_time_ms"],
                "status_code": df["status_code"],
                "is_error": df["is_error"].astype(int),
            }
        )
        return features

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Returns a copy of df with three new columns:
        - is_anomaly (bool): flagged by ML model OR rule-based checks
        - anomaly_score (float): Isolation Forest decision score
          (lower = more anomalous; kept as-is for transparency)
        - anomaly_reason (str): human-readable explanation, or None
        """
        df = df.copy()

        if len(df) < 10:
            # Not enough data to fit a meaningful model - fall back to
            # rule-based detection only.
            df["is_anomaly"] = False
            df["anomaly_score"] = 0.0
        else:
            features = self._build_features(df)
            self.model.fit(features)
            # decision_function: higher = more normal, lower = more anomalous
            df["anomaly_score"] = self.model.decision_function(features)
            ml_flags = self.model.predict(features) == -1  # -1 = anomaly
            df["is_anomaly"] = ml_flags

        reasons = df.apply(self._rule_based_reason, axis=1)
        df["anomaly_reason"] = reasons
        # Rule-based reason present => also counts as an anomaly.
        df["is_anomaly"] = df["is_anomaly"] | reasons.notna()

        return df

    @staticmethod
    def _rule_based_reason(row) -> str | None:
        """Explainable rule checks. Returns a human-readable reason or None."""
        reasons = []

        if row["response_time_ms"] > RESPONSE_TIME_ANOMALY_THRESHOLD_MS:
            reasons.append(
                f"Response time of {row['response_time_ms']:.0f} ms is "
                f"significantly higher than the {RESPONSE_TIME_ANOMALY_THRESHOLD_MS} ms threshold."
            )

        if row["status_code"] >= SERVER_ERROR_STATUS_MIN:
            reasons.append(
                f"HTTP {int(row['status_code'])} indicates a server-side error."
            )
        elif row["status_code"] >= CLIENT_ERROR_STATUS_MIN:
            reasons.append(
                f"HTTP {int(row['status_code'])} indicates a client/auth error."
            )

        if not reasons:
            return None
        return " ".join(reasons)
