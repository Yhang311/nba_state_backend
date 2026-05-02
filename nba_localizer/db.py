from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from nba_localizer.config import Settings


def _require_sqlalchemy():
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session, sessionmaker
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "SQLAlchemy and psycopg are required. Install project dependencies with "
            "`python -m pip install -e .[dev]`."
        ) from exc
    return create_engine, Session, sessionmaker


def create_engine_from_settings(settings: Settings | None = None):
    settings = settings or Settings.from_env()
    create_engine, _, _ = _require_sqlalchemy()
    return create_engine(settings.database_url, pool_pre_ping=True)


def create_session_factory(settings: Settings | None = None):
    settings = settings or Settings.from_env()
    _, _, sessionmaker = _require_sqlalchemy()
    engine = create_engine_from_settings(settings)
    return sessionmaker(bind=engine, expire_on_commit=False)


@contextmanager
def session_scope(settings: Settings | None = None) -> Iterator[object]:
    _, Session, _ = _require_sqlalchemy()
    engine = create_engine_from_settings(settings)
    with Session(engine) as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
