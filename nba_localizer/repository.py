from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any


CAREER_COLUMNS = [
    "player_id",
    "season_id",
    "league_id",
    "team_id",
    "team_abbreviation",
    "player_age",
    "gp",
    "gs",
    "min",
    "fgm",
    "fga",
    "fg_pct",
    "fg3m",
    "fg3a",
    "fg3_pct",
    "ftm",
    "fta",
    "ft_pct",
    "oreb",
    "dreb",
    "reb",
    "ast",
    "stl",
    "blk",
    "tov",
    "pf",
    "pts",
]


def _text(sql: str):
    try:
        from sqlalchemy import text

        return text(sql)
    except ModuleNotFoundError:
        return sql


def _schema_name(schema: str) -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", schema):
        raise ValueError(f"Invalid PostgreSQL schema name: {schema!r}")
    return schema


def init_schema(session: Any, schema: str) -> None:
    schema = _schema_name(schema)
    session.execute(_text(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
    session.execute(
        _text(
            f"""
            CREATE TABLE IF NOT EXISTS {schema}.players (
                player_id BIGINT PRIMARY KEY,
                full_name TEXT NOT NULL,
                first_name TEXT,
                last_name TEXT,
                is_active BOOLEAN NOT NULL DEFAULT FALSE,
                last_synced_at TIMESTAMPTZ NOT NULL
            )
            """
        )
    )
    session.execute(
        _text(
            f"""
            CREATE TABLE IF NOT EXISTS {schema}.player_career_regular_season (
                player_id BIGINT NOT NULL,
                season_id TEXT NOT NULL,
                league_id TEXT,
                team_id BIGINT NOT NULL,
                team_abbreviation TEXT,
                player_age NUMERIC,
                gp INTEGER,
                gs INTEGER,
                min NUMERIC,
                fgm INTEGER,
                fga INTEGER,
                fg_pct NUMERIC,
                fg3m INTEGER,
                fg3a INTEGER,
                fg3_pct NUMERIC,
                ftm INTEGER,
                fta INTEGER,
                ft_pct NUMERIC,
                oreb INTEGER,
                dreb INTEGER,
                reb INTEGER,
                ast INTEGER,
                stl INTEGER,
                blk INTEGER,
                tov INTEGER,
                pf INTEGER,
                pts INTEGER,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                PRIMARY KEY (player_id, season_id, team_id),
                FOREIGN KEY (player_id) REFERENCES {schema}.players(player_id)
            )
            """
        )
    )
    session.execute(
        _text(
            f"""
            CREATE TABLE IF NOT EXISTS {schema}.sync_runs (
                id BIGSERIAL PRIMARY KEY,
                task_name TEXT NOT NULL,
                status TEXT NOT NULL,
                started_at TIMESTAMPTZ NOT NULL,
                finished_at TIMESTAMPTZ,
                success_count INTEGER NOT NULL DEFAULT 0,
                failure_count INTEGER NOT NULL DEFAULT 0,
                error_summary TEXT
            )
            """
        )
    )


def upsert_player_rows(
    session: Any,
    schema: str,
    rows: list[dict[str, Any]],
    synced_at: datetime | None = None,
) -> int:
    if not rows:
        return 0
    schema = _schema_name(schema)
    synced_at = synced_at or datetime.now(UTC)
    params = [{**row, "last_synced_at": synced_at} for row in rows]
    session.execute(
        _text(
            f"""
            INSERT INTO {schema}.players (
                player_id, full_name, first_name, last_name, is_active, last_synced_at
            )
            VALUES (
                :player_id, :full_name, :first_name, :last_name, :is_active, :last_synced_at
            )
            ON CONFLICT (player_id) DO UPDATE SET
                full_name = EXCLUDED.full_name,
                first_name = EXCLUDED.first_name,
                last_name = EXCLUDED.last_name,
                is_active = EXCLUDED.is_active,
                last_synced_at = EXCLUDED.last_synced_at
            """
        ),
        params,
    )
    return len(rows)


def upsert_career_rows(session: Any, schema: str, rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0
    schema = _schema_name(schema)
    params = [{column: row.get(column) for column in CAREER_COLUMNS} for row in rows]
    columns = ", ".join(CAREER_COLUMNS)
    values = ", ".join(f":{column}" for column in CAREER_COLUMNS)
    update_columns = [column for column in CAREER_COLUMNS if column not in {"player_id", "season_id", "team_id"}]
    updates = ", ".join(f"{column} = EXCLUDED.{column}" for column in update_columns)
    session.execute(
        _text(
            f"""
            INSERT INTO {schema}.player_career_regular_season ({columns})
            VALUES ({values})
            ON CONFLICT (player_id, season_id, team_id) DO UPDATE SET
                {updates},
                updated_at = NOW()
            """
        ),
        params,
    )
    return len(rows)


def record_sync_run(
    session: Any,
    schema: str,
    task_name: str,
    status: str,
    started_at: datetime,
    finished_at: datetime | None,
    success_count: int = 0,
    failure_count: int = 0,
    error_summary: str | None = None,
) -> None:
    schema = _schema_name(schema)
    session.execute(
        _text(
            f"""
            INSERT INTO {schema}.sync_runs (
                task_name,
                status,
                started_at,
                finished_at,
                success_count,
                failure_count,
                error_summary
            )
            VALUES (
                :task_name,
                :status,
                :started_at,
                :finished_at,
                :success_count,
                :failure_count,
                :error_summary
            )
            """
        ),
        {
            "task_name": task_name,
            "status": status,
            "started_at": started_at,
            "finished_at": finished_at,
            "success_count": success_count,
            "failure_count": failure_count,
            "error_summary": error_summary,
        },
    )


def list_players(
    session: Any,
    schema: str,
    search: str | None = None,
    active_only: bool | None = None,
) -> list[dict[str, Any]]:
    schema = _schema_name(schema)
    conditions = []
    params: dict[str, Any] = {}
    if search:
        conditions.append("full_name ILIKE :search")
        params["search"] = f"%{search}%"
    if active_only is not None:
        conditions.append("is_active = :active_only")
        params["active_only"] = active_only
    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    result = session.execute(
        _text(
            f"""
            SELECT player_id, full_name, first_name, last_name, is_active, last_synced_at
            FROM {schema}.players
            {where_clause}
            ORDER BY full_name
            LIMIT 200
            """
        ),
        params,
    )
    return [dict(row) for row in result.mappings().all()]


def get_player(session: Any, schema: str, player_id: int) -> dict[str, Any] | None:
    schema = _schema_name(schema)
    result = session.execute(
        _text(
            f"""
            SELECT player_id, full_name, first_name, last_name, is_active, last_synced_at
            FROM {schema}.players
            WHERE player_id = :player_id
            """
        ),
        {"player_id": player_id},
    )
    row = result.mappings().first()
    return dict(row) if row else None


def get_player_career(session: Any, schema: str, player_id: int) -> list[dict[str, Any]]:
    schema = _schema_name(schema)
    result = session.execute(
        _text(
            f"""
            SELECT {", ".join(CAREER_COLUMNS)}, updated_at
            FROM {schema}.player_career_regular_season
            WHERE player_id = :player_id
            ORDER BY season_id, team_id
            """
        ),
        {"player_id": player_id},
    )
    return [dict(row) for row in result.mappings().all()]
