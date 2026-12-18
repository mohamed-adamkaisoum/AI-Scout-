"""Forward evaluation for a fixed 20-player scouting budget."""

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    auc,
    brier_score_loss,
    precision_recall_curve,
    roc_auc_score,
)
from features import KEY

YEARS = range(2019, 2024)
K = 20
SEED = 42


def labeled_panel(panel, cohort):
    if panel.duplicated(KEY).any() or cohort.duplicated(KEY).any():
        raise ValueError("Duplicate player-season")
    labels = cohort.loc[cohort.season <= max(YEARS), KEY + ["success"]]
    data = labels.merge(panel, on=KEY, how="left", indicator=True, validate="1:1")
    if not data["_merge"].eq("both").all():
        raise ValueError("Missing predictors")
    return data.drop(columns="_merge").sort_values(KEY).reset_index(drop=True)


def split(data, year):
    train = data.loc[data.season <= year - 2]
    test = data.loc[data.season == year]
    if train.empty or len(test) < K:
        raise ValueError("Insufficient history or candidates")
    return train, test


def hits(test, scores):
    # Break ties deterministically, independent of the outcome.
    order = np.lexsort((test.player_id.to_numpy(), -np.asarray(scores, dtype=float)))
    return int(test.success.iloc[order[:K]].sum())


def evaluate(test, scores):
    y = test.success
    p = np.asarray(scores)
    if not np.isfinite(p).all() or p.min() < 0 or p.max() > 1:
        raise ValueError("Invalid probability")
    count = hits(test, p)
    precision, recall, _ = precision_recall_curve(y, p)
    return {
        "hits": count,
        "P@20": count / K,
        "R@20": count / y.sum(),
        "ROC AUC": roc_auc_score(y, p),
        "PR AUC": auc(recall, precision),
        "AP": average_precision_score(y, p),
        "Brier": brier_score_loss(y, p),
    }


def models():
    from sklearn.ensemble import (
        ExtraTreesClassifier,
        RandomForestClassifier,
        GradientBoostingClassifier,
    )
    from sklearn.linear_model import LogisticRegression
    from lightgbm import LGBMClassifier
    from xgboost import XGBClassifier
    from catboost import CatBoostClassifier

    forest = dict(n_estimators=150, min_samples_leaf=6, random_state=SEED, n_jobs=2)
    boost = dict(n_estimators=100, learning_rate=0.05, max_depth=3, random_state=SEED)
    return {
        "Logistique": LogisticRegression(max_iter=1000),
        "Random Forest": RandomForestClassifier(**forest),
        "Extra Trees": ExtraTreesClassifier(**forest),
        "Gradient Boosting": GradientBoostingClassifier(**boost),
        "XGBoost": XGBClassifier(**boost, n_jobs=2, eval_metric="logloss"),
        "LightGBM": LGBMClassifier(**boost, num_leaves=8, verbosity=-1, n_jobs=2),
        "CatBoost": CatBoostClassifier(
            iterations=100,
            learning_rate=0.05,
            depth=3,
            random_seed=SEED,
            thread_count=2,
            verbose=False,
            allow_writing_files=False,
        ),
    }


def fit_model(estimator, train, cols):
    from sklearn.base import clone
    from sklearn.pipeline import make_pipeline
    from sklearn.impute import SimpleImputer
    from sklearn.preprocessing import StandardScaler

    if set(cols).intersection(KEY + ["success", "future", "position"]):
        raise ValueError("Unsafe predictor")
    impute = SimpleImputer(strategy="median").set_output(transform="pandas")
    scale = StandardScaler().set_output(transform="pandas")
    model = make_pipeline(impute, scale, clone(estimator))
    model.fit(train[cols], train.success)
    return model


def compare(data, cols, estimators):
    records, predictions = [], []
    for year in YEARS:
        train, test = split(data, year)
        for name, estimator in estimators.items():
            model = fit_model(estimator, train, cols)
            scores = model.predict_proba(test[cols])[:, 1]
            records.append(dict(year=year, model=name, **evaluate(test, scores)))
            predictions.append(test[KEY + ["success"]].assign(model=name, score=scores))
    return pd.DataFrame(records), pd.concat(predictions, ignore_index=True)


def summary(results):
    return (
        results.groupby("model")
        .agg(
            {
                key: "sum" if key == "hits" else "mean"
                for key in results.columns
                if key not in ["year", "model"]
            }
        )
        .sort_values(["hits", "AP"], ascending=False)
    )
