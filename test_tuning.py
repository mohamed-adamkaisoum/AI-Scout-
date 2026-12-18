import unittest
import pandas as pd
import tuning as tune
from sklearn.linear_model import LogisticRegression


class TestOptuna(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame(
            [
                dict(season=y, player_id=i, success=i < 8, minutes=i)
                for y in range(2013, 2018)
                for i in range(25)
            ]
        )

    def test_forward_only(self):
        splits = tune.windows(self.data, 2019)
        self.assertEqual(len(splits), 3)
        for learn, test in splits:
            self.assertLessEqual(learn.season.max() + 2, test.season.min())
            self.assertLessEqual(test.season.max() + 2, 2019)

    def test_forbid_recent_outcomes(self):
        with self.assertRaises(ValueError):
            tune.windows(self.data, 2018)

    def test_objective(self):
        tune.optuna.logging.set_verbosity(tune.optuna.logging.WARNING)
        study = tune.search(
            self.data, 2019, ["minutes"], {"Logistique": LogisticRegression()}, trials=2
        )
        self.assertEqual(study.best_trial.user_attrs["hits"], 24)
        self.assertAlmostEqual(study.best_value, 24.1)
