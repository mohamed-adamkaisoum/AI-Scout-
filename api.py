"""AI Scout local inference API."""

import json
import unicodedata
from threading import Lock
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from inference import LIVE, predict

Variant = Literal["application", "sport", "marche"]


class Candidate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        json_schema_extra={
            "examples": [
                {
                    "age": 18,
                    "minutes": 1323,
                    "apps": 26,
                    "goals": 2,
                    "assists": 2,
                    "recent": 776,
                    "long_games": 12,
                }
            ]
        },
    )
    age: int = Field(ge=18, le=21, description="Âge au 30 juin en fin de saison")
    minutes: int = Field(ge=270, le=1499)
    apps: int = Field(ge=1, description="Apparitions avec au moins une minute")
    goals: int = Field(ge=0, le=100)
    assists: int = Field(ge=0, le=100)
    recent: int = Field(ge=0, description="Minutes de mars à juin inclus")
    long_games: int = Field(ge=0, description="Matchs d’au moins 60 minutes")

    @model_validator(mode="after")
    def possible(self):
        short = self.apps - self.long_games
        if (
            short < 0
            or self.recent > self.minutes
            or not 60 * self.long_games + short
            <= self.minutes
            <= 90 * self.long_games + 59 * short
        ):
            raise ValueError(
                "Minutes incompatibles avec les apparitions ou les matchs longs"
            )
        return self


class Explanation(BaseModel):
    model_uri: str
    probability: float
    base_logit: float
    contributions: dict[str, float]
    imputed: list[str]


class Player(BaseModel):
    player_id: int
    name: str
    club: str
    league: str
    position: str
    age: int
    minutes: int
    rank: int
    probability: float


class Listing(BaseModel):
    total: int
    model_uri: str
    season: int
    target_season: int
    players: list[Player]


def explain(model, inputs):
    return Explanation(
        model_uri=model["uri"],
        **predict(model, inputs),
        imputed=[k for k in model["features"] if inputs[k] is None],
    )


def norm(s):
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", s.casefold())
        if not unicodedata.combining(c)
    )


class Catalog:
    def __init__(self, path):
        self.path = path
        self.lock = Lock()
        self.stamp = None

    def read(self):
        with self.lock:
            try:
                stat = self.path.stat()
                stamp = (stat.st_mtime_ns, stat.st_size, stat.st_ino)
                if stamp != self.stamp:
                    data = json.loads(self.path.read_bytes())
                    if data["schema"] != 1 or set(data["models"]) != {
                        "application",
                        "sport",
                        "marche",
                    }:
                        raise ValueError("Invalid release")
                    rows = data["players"]
                    index = {p["player_id"]: p for p in rows}
                    if not rows or len(index) != len(rows):
                        raise ValueError("Invalid player index")
                    rankings = {}
                    for name, model in data["models"].items():
                        scores = {
                            i: predict(model, p["inputs"])["probability"]
                            for i, p in index.items()
                        }
                        order = sorted(scores, key=lambda i: (-scores[i], i))
                        rankings[name] = [
                            Player(
                                **{
                                    k: index[i][k]
                                    for k in (
                                        "player_id",
                                        "name",
                                        "club",
                                        "league",
                                        "position",
                                    )
                                },
                                age=index[i]["inputs"]["age"],
                                minutes=index[i]["inputs"]["minutes"],
                                rank=n,
                                probability=scores[i],
                            )
                            for n, i in enumerate(order, 1)
                        ]
                    self.snapshot = (data, index, rankings)
                    self.stamp = stamp
                return self.snapshot
            except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as exc:
                raise HTTPException(
                    503, "Version indisponible. Exécuter pipeline.py."
                ) from exc


def create_app(path=LIVE):
    catalog = Catalog(path)
    api = FastAPI(
        title="AI Scout",
        version="1.0.0",
        description=(
            "Projection du seuil de 1 500 minutes en N+2 dans huit championnats. "
            "Probabilités entre 0 et 1. Les contributions au logit décrivent le modèle et ne sont pas causales."
        ),
    )

    @api.get("/", include_in_schema=False)
    def home():
        return RedirectResponse("/docs")

    @api.get("/health", tags=["Service"])
    def health():
        return {"status": "ok"}

    @api.get("/ready", tags=["Service"])
    def ready():
        data, index, _ = catalog.read()
        return {"status": "ready", "players": len(index), "release": data["created_at"]}

    @api.get("/v1/models", tags=["Modèles"])
    def models():
        data, _, _ = catalog.read()
        return {
            **{
                k: data[k]
                for k in ["season", "target_season", "threshold", "created_at"]
            },
            "models": {
                key: {
                    "features": list(m["features"]),
                    "uri": m["uri"],
                    "validation": m["validation"],
                    "run_id": m["run_id"],
                }
                for key, m in data["models"].items()
            },
        }

    @api.get("/v1/players", tags=["Recrutement"], response_model=Listing)
    def players(
        model: Variant = "application",
        q: str = Query("", max_length=80),
        league: str = Query("", max_length=60),
        position: str = Query("", max_length=40),
        max_age: int = Query(21, ge=18, le=21),
        limit: int = Query(20, ge=1, le=100),
        offset: int = Query(0, ge=0),
    ):
        """Chercher par nom ou club. Le rang reste celui de la cohorte entière."""
        data, _, rankings = catalog.read()
        term = norm(q.strip())
        selected = [
            p
            for p in rankings[model]
            if p.age <= max_age
            and (not league or norm(league) == norm(p.league))
            and (not position or norm(position) == norm(p.position))
            and (not term or term in norm(p.name + " " + p.club))
        ]
        return Listing(
            total=len(selected),
            model_uri=data["models"][model]["uri"],
            season=data["season"],
            target_season=data["target_season"],
            players=selected[offset : offset + limit],
        )

    @api.get("/v1/players/{player_id}", tags=["Recrutement"])
    def player(player_id: int):
        """Détail et rang global pour les trois variantes."""
        data, index, rankings = catalog.read()
        if player_id not in index:
            raise HTTPException(404, "Joueur absent de cette cohorte")
        return {
            **index[player_id],
            "season": data["season"],
            "target_season": data["target_season"],
            "models": {
                k: next(
                    {
                        "rank": p.rank,
                        "probability": p.probability,
                        "uri": data["models"][k]["uri"],
                    }
                    for p in rows
                    if p.player_id == player_id
                )
                for k, rows in rankings.items()
            },
        }

    @api.get(
        "/v1/players/{player_id}/explanation",
        tags=["Recrutement"],
        response_model=Explanation,
    )
    def explanation(player_id: int, model: Variant = "application"):
        """Décomposer le score en contributions additives sur l’échelle du logit."""
        data, index, _ = catalog.read()
        if player_id not in index:
            raise HTTPException(404, "Joueur absent de cette cohorte")
        return explain(data["models"][model], index[player_id]["inputs"])

    @api.post("/v1/predict", tags=["Modèles"], response_model=Explanation)
    def evaluate(profile: Candidate):
        """Évaluer sans sauvegarde un profil avec le modèle Application."""
        data, _, _ = catalog.read()
        return explain(
            data["models"]["application"],
            dict(**profile.model_dump(), average=profile.minutes / profile.apps),
        )

    return api


app = create_app()
