"""
Log parsing and cleaning.

Takes a raw CSV of production logs and turns it into a clean pandas
DataFrame with normalized types and a few derived boolean columns
that downstream services (anomaly detection, incident detection,
etc.) rely on.

Deliberately simple: no streaming, no chunking, no schema-inference
magic. This is meant to be readable top to bottom.
"""

import pandas as pd

REQUIRED_COLUMNS = [
    "timestamp",
    "service",
    "level",
    "message",
    "response_time_ms",
    "status_code",
    "endpoint",
]

# Thresholds used to derive fields. Simple, explainable constants -
# not learned, not configurable via UI. Easy to justify in interview.
SLOW_REQUEST_THRESHOLD_MS = 1000
SERVER_ERROR_STATUS_MIN = 500


class LogValidationError(Exception):
    """Raised when a CSV is missing required columns or has no usable rows."""


class LogParser:
    """Loads, validates, and cleans production log CSVs."""

    def load_csv(self, filepath_or_buffer) -> pd.DataFrame:
        """Load a CSV into a DataFrame and run it through cleaning."""
        try:
            df = pd.read_csv(filepath_or_buffer)
        except Exception as exc:  # pandas raises various error types
            raise LogValidationError(f"Could not read CSV: {exc}") from exc

        self._validate_columns(df)
        df = self.clean(df)

        if df.empty:
            raise LogValidationError("No valid rows remained after cleaning.")

        return df

    def _validate_columns(self, df: pd.DataFrame) -> None:
        missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
        if missing:
            raise LogValidationError(
                f"CSV is missing required columns: {', '.join(missing)}"
            )

    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and normalize a raw logs DataFrame:
        - parse timestamps
        - normalize log level casing
        - coerce numeric columns
        - drop rows that are unusable (bad timestamp / missing numerics)
        - add derived boolean columns
        """
        df = df.copy()

        # Timestamps: invalid values become NaT and are dropped below.
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

        # Normalize log level to upper-case, fill missing as "INFO".
        df["level"] = df["level"].fillna("INFO").astype(str).str.upper().str.strip()

        # Coerce numerics; invalid values become NaN and are dropped below.
        df["response_time_ms"] = pd.to_numeric(
            df["response_time_ms"], errors="coerce"
        )
        df["status_code"] = pd.to_numeric(df["status_code"], errors="coerce")

        # Fill missing text fields rather than dropping the row for those alone.
        df["message"] = df["message"].fillna("").astype(str)
        df["service"] = df["service"].fillna("Unknown Service").astype(str)
        df["endpoint"] = df["endpoint"].fillna("unknown").astype(str)

        # Drop rows where we can't reasonably use the data.
        df = df.dropna(subset=["timestamp", "response_time_ms", "status_code"])

        df["status_code"] = df["status_code"].astype(int)
        df["response_time_ms"] = df["response_time_ms"].astype(float)

        df = df.sort_values("timestamp").reset_index(drop=True)

        # --- Derived fields ---
        df["is_server_error"] = df["status_code"] >= SERVER_ERROR_STATUS_MIN
        df["is_slow_request"] = df["response_time_ms"] > SLOW_REQUEST_THRESHOLD_MS
        df["is_error"] = (
            (df["status_code"] >= 400) | (df["level"].isin(["ERROR", "CRITICAL"]))
        )

        return df
