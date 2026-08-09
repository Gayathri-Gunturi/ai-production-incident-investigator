"""
Generates a synthetic production log dataset (~800 rows) for the
AI Production Incident Investigator project.

The dataset contains normal background traffic across 5 services,
plus 5 distinct, clearly-separated incidents. It is intentionally
synthetic and deterministic (fixed random seed) so results are
reproducible and explainable in an interview.

Run:
    python generate_data.py
Produces:
    production_logs.csv (in the same folder)
"""

import random
from datetime import datetime, timedelta
import csv

random.seed(42)

SERVICES = [
    "API Gateway",
    "Authentication Service",
    "User Service",
    "Payment Service",
    "Database Service",
]

ENDPOINTS = {
    "API Gateway": ["/api/v1/route", "/api/v1/health", "/api/v1/gateway"],
    "Authentication Service": ["/auth/login", "/auth/refresh", "/auth/verify"],
    "User Service": ["/users/profile", "/users/update", "/users/search"],
    "Payment Service": ["/payments/charge", "/payments/refund", "/payments/status"],
    "Database Service": ["/db/query", "/db/write", "/db/connect"],
}

START_TIME = datetime(2026, 8, 5, 9, 0, 0)

rows = []


def add_row(ts, service, level, message, response_time_ms, status_code, endpoint):
    rows.append(
        {
            "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "service": service,
            "level": level,
            "message": message,
            "response_time_ms": response_time_ms,
            "status_code": status_code,
            "endpoint": endpoint,
        }
    )


def normal_event(ts, service=None):
    """A healthy, everyday log line."""
    service = service or random.choice(SERVICES)
    endpoint = random.choice(ENDPOINTS[service])
    response_time = round(random.gauss(120, 40))
    response_time = max(15, response_time)
    status_code = random.choices([200, 201, 204, 304], weights=[85, 8, 5, 2])[0]
    message = f"{service} handled request successfully"
    add_row(ts, service, "INFO", message, response_time, status_code, endpoint)


def background_traffic(current_time, seconds, avg_gap=6):
    """Generate normal traffic for a stretch of time. Returns end time."""
    t = current_time
    end = current_time + timedelta(seconds=seconds)
    while t < end:
        normal_event(t)
        t += timedelta(seconds=max(1, int(random.gauss(avg_gap, 2))))
    return end


def incident_database_connection_failures(start):
    """Incident 1: Database connection failures cascading to API 500s."""
    t = start
    messages = [
        ("Database Service", "ERROR", "Database connection timeout", 4800, 500, "/db/connect"),
        ("Database Service", "ERROR", "Connection pool exhausted", 5200, 500, "/db/query"),
        ("Database Service", "ERROR", "Database connection timeout", 4600, 500, "/db/connect"),
        ("API Gateway", "ERROR", "Upstream database error", 5300, 500, "/api/v1/route"),
        ("Database Service", "WARN", "Retrying database connection", 3900, 503, "/db/connect"),
        ("API Gateway", "ERROR", "Request failed: dependency unavailable", 5100, 500, "/api/v1/gateway"),
        ("Database Service", "ERROR", "Connection pool exhausted", 5000, 500, "/db/write"),
        ("User Service", "ERROR", "Failed to load user profile: db timeout", 4700, 500, "/users/profile"),
        ("API Gateway", "ERROR", "Upstream database error", 4900, 500, "/api/v1/route"),
        ("Database Service", "ERROR", "Database connection timeout", 5400, 500, "/db/connect"),
        ("Database Service", "WARN", "Connection recovered after retry", 2100, 200, "/db/connect"),
        ("API Gateway", "INFO", "Request succeeded", 350, 200, "/api/v1/route"),
    ]
    for service, level, msg, rt, code, ep in messages:
        add_row(t, service, level, msg, rt, code, ep)
        t += timedelta(seconds=random.randint(4, 12))
    return t


def incident_high_api_latency(start):
    """Incident 2: High API latency without major error spike."""
    t = start
    for _ in range(14):
        rt = random.randint(2200, 4800)
        add_row(
            t,
            "API Gateway",
            "WARN",
            "Response time exceeded expected threshold",
            rt,
            200,
            "/api/v1/route",
        )
        t += timedelta(seconds=random.randint(5, 10))
    return t


