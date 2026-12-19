"""Exercise the running service against a locally verified pipeline release."""

import json
import math

import requests

from inference import LIVE, predict

BASE = "http://127.0.0.1:8000"


def query(session, route, payload=None):
    response = session.request(
        "POST" if payload is not None else "GET", BASE + route, json=payload, timeout=10
    )
    response.raise_for_status()
    return response.json()


def check():
    bundle = json.loads(LIVE.read_bytes())
    rows = {p["player_id"]: p for p in bundle["players"]}
    with requests.Session() as session:
        assert query(session, "/ready")["release"] == bundle["created_at"]
        assert query(session, "/openapi.json")["info"]["title"] == "AI Scout"
        for key, model in bundle["models"].items():
            ranking = []
            for offset in range(0, len(rows), 100):
                ranking.extend(
                    query(
                        session, f"/v1/players?model={key}&limit=100&offset={offset}"
                    )["players"]
                )
            assert (
                len(ranking) == len(rows)
                and {p["player_id"] for p in ranking} == rows.keys()
            )
            assert [p["rank"] for p in ranking] == list(range(1, len(rows) + 1))
            assert ranking == sorted(
                ranking, key=lambda p: (-p["probability"], p["player_id"])
            )
            for row in ranking:
                pid = row["player_id"]
                expected = predict(model, rows[pid]["inputs"])
                assert abs(row["probability"] - expected["probability"]) < 1e-10
                if key == "application":
                    raw = {
                        k: int(v)
                        for k, v in rows[pid]["inputs"].items()
                        if k in model["features"] and k != "average"
                    }
                    result = query(session, "/v1/predict", raw)
                    assert abs(result["probability"] - expected["probability"]) < 1e-10
            top = ranking[0]
            route = "/v1/players/" + str(top["player_id"])
            assert query(session, route)["models"][key]["rank"] == 1
            effects = query(session, route + "/explanation?model=" + key)
            odds = effects["base_logit"] + sum(effects["contributions"].values())
            assert abs(1 / (1 + math.exp(-odds)) - top["probability"]) < 1e-10
            print(key, len(ranking), "verified")
        assert query(session, "/ready")["release"] == bundle["created_at"]


if __name__ == "__main__":
    check()
