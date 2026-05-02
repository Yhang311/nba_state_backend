# NBA Localizer

Localizes selected `nba_api` data into PostgreSQL and exposes read-only APIs for a display platform.

## Setup

Install dependencies into your Python environment:

```powershell
python -m pip install -e .[dev]
```

Create a local `.env` from `.env.example` and set `NBA_DB_PASSWORD`.

## Commands

```powershell
python -m nba_localizer.cli init-db
python -m nba_localizer.cli sync-players
python -m nba_localizer.cli sync-career --player-id 203999
python -m nba_localizer.cli sync-career-batch --file players.txt
python -m uvicorn nba_localizer.api:app --reload
```

## API

- `GET /health`
- `GET /players?search=Jokic&active_only=true`
- `GET /players/{player_id}`
- `GET /players/{player_id}/career`
