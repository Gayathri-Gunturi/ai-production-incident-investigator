"""
Routes for browsing incidents and their investigation results.
"""

import json

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Incident, InvestigationResult
from app.schemas import IncidentOut, IncidentDetailOut, InvestigationResultOut
from app.services.ai_summary import generate_summary
from app.services.report import generate_markdown_report

router = APIRouter(tags=["incidents"])


@router.get("/incidents", response_model=list[IncidentOut])
def list_incidents(db: Session = Depends(get_db)):
    return db.query(Incident).order_by(Incident.start_time).all()


@router.get("/incidents/{incident_id}", response_model=IncidentDetailOut)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found.")

    result = None
    if incident.investigation:
        result = _investigation_to_schema(incident.investigation)

    return IncidentDetailOut(
        id=incident.id,
        title=incident.title,
        start_time=incident.start_time,
        end_time=incident.end_time,
        duration_seconds=incident.duration_seconds,
        severity=incident.severity,
        affected_services=incident.affected_services,
        event_count=incident.event_count,
        error_count=incident.error_count,
        status=incident.status,
        investigation=result,
    )


@router.post("/incidents/{incident_id}/analyze", response_model=InvestigationResultOut)
def analyze_incident(incident_id: int, db: Session = Depends(get_db)):
    """
    Generates (or regenerates) the AI-written natural-language summary
    for this incident's investigation. Uses the LLM API if
    ANTHROPIC_API_KEY is set, otherwise falls back to a deterministic
    template - either way the endpoint always succeeds.
    """
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found.")
    if not incident.investigation:
        raise HTTPException(status_code=404, detail="No investigation found for this incident.")

    investigation = incident.investigation
    context = {
        "title": incident.title,
        "severity": investigation.severity,
        "affected_services": incident.affected_services.split(", "),
        "duration_seconds": incident.duration_seconds,
        "event_count": incident.event_count,
        "error_count": incident.error_count,
        "likely_root_cause": investigation.likely_root_cause,
        "evidence": json.loads(investigation.evidence),
        "immediate_actions": json.loads(investigation.immediate_actions),
    }

    summary = generate_summary(context)
    investigation.ai_summary = summary
    db.commit()
    db.refresh(investigation)

    return _investigation_to_schema(investigation)


@router.get("/incidents/{incident_id}/report")
def get_incident_report(incident_id: int, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found.")
    if not incident.investigation:
        raise HTTPException(status_code=404, detail="No investigation found for this incident.")

    markdown = generate_markdown_report(incident, incident.investigation)
    return PlainTextResponse(
        content=markdown,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="incident_{incident_id}_report.md"'
        },
    )


def _investigation_to_schema(investigation: InvestigationResult) -> InvestigationResultOut:
    return InvestigationResultOut(
        incident_id=investigation.incident_id,
        likely_root_cause=investigation.likely_root_cause,
        evidence=json.loads(investigation.evidence),
        confidence=investigation.confidence,
        root_cause_category=investigation.root_cause_category,
        severity=investigation.severity,
        severity_reasoning=investigation.severity_reasoning,
        immediate_actions=json.loads(investigation.immediate_actions),
        preventive_actions=json.loads(investigation.preventive_actions),
        timeline=json.loads(investigation.timeline),
        ai_summary=investigation.ai_summary,
    )
