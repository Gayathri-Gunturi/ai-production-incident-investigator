"""
FastAPI application entrypoint.

Wires up CORS (for the local Vite dev server), the database, and the
two route modules. Swagger docs are automatically available at /docs.
"""

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routes import logs, incidents

app = FastAPI(
    title="AI Production Incident Investigator",
    description="AI-assisted production monitoring and incident investigation.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok"}


app.include_router(logs.router)
app.include_router(incidents.router)
