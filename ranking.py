"""Season-level ranking metrics and forward-only scouting evaluation."""

import numpy as np
import pandas as pd
import benchmark as b
import position_models as pm

BASE = ["Global + poste", "Interactions", "LambdaRank", "XGBRanker", "CatBoostRanker"]
YEARS = range(2020, 2024)


def metrics(group, scores):
    """Binary relevance, explicit tie-breaking and AP denominator min(k, positives)."""
    values = np.asarray(scores, dtype=float)
    if (
        len(group) < 20
        or values.shape != (len(group),)
        or not np.isfinite(values).all()
        or group.season.nunique() != 1
        or group.player_id.duplicated().any()
    ):
        raise ValueError("Expected one complete season and one finite score per player")
    order = np.lexsort((group.player_id.to_numpy(), -values))
    y = group.success.to_numpy(dtype=int)[order]
    if not np.isin(y, [0, 1]).all() or y.sum() == 0:
        raise ValueError("Binary relevance and at least one positive required")
    d = 1 / np.log2(np.arange(2, 22))
    out = {}
    for k in (5, 10, 20):
        out[f"P@{k}"] = y[:k].mean()
        out[f"NDCG@{k}"] = (y[:k] @ d[:k]) / d[: min(k, y.sum())].sum()
    out["AP@20"] = (y[:20] @ (y[:20].cumsum() / np.arange(1, 21))) / min(20, y.sum())
    out["hits"] = int(y[:20].sum())
    return out


def prepare(field):
    data = field.sort_values(["season", "player_id"]).reset_index(drop=True).copy()
    if data.duplicated(["season", "player_id"]).any() or set(data.role) != set(
        pm.ROLES
    ):
        raise ValueError("Expected unique outfield player-seasons")
    roles, cross = [], []
    for role, names in pm.ROLES.items():
        flag = "role_" + role
        data[flag] = data.role.eq(role).astype(int)
        roles.append(flag)
        for name in names:
            col = flag + "_" + name
            data[col] = data[flag] * (data[name + "90_pct"] - 50) / 50
            cross.append(col)
    return data, roles, cross


def evaluate(predictions, names):
    rows = []
    for (scenario, year), group in predictions.groupby(["scenario", "season"]):
        for name in names:
            rows.append(
                dict(
                    scenario=scenario,
                    season=year,
                    model=name,
                    **metrics(group, group[name]),
                )
            )
    return pd.DataFrame(rows)


def summary(results):
    keys = ["scenario", "model"]
    means = results.groupby(keys).agg(
        {
            c: "sum" if c == "hits" else "mean"
            for c in results
            if c not in keys + ["season"]
        }
    )
    return means.rename(columns={"AP@20": "MAP@20"}).sort_values(
        ["scenario", "hits", "NDCG@20"], ascending=[True, False, False]
    )
