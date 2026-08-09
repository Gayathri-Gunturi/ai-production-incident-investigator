# AI Production Incident Investigator

A lightweight internal engineering tool that investigates production
failures from application logs: it detects anomalies, groups them
into incidents, builds a timeline, proposes a likely root cause with
evidence and a confidence score, classifies severity, and suggests
remediation steps — with an optional AI-generated natural-language
summary layered on top.

Built as a portfolio project. Kept intentionally simple: every
component uses a small, explainable technique (rule-based logic or a
single classic ML model) rather than complex frameworks, so the whole
system can be explained end-to-end in an interview.

---

## Problem Statement

When something goes wrong in production, engineers spend a lot of
time manually digging through logs to answer three questions: *What
happened? Why did it happen? What do we do about it?* This project
automates the first pass of that investigation: it turns a flat CSV
of log lines into a structured incident report with evidence and
recommended actions, in seconds.

---

## Architecture

```
Production Logs (CSV)
        |
        v
  Log Parsing & Cleaning (pandas)
        |
        v
  Anomaly Detection (Isolation Forest + rules)
        |
        v
  Incident Detection (time-window grouping)
        |
        v
  Timeline Generation
        |
        v
  Root Cause Analysis (rule-based reasoning)
        |
        v
  Severity Classification (rule-based)
        |
        v
  Remediation Suggestions (lookup table)
        |
        v
  SQLite (via SQLAlchemy) <---> FastAPI REST API <---> React Dashboard
                                        |
                                        v
                          Optional LLM summary (Anthropic API,
                          falls back to a template if no key is set)
```

**Backend:** FastAPI + SQLAlchemy + SQLite, with the detection/analysis
logic split into small, single-purpose service modules under
`backend/app/services/`.

**Frontend:** React (Vite) dashboard that talks to the API over REST.

---

## System Workflow

1. A CSV of raw logs is uploaded via the dashboard (or `POST /logs/upload`).
2. `log_parser.py` validates columns, cleans the data, and derives
   `is_error`, `is_slow_request`, `is_server_error`.
3. `anomaly_detector.py` scores every event with an Isolation Forest
   model and cross-checks it against simple rule-based thresholds.
4. `incident_detector.py` groups anomalous events that occur close
   together in time into incidents (regardless of service, since
   failures cascade — e.g. a DB timeout causing API 500s).
5. For each incident: `timeline.py` builds a chronological view,
   `severity.py` assigns P1–P4 with reasoning, `root_cause.py`
   proposes a likely cause with evidence and a confidence score, and
   `remediation.py` looks up immediate/preventive actions.
6. Everything is persisted to SQLite and served through the FastAPI
   REST API, which the React dashboard renders.
7. Optionally, `ai_summary.py` asks an LLM to turn the already-computed
   investigation into a short natural-language write-up. The LLM never
   sees raw logs — only the structured investigation.

---

## Features

- CSV log upload with validation and error handling
- Isolation Forest anomaly detection with rule-based explanations
- Time-window incident grouping across services
- Auto-generated incident timelines
- Rule-based root cause analysis with evidence + heuristic confidence
- Rule-based P1–P4 severity classification with reasoning
- Deterministic remediation suggestions (immediate + preventive)
- Optional AI-generated incident summary (works with or without an API key)
- Downloadable Markdown incident report
- Filterable/searchable log viewer
- Dashboard with metric cards and charts (severity distribution,
  errors by service, incidents over time, response-time trend)

---

## Tech Stack

**Backend:** Python 3.11+, FastAPI, pandas, NumPy, scikit-learn, SQLAlchemy, SQLite, Pydantic
**Frontend:** React, Vite, JavaScript, CSS, recharts, react-router-dom
**ML:** Isolation Forest (scikit-learn)
**Optional AI:** Anthropic API (Claude), with a deterministic template fallback

No LangChain, RAG, vector databases, Postgres, Redis, Kafka,
Kubernetes, Docker, microservices, authentication, or deep learning —
none of it is needed for what this project demonstrates.

---

## Dataset

`data/generate_data.py` generates a synthetic, deterministic (seeded)
dataset of **800 log records** across 5 services (API Gateway,
Authentication Service, User Service, Payment Service, Database
Service), containing normal background traffic plus 5 realistic
incidents:

1. Database connection failures (cascading into API 500s)
2. High API latency (no major error spike)
3. Payment service failures (gateway timeouts)
4. Authentication service failures (401/403 spike)
5. Resource/memory problems (OutOfMemoryError, service restart)

Regenerate it any time with `python generate_data.py` — same seed,
same output, every time.

---

## Machine Learning Approach

**Isolation Forest** is the core ML component. It's an unsupervised
model that isolates points which are "few and different" from the
bulk of the data — well suited to anomaly detection where labeled
examples of "incidents" aren't available. It's trained on three
numeric features per request: `response_time_ms`, `status_code`, and
`is_error` (0/1).

**Why not deep learning?** The dataset is small (hundreds of rows)
and the signal is simple (a handful of numeric features) — a
neural network would be unjustifiable overkill and much harder to
explain or debug. Isolation Forest gives a interpretable anomaly
score with a few lines of code.

## Anomaly Detection

An event is flagged anomalous if **either**:
- The Isolation Forest model scores it as an outlier, **or**
- A simple rule fires (response time > 1000ms, or status code ≥ 400)