def incident_payment_service_failures(start):
    """Incident 3: Payment service failures."""
    t = start
    messages = [
        ("Payment Service", "ERROR", "Payment gateway timeout", 4300, 504, "/payments/charge"),
        ("Payment Service", "ERROR", "Transaction failed: gateway unreachable", 4100, 502, "/payments/charge"),
        ("Payment Service", "ERROR", "Payment gateway timeout", 4500, 504, "/payments/charge"),
        ("API Gateway", "ERROR", "Downstream payment failure", 4200, 502, "/api/v1/gateway"),
        ("Payment Service", "ERROR", "Transaction failed: gateway unreachable", 4400, 502, "/payments/refund"),
        ("Payment Service", "WARN", "Retrying payment transaction", 3200, 503, "/payments/charge"),
        ("Payment Service", "ERROR", "Payment gateway timeout", 4600, 504, "/payments/status"),
        ("Payment Service", "ERROR", "Transaction failed: gateway unreachable", 4000, 502, "/payments/charge"),
        ("Payment Service", "INFO", "Payment gateway connection restored", 210, 200, "/payments/charge"),
    ]
    for service, level, msg, rt, code, ep in messages:
        add_row(t, service, level, msg, rt, code, ep)
        t += timedelta(seconds=random.randint(4, 11))
    return t


def incident_authentication_failures(start):
    """Incident 4: Authentication service failures (401/403 spike)."""
    t = start
    messages = [
        ("Authentication Service", "ERROR", "Invalid token signature", 380, 401, "/auth/verify"),
        ("Authentication Service", "ERROR", "Token validation failed", 410, 401, "/auth/refresh"),
        ("Authentication Service", "ERROR", "Auth service unavailable", 3100, 503, "/auth/login"),
        ("Authentication Service", "ERROR", "Invalid token signature", 390, 401, "/auth/verify"),
        ("API Gateway", "ERROR", "Request rejected: unauthorized", 300, 401, "/api/v1/route"),
        ("Authentication Service", "ERROR", "Access forbidden for resource", 340, 403, "/auth/verify"),
        ("Authentication Service", "ERROR", "Auth service unavailable", 2900, 503, "/auth/login"),
        ("Authentication Service", "ERROR", "Token validation failed", 400, 401, "/auth/refresh"),
        ("Authentication Service", "WARN", "Auth service recovering", 600, 200, "/auth/login"),
    ]
    for service, level, msg, rt, code, ep in messages:
        add_row(t, service, level, msg, rt, code, ep)
        t += timedelta(seconds=random.randint(4, 10))
    return t


def incident_resource_memory_problems(start):
    """Incident 5: Resource/memory-related problems on User Service."""
    t = start
    messages = [
        ("User Service", "ERROR", "OutOfMemoryError: heap space exhausted", 5100, 503, "/users/search"),
        ("User Service", "WARN", "GC overhead limit approaching", 3400, 200, "/users/profile"),
        ("User Service", "ERROR", "OutOfMemoryError: heap space exhausted", 5300, 503, "/users/search"),
        ("User Service", "ERROR", "Request rejected: server overloaded", 4900, 503, "/users/update"),
        ("API Gateway", "ERROR", "Downstream service unavailable", 5000, 503, "/api/v1/gateway"),
        ("User Service", "WARN", "High memory usage detected", 2800, 200, "/users/profile"),
        ("User Service", "ERROR", "OutOfMemoryError: heap space exhausted", 5200, 503, "/users/update"),
        ("User Service", "INFO", "Service restarted, memory usage normal", 140, 200, "/users/profile"),
    ]
    for service, level, msg, rt, code, ep in messages:
        add_row(t, service, level, msg, rt, code, ep)
        t += timedelta(seconds=random.randint(5, 12))
    return t


def main():
    t = START_TIME
    t = background_traffic(t, seconds=780, avg_gap=8)  # ~13 min normal traffic

    t = incident_database_connection_failures(t)
    t = background_traffic(t, seconds=780, avg_gap=8)

    t = incident_high_api_latency(t)
    t = background_traffic(t, seconds=780, avg_gap=8)

    t = incident_payment_service_failures(t)
    t = background_traffic(t, seconds=780, avg_gap=8)

    t = incident_authentication_failures(t)
    t = background_traffic(t, seconds=780, avg_gap=8)

    t = incident_resource_memory_problems(t)
    t = background_traffic(t, seconds=780, avg_gap=8)

    # top up with extra normal traffic if we're under ~800 rows
    while len(rows) < 800:
        normal_event(t)
        t += timedelta(seconds=random.randint(4, 9))

    # sort just in case (should already be chronological)
    rows.sort(key=lambda r: r["timestamp"])

    with open("production_logs.csv", "w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "timestamp",
                "service",
                "level",
                "message",
                "response_time_ms",
                "status_code",
                "endpoint",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} log records -> production_logs.csv")


if __name__ == "__main__":
    main()
