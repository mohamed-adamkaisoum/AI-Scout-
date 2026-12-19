"""Optional scouting routes on top of the inference API."""
import json
from functools import lru_cache

import pandas as pd
from fastapi import HTTPException

from api import app
from scouting import fit, nearest, shortlist, vectors


@lru_cache(maxsize=1)
def profiles():
    data = pd.read_csv("profiles.csv")
    photos = pd.read_csv("players.csv.gz", usecols=["player_id", "image_url"])
    data = data.merge(photos, how="left", validate="one_to_one")
    youth = shortlist(data)
    return data, youth, vectors(data)


def records(frame, columns):
    return json.loads(frame[columns.split()].to_json(orient="records"))


@app.get("/v1/scouting")
def scouting():
    data, youth, _ = profiles()
    refs = data[(data.age >= 23) & (data.minutes >= 1800)].sort_values("name")
    return {
        "season": int(data.season.max()),
        "clubs": sorted(data.loc[data.minutes >= 900, "club"].unique()),
        "references": records(refs, "player_id name club position"),
        "profiles": records(youth, "player_id image_url apps goals assists average recent long_games value gap score"),
    }


@app.get("/v1/matches")
def matches(club: str | None = None, reference: int | None = None):
    data, youth, features = profiles()
    if club and club in data.club.values:
        result = fit(data, youth, club)
        return records(result, "player_id fit")
    if reference in data.player_id.values:
        row = data[data.player_id == reference].iloc[0]
        pool = youth[(youth.position == row.position) & (youth.player_id != reference)]
        return records(nearest(pool, features, features.loc[row.name]), "player_id similarity")
    raise HTTPException(404, "Club ou joueur inconnu")
