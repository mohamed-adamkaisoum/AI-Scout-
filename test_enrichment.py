import unittest
import pandas as pd
import enrichment as e


class TestEnrichment(unittest.TestCase):
    def test_lists(self):
        d = e.finalists()
        self.assertEqual(
            d.groupby("season").size().to_dict(), dict.fromkeys(range(2018, 2022), 20)
        )
        self.assertEqual(d.player_id.nunique(), 64)

    def test_missing_seasons(self):
        first = pd.DataFrame({"player_id": [1, 2, 3], "season": [2018] * 3})
        stats = pd.DataFrame(
            [
                (1, 2019, 1500),
                (1, 2022, 1500),
                (2, 2019, 500),
                (2, 2020, 500),
                (2, 2021, 500),
                (3, 2020, 2000),
                (3, 2023, 3000),
            ],
            columns=e.KEY + ["minutes"],
        )
        outcome = e.trajectories(first, stats, 2022)
        self.assertEqual(
            outcome.status.tolist(), ["Seuil atteint", "Sous le seuil", "Indéterminé"]
        )
        with self.assertRaises(ValueError):
            e.trajectories(first, stats, 2021)

    def test_lineups(self):
        import io

        games = pd.DataFrame({"game_id": [1, 2], "season": [2020, 2020]})
        raw = pd.DataFrame(
            {
                "game_id": [1] * 24 + [2],
                "player_id": list(range(24)) + [0],
                "position": "Midfield",
                "date": "2021-04-01",
                "team_captain": 0,
                "type": ["starting_lineup"] * 22 + ["substitutes"] * 3,
            }
        )
        matches = pd.DataFrame(
            {"game_id": [1, 1], "player_id": [0, 22], "minutes_played": [70, 20]}
        )
        out, audit = e.sheets(games, matches, io.StringIO(raw.to_csv(index=False)))
        self.assertEqual(audit.loc[2020, "sum"], 1)
        out = out.set_index("player_id")
        self.assertEqual(out.at[0, "late_start_share"], 1)
        self.assertEqual(out.at[22, "bench_entries"], 1)
        self.assertEqual(out.at[23, "unused_share"], 1)
