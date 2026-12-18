import io
import unittest
import pandas as pd
import performance as p


class PerformanceTests(unittest.TestCase):
    def test_window_and_overlap(self):
        cohort = pd.DataFrame(
            dict(
                player_id=[1, 2],
                season=[2023, 2023],
                deadline=pd.to_datetime(["2024-06-30"] * 2),
            )
        )
        events = pd.DataFrame(
            dict(
                player_id=[1] * 5,
                from_date=[
                    "2024-06-10",
                    "2024-06-12",
                    "2024-06-20",
                    "2024-07-01",
                    "2024-05-01",
                ],
                end_date=["2024-06-21", "2024-06-13", "2024-07-01", "2024-07-05", None],
            )
        )
        out = p.availability(cohort, events)
        self.assertEqual(out.reported_events.tolist(), [4, 0])
        self.assertEqual(out.reported_days.tolist(), [21, 0])

    def test_ambiguous_name(self):
        src = pd.DataFrame(dict(fb=["abc"], Born=[2001], Player=["René Martin"]))
        players = pd.DataFrame(
            dict(
                player_id=[1, 2],
                date_of_birth=["2001-01-01", "2001-06-01"],
                name=["Rene Martin", "René Martin"],
            )
        )
        self.assertTrue(
            p.mapping(src, players, io.StringIO("UrlFBref,UrlTmarkt\n")).empty
        )

    def test_transfers_and_missing_component(self):
        tables = {}
        for name, cols in p.STATS.items():
            table = pd.DataFrame(
                dict(
                    Season_End_Year=[2023] * 2,
                    Squad=["A", "B"],
                    Comp=["Liga"] * 2,
                    Url=["/players/abc/test"] * 2,
                    Pos=["MF", "FW"],
                    Player=["Alex"] * 2,
                    Born=[2001] * 2,
                )
            )
            for col in cols:
                table[col] = [1.0, 2.0]
            tables[name] = table
        tables["standard"]["Min_Playing"] = [90, 180]
        tables["passing"]["KP"] = [None, 2.0]
        players = pd.DataFrame(
            dict(player_id=[1], date_of_birth=["2001-06-01"], name=["Alex"])
        )
        row = p.build(tables, players, io.StringIO("UrlFBref,UrlTmarkt\n")).iloc[0]
        self.assertEqual(row.xG90, 1)
        self.assertTrue(pd.isna(row.key_passes90))
        self.assertEqual(row.role, "FW")
