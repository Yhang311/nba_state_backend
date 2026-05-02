from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

from nba_api.stats.endpoints import playercareerstats
from nba_api.stats.static import players as static_players

from nba_localizer import normalizers
from nba_localizer.config import Settings
from nba_localizer.db import session_scope
from nba_localizer.repository import (
    init_schema,
    record_sync_run,
    upsert_career_rows,
    upsert_player_rows,
)


def initialize_database(settings: Settings | None = None) -> None:
    settings = settings or Settings.from_env()
    with session_scope(settings) as session:
        init_schema(session, settings.db_schema)


def sync_players(settings: Settings | None = None) -> int:
    settings = settings or Settings.from_env()
    started_at = utc_now()
    player_rows = normalizers.normalize_players(static_players.get_players())
    with session_scope(settings) as session:
        count = upsert_player_rows(session, settings.db_schema, player_rows)
        record_sync_run(
            session,
            settings.db_schema,
            task_name="sync-players",
            status="success",
            started_at=started_at,
            finished_at=utc_now(),
            success_count=count,
        )
        return count


def fetch_player_career_rows(player_id: int) -> list[dict]:
    career = playercareerstats.PlayerCareerStats(player_id=str(player_id))
    frame = career.season_totals_regular_season.get_data_frame()
    return normalizers.normalize_career_dataframe(frame)


def sync_player_career(player_id: int, settings: Settings | None = None) -> int:
    settings = settings or Settings.from_env()
    started_at = utc_now()
    rows = fetch_player_career_rows(player_id)
    with session_scope(settings) as session:
        count = upsert_career_rows(session, settings.db_schema, rows)
        record_sync_run(
            session,
            settings.db_schema,
            task_name="sync-career",
            status="success",
            started_at=started_at,
            finished_at=utc_now(),
            success_count=count,
        )
        return count


def read_player_ids(path: str | Path) -> list[int]:
    ids = []
    for raw_line in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        ids.append(int(line))
    return ids


def sync_player_career_batch(
    player_ids: Iterable[int],
    settings: Settings | None = None,
) -> tuple[int, int]:
    settings = settings or Settings.from_env()
    started_at = utc_now()
    success = 0
    failure = 0
    player_ids = list(player_ids)
    total = len(player_ids)
    for i, player_id in enumerate(player_ids, 1):
        try:
            sync_player_career(player_id, settings=settings)
            success += 1
        except Exception:
            failure += 1
        if i % 50 == 0 or i == total:
            print(f"  [{i}/{total}] success={success} failure={failure}")
    with session_scope(settings) as session:
        record_sync_run(
            session,
            settings.db_schema,
            task_name="sync-career-batch",
            status="success" if failure == 0 else "partial_failure",
            started_at=started_at,
            finished_at=utc_now(),
            success_count=success,
            failure_count=failure,
        )
    return success, failure


def sync_all_player_careers(settings: Settings | None = None) -> tuple[int, int]:
    settings = settings or Settings.from_env()
    with session_scope(settings) as session:
        from nba_localizer.repository import _text

        result = session.execute(
            _text(f"SELECT player_id FROM {settings.db_schema}.players ORDER BY player_id")
        )
        player_ids = [row[0] for row in result.fetchall()]
    print(f"Syncing career data for {len(player_ids)} players...")
    return sync_player_career_batch(player_ids, settings)


def utc_now() -> datetime:
    return datetime.now(UTC)
