from __future__ import annotations

from typing import Any

from nba_localizer.config import Settings
from nba_localizer.db import create_engine_from_settings
from nba_localizer.repository import get_player, get_player_career, list_players


def build_player_response(player: dict[str, Any] | None) -> dict[str, Any] | None:
    return player


def build_career_response(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return rows


def create_app():
    try:
        from fastapi import Depends, FastAPI, HTTPException, Query
        from sqlalchemy import text
        from sqlalchemy.orm import Session
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "FastAPI and SQLAlchemy are required. Install project dependencies with "
            "`python -m pip install -e .[dev]`."
        ) from exc

    settings = Settings.from_env()
    engine = create_engine_from_settings(settings)
    app = FastAPI(title="NBA Localizer API", version="0.1.0")

    def get_session():
        with Session(engine) as session:
            yield session

    @app.get("/health")
    def health(session=Depends(get_session)):
        session.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}

    @app.get("/players")
    def players(
        search: str | None = None,
        active_only: bool | None = Query(default=None),
        session=Depends(get_session),
    ):
        return list_players(session, settings.db_schema, search=search, active_only=active_only)

    @app.get("/players/{player_id}")
    def player(player_id: int, session=Depends(get_session)):
        response = build_player_response(get_player(session, settings.db_schema, player_id))
        if response is None:
            raise HTTPException(status_code=404, detail="Player not found")
        return response

    @app.get("/players/{player_id}/career")
    def player_career(player_id: int, session=Depends(get_session)):
        return build_career_response(get_player_career(session, settings.db_schema, player_id))

    return app


class _LazyApp:
    def __init__(self):
        self._app = None

    async def __call__(self, scope, receive, send):
        if self._app is None:
            self._app = create_app()
        await self._app(scope, receive, send)


app = _LazyApp()
