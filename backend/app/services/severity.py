"""
Severity classification.

Simple, explainable rules based on error volume, number of affected
services, and incident duration. No ML here - severity needs to be
defensible and consistent, which rules are better suited for than a
learned model on a dataset this small.
"""


class SeverityClassifier:
    def classify(self, incident: dict) -> dict:
        """
        Returns {"severity": "P1"|"P2"|"P3"|"P4", "reasoning": str}
        """
        error_count = incident["error_count"]
        event_count = incident["event_count"]
        num_services = len(incident["affected_services"])
        duration = incident["duration_seconds"]
        error_rate = error_count / event_count if event_count else 0

        services_str = ", ".join(incident["affected_services"])
        duration_min = max(1, round(duration / 60))

        if num_services >= 2 and error_rate >= 0.5:
            return {
                "severity": "P1",
                "reasoning": (
                    f"High error rate ({error_rate:.0%}) detected across "
                    f"{num_services} services ({services_str}) for about "
                    f"{duration_min} minute(s)."
                ),
            }

        if error_rate >= 0.5 and num_services == 1:
            return {
                "severity": "P2",
                "reasoning": (
                    f"Major degradation in {services_str} with a {error_rate:.0%} "
                    f"error rate over about {duration_min} minute(s)."
                ),
            }

        if error_count > 0 or event_count >= 5:
            return {
                "severity": "P3",
                "reasoning": (
                    f"Limited impact: {error_count} error(s) out of {event_count} "
                    f"anomalous events in {services_str}."
                ),
            }

        return {
            "severity": "P4",
            "reasoning": (
                f"Minor anomaly detected in {services_str} with no significant "
                f"error increase."
            ),
        }
