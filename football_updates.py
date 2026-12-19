"""Independent display data. Never overwrite training inputs or model artifacts."""
import csv
import gzip
import json
import subprocess
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".scout" / "football.json"
BASE = "https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/"
COUNTRIES = dict(ES1="Espagne", FR1="France", GB1="Angleterre", IT1="Italie",
                 L1="Allemagne", NL1="Pays-Bas", PO1="Portugal", BE1="Belgique",
                 TR1="Turquie", A1="Autriche", SA1="Arabie saoudite", GR1="Grèce",
                 ARG1="Argentine", AUS1="Australie")


def fetch(folder, table):
    path = folder / (table + ".csv.gz")
    headers = subprocess.check_output([
        "curl", "--fail", "--silent", "--show-error", "--retry", "2",
        "--max-time", "90", "--dump-header", "-", "--output", str(path),
        BASE + path.name,
    ], text=True)
    modified = next(line.split(":", 1)[1].strip() for line in headers.splitlines()
                    if line.lower().startswith("last-modified:"))
    return path, parsedate_to_datetime(modified).date()


def rows(path):
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def build(players, transfers, ids, stamp):
    results = {}
    for row in players:
        key = row["player_id"]
        if key not in ids:
            continue
        if key in results:
            raise ValueError("Duplicate player " + key)
        club = row["current_club_name"].strip()
        if not club:
            continue
        birth = row["date_of_birth"][:10]
        if birth:
            date.fromisoformat(birth)
        results[key] = dict(
            latest_club=club,
            latest_league=COUNTRIES.get(row["current_club_domestic_competition_id"]),
            birth=birth, photo=row["image_url"], moves=[],
            market=int(float(row["market_value_in_eur"] or 0)) or None,
        )
    if not ids or len(results) < len(ids) * .98:
        raise ValueError("Insufficient player coverage")
    for row in transfers:
        key = row["player_id"]
        if key in results and date.fromisoformat(row["transfer_date"]) <= stamp:
            results[key]["moves"].append([row["transfer_date"], row["from_club_name"],
                                          row["to_club_name"]])
    for item in results.values():
        item["moves"].sort(reverse=True)
    return results


def read_cache():
    if not CACHE.exists():
        return {}
    return json.loads(CACHE.read_text(encoding="utf-8"))


def refresh():
    with (ROOT / "profiles.csv").open(encoding="utf-8-sig") as file:
        ids = {row["player_id"] for row in csv.DictReader(file)}
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=CACHE.parent) as tmp:
        folder = Path(tmp)
        players, stamp = fetch(folder, "players")
        transfers, transfer_stamp = fetch(folder, "transfers")
        now = datetime.now(timezone.utc)
        old = read_cache()
        if stamp > now.date() or stamp.isoformat() < old.get("source_date", ""):
            raise ValueError("Unexpected source date")
        if transfer_stamp > now.date() or transfer_stamp.isoformat() < old.get("transfer_date", ""):
            raise ValueError("Unexpected transfer date")
        records = build(rows(players), rows(transfers), ids, transfer_stamp)
        count = sum(len(p["moves"]) for p in records.values())
        if count < len(records) or count < .9 * old.get("move_count", 0):
            raise ValueError("Incomplete transfer history")
        snapshot = dict(source_date=stamp.isoformat(), transfer_date=transfer_stamp.isoformat(),
                        checked_at=now.isoformat(), move_count=count, records=records)
        target = folder / "snapshot.json"
        target.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
        target.replace(CACHE)
        print(len(records), "profiles,", count, "transfers, source", stamp)


if __name__ == "__main__":
    refresh()
