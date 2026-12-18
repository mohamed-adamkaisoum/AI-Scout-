import unittest
import numpy as np
import pandas as pd
import benchmark as b


class TestBenchmark(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame(
            {
                "season": np.repeat([2019, 2020, 2021], 25),
                "player_id": list(range(25)) * 3,
                "success": [True] * 10
                + [False] * 15
                + [True] * 10
                + [False] * 15
                + [True] * 10
                + [False] * 15,
            }
        )

    def test_embargo(self):
        learn, test = b.split(self.data, 2021)
        self.assertEqual(set(learn.season), {2019})
        self.assertEqual(set(test.season), {2021})

    def test_perfect_classifier(self):
        _, test = b.split(self.data, 2021)
        r = b.evaluate(test, test.success.astype(float))
        self.assertEqual(r["P@20"], 0.5)
        self.assertEqual(r["R@20"], 1)
        self.assertEqual(r["PR AUC"], 1)
        self.assertEqual(r["Brier"], 0)

    def test_tied_scores(self):
        test = self.data.iloc[:25].iloc[::-1]
        self.assertEqual(b.hits(test, np.ones(25)), 10)

    def test_guardrails(self):
        with self.assertRaises(ValueError):
            b.fit_model(None, self.data, ["future"])
        with self.assertRaises(ValueError):
            b.evaluate(self.data, np.repeat(1.1, len(self.data)))
        with self.assertRaises(ValueError):
            b.labeled_panel(self.data.iloc[1:][b.KEY], self.data)
