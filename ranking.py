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


def base_predictions(data, scenarios, roles, cross):
    from lightgbm import LGBMRanker
    from xgboost import XGBRanker
    from catboost import CatBoostRanker
    from sklearn.impute import SimpleImputer

    records = []
    for year in range(min(YEARS) - 1, max(YEARS) + 1):
        history, hold = b.split(data, year)
        history = history.sort_values(["season", "player_id"])
        group = history.groupby("season", sort=True).size().to_numpy()
        y = history.success.to_numpy(dtype=int)
        for scenario, columns in scenarios.items():
            cols = columns + roles
            if set(cols + cross).intersection(
                ["success", "future", "player_id", "season"]
            ):
                raise ValueError("Invalid ranking input")
            out = hold[["season", "player_id", "role", "success"]].assign(
                scenario=scenario
            )
            out["Global + poste"] = pm.forecast(history, hold, cols)
            out["Interactions"] = pm.forecast(history, hold, cols + cross)
            imputer = SimpleImputer(strategy="median").set_output(transform="pandas")
            x = imputer.fit_transform(history[cols])
            test = imputer.transform(hold[cols])
            params = dict(
                n_estimators=80,
                learning_rate=0.05,
                max_depth=3,
                n_jobs=2,
                random_state=b.SEED,
            )
            light = LGBMRanker(
                objective="lambdarank",
                num_leaves=8,
                min_child_samples=10,
                lambdarank_truncation_level=23,
                verbosity=-1,
                **params,
            )
            light.fit(x, y, group=group)
            out["LambdaRank"] = light.predict(test)
            xgb = XGBRanker(
                objective="rank:ndcg",
                lambdarank_pair_method="topk",
                lambdarank_num_pair_per_sample=20,
                **params,
            )
            xgb.fit(x, y, group=group)
            out["XGBRanker"] = xgb.predict(test)
            cat = CatBoostRanker(
                loss_function="YetiRank",
                iterations=80,
                learning_rate=0.05,
                depth=3,
                thread_count=2,
                random_seed=b.SEED,
                verbose=False,
                allow_writing_files=False,
            )
            cat.fit(x, y, group_id=history.season.to_numpy())
            out["CatBoostRanker"] = cat.predict(test)
            records.append(out)
    return pd.concat(records, ignore_index=True)


FIXED = "Moyenne"
LEARNED = ["Pondération", "Stacking"]


def blend(history, current):
    """Only use labels of prior out-of-time predictions available at selection."""
    from sklearn.linear_model import LogisticRegression

    if (
        current.season.nunique() != 1
        or history.empty
        or history.season.max() + 2 > current.season.min()
        or set(history.scenario) != set(current.scenario)
        or current.scenario.nunique() != 1
    ):
        raise ValueError("Unavailable labels or incompatible scenarios")
    quality = evaluate(history, BASE).groupby("model")["NDCG@20"].mean().reindex(BASE)
    if quality.sum() <= 0:
        weights = pd.Series(1 / len(BASE), index=BASE)
    else:
        weights = quality / quality.sum()
    model = LogisticRegression(max_iter=1000)
    model.fit(history[BASE], history.success)
    out = current.copy()
    out[LEARNED[0]] = current[BASE].to_numpy() @ weights.to_numpy()
    out[LEARNED[1]] = model.predict_proba(current[BASE])[:, 1]
    return out, weights


def ensembles(base):
    keys = ["scenario", "season"]
    if (
        base.duplicated(keys + ["player_id"]).any()
        or not np.isfinite(base[BASE]).all().all()
    ):
        raise ValueError("Missing scores or duplicate observations")
    pct = base.copy()
    pct[BASE] = base.groupby(keys)[BASE].rank(method="average", pct=True)
    pct[FIXED] = pct[BASE].mean(axis=1)
    rows, logs = [], []
    for (scenario, year), current in pct.groupby(keys):
        if year not in YEARS:
            continue
        history = pct[(pct.scenario == scenario) & (pct.season <= year - 2)]
        if history.empty:
            rows.append(current)
            continue
        out, weights = blend(history, current)
        rows.append(out)
        logs.append(
            {
                "scenario": scenario,
                "season": year,
                "last": history.season.max(),
                "n": len(history),
                **weights.to_dict(),
            }
        )
    return pd.concat(rows, ignore_index=True), pd.DataFrame(logs)
