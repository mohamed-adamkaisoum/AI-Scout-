from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests

ROOT = Path("performance_data")
BASE = "https://raw.githubusercontent.com/JaseZiv/worldfootballR_data/2df143967509ff45584e261a2a033687346d654b/"
FILES = {
    s
    + ".rds": "https://github.com/JaseZiv/worldfootballR_data/releases/download/fb_big5_advanced_season_stats/big5_player_"
    + s
    + ".rds"
    for s in ("standard", "passing", "possession", "defense", "misc")
}
FILES["ids.csv"] = (
    BASE + "raw-data/fbref-tm-player-mapping/output/fbref_to_tm_mapping.csv"
)
FILES["injuries.csv"] = (
    "https://raw.githubusercontent.com/salimt/football-datasets/da9227e1f42baf74561324290dbf1ad2e3c00edd/datalake/transfermarkt/player_injuries/player_injuries_updated_20260929.csv"
)


def fetch(item):
    name, url = item
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    (ROOT / name).write_bytes(r.content)


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, FILES.items()))
