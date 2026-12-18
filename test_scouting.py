import unittest
import pandas as pd
from scouting import shortlist, fit, vectors, nearest


class TestScouting(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame(
            dict(
                position=["Milieu"] * 4,
                club=["A", "B", "C", "A"],
                formation=["4-3-3"] * 4,
                minutes=[2200, 800, 800, 900],
                average=[65, 65, 65, 65],
                duration=[0.5] * 4,
                g90=[0] * 4,
                a90=[0] * 4,
                score=[None, 0.8, 0.3, 0.2],
                value=[40, 1, 5, None],
                **{"system_4-3-3": [1.0, 1.0, 0.0, 0.5]},
            )
        )

    def test_market_percentiles(self):
        young = shortlist(self.data)
        self.assertEqual(young.index.tolist(), [1, 2, 3])
        self.assertAlmostEqual(young.loc[1, "gap"], 50)
        self.assertTrue(pd.isna(young.loc[3, "gap"]))

    def test_constant_features(self):
        x = vectors(self.data)
        self.assertTrue((nearest(self.data, x, x.iloc[0]).similarity == 100).all())

    def test_formation_and_exclusion(self):
        result = fit(self.data, shortlist(self.data), "A")
        self.assertEqual(result.index.tolist(), [1, 2])
        self.assertEqual(result.fit.tolist(), [100, 80])

    def test_nearest_distance(self):
        self.data.loc[1, "average"] = 10
        x = vectors(self.data)
        result = nearest(self.data, x, x.iloc[0])
        self.assertEqual(result.index[-1], 1)
        self.assertTrue(result.similarity.between(0, 100).all())
