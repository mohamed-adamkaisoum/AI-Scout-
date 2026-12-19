"""Refresh in the running API and expose dated, non-model information."""
import asyncio
import json
import logging
from contextlib import asynccontextmanager, suppress
from datetime import date, datetime, timezone

from football_updates import ROOT, read_cache, refresh

LOG = logging.getLogger("uvicorn.error")
CONFIRMATIONS = json.loads((ROOT / "club_confirmations.json").read_text(encoding="utf-8"))


def enrich(key, item, source, today):
    row = {**item, "club_date": source}
    birthday = row.pop("birth", None)
    if birthday:
        birth = date.fromisoformat(birthday)
        row["age_today"] = today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
    info = CONFIRMATIONS.get(str(key))
    if info and info["confirmed"] <= today.isoformat():
        if info["confirmed"] >= source:
            row.update(latest_club=info["club"], latest_league=info["league"],
                       club_date=info["confirmed"], confirmation=info["source"])
        move = info.get("move")
        if move and not any(m[0] == move[0] for m in row["moves"]):
            row["moves"] = sorted([move, *row["moves"]], reverse=True)
    return row


def metadata(cache):
    stamp = cache.get("source_date")
    return dict(source_date=stamp, checked_at=cache.get("checked_at"),
                transfer_date=cache.get("transfer_date"),
                stale=not stamp or (date.today() - date.fromisoformat(stamp)).days > 30)


async def schedule():
    while True:
        try:
            last = (await asyncio.to_thread(read_cache)).get("checked_at")
            if last:
                elapsed = (datetime.now(timezone.utc) - datetime.fromisoformat(last)).total_seconds()
                if 0 <= elapsed < 86400:
                    await asyncio.sleep(86400 - elapsed)
            await asyncio.to_thread(refresh)
        except Exception:
            LOG.exception("Football update failed. Retrying in one hour.")
            await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(schedule())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
