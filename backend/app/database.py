"""
SQLAlchemy engine + session setup.

Kept intentionally simple: one SQLite file, one engine, one
sessionmaker. No connection pooling config, no async engine -
this project doesn't need it and it would just add surface area
that's hard to explain in an interview.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Resolve the DB path relative to this file so it works no matter
# where the app is launched from.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # backend/
DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data")
os.makedirs(DATA_DIR, exist_ok=True)

DATABASE_URL = os.getenv(
    "DATABASE_URL", f"sqlite:///{os.path.join(DATA_DIR, 'incidents.db')}"
)

# check_same_thread=False is required for SQLite when used with
# FastAPI's threaded request handling.
engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and closes it after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables. Safe to call multiple times (no-op if they exist)."""
    import app.models  # noqa: F401 (ensures models are registered on Base)

    Base.metadata.create_all(bind=engine)
