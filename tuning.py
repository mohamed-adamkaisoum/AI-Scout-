"""Nested forward selection for AI Scout."""

import numpy as np
import pandas as pd
import optuna
from sklearn.metrics import average_precision_score
import benchmark as b

TRIALS = 28


def windows(history, year):
    if history.season.max() > year - 2:
        raise ValueError("Outer outcomes must be withheld")
    years = range(max(history.season.min() + 2, year - 4), year - 1)
    if len(years) < 2:
        raise ValueError("At least two inner seasons required")
    return [b.split(history, y) for y in years]


def configuration(trial, models):
    name = trial.suggest_categorical("family", list(models))
    model = models[name]
    if name == "Logistique":
        params = dict(alpha=1.0 / trial.suggest_float("C", 1e-3, 100, log=True))
    elif name in ("Random Forest", "Extra Trees"):
        params = dict(
            n_estimators=100,
            n_jobs=1,
            min_samples_leaf=trial.suggest_int("leaf", 2, 30),
            max_depth=trial.suggest_int("forest_depth", 3, 12),
            max_features=trial.suggest_float("fraction", 0.25, 1.0),
        )
    else:
        depth = trial.suggest_int("depth", 2, 5)
        n = trial.suggest_int("rounds", 40, 140, step=20)
        rate = trial.suggest_float("rate", 0.015, 0.15, log=True)
        if name == "CatBoost":
            params = dict(depth=depth, iterations=n, learning_rate=rate)
        else:
            params = dict(max_depth=depth, n_estimators=n, learning_rate=rate)
            if name == "LightGBM":
                params["num_leaves"] = 2**depth
    from sklearn.base import clone

    return clone(model).set_params(**params)


def search(history, year, cols, models, trials=TRIALS):
    folds = windows(history, year)
    study = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=b.SEED + year, n_startup_trials=10),
    )
    for name in models:
        params = {"family": name}
        if name == "Logistique":
            params["C"] = 1.0
        study.enqueue_trial(params)

    def objective(trial):
        estimator = configuration(trial, models)
        hits, ap = [], []
        for train, valid in folds:
            active = [c for c in cols if train[c].notna().any()]
            pipe = b.fit_model(estimator, train, active)
            p = pipe.predict_proba(valid[active])[:, 1]
            hits.append(b.hits(valid, p))
            ap.append(average_precision_score(valid.success, p))
        trial.set_user_attr("hits", sum(hits))
        trial.set_user_attr("ap", float(np.mean(ap)))
        return sum(hits) + 0.1 * np.mean(ap)

    study.optimize(objective, n_trials=trials)
    return study

