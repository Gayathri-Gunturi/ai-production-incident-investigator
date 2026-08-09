"""
Routes for uploading logs and browsing individual log events.
"""

import io
import json
from typing import Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import LogEvent, Incident, InvestigationResult
from app.schemas import UploadResponse, LogEventOut
from app.services.log_parser import LogParser, LogValidationError
from app.services.pipeline import run_pipeline

router = APIRouter(tags=["logs"])


@router.post("/logs/upload", response_model=UploadResponse)
async def upload_logs(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Upload a CSV of production logs. This replaces the current dataset:
    parses + cleans the CSV, runs the full anomaly/incident detection
    pipeline, and persists log events, incidents, and investigation
    results to the database.
    """
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported.")

    raw_bytes = await file.read()
    parser = LogParser()

    try:
        df = parser.load_csv(io.BytesIO(raw_bytes))
    except LogValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    rows_loaded = len(df)

    df, investigated_incidents = run_pipeline(df)

    # Replace existing data (simple "one active dataset" model).
    db.query(InvestigationResult).delete()
    db.query(LogEvent).delete()
    db.query(Incident).delete()
    db.commit()

    # Insert log events first, keeping a map from the DataFrame's
    # positional index to the new DB row so incidents can link to them.
    index_to_db_id = {}
    for idx, row in df.iterrows():
        event = LogEvent(
            timestamp=row["timestamp"],
            service=row["service"],
            level=row["level"],
            message=row["message"],
            response_time_ms=float(row["response_time_ms"]),
            status_code=int(row["status_code"]),
            endpoint=row["endpoint"],
            is_error=bool(row["is_error"]),
            is_slow_request=bool(row["is_slow_request"]),
            is_server_error=bool(row["is_server_error"]),
            is_anomaly=bool(row["is_anomaly"]),
            anomaly_score=float(row["anomaly_score"]) if pd_notna(row["anomaly_score"]) else None,
            anomaly_reason=row["anomaly_reason"] if pd_notna(row["anomaly_reason"]) else None,
        )
        db.add(event)
        db.flush()  # get event.id without committing
        index_to_db_id[idx] = event.id

    for item in investigated_incidents:
        incident_data = item["incident"]
        severity = item["severity"]
        root_cause = item["root_cause"]
        remediation = item["remediation"]
        timeline = item["timeline"]

        incident = Incident(
            title=incident_data["title"],
            start_time=incident_data["start_time"],
            end_time=incident_data["end_time"],
            duration_seconds=incident_data["duration_seconds"],
            severity=severity["severity"],
            affected_services=", ".join(incident_data["affected_services"]),
            event_count=incident_data["event_count"],
            error_count=incident_data["error_count"],
            status="Investigated",
        )
        db.add(incident)
        db.flush()

        for idx in incident_data["event_indices"]:
            db_id = index_to_db_id[idx]
            db.query(LogEvent).filter(LogEvent.id == db_id).update(
                {"incident_id": incident.id}
            )

        investigation = InvestigationResult(
            incident_id=incident.id,
            likely_root_cause=root_cause["likely_root_cause"],
            evidence=json.dumps(root_cause["evidence"]),
            confidence=root_cause["confidence"],
            root_cause_category=root_cause["category"],
            severity=severity["severity"],
            severity_reasoning=severity["reasoning"],
            immediate_actions=json.dumps(remediation["immediate_actions"]),
            preventive_actions=json.dumps(remediation["preventive_actions"]),
            timeline=json.dumps(timeline),
            ai_summary=None,
        )
        db.add(investigation)

    db.commit()

    return UploadResponse(
        filename=file.filename,
        rows_loaded=rows_loaded,
        rows_rejected=0,
        message=f"Loaded {rows_loaded} log events and detected {len(investigated_incidents)} incident(s).",
    )


@router.get("/logs", response_model=list[LogEventOut])
def list_logs(
    db: Session = Depends(get_db),
    service: Optional[str] = Query(None),
    level: Optional[str] = Query(None),
    errors_only: bool = Query(False),
    anomalous_only: bool = Query(False),
    limit: int = Query(1000, le=5000),
):
    """Browse log events with simple filters, for the log viewer UI."""
    query = db.query(LogEvent)

    if service:
        query = query.filter(LogEvent.service == service)
    if level:
        query = query.filter(LogEvent.level == level.upper())
    if errors_only:
        query = query.filter(LogEvent.is_error.is_(True))
    if anomalous_only:
        query = query.filter(LogEvent.is_anomaly.is_(True))

    return query.order_by(LogEvent.timestamp).limit(limit).all()


def pd_notna(value) -> bool:
    """Small local helper to avoid importing pandas just for this check."""
    return value is not None and value == value  # NaN != NaN
