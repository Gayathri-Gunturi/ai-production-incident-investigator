"""
Pydantic schemas used for API responses (Phase 3) and for validating
data as it moves between the parser, ML services, and the database.

Kept as a straightforward mirror of the ORM models - no nested
polymorphism, no custom validators beyond what's genuinely useful.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class LogEventBase(BaseModel):
    timestamp: datetime
    service: str
    level: str
    message: str
    response_time_ms: float
    status_code: int
    endpoint: str


class LogEventOut(LogEventBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_error: bool
    is_slow_request: bool
    is_server_error: bool
    is_anomaly: bool
    anomaly_score: Optional[float] = None
    anomaly_reason: Optional[str] = None
    incident_id: Optional[int] = None


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    start_time: datetime
    end_time: datetime
    duration_seconds: int
    severity: Optional[str] = None
    affected_services: str
    event_count: int
    error_count: int
    status: str


class TimelineEntry(BaseModel):
    time: str
    label: str
    service: str
    message: str
    status_code: int
    response_time_ms: float


class InvestigationResultOut(BaseModel):
    incident_id: int
    likely_root_cause: str
    evidence: List[str]
    confidence: float
    root_cause_category: str
    severity: str
    severity_reasoning: str
    immediate_actions: List[str]
    preventive_actions: List[str]
    timeline: List[TimelineEntry]
    ai_summary: Optional[str] = None


class IncidentDetailOut(IncidentOut):
    investigation: Optional[InvestigationResultOut] = None


class UploadResponse(BaseModel):
    filename: str
    rows_loaded: int
    rows_rejected: int
    message: str
