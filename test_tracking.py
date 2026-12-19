import unittest

import numpy as np
import pandas as pd

import experiment_runs as er
import tracking as tr


class TestTracking(unittest.TestCase):
    def test_metrics(self):
        data = pd.DataFrame({"player_id": range(30), "success": np.arange(30) < 10})
        scores = data.success.to_numpy(dtype=float)
        metrics = er.measure(data, scores)
        self.assertEqual(metrics["precision_at_20"], 0.5)
        self.assertEqual(metrics["hits"], 10)
        self.assertEqual(metrics["brier"], 0)
        self.assertEqual(set(metrics), set(er.NAMES.values()))

    def test_aggregation(self):
        a = {v: 0.2 for v in er.NAMES.values()}
        other = {v: 0.6 for v in er.NAMES.values()}
        a["hits"] = 4
        other["hits"] = 12
        result = er.aggregate([a, other])
        self.assertEqual(result["hits"], 16)
        self.assertAlmostEqual(result["precision_at_20"], 0.4)

    def test_fingerprint(self):
        meta = er.manifest({"players": "v1"}, "Sport", ["age", "minutes"])
        key = er.fingerprint(meta)
        self.assertEqual(key, er.fingerprint(dict(reversed(list(meta.items())))))
        self.assertNotEqual(
            key, er.fingerprint({**meta, "columns": ["minutes", "age"]})
        )
        self.assertNotEqual(key, er.fingerprint({**meta, "sources": {"players": "v2"}}))

    def test_no_tracking_outside_project(self):
        self.assertTrue(tr.STORE.is_relative_to(tr.ROOT))
        self.assertEqual(tr.URI, "sqlite:///" + (tr.STORE / "scout.db").as_posix())
