"""Register candidate pipelines after replaying their historical evaluations."""

import tracking as tr
import mlflow
import mlflow.sklearn
import numpy as np
from sklearn.linear_model import LogisticRegression
from mlflow import MlflowClient
from mlflow.models import infer_signature
from importlib.metadata import version
import benchmark as b
import experiment_runs as er


def register(parent, variant, cols, data, current):
    exp = tr.configure()
    client = MlflowClient()
    name = "AI-Scout-" + variant
    if (
        data.season.max() + 2 > current.season.min()
        or parent.data.tags["variant"] != variant
    ):
        raise ValueError("Training window or variant mismatch")
    x = current[cols].astype(float)
    fitted = b.fit_model(LogisticRegression(max_iter=1000), data, cols)
    scores = fitted.predict_proba(x)
    key = er.fingerprint(
        {
            "parent": parent.info.run_id,
            "registry": tr.digest(tr.ROOT / "model_registry.py"),
            "columns": cols,
        }
    )
    run = er.find_run(exp, key)
    if run is None:
        with mlflow.start_run(
            run_name=variant + " | 2025-26",
            tags={
                "kind": "final_fit",
                "variant": variant,
                "fingerprint": key,
                "validation_run": parent.info.run_id,
            },
        ) as active:
            mlflow.log_params(
                {
                    "train_until": int(data.season.max()),
                    "n_train": len(data),
                    "n_scored": len(current),
                    "n_features": len(cols),
                    "target_season": 2027,
                }
            )
            mlflow.log_dict(
                {"columns": cols, "classes": [False, True], "positive_column": 1},
                "input.json",
            )
            requirements = [f"{pkg}=={version(pkg)}" for pkg in er.PACKAGES]
            info = mlflow.sklearn.log_model(
                fitted,
                name="scout-" + variant.lower(),
                serialization_format="skops",
                skops_trusted_types=["numpy.dtype"],
                pyfunc_predict_fn="predict_proba",
                pip_requirements=requirements,
                signature=infer_signature(x, scores),
                registered_model_name=name,
                metadata={"positive_column": 1},
            )
            number = str(info.registered_model_version)
            mlflow.set_tag("registry_version", number)
            mlflow.set_tag("registry_name", name)
            run_id = active.info.run_id
    else:
        number = run.data.tags["registry_version"]
        run_id = run.info.run_id
    uri = f"models:/{name}/{number}"
    loaded = mlflow.pyfunc.load_model(uri)
    restored = loaded.predict(x)
    np.testing.assert_allclose(scores, restored, atol=1e-10, rtol=0)
    error = float(np.abs(scores - restored).max())
    client.log_metric(run_id, "max_reload_error", error)
    client.set_model_version_tag(name, number, "verified", "true")
    client.set_model_version_tag(name, number, "validation_run", parent.info.run_id)
    return uri, restored[:, 1], error
