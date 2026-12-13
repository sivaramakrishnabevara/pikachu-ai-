"""
PIKACHU AI — Local MySQL Database Engine & Session Management
Uses SQLAlchemy 2.0 + PyMySQL with utf8mb4 and UTC timestamps.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


_engine = None
_SessionLocal = None


def get_engine():
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_engine(
            settings.mysql_url,
            pool_pre_ping=True,
            pool_recycle=3600,
            pool_size=5,
            max_overflow=10,
            echo=False,
        )
    return _engine


def get_session_factory():
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    factory = get_session_factory()
    db = factory()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def db_session() -> Generator[Session, None, None]:
    factory = get_session_factory()
    db = factory()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def check_mysql_health() -> dict:
    try:
        engine = get_engine()
        with engine.connect() as conn:
            row = conn.execute(text("SELECT VERSION() AS ver, DATABASE() AS db")).mappings().first()
            return {
                "connected": True,
                "version": row["ver"] if row else "unknown",
                "database": row["db"] if row else get_settings().mysql_database,
                "error": None,
            }
    except Exception as exc:
        return {
            "connected": False,
            "version": None,
            "database": get_settings().mysql_database,
            "error": str(exc),
        }
