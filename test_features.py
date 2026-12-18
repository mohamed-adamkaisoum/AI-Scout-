import unittest
import pandas as pd
import features as f


class TestFeatures(unittest.TestCase):
    def test_valuation_cutoffs(self):
        data = pd.DataFrame(
            {
                "season": [2024, 2024],
                "player_id": [1, 2],
                "deadline": pd.to_datetime(["2025-06-30"] * 2),
            }
        )
        quotes = pd.DataFrame(
            {
                "player_id": [1, 1, 1, 2],
                "date": ["2024-06-30", "2025-06-30", "2025-07-01", "2024-06-30"],
                "market_value_in_eur": [10, 20, 100, 5],
            }
        )
        out = f.market(data, quotes)
        self.assertEqual(out.price_0.iloc[0], 20)
        self.assertEqual(out.price_1.iloc[0], 10)
        self.assertTrue(pd.isna(out.price_0.iloc[1]))
        self.assertEqual(out.quote_missing.iloc[1], 1)

    def test_missing_year_is_not_previous_observation(self):
        stats = pd.DataFrame(
            {
                "player_id": [1] * 3,
                "season": [2018, 2020, 2021],
                "minutes": [200, 600, 1800],
                "apps": [4, 9, 30],
            }
        )
        row = f.history(stats.iloc[[1]], stats).iloc[0]
        self.assertTrue(pd.isna(row.minutes_lag1))
        self.assertTrue(pd.isna(row.minutes_change))
        self.assertEqual(row.minutes_lag2, 200)
        self.assertEqual(row.prior_minutes, 200)

    def test_extended_calendar_and_zero_months(self):
        matches = pd.DataFrame(
            {
                "player_id": [1, 1],
                "season": [2019] * 2,
                "minutes_played": [30, 90],
                "date": ["2019-07-15", "2020-08-02"],
            }
        )
        cohort = pd.DataFrame(
            {
                "player_id": [1],
                "season": [2019],
                "minutes": [120],
                "apps": [2],
                "long_games": [1],
            }
        )
        row = f.usage(matches, cohort).iloc[0]
        self.assertAlmostEqual(row.active_share, 2 / 14)
        self.assertEqual(row.last_90_share, 0.75)
        self.assertGreater(row.monthly_slope, 0)
        self.assertEqual(row.days_since_game, 0)

    def test_small_peer_group_and_shrinkage(self):
        cohort = pd.DataFrame(
            {
                "season": [2025] * 2,
                "minutes": [270, 900],
                "goals": [3, 0],
                "assists": [0, 0],
                "age": [19, 19],
                "position": ["A", "A"],
            }
        )
        out = f.production(cohort)
        self.assertTrue(out[f.ROLE].isna().all().all())
        self.assertLess(out.involvement90_smoothed.iloc[0], 1)
        self.assertGreater(out.involvement90_smoothed.iloc[1], 0)
