"""Local MLflow tracking and registry for AI Scout."""

from pathlib import Path
import hashlib
import os
import sys
import subprocess

os.environ["MLFLOW_ENABLE_ARTIFACTS_PROGRESS_BAR"] = "false"
os.environ["MLFLOW_DISABLE_TELEMETRY"] = "true"
os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"
import mlflow
from mlflow import MlflowClient

ROOT = Path(__file__).resolve().parent
STORE = ROOT / ".mlflow"
URI = "sqlite:///" + (STORE / "scout.db").as_posix()
EXPERIMENT = "AI Scout - validation temporelle"
ARCHIVE = "AI Scout - archives"
PORT = 5058


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def configure(name=EXPERIMENT):
    STORE.mkdir(exist_ok=True)
    mlflow.set_tracking_uri(URI)
    mlflow.set_registry_uri(URI)
    client = MlflowClient()
    exp = client.get_experiment_by_name(name)
    if exp is None:
        folder = STORE / ("archive" if name == ARCHIVE else "artifacts")
        folder.mkdir(exist_ok=True)
        client.create_experiment(name, artifact_location=folder.as_uri())
    return mlflow.set_experiment(name)


def serve():
    configure()
    subprocess.run(
        [
            sys.executable,
            "-m",
            "mlflow",
            "server",
            "--backend-store-uri",
            URI,
            "--no-serve-artifacts",
            "--host",
            "127.0.0.1",
            "--port",
            str(PORT),
            "--workers",
            "1",
        ],
        check=True,
    )


if __name__ == "__main__":
    serve()
