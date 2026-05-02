from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote_plus


def _load_dotenv(path: Path = Path(".env")) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass
class Settings:
    db_host: str = "81.70.198.133"
    db_port: int = 35432
    db_user: str = "postgres"
    db_password: str = field(default="", repr=False)
    db_name: str = "nba_state"
    db_schema: str = "nba_data"

    @classmethod
    def from_env(cls) -> "Settings":
        _load_dotenv()
        return cls(
            db_host=os.getenv("NBA_DB_HOST", cls.db_host),
            db_port=int(os.getenv("NBA_DB_PORT", str(cls.db_port))),
            db_user=os.getenv("NBA_DB_USER", cls.db_user),
            db_password=os.getenv("NBA_DB_PASSWORD", ""),
            db_name=os.getenv("NBA_DB_NAME", cls.db_name),
            db_schema=os.getenv("NBA_DB_SCHEMA", cls.db_schema),
        )

    @property
    def database_url(self) -> str:
        password = quote_plus(self.db_password)
        return (
            f"postgresql+psycopg://{self.db_user}:{password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    def __repr__(self) -> str:
        return (
            "Settings("
            f"db_host={self.db_host!r}, "
            f"db_port={self.db_port!r}, "
            f"db_user={self.db_user!r}, "
            "db_password='***', "
            f"db_name={self.db_name!r}, "
            f"db_schema={self.db_schema!r})"
        )
