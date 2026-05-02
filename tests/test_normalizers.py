import unittest

import pandas as pd

from nba_localizer.normalizers import normalize_career_dataframe, normalize_players


class NormalizerTests(unittest.TestCase):
    def test_normalize_players_maps_static_nba_api_shape(self):
        rows = [
            {
                "id": 203999,
                "full_name": "Nikola Jokic",
                "first_name": "Nikola",
                "last_name": "Jokic",
                "is_active": True,
            }
        ]

        normalized = normalize_players(rows)

        self.assertEqual(
            normalized,
            [
                {
                    "player_id": 203999,
                    "full_name": "Nikola Jokic",
                    "first_name": "Nikola",
                    "last_name": "Jokic",
                    "is_active": True,
                }
            ],
        )

    def test_normalize_career_dataframe_uses_snake_case_and_required_core_columns(self):
        frame = pd.DataFrame(
            [
                {
                    "PLAYER_ID": 203999,
                    "SEASON_ID": "2023-24",
                    "LEAGUE_ID": "00",
                    "TEAM_ID": 1610612743,
                    "TEAM_ABBREVIATION": "DEN",
                    "PLAYER_AGE": 29.0,
                    "GP": 79,
                    "GS": 79,
                    "MIN": 2737.0,
                    "FGM": 822,
                    "FGA": 1411,
                    "FG_PCT": 0.583,
                    "FG3M": 83,
                    "FG3A": 231,
                    "FG3_PCT": 0.359,
                    "FTM": 358,
                    "FTA": 438,
                    "FT_PCT": 0.817,
                    "OREB": 223,
                    "DREB": 753,
                    "REB": 976,
                    "AST": 708,
                    "STL": 108,
                    "BLK": 68,
                    "TOV": 237,
                    "PF": 194,
                    "PTS": 2085,
                }
            ]
        )

        normalized = normalize_career_dataframe(frame)

        self.assertEqual(normalized[0]["player_id"], 203999)
        self.assertEqual(normalized[0]["season_id"], "2023-24")
        self.assertEqual(normalized[0]["team_id"], 1610612743)
        self.assertEqual(normalized[0]["team_abbreviation"], "DEN")
        self.assertEqual(normalized[0]["fg_pct"], 0.583)
        self.assertNotIn("PLAYER_ID", normalized[0])


if __name__ == "__main__":
    unittest.main()
