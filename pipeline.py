"""Build the 2025-26 AI Scout release from verified archives."""

import argparse
import logging
import os
import tempfile
from datetime import UTC, datetime

from filelock import FileLock

from inference import LIVE, ROOT, predict, publish

logger = logging.getLogger(__name__)


def sources(fetch=False):
    import tracking as tr
    from download import download

    files = {}
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split()
        path = ROOT / name
        if not path.exists() and fetch:
            with tempfile.TemporaryDirectory(dir=LIVE.parent) as tmp:
                download(name.removesuffix(".csv.gz"), tmp)
                staged = ROOT / tmp / name
                if tr.digest(staged) != expected.lower():
                    raise ValueError(f"Archive changed: {name}")
                staged.replace(path)
        if not path.exists():
            raise FileNotFoundError(f"{name} missing. Run python pipeline.py --fetch")
        files[name] = tr.digest(path)
        if files[name] != expected.lower():
            raise ValueError(f"Unexpected source version: {name}")
    return files


def export_model(uri, cols, metrics):
    import mlflow.sklearn

    pipe = mlflow.sklearn.load_model(uri)
    if list(pipe.feature_names_in_) != cols or list(pipe.classes_) != [False, True]:
        raise ValueError("Unexpected MLflow signature")
    imputer, scaler, logistic = pipe.steps
    features = {}
    for i, key in enumerate(cols):
        features[key] = {
            "median": float(imputer[1].statistics_[i]),
            "mean": float(scaler[1].mean_[i]),
            "scale": float(scaler[1].scale_[i]),
            "weight": float(logistic[1].coef_[0, i]),
        }
    return {
        "uri": uri,
        "features": features,
        "intercept": float(logistic[1].intercept_[0]),
        "validation": {k: metrics[k] for k in ["precision_at_20", "roc_auc", "brier"]},
    }


def build(fetch=False, force=False):
    import numpy as np
    import pandas as pd

    import benchmark as b
    import experiment_runs as er
    import features as f
    from model_registry import register

    files = sources(fetch)
    import train as t

    base = t.df[f.KEY + t.features].copy()
    base["deadline"] = base.season.map(f.deadlines(t.matches))
    panel = f.market(
        f.history(base, t.stats),
        pd.read_csv(
            "player_valuations.csv.gz",
            usecols=["player_id", "date", "market_value_in_eur"],
        ),
    )
    cols = t.features + f.HISTORY + f.MARKET
    labeled = b.labeled_panel(panel[f.KEY + cols], t.df)
    current = panel[panel.season.eq(2025)].copy()
    if (
        len(current) != 310
        or len(labeled) != 2758
        or current.player_id.duplicated().any()
        or current[t.features].isna().any().any()
        or labeled.season.max() > 2023
    ):
        raise ValueError("Unexpected cohort for reference archives")
    info = t.profiles.set_index("player_id").loc[
        current.player_id, ["name", "position", "club", "league"]
    ]
    players = []
    for (_, row), meta in zip(current.iterrows(), info.to_dict("records"), strict=True):
        players.append(
            dict(
                player_id=int(row.player_id),
                **meta,
                inputs={k: None if pd.isna(row[k]) else float(row[k]) for k in cols},
            )
        )
    models = {}
    for name, extra in [
        ("Application", []),
        ("Sport", f.HISTORY),
        ("Marche", f.MARKET),
    ]:
        fields = t.features + extra
        logger.info("Validation MLflow: %s", name)
        run = er.backtest(labeled, fields, name, files, force=force)
        uri, scores, _ = register(run, name, fields, labeled, current)
        model = export_model(uri, fields, run.data.metrics)
        model["run_id"] = run.info.run_id
        actual = [predict(model, p["inputs"])["probability"] for p in players]
        np.testing.assert_allclose(actual, scores, atol=1e-10, rtol=0)
        if name == "Application":
            expected = (
                t.rank(2025).set_index("player_id").loc[current.player_id, "score"]
            )
            np.testing.assert_allclose(actual, expected, atol=1e-8, rtol=0)
        models[name.lower()] = model
    if files != sources():
        raise ValueError("Inputs changed during training")
    bundle = {
        "schema": 1,
        "season": 2025,
        "target_season": 2027,
        "threshold": 1500,
        "created_at": datetime.now(UTC).isoformat(),
        "sources": files,
        "models": models,
        "players": players,
    }
    publish(bundle)
    logger.info("Published %d verified predictions", len(players) * len(models))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fetch", action="store_true", help="Fetch missing inputs only"
    )
    parser.add_argument(
        "--force", action="store_true", help="Create new MLflow runs and versions"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    os.chdir(ROOT)
    LIVE.parent.mkdir(exist_ok=True)
    with FileLock(str(LIVE.parent / "build.lock"), timeout=0):
        build(**vars(args))
