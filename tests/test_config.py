import os
import unittest
from unittest.mock import patch

from nba_localizer.config import Settings


class SettingsTests(unittest.TestCase):
    def test_loads_database_defaults_and_password_from_environment(self):
        with patch.dict(
            os.environ,
            {"NBA_DB_PASSWORD": "secret-value"},
            clear=True,
        ):
            settings = Settings.from_env()

        self.assertEqual(settings.db_host, "81.70.198.133")
        self.assertEqual(settings.db_port, 35432)
        self.assertEqual(settings.db_user, "postgres")
        self.assertEqual(settings.db_name, "nba_state")
        self.assertEqual(settings.db_schema, "nba_data")
        self.assertIn("postgresql+psycopg://postgres:secret-value@", settings.database_url)

    def test_repr_redacts_database_password(self):
        settings = Settings(db_password="very-secret")

        rendered = repr(settings)

        self.assertIn("db_password='***'", rendered)
        self.assertNotIn("very-secret", rendered)


if __name__ == "__main__":
    unittest.main()