Combining both catches obvious cases even when the model's score is
borderline, and gives every flagged event a human-readable reason
(e.g. *"Response time of 4200 ms is significantly higher than the
1000 ms threshold."*).

## Root Cause Analysis

Deliberately rule-based, not ML-based: a small set of rules checks
error-message keywords and HTTP status code patterns against each
incident's events. The best-matching rule's conclusion is reported as
the **Likely** (never "Confirmed") Root Cause, along with the
evidence that supports it. Confidence is computed from how many of
two independent signal checks (keyword match, status-code pattern)
agreed — not an invented number.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/logs/upload` | Upload a CSV, run the full pipeline, persist results |
| GET | `/logs` | Browse log events (filters: `service`, `level`, `errors_only`, `anomalous_only`) |
| GET | `/incidents` | List all incidents |
| GET | `/incidents/{id}` | Incident detail including full investigation |
| POST | `/incidents/{id}/analyze` | Generate/regenerate the AI incident summary |
| GET | `/incidents/{id}/report` | Download the Markdown incident report |

Interactive Swagger docs are available at `http://127.0.0.1:8000/docs`
once the backend is running.

---

## Installation

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env         # optional: only needed for the AI summary
```

### Frontend

```bash
cd frontend
npm install
```

---

## Running the Backend

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

The database (`data/incidents.db`) and tables are created
automatically on startup. Visit `http://127.0.0.1:8000/docs` for the
interactive API docs.

To load the sample dataset immediately:

```bash
cd data
python generate_data.py    # regenerates production_logs.csv (optional, already included)
```

Then upload `data/production_logs.csv` from the dashboard, or via:

```bash
curl -X POST http://127.0.0.1:8000/logs/upload \
  -F "file=@../data/production_logs.csv;type=text/csv"
```

---

## Running the Frontend

```bash
cd frontend
npm run dev
```

Visit `http://127.0.0.1:5173`. Upload `data/production_logs.csv` from
the dashboard to populate it.

---

## Testing

```bash
cd backend
pytest tests/ -v
```

18 tests cover: CSV loading (valid/invalid/missing columns/messy
rows), anomaly detection (high latency, server errors, normal traffic,
small-dataset fallback), incident grouping (close events merge, distant
events split, isolated anomalies are ignored), root cause rules
(database/authentication/unknown), and severity classification.

---

## Example Incident

Uploading the sample dataset produces an incident like:

> **#1 — Database connectivity issue affecting Database Service and 2
> other service(s)** — **P1 Critical**
> High error rate (91%) detected across 3 services (Database Service,
> API Gateway, User Service) for about 2 minutes.
>
> **Likely Root Cause:** Database connection or latency problems
> caused downstream API failures. (Confidence: 95%)
>
> **Evidence:** 10 error-level events; 4636ms average response time
> vs. ~120ms baseline; 10 HTTP 5xx responses; 3 affected services.
>
> **Immediate Actions:** Check active database connections and
> connection pool usage; inspect slow queries; verify database server
> health.

---

## Engineering Decisions

**Why Isolation Forest?** It's an unsupervised anomaly detector well
suited to a dataset with no labeled "this was an incident" examples,
gives a numeric anomaly score for transparency, and trains/predicts in
milliseconds on data this size — no GPU, no hyperparameter search
needed to make a defensible case for it.

**Why FastAPI?** Automatic request/response validation via Pydantic,
automatic OpenAPI/Swagger docs, and async-ready — a good fit for a
small, well-typed REST API without extra boilerplate.

**Why React?** Component-based UI makes it natural to split the
dashboard into reusable pieces (metric cards, tables, charts, timeline)
that map directly onto the data the API returns.

**Why SQLite?** Zero-config, file-based, and more than sufficient for
a single-instance demo. Using Postgres here would add operational
complexity with no benefit to what the project is demonstrating.

**Why rule-based root-cause analysis instead of an LLM or a trained
classifier?** Root cause conclusions need to be explainable and
consistent — a fixed set of rules over keywords and status-code
patterns is easy to justify, easy to test, and easy to extend, whereas
an LLM's reasoning here would be harder to verify and a trained
classifier would need labeled incident data that doesn't exist.

---

## Limitations

- The dataset is synthetic; the model has not been validated against
  real production traffic.
- Isolation Forest is retrained on every upload rather than persisted
  and reused — fine for this dataset's size, but wouldn't scale to
  continuous streaming logs without changes.
- Root cause rules cover the 5 incident categories in the sample
  dataset; a real system would need a larger, evolving rule set (or a
  supervised model trained on confirmed past incidents).
- Incident grouping uses a single fixed time-gap threshold (60s); a
  production system might tune this per service or incident type.
- No authentication — this is a demo tool, not a multi-tenant
  production service.

## Future Improvements

- Persist the trained Isolation Forest model instead of refitting on
  every upload.
- Let users provide feedback on root-cause accuracy to refine the
  rules over time.
- Support streaming/incremental log ingestion instead of full-file
  upload.
- Add per-service or per-incident-type configurable thresholds.

---

## Project Structure

```
ai-production-incident-investigator/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── routes/
│   │   │   ├── logs.py
│   │   │   └── incidents.py
│   │   └── services/
│   │       ├── log_parser.py
│   │       ├── anomaly_detector.py
│   │       ├── incident_detector.py
│   │       ├── timeline.py
│   │       ├── root_cause.py
│   │       ├── severity.py
│   │       ├── remediation.py
│   │       ├── pipeline.py
│   │       ├── ai_summary.py
│   │       └── report.py
│   ├── tests/
│   │   ├── test_parser.py
│   │   ├── test_anomaly.py
│   │   ├── test_incidents.py
│   │   └── test_root_cause.py
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/api.js
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── data/
│   ├── generate_data.py
│   └── production_logs.csv
├── .env.example
└── README.md
```
