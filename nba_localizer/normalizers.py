from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

import pandas as pd


def to_snake_case(value: str) -> str:
    value = value.strip()
    value = re.sub(r"[^0-9A-Za-z]+", "_", value)
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", value)
    return value.strip("_").lower()


def _none_if_nan(value: Any) -> Any:
    if pd.isna(value):
        return None
    return value


def normalize_players(players: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized = []
    for player in players:
        normalized.append(
            {
                "player_id": int(player["id"]),
                "full_name": player.get("full_name"),
                "first_name": player.get("first_name"),
                "last_name": player.get("last_name"),
                "is_active": bool(player.get("is_active", False)),
            }
        )
    return normalized


def normalize_career_dataframe(frame: pd.DataFrame) -> list[dict[str, Any]]:
    renamed = frame.rename(columns={column: to_snake_case(column) for column in frame.columns})
    records = []
    for row in renamed.to_dict(orient="records"):
        records.append({key: _none_if_nan(value) for key, value in row.items()})
    return records
