"""
SQLAlchemy ORM models.

Three simple tables:
- LogEvent: one row per parsed log line, plus derived/ML fields.
- Incident: a group of related anomalous LogEvents.
- InvestigationResult: the root cause / severity / remediation /
  AI summary produced for one incident (1-to-1 with Incident).

Kept deliberately flat - no complex relationships beyond simple
foreign keys, since the whole point is to be easy to reason about
and explain.
"""

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


class LogEvent(Base):
    __tablename__ = "log_events"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    service = Column(String, nullable=False, index=True)
    level = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    response_time_ms = Column(Float, nullable=False)
    status_code = Column(Integer, nullable=False)
    endpoint = Column(String, nullable=False)

    # Derived fields (log_parser.py)
    is_error = Column(Boolean, default=False)
    is_slow_request = Column(Boolean, default=False)
    is_server_error = Column(Boolean, default=False)

    # ML / anomaly detection fields (filled in Phase 2)
    is_anomaly = Column(Boolean, default=False)
    anomaly_score = Column(Float, nullable=True)
    anomaly_reason = Column(Text, nullable=True)

    # Set once this event has been grouped into an incident
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=True)

    incident = relationship("Incident", back_populates="events")


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    duration_seconds = Column(Integer, nullable=False)
    severity = Column(String, nullable=True)  # P1 - P4, set in Phase 2
    affected_services = Column(String, nullable=False)  # comma-separated
    event_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    status = Column(String, default="Detected")  # Detected / Investigated

    events = relationship("LogEvent", back_populates="incident")
    investigation = relationship(
        "InvestigationResult", back_populates="incident", uselist=False
    )


class InvestigationResult(Base):
    __tablename__ = "investigation_results"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("incidents.id"), nullable=False, unique=True)

    likely_root_cause = Column(Text, nullable=False)
    evidence = Column(Text, nullable=False)  # JSON-encoded list of evidence strings
    confidence = Column(Float, nullable=False)  # 0-100 heuristic confidence score
    root_cause_category = Column(String, nullable=False)
    timeline = Column(Text, nullable=False)  # JSON-encoded list of timeline entry dicts

    severity = Column(String, nullable=False)
    severity_reasoning = Column(Text, nullable=False)

    immediate_actions = Column(Text, nullable=False)  # JSON-encoded list
    preventive_actions = Column(Text, nullable=False)  # JSON-encoded list

    ai_summary = Column(Text, nullable=True)  # populated on demand (Phase 3)

    incident = relationship("Incident", back_populates="investigation")
