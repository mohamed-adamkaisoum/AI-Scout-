import unittest
import numpy as np
import pandas as pd
import ranking as r


class RankingTests(unittest.TestCase):
    def sample(self, year):
        data = pd.DataFrame(
            dict(
                player_id=range(25),
                season=year,
                success=[True] * 5 + [False] * 20,
                scenario="Sport",
            )
        )
        for i, col in enumerate(r.BASE):
            data[col] = np.roll(np.arange(25), i)
        return data

    def test_ideal_and_ties(self):
        frame = self.sample(2021).iloc[::-1]
        scores = r.metrics(frame, np.ones(25))
        for k in (5, 10, 20):
            self.assertAlmostEqual(scores[f"NDCG@{k}"], 1)
        self.assertAlmostEqual(scores["AP@20"], 1)
        self.assertEqual(scores["hits"], 5)

    def test_irrelevant_first_twenty(self):
        frame = self.sample(2021)
        scores = r.metrics(frame, frame.player_id)
        self.assertEqual(scores["NDCG@20"], 0)
        self.assertEqual(scores["AP@20"], 0)

    def test_invalid_groups(self):
        frame = self.sample(2021)
        frame.loc[0, "season"] = 2020
        with self.assertRaises(ValueError):
            r.metrics(frame, frame.player_id)
        with self.assertRaises(ValueError):
            r.blend(self.sample(2020), self.sample(2021))

    def test_future_outcomes_do_not_change_earlier_ensembles(self):
        d = pd.concat([self.sample(y) for y in range(2019, 2024)], ignore_index=True)
        a, w = r.ensembles(d)
        d.loc[d.season >= 2021, "success"] = ~d.loc[d.season >= 2021, "success"]
        altered, weights = r.ensembles(d)
        pd.testing.assert_frame_equal(
            a.loc[a.season <= 2022, r.LEARNED],
            altered.loc[altered.season <= 2022, r.LEARNED],
        )
        pd.testing.assert_frame_equal(
            w[w.season <= 2022], weights[weights.season <= 2022]
        )
        self.assertTrue(a.loc[a.season == 2020, r.LEARNED].isna().all().all())
        self.assertTrue(a.loc[a.season > 2020, r.LEARNED].notna().all().all())
        np.testing.assert_allclose(w[r.BASE].sum(axis=1), 1)
