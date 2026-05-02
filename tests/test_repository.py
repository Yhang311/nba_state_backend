import unittest
from datetime import UTC, datetime

from nba_localizer.repository import (
    record_sync_run,
    upsert_career_rows,
    upsert_player_rows,
)


class FakeSession:
    def __init__(self):
        self.executed = []

    def execute(self, statement, params=None):
        self.executed.append((str(statement), params))


class RepositoryTests(unittest.TestCase):
    def test_upsert_player_rows_uses_player_id_conflict_key(self):
        session = FakeSession()
        synced_at = datetime(2026, 5, 2, tzinfo=UTC)

        count = upsert_player_rows(
            session,
            "nba_data",
            [
                {
                    "player_id": 203999,
                    "full_name": "Nikola Jokic",
                    "first_name": "Nikola",
                    "last_name": "Jokic",
                    "is_active": True,
                }
            ],
            synced_at=synced_at,
        )

        self.assertEqual(count, 1)
        sql, params = session.executed[0]
        self.assertIn("ON CONFLICT (player_id)", sql)
        self.assertEqual(params[0]["player_id"], 203999)
        self.assertEqual(params[0]["last_synced_at"], synced_at)

    def test_upsert_career_rows_uses_compound_conflict_key(self):
        session = FakeSession()

        count = upsert_career_rows(
            session,
            "nba_data",
            [
                {
                    "player_id": 203999,
                    "season_id": "2023-24",
                    "team_id": 1610612743,
                    "team_abbreviation": "DEN",
                    "gp": 79,
                }
            ],
        )

        self.assertEqual(count, 1)
        sql, params = session.executed[0]
        self.assertIn("ON CONFLICT (player_id, season_id, team_id)", sql)
        self.assertEqual(params[0]["season_id"], "2023-24")

    def test_record_sync_run_inserts_audit_row_without_passwords(self):
        session = FakeSession()
        started_at = datetime(2026, 5, 2, 1, 0, tzinfo=UTC)
        finished_at = datetime(2026, 5, 2, 1, 1, tzinfo=UTC)

        record_sync_run(
            session,
            "nba_data",
            task_name="sync-players",
            status="success",
            started_at=started_at,
            finished_at=finished_at,
            success_count=1,
            failure_count=0,
            error_summary=None,
        )

        sql, params = session.executed[0]
        self.assertIn("INSERT INTO nba_data.sync_runs", sql)
        self.assertEqual(params["task_name"], "sync-players")
        self.assertNotIn("password", str(params).lower())


if __name__ == "__main__":
    unittest.main()
