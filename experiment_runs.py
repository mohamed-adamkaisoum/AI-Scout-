"""Backtests, reproducibility metadata and MLflow registry operations."""

import hashlib
import json
import platform
from importlib.metadata import version

import mlflow
import pandas as pd
from mlflow import MlflowClient
from sklearn.linear_model import LogisticRegression

import benchmark as b
import tracking as tr

NAMES = {
    "hits": "hits",
    "P@20": "precision_at_20",
    "R@20": "recall_at_20",
    "ROC AUC": "roc_auc",
    "PR AUC": "pr_auc",
    "AP": "average_precision",
    "Brier": "brier",
}
PACKAGES = ["numpy", "scipy", "pandas", "scikit-learn", "mlflow", "skops", "pyarrow"]


def fingerprint(metadata):
    return hashlib.sha256(json.dumps(metadata, sort_keys=True).encode()).hexdigest()


def manifest(sources, variant, cols):
    return dict(
        sources=sources,
        variant=variant,
        columns=cols,
        code={
            name: tr.digest(tr.ROOT / name)
            for name in [
                "train.py",
                "benchmark.py",
                "features.py",
                "experiment_runs.py",
                "tracking.py",
            ]
        },
        python=platform.python_version(),
        packages={p: version(p) for p in PACKAGES},
        years=list(b.YEARS),
        k=b.K,
        horizon=2,
        threshold=1500,
        estimator=LogisticRegression(max_iter=1000).get_params(),
    )


def measure(test, scores):
    return {NAMES[k]: float(v) for k, v in b.evaluate(test, scores).items()}


def aggregate(rows):
    table = pd.DataFrame(rows)
    return {
        k: float(table[k].sum() if k == "hits" else table[k].mean())
        for k in NAMES.values()
    }


def find_run(exp, key):
    runs = MlflowClient().search_runs(
        [exp.experiment_id],
        filter_string=f"tags.fingerprint = '{key}' AND attributes.status = 'FINISHED'",
        max_results=1,
    )
    return runs[0] if runs else None


def backtest(data, cols, variant, sources, force=False):
    exp = tr.configure()
    meta = manifest(sources, variant, cols)
    key = fingerprint(meta)
    old = find_run(exp, key)
    if old and not force:
        return old
    rows = []
    with mlflow.start_run(
        run_name=variant + " | 2019-2023",
        tags={"fingerprint": key, "variant": variant, "kind": "backtest"},
    ) as parent:
        mlflow.log_dict(meta, "manifest.json")
        mlflow.log_params(
            {
                "n_features": len(cols),
                "horizon": 2,
                "threshold": 1500,
                "k": b.K,
                "folds": len(b.YEARS),
                "imputer": "median",
                "scaling": "StandardScaler",
                **meta["estimator"],
            }
        )
        for year in b.YEARS:
            train, test = b.split(data, year)
            if train.season.max() + 2 > year or set(cols) & {
                "success",
                "future",
                "player_id",
                "season",
            }:
                raise ValueError("Invalid time window or predictors")
            with mlflow.start_run(
                run_name=f"{variant} | {year}",
                nested=True,
                tags={"kind": "fold", "variant": variant},
            ):
                mlflow.log_params(
                    {
                        "train_until": int(train.season.max()),
                        "n_train": len(train),
                        "season": year,
                        "n_test": len(test),
                        "n_features": len(cols),
                    }
                )
                model = b.fit_model(LogisticRegression(max_iter=1000), train, cols)
                metrics = measure(test, model.predict_proba(test[cols])[:, 1])
                mlflow.log_metrics(metrics)
                rows.append({"year": year, "n": len(test), **metrics})
            mlflow.log_metrics(
                {"annual_" + k: v for k, v in metrics.items()}, step=year
            )
        mlflow.log_metrics(aggregate(rows))
        mlflow.log_dict({"folds": rows}, "validation.json")
    return MlflowClient().get_run(parent.info.run_id)
