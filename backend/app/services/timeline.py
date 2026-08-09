"""
Timeline generation.

Builds a chronological list of human-readable timeline entries for
one incident: a snapshot of normal traffic just before it started,
each anomalous event during the incident, and the first normal event
after it ended (the "recovery" marker).

Pure presentation logic on top of already-detected anomalies - no
new detection happens here.
"""

import pandas as pd

CONTEXT_WINDOW_SECONDS = 30


class TimelineBuilder:
    def build(self, df: pd.DataFrame, incident: dict) -> list[dict]:
        start = incident["start_time"]
        end = incident["end_time"]

        entries = []

        # One normal event shortly before the incident, for context.
        before = df[
            (df["timestamp"] < start)
            & (df["timestamp"] >= start - pd.Timedelta(seconds=CONTEXT_WINDOW_SECONDS * 4))
            & (~df["is_anomaly"])
        ].tail(1)
        for _, row in before.iterrows():
            entries.append(self._entry(row, "Normal traffic"))

        # The anomalous events themselves, in order.
        incident_events = df.loc[incident["event_indices"]].sort_values("timestamp")
        for _, row in incident_events.iterrows():
            entries.append(self._entry(row, "Anomaly detected"))

        # First normal event after the incident ends = recovery marker.
        after = df[
            (df["timestamp"] > end)
            & (~df["is_anomaly"])
        ].head(1)
        for _, row in after.iterrows():
            entries.append(self._entry(row, "Error rate returned to normal"))

        return entries

    @staticmethod
    def _entry(row, label: str) -> dict:
        return {
            "time": row["timestamp"].strftime("%Y-%m-%d %H:%M:%S"),
            "label": label,
            "service": row["service"],
            "message": row["message"],
            "status_code": int(row["status_code"]),
            "response_time_ms": float(row["response_time_ms"]),
        }
