from __future__ import annotations

import argparse

from nba_localizer.config import Settings
from nba_localizer.sync import (
    initialize_database,
    read_player_ids,
    sync_all_player_careers,
    sync_player_career,
    sync_player_career_batch,
    sync_players,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Localize selected NBA data into PostgreSQL.")
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("init-db", help="Create PostgreSQL schema and tables.")
    subcommands.add_parser("sync-players", help="Import or update the local player directory.")
    career = subcommands.add_parser("sync-career", help="Sync one player's career stats.")
    career.add_argument("--player-id", type=int, required=True)
    batch = subcommands.add_parser("sync-career-batch", help="Sync career stats for player IDs from a file.")
    batch.add_argument("--file", required=True)
    subcommands.add_parser("sync-career-all", help="Sync career stats for every player in the database.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    settings = Settings.from_env()
    if args.command == "init-db":
        initialize_database(settings)
        print("Database schema initialized.")
    elif args.command == "sync-players":
        count = sync_players(settings)
        print(f"Synced {count} players.")
    elif args.command == "sync-career":
        count = sync_player_career(args.player_id, settings)
        print(f"Synced {count} career rows for player {args.player_id}.")
    elif args.command == "sync-career-batch":
        success, failure = sync_player_career_batch(read_player_ids(args.file), settings)
        print(f"Career batch complete: {success} succeeded, {failure} failed.")
    elif args.command == "sync-career-all":
        success, failure = sync_all_player_careers(settings)
        print(f"Career sync complete: {success} succeeded, {failure} failed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
