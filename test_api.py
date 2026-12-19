import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from api import create_app
from inference import predict, publish


class ServiceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "current.json"
        self.client = TestClient(create_app(self.path))
        self.addCleanup(self.client.close)
        spec = {"mean": 45, "scale": 10, "weight": 1, "median": 50}
        model = {
            "uri": "models:/Test/1",
            "features": {"average": spec},
            "intercept": 0.0,
            "run_id": "abc",
            "validation": {},
        }
        players = [
            {
                "player_id": i,
                "name": "Joueur " + str(i),
                "position": "Défenseur",
                "club": "Équipe",
                "league": "France",
                "inputs": {"minutes": 400, "age": 19, "average": 40 if i == 1 else 50},
            }
            for i in [1, 2, 3]
        ]
        self.bundle = {
            "schema": 1,
            "season": 2025,
            "target_season": 2027,
            "threshold": 1500,
            "created_at": "test",
            "models": dict.fromkeys(["application", "sport", "marche"], model),
            "players": players,
        }
        self.profile = {
            "age": 19,
            "minutes": 400,
            "apps": 10,
            "recent": 190,
            "goals": 1,
            "assists": 2,
            "long_games": 3,
        }

    def test_not_ready(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(self.client.get("/ready").status_code, 503)
        self.path.write_text("broken")
        self.assertEqual(self.client.get("/v1/players").status_code, 503)

    def test_search_and_order(self):
        publish(self.bundle, self.path)
        r = self.client.get(
            "/v1/players?position=defenseur&q=equipe&limit=1&offset=1"
        ).json()
        self.assertEqual(r["total"], 3)
        self.assertEqual(r["players"][0]["player_id"], 3)
        self.assertEqual(self.client.get("/v1/players/21").status_code, 404)
        self.assertEqual(self.client.get("/v1/players?model=nope").status_code, 422)
        self.assertEqual(self.client.get("/v1/players?limit=101").status_code, 422)

    def test_validation(self):
        publish(self.bundle, self.path)
        for change in (
            {"age": 22},
            {"recent": 401},
            {"long_games": 11},
            {"apps": 3},
            {"goals": -1},
            {"success": 1},
            {"age": "19"},
        ):
            self.assertEqual(
                self.client.post("/v1/predict", json=self.profile | change).status_code,
                422,
            )

    def test_explanations(self):
        publish(self.bundle, self.path)
        result = self.client.post("/v1/predict", json=self.profile).json()
        self.assertEqual(result, self.client.get("/v1/players/1/explanation").json())
        self.assertAlmostEqual(result["probability"], 1 / (1 + math.exp(0.5)))
        missing = predict(self.bundle["models"]["sport"], {"average": None})
        self.assertEqual(missing["contributions"]["average"], 0.5)

    def test_atomic_refresh(self):
        publish(self.bundle, self.path)
        self.assertEqual(self.client.get("/ready").json()["players"], 3)
        with self.assertRaises(ValueError):
            publish({"bad": float("nan")}, self.path)
        self.assertEqual(self.client.get("/ready").json()["players"], 3)
        self.bundle["players"].pop()
        publish(self.bundle, self.path)
        self.assertEqual(self.client.get("/ready").json()["players"], 2)
