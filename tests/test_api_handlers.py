import unittest

from nba_localizer.api import build_career_response, build_player_response


class ApiHandlerTests(unittest.TestCase):
    def test_build_player_response_returns_none_for_missing_player(self):
        self.assertIsNone(build_player_response(None))

    def test_build_career_response_returns_empty_list_for_no_rows(self):
        self.assertEqual(build_career_response([]), [])

    def test_build_career_response_preserves_rows(self):
        rows = [{"player_id": 203999, "season_id": "2023-24", "pts": 2085}]

        self.assertEqual(build_career_response(rows), rows)


if __name__ == "__main__":
    unittest.main()
