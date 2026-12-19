"""Portable inference for standardised binary logistic pipelines."""

import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent
LIVE = ROOT / ".scout" / "current.json"


def predict(model, values):
    effects = {}
    for key, spec in model["features"].items():
        value = values[key]
        if value is None:
            value = spec["median"]
        effects[key] = (value - spec["mean"]) / spec["scale"] * spec["weight"]
    logit = model["intercept"] + sum(effects.values())
    probability = (
        1 / (1 + math.exp(-logit))
        if logit >= 0
        else math.exp(logit) / (1 + math.exp(logit))
    )
    return {
        "probability": probability,
        "base_logit": model["intercept"],
        "contributions": effects,
    }


def publish(bundle, path=LIVE):
    payload = json.dumps(bundle, allow_nan=False, ensure_ascii=False).encode()
    path.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(payload)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
