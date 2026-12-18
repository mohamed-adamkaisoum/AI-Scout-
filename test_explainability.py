import unittest
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from scipy.special import expit
import benchmark as b
import explainability as x


class TestExplanations(unittest.TestCase):
    def setUp(self):
        self.history = pd.DataFrame(
            {
                "season": 2019,
                "minutes": np.arange(150, dtype=float),
                "success": np.arange(150) > 80,
            }
        )
        self.history.loc[0, "minutes"] = np.nan
        self.cols = ["minutes"]
        self.pipe = b.fit_model(LogisticRegression(), self.history, self.cols)
        self.test = pd.DataFrame({"season": 2021, "minutes": [12.0, np.nan, 130.0]})

    def test_imputation_and_full_background(self):
        ex = x.explain(self.pipe, self.history, self.test, self.cols)
        self.assertAlmostEqual(ex.data[1, 0], self.history.minutes.median())
        self.assertAlmostEqual(ex.base_values[0], self.pipe[-1].intercept_[0])
        np.testing.assert_allclose(
            expit(ex.base_values + ex.values.sum(axis=1)),
            self.pipe.predict_proba(self.test[self.cols])[:, 1],
        )

    def test_temporal_guard(self):
        with self.assertRaises(ValueError):
            x.explain(self.pipe, self.history, self.test.assign(season=2020), self.cols)

    def test_top_k(self):
        df = pd.DataFrame(
            {
                "season": 2021,
                "scenario": "Sport",
                "player_id": [2, 1, 3, 4],
                "score": [0.6, 0.6, 0.6, 0.3],
                "success": [False, True, True, False],
            }
        )
        self.assertEqual(x.classify(df, 2).case.tolist(), ["VP", "FP", "FN", "VN"])
        with self.assertRaises(ValueError):
            x.classify(df, 5)
