"""
Incident detection.

Groups anomalous log events into incidents using a simple time-window
approach: anomalous events that occur close together in time are
considered part of the same incident, regardless of which service
they came from (since one service's failure often cascades into
others - e.g. a database timeout causing API Gateway 500s).

No clustering algorithms, no graph analysis - just a sorted walk
through anomalous events with a gap threshold. This is intentionally
simple and easy to explain.
"""

import pandas as pd

# If two consecutive anomalous events are more than this many seconds
# apart, they're treated as separate incidents.
MAX_GAP_SECONDS = 60

MIN_EVENTS_PER_INCIDENT = 2


class IncidentDetector:
    def __init__(self, max_gap_seconds: int = MAX_GAP_SECONDS):
        self.max_gap_seconds = max_gap_seconds

    def detect(self, df: pd.DataFrame) -> list[dict]:
        """
        df must contain an 'is_anomaly' column (see anomaly_detector.py).
        Returns a list of incident dicts, each with:
            title, start_time, end_time, duration_seconds,
            affected_services (list[str]), event_count, error_count,
            event_indices (list[int] - positional indices into df)
        """
        anomalous = df[df["is_anomaly"]].sort_values("timestamp")

        if anomalous.empty:
            return []

        groups: list[list[int]] = []
        current_group: list[int] = []
        last_time = None

        for idx, row in anomalous.iterrows():
            if last_time is None:
                current_group = [idx]
            else:
                gap = (row["timestamp"] - last_time).total_seconds()
                if gap <= self.max_gap_seconds:
                    current_group.append(idx)
                else:
                    groups.append(current_group)
                    current_group = [idx]
            last_time = row["timestamp"]

        if current_group:
            groups.append(current_group)

        incidents = []
        for group in groups:
            if len(group) < MIN_EVENTS_PER_INCIDENT:
                continue
            incidents.append(self._build_incident(df, group))

        return incidents

    def _build_incident(self, df: pd.DataFrame, event_indices: list[int]) -> dict:
        subset = df.loc[event_indices].sort_values("timestamp")
        services = subset["service"].unique().tolist()
        error_count = int(subset["is_error"].sum())

        title = self._generate_title(subset, services)

        return {
            "title": title,
            "start_time": subset["timestamp"].min(),
            "end_time": subset["timestamp"].max(),
            "duration_seconds": max(
                1, int((subset["timestamp"].max() - subset["timestamp"].min()).total_seconds())
            ),
            "affected_services": services,
            "event_count": len(subset),
            "error_count": error_count,
            "event_indices": event_indices,
        }

    @staticmethod
    def _generate_title(subset: pd.DataFrame, services: list[str]) -> str:
        """Build a short human-readable title from the dominant service/pattern."""
        primary_service = subset["service"].value_counts().idxmax()

        messages = " ".join(subset["message"].str.lower())
        if "database" in messages or "connection pool" in messages or "db " in messages:
            pattern = "Database connectivity issue"
        elif "memory" in messages or "gc overhead" in messages:
            pattern = "Resource/memory issue"
        elif "payment" in messages or "gateway timeout" in messages:
            pattern = "Payment processing failure"
        elif "token" in messages or "auth" in messages or "unauthorized" in messages:
            pattern = "Authentication failure"
        elif subset["response_time_ms"].mean() > 1000 and subset["is_server_error"].sum() == 0:
            pattern = "High latency"
        else:
            pattern = "Service degradation"

        if len(services) > 1:
            return f"{pattern} affecting {primary_service} and {len(services) - 1} other service(s)"
        return f"{pattern} in {primary_service}"
