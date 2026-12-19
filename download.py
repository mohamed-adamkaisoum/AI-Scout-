from concurrent.futures import ThreadPoolExecutor
import subprocess
from pathlib import Path


def download(table, folder="."):
    url = f"https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/{table}.csv.gz"
    subprocess.run(
        [
            "curl",
            "-fsSL",
            "--retry",
            "3",
            url,
            "-o",
            str(Path(folder) / (table + ".csv.gz")),
        ],
        check=True,
    )


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(
            pool.map(download, ["appearances", "players", "games", "player_valuations"])
        )
