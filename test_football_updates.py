import json
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import football_updates as pipeline
from football_service import enrich, metadata


class FootballTests(unittest.TestCase):
    row = dict(player_id="971570", current_club_name="Club",
               date_of_birth="2006-07-21", current_club_domestic_competition_id="ES1",
               market_value_in_eur="", image_url="")
    stamp = date(2026, 9, 5)

    def test_future_moves(self):
        transfers = [dict(player_id="971570", transfer_date=day,
                          from_club_name="A", to_club_name="B")
                     for day in ["2026-08-25", "2027-06-30"]]
        result = pipeline.build([self.row], transfers, {"971570"}, self.stamp)
        self.assertEqual(result["971570"]["moves"], [["2026-08-25", "A", "B"]])

    def test_invalid_coverage_and_duplicates(self):
        for sample in [[], [self.row, self.row]]:
            with self.assertRaises(ValueError):
                pipeline.build(sample, [], {"971570"}, self.stamp)

    def test_official_club_and_newer_source(self):
        item = dict(latest_club="Club", birth="2006-07-21", moves=[])
        for key in ("971570", "1063338"):
            updated = enrich(key, item, "2026-09-05", date(2026, 12, 19))
            self.assertEqual(updated["latest_club"], "Real Madrid")
            self.assertEqual(updated["age_today"], 20)
            newer = enrich(key, item, "2027-03-01", date(2027, 3, 2))
            self.assertEqual(newer["latest_club"], "Club")
        self.assertEqual(item["moves"], [])

    def test_failure_preserves_cache(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "profiles.csv").write_text("player_id\n971570\n")
            cache = root / "cache.json"
            cache.write_text(json.dumps({"source_date": "2025-01-01"}))
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "CACHE", cache), \
                 patch.object(pipeline, "fetch", side_effect=OSError):
                with self.assertRaises(OSError):
                    pipeline.refresh()
                self.assertEqual(pipeline.read_cache()["source_date"], "2025-01-01")
                self.assertTrue(metadata(pipeline.read_cache())["stale"])
