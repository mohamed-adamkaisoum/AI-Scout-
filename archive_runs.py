"""Import optional, aggregate-only notebook results without claiming new training."""

import time
import pandas as pd
import tracking as tr
import experiment_runs as er
from mlflow import MlflowClient
from mlflow.entities import Metric, Param

# notebook, file, dimensions, step
SPECS = [
    ("02", "features_validation.csv", ["Variante"], "Saison"),
    ("03", "model_metrics.csv", ["scenario", "model"], "year"),
    ("04", "optuna_results.csv", ["scenario"], "year"),
    ("04", "optuna_trials.csv", ["scenario", "year"], "trial"),
    ("05", "enrichment_scores.csv", ["scenario", "variant"], "year"),
    ("06", "performance_metrics.csv", ["scenario", "variant"], "year"),
    ("07", "position_metrics.csv", ["scenario", "model", "role"], "season"),
    ("08", "ranking_metrics.csv", ["scenario", "model"], "season"),
]
ALIASES = {
    **er.NAMES,
    "AUC": "roc_auc",
    "Top20": "hits",
    "NDCG@20": "ndcg_at_20",
    "NDCG@10": "ndcg_at_10",
    "NDCG@5": "ndcg_at_5",
    "P@5": "precision_at_5",
    "P@10": "precision_at_10",
    "AP@20": "ap_at_20",
    "precision": "precision",
    "objective": "objective",
    "ap": "average_precision",
    "baseline": "baseline_hits",
}


def import_results():
    exp = tr.configure(tr.ARCHIVE)
    client = MlflowClient()
    existing = {
        r.data.tags.get("fingerprint")
        for r in client.search_runs(
            [exp.experiment_id],
            filter_string="attributes.status = 'FINISHED'",
            max_results=1000,
        )
    }
    report = []
    for notebook, filename, dimensions, step in SPECS:
        path = tr.ROOT / filename
        if not path.exists():
            continue
        data = pd.read_csv(path)
        if data.duplicated(dimensions + [step]).any():
            raise ValueError(f"Duplicate results in {filename}")
        source = tr.digest(path)
        groups = data.groupby(dimensions)
        for _, rows in groups:
            rows = rows.sort_values(step)
            params = {c: str(rows[c].iloc[0]) for c in dimensions}
            key = er.fingerprint([source, filename, params])
            if key in existing:
                continue
            tags = {
                "kind": "archive",
                "notebook": notebook,
                "source": filename,
                "fingerprint": key,
                "step_type": step,
                "source_sha256": source,
            }
            name = " | ".join([notebook, path.stem, *params.values()])
            run = client.create_run(exp.experiment_id, tags=tags, run_name=name)
            rid = run.info.run_id
            try:
                stamp = int(time.time() * 1000)
                metrics = []
                for col, label in ALIASES.items():
                    if col not in rows:
                        continue
                    metrics.extend(
                        Metric("series_" + label, float(v), stamp, int(i))
                        for i, v in zip(rows[step], rows[col])
                    )
                    metrics.append(
                        Metric("mean_" + label, float(rows[col].mean()), stamp, 0)
                    )
                client.log_batch(
                    rid,
                    metrics=metrics,
                    params=[Param(k, v) for k, v in params.items()],
                )
                client.log_dict(
                    rid, {"rows": rows.to_dict(orient="records")}, "source.json"
                )
            except Exception:
                client.set_terminated(rid, status="FAILED")
                raise
            client.set_terminated(rid)
        report.append([notebook, filename, len(data), len(groups)])
    tr.configure()
    return pd.DataFrame(report, columns=["Notebook", "Fichier", "Lignes", "Groupes"])
