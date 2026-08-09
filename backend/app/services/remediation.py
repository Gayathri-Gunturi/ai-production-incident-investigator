"""
Remediation engine.

Maps the root cause category (from root_cause.py) to a fixed set of
immediate and preventive actions. Deterministic and explainable -
no generation involved, just a lookup table. This mirrors how a real
runbook/playbook system would work.
"""

REMEDIATION_MAP = {
    "database": {
        "immediate_actions": [
            "Check active database connections and connection pool usage.",
            "Inspect slow queries running at the time of the incident.",
            "Verify database server health and available resources.",
        ],
        "preventive_actions": [
            "Add monitoring/alerting on database connection pool saturation.",
            "Configure sensible connection and query timeouts.",
            "Set up alerts for elevated database latency.",
        ],
    },
    "authentication": {
        "immediate_actions": [
            "Check authentication service health and recent deployments.",
            "Inspect logs for a spike in invalid/expired tokens.",
            "Verify upstream identity provider availability.",
        ],
        "preventive_actions": [
            "Add monitoring for authentication error rate (401/403).",
            "Add automatic token refresh / retry handling on the client.",
            "Set up alerting for authentication service downtime.",
        ],
    },
    "payment": {
        "immediate_actions": [
            "Check payment service health and dependency status.",
            "Inspect failed transaction logs for a common gateway error.",
            "Verify connectivity to the external payment gateway.",
        ],
        "preventive_actions": [
            "Add dependency health monitoring for the payment gateway.",
            "Improve retry handling with exponential backoff.",
            "Add clearer error handling/alerting for failed transactions.",
        ],
    },
    "resource": {
        "immediate_actions": [
            "Check memory/CPU usage on the affected service instances.",
            "Restart or scale the affected service if resource-exhausted.",
            "Inspect for memory leaks in recent deployments.",
        ],
        "preventive_actions": [
            "Add memory/CPU usage monitoring and alerts.",
            "Set appropriate resource limits and autoscaling policies.",
            "Add regular load testing to catch leaks before production.",
        ],
    },
    "latency": {
        "immediate_actions": [
            "Check for increased traffic volume or slow downstream calls.",
            "Inspect recent deployments for performance regressions.",
            "Review response time trends for the affected endpoint(s).",
        ],
        "preventive_actions": [
            "Add response-time monitoring and SLO-based alerting.",
            "Add caching or request batching where applicable.",
            "Set up performance regression testing in CI.",
        ],
    },
    "unknown": {
        "immediate_actions": [
            "Review the incident timeline and affected service logs manually.",
            "Check recent deployments or configuration changes.",
            "Escalate to the owning service team if the pattern is unclear.",
        ],
        "preventive_actions": [
            "Add more granular logging around the affected endpoints.",
            "Review monitoring coverage for the affected service.",
            "Document findings once root cause is confirmed.",
        ],
    },
}


class RemediationEngine:
    def suggest(self, category: str) -> dict:
        actions = REMEDIATION_MAP.get(category, REMEDIATION_MAP["unknown"])
        return {
            "immediate_actions": actions["immediate_actions"],
            "preventive_actions": actions["preventive_actions"],
        }
