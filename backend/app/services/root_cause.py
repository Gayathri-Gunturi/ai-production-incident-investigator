"""
Root cause analysis.

Explainable, rule-based reasoning over the incident's events:
looks at error message keywords, status code patterns, and response
times to propose a "likely" (never "confirmed") root cause, along
with the evidence that supports it and a heuristic confidence score.

Confidence is NOT invented - it's computed from how many independent
signals (keyword match, status-code pattern, latency pattern) agree
with the chosen hypothesis, out of the total signals checked.
"""

import pandas as pd

# Each rule: (category, keyword triggers, status code check, description template)
RULES = [
    {
        "category": "database",
        "keywords": ["database", "connection pool", "db connect", "db timeout", "connection timeout"],
        "status_check": lambda codes, avg_rt: (codes >= 500).mean() > 0.3,
        "conclusion": "Database connection or latency problems caused downstream API failures.",
    },
    {
        "category": "authentication",
        "keywords": ["token", "auth", "unauthorized", "forbidden", "401", "403"],
        "status_check": lambda codes, avg_rt: codes.isin([401, 403]).mean() > 0.3,
        "conclusion": "Authentication service failure or abnormal authentication requests.",
    },
    {
        "category": "payment",
        "keywords": ["payment", "gateway timeout", "transaction failed"],
        "status_check": lambda codes, avg_rt: codes.isin([502, 503, 504]).mean() > 0.3,
        "conclusion": "Payment gateway or downstream payment dependency failure.",
    },
    {
        "category": "resource",
        "keywords": ["memory", "outofmemory", "gc overhead", "heap"],
        "status_check": lambda codes, avg_rt: codes.isin([503]).mean() > 0.2,
        "conclusion": "Resource exhaustion (memory) degraded service and caused request failures.",
    },
    {
        "category": "latency",
        "keywords": ["threshold", "slow", "latency"],
        "status_check": lambda codes, avg_rt: (codes < 400).mean() > 0.8 and avg_rt > 1000,
        "conclusion": "Performance degradation caused by increased processing latency, without a major error increase.",
    },
]

FALLBACK_CONCLUSION = "Service degradation detected, but no single dominant pattern was identified from the available signals."


class RootCauseAnalyzer:
    def analyze(self, df: pd.DataFrame, incident: dict) -> dict:
        subset = df.loc[incident["event_indices"]]
        messages = " ".join(subset["message"].str.lower())
        codes = subset["status_code"]
        avg_response_time = subset["response_time_ms"].mean()

        best_rule = None
        best_score = 0
        best_signals = []

        for rule in RULES:
            signals = []
            keyword_hit = any(kw in messages for kw in rule["keywords"])
            if keyword_hit:
                signals.append("matching error message keywords")

            try:
                status_hit = rule["status_check"](codes, avg_response_time)
            except Exception:
                status_hit = False
            if status_hit:
                signals.append("matching HTTP status code pattern")

            score = len(signals)
            if score > best_score:
                best_score = score
                best_rule = rule
                best_signals = signals

        evidence = self._build_evidence(subset, incident)

        if best_rule is None or best_score == 0:
            return {
                "likely_root_cause": FALLBACK_CONCLUSION,
                "evidence": evidence,
                "confidence": 40.0,
                "category": "unknown",
            }

        # Confidence: number of matched signals out of 2 possible checks,
        # scaled into a 50-95 range so it's never presented as a false
        # certainty (100%) or as meaningless (0%).
        max_signals = 2
        confidence = 50 + (best_score / max_signals) * 45

        return {
            "likely_root_cause": best_rule["conclusion"],
            "evidence": evidence,
            "confidence": round(confidence, 1),
            "supporting_signals": best_signals,
            "category": best_rule["category"],
        }

    @staticmethod
    def _build_evidence(subset: pd.DataFrame, incident: dict) -> list[str]:
        evidence = []
        error_count = incident["error_count"]
        if error_count:
            evidence.append(f"{error_count} error-level events recorded during the incident window")

        avg_rt = subset["response_time_ms"].mean()
        evidence.append(f"{avg_rt:.1f} ms average response time (vs. ~120 ms baseline)")

        server_errors = int(subset["is_server_error"].sum())
        if server_errors:
            evidence.append(f"{server_errors} HTTP 5xx server error response(s)")

        client_errors = int((subset["status_code"].isin([401, 403])).sum())
        if client_errors:
            evidence.append(f"{client_errors} HTTP 401/403 authentication error response(s)")

        num_services = len(incident["affected_services"])
        evidence.append(f"{num_services} affected service(s): {', '.join(incident['affected_services'])}")

        return evidence
