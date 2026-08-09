"""
Incident report generation.

Produces a Markdown report from an incident + its investigation
result. Deliberately simple string templating - no PDF library, no
HTML rendering engine. Markdown is easy to explain, easy to read on
GitHub, and easy to convert to other formats later if needed.
"""

import json


def generate_markdown_report(incident, investigation) -> str:
    evidence = json.loads(investigation.evidence)
    immediate = json.loads(investigation.immediate_actions)
    preventive = json.loads(investigation.preventive_actions)
    timeline = json.loads(investigation.timeline)

    lines = [
        f"# Incident Report: {incident.title}",
        "",
        f"**Incident ID:** {incident.id}",
        f"**Severity:** {investigation.severity}",
        f"**Status:** {incident.status}",
        f"**Start Time:** {incident.start_time}",
        f"**End Time:** {incident.end_time}",
        f"**Duration:** {incident.duration_seconds} seconds",
        f"**Affected Services:** {incident.affected_services}",
        "",
        "## Impact",
        f"- Total anomalous events: {incident.event_count}",
        f"- Error events: {incident.error_count}",
        "",
        "## Severity Reasoning",
        investigation.severity_reasoning,
        "",
        "## Timeline",
    ]
    for entry in timeline:
        lines.append(
            f"- `{entry['time']}` **[{entry['label']}]** {entry['service']} - "
            f"{entry['message']} (HTTP {entry['status_code']}, {entry['response_time_ms']:.0f} ms)"
        )

    lines += [
        "",
        "## Likely Root Cause",
        f"> {investigation.likely_root_cause}",
        "",
        "## Evidence",
    ]
    for item in evidence:
        lines.append(f"- {item}")

    lines += [
        "",
        f"## Confidence",
        f"{investigation.confidence}% (heuristic score based on matching evidence signals)",
        "",
        "## Recommended Actions",
        "### Immediate Actions",
    ]
    for i, action in enumerate(immediate, 1):
        lines.append(f"{i}. {action}")

    lines.append("### Preventive Actions")
    for i, action in enumerate(preventive, 1):
        lines.append(f"{i}. {action}")

    if investigation.ai_summary:
        lines += ["", "## AI-Generated Summary", investigation.ai_summary]

    return "\n".join(lines)
