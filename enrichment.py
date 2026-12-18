"""Match sheets and dated Golden Boy finalist cohorts."""

import pandas as pd
import numpy as np

KEY = ["player_id", "season"]
SHEET = [
    "start_share",
    "late_start_share",
    "unused_share",
    "captain_share",
    "role_concentration",
    "starts",
    "bench_entries",
]


def sheets(games, matches, path="game_lineups.csv.gz"):
    cols = ["game_id", "player_id", "type", "position", "team_captain", "date"]
    chunks = pd.read_csv(path, usecols=cols, chunksize=200000)
    raw = pd.concat(
        [c.merge(games[["game_id", "season"]], on="game_id") for c in chunks],
        ignore_index=True,
    )
    raw["start"] = raw.type.eq("starting_lineup")
    valid = raw.groupby("game_id").start.sum().eq(22)
    valid = valid[valid].index
    data = raw[raw.game_id.isin(valid)].copy()
    keys = ["game_id", "player_id"]
    duplicate = data.duplicated(keys, keep=False)
    data = data[~data.game_id.isin(data.loc[duplicate, "game_id"])]
    audit = (
        games.assign(covered=games.game_id.isin(data.game_id))
        .groupby("season")
        .covered.agg(["size", "sum", "mean"])
    )
    data = data.merge(
        matches[keys + ["minutes_played"]], how="left", on=keys, validate="1:1"
    )
    data["late"] = data.date.str[5:7].isin(["03", "04", "05", "06"])
    data["late_start"] = data.start.where(data.late)
    data["entry"] = ~data.start & data.minutes_played.notna()
    data["unused"] = ~data.start & data.minutes_played.isna()
    result = data.groupby(KEY).agg(
        starts=("start", "sum"),
        sheets=("game_id", "size"),
        start_share=("start", "mean"),
        late_start_share=("late_start", "mean"),
        unused_share=("unused", "mean"),
        captain_share=("team_captain", "mean"),
        bench_entries=("entry", "sum"),
    )
    roles = data[data.start].groupby(KEY + ["position"]).size()
    result["role_concentration"] = roles.groupby(level=[0, 1]).max() / result.starts
    return result.reset_index(), audit


def finalists(path="golden_boy.json"):
    import json
    from pathlib import Path

    editions = json.loads(Path(path).read_text())
    rows = []
    for year, entry in editions.items():
        if len(entry["ids"]) != 20 or len(set(entry["ids"])) != 20:
            raise ValueError("Expected 20 distinct finalists")
        rows.extend((pid, int(year)) for pid in entry["ids"])
    return pd.DataFrame(rows, columns=KEY).sort_values("season", kind="stable")


def trajectories(cohort, stats, last_season):
    if cohort.season.max() + 4 > last_season:
        raise ValueError("Incomplete follow-up")
    result = cohort[KEY].copy()
    cols = []
    for lag in range(1, 5):
        col = f"N+{lag}"
        cols.append(col)
        step = stats[KEY + ["minutes"]].rename(columns={"minutes": col})
        step["season"] -= lag
        result = result.merge(step, on=KEY, how="left", validate="1:1")
    result["observed"] = result[cols].notna().sum(axis=1)
    result["regular"] = result[cols].ge(1500).sum(axis=1)
    result["status"] = np.select(
        [result.regular >= 2, result.regular + 4 - result.observed < 2],
        ["Seuil atteint", "Sous le seuil"],
        default="Indéterminé",
    )
    return result

