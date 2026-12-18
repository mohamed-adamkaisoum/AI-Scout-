import unittest
import pandas as pd
import position_models as pm


class TestPositions(unittest.TestCase):
    def test_rank_budget(self):
        df = pd.DataFrame({"score": [0.2, 0.6, 0.6], "player_id": [1, 3, 2]})
        self.assertEqual(pm.ranked(df, 2).player_id.tolist(), [2, 3])
        with self.assertRaises(ValueError):
            pm.ranked(df, 4)

    def test_embargo(self):
        with self.assertRaises(ValueError):
            pm.forecast(
                pd.DataFrame({"season": [2020]}), pd.DataFrame({"season": [2021]}), []
            )

    def test_role_columns(self):
        for names in pm.ROLES.values():
            self.assertEqual(len(set(names)), 5)
            self.assertTrue({m + "90_pct" for m in names}.issubset(pm.RANKS))

    def test_budgets_and_consistent_scores(self):
        df = pd.DataFrame(
            {
                "player_id": range(30),
                "season": 2023,
                "scenario": "Sport",
                "role": ["DF", "FW", "MF"] * 10,
                "success": [True, False] * 15,
            }
        )
        for col in ["Global", "Global + poste", "Séparé", "Spécialisé"]:
            df[col] = df.success.astype(float)
        table = pm.score_lists(df)
        self.assertEqual(len(table), 16)
        self.assertTrue(table.loc[table.role == "Tous", "hits"].eq(15).all())
        self.assertTrue(table.loc[table.role != "Tous", "hits"].eq(5).all())
        df.loc[1, "Global"] = float("nan")
        with self.assertRaises(ValueError):
            pm.score_lists(df)
