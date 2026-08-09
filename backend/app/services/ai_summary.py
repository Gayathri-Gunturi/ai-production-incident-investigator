"""
Optional AI-generated incident summary.

The application must remain fully functional without an API key.
If ANTHROPIC_API_KEY is not set, generate_summary() falls back to a
deterministic, template-based summary built from the same structured
investigation data.

Importantly: the LLM is never given raw logs. It only receives the
already-computed investigation (title, severity, root cause, evidence,
timeline, remediation) and is asked to turn that into a short
professional write-up. This keeps the AI's role small, cheap, and
easy to explain ("it's a text formatter, not the investigator").
"""

import os
import httpx

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_MODEL = "claude-3-5-haiku-20241022"


def _build_template_summary(context: dict) -> str:
    """Deterministic, no-API-key-required summary."""
    services = ", ".join(context["affected_services"])
    return (
        f"Incident Summary: {context['title']}\n\n"
        f"Severity {context['severity']} incident affecting {services}, lasting "
        f"approximately {max(1, round(context['duration_seconds'] / 60))} minute(s). "
        f"{context['event_count']} anomalous events were recorded, including "
        f"{context['error_count']} errors.\n\n"
        f"Likely Root Cause: {context['likely_root_cause']}\n\n"
        f"Key Evidence: {'; '.join(context['evidence'])}.\n\n"
        f"Recommended Immediate Action: {context['immediate_actions'][0]}\n\n"
        f"(Generated with a deterministic template - no LLM API key configured.)"
    )


def _build_prompt(context: dict) -> str:
    services = ", ".join(context["affected_services"])
    evidence = "; ".join(context["evidence"])
    immediate = "; ".join(context["immediate_actions"])
    return (
        "You are helping summarize a production incident investigation for an "
        "engineering team. Write a short, professional 3-5 sentence summary "
        "based ONLY on the structured facts below. Do not invent details.\n\n"
        f"Incident: {context['title']}\n"
        f"Severity: {context['severity']}\n"
        f"Affected services: {services}\n"
        f"Duration: {context['duration_seconds']} seconds\n"
        f"Events: {context['event_count']} (errors: {context['error_count']})\n"
        f"Likely root cause: {context['likely_root_cause']}\n"
        f"Evidence: {evidence}\n"
        f"Recommended immediate actions: {immediate}\n"
    )


def generate_summary(context: dict) -> str:
    """
    context: dict with keys title, severity, affected_services,
    duration_seconds, event_count, error_count, likely_root_cause,
    evidence (list[str]), immediate_actions (list[str]).
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return _build_template_summary(context)

    try:
        response = httpx.post(
            ANTHROPIC_API_URL,
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": ANTHROPIC_MODEL,
                "max_tokens": 300,
                "messages": [{"role": "user", "content": _build_prompt(context)}],
            },
            timeout=15.0,
        )
        response.raise_for_status()
        data = response.json()
        text_blocks = [b["text"] for b in data.get("content", []) if b.get("type") == "text"]
        summary = "\n".join(text_blocks).strip()
        return summary if summary else _build_template_summary(context)
    except Exception:
        # Any network/API failure => fall back gracefully, never break the app.
        return _build_template_summary(context)
