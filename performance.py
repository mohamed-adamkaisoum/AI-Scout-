"""Link player-season performance records and compute historical rates."""

import unicodedata

import pandas as pd

KEY = ["player_id", "season"]
BIG5 = ["GB1", "ES1", "IT1", "FR1", "L1"]
STATS = {
    "standard": {
        "Min_Playing": "fb_minutes",
        "xG_Expected": "xG",
        "xAG_Expected": "xAG",
        "PrgP_Progression": "progressive_passes",
    },
    "passing": {"KP": "key_passes", "xA_Expected": "xA"},
    "possession": {"Succ_Take": "take_ons", "PrgC_Carries": "progressive_carries"},
    "defense": {"TklW_Tackles": "tackles_won", "Int": "interceptions"},
    "misc": {
        "Recov": "recoveries",
        "Won_Aerial": "aerial_wins",
        "Lost_Aerial": "aerial_losses",
    },
}
ATTACK = ["xG", "xAG", "key_passes"]
PROGRESS = ["progressive_passes", "take_ons", "progressive_carries"]
DEFENSE = ["tackles_won", "interceptions", "recoveries", "aerial_wins"]
METRICS = ATTACK + PROGRESS + DEFENSE
RATES = [k + "90" for k in METRICS]


def canonical(value):
    return "".join(
        c for c in unicodedata.normalize("NFKD", str(value).casefold()) if c.isalpha()
    )


def mapping(source, players, path):
    links = pd.read_csv(path, encoding="latin1", usecols=["UrlFBref", "UrlTmarkt"])
    links["fb"] = links.UrlFBref.str.extract(r"/players/([^/]+)", expand=False)
    links["player_id"] = pd.to_numeric(
        links.UrlTmarkt.str.extract(r"/spieler/(\d+)", expand=False)
    )
    links = links[["fb", "player_id"]].dropna().drop_duplicates()
    links = links[~links.fb.duplicated(False) & ~links.player_id.duplicated(False)]
    p = players.dropna(subset=["name", "date_of_birth"]).copy()
    p["born"] = pd.to_datetime(p.date_of_birth).dt.year
    p["norm"] = p.name.map(canonical)
    src = source.dropna(subset=["Born", "Player"]).drop_duplicates("fb").copy()
    src["norm"] = src.Player.map(canonical)
    src["born"] = src.Born.astype(int)
    official = src.merge(links, on="fb").merge(
        p[["player_id", "born"]], on=["player_id", "born"]
    )
    fallback = src[~src.duplicated(["norm", "born"], False)].merge(
        p[~p.duplicated(["norm", "born"], False)], on=["norm", "born"]
    )
    fallback = fallback[
        ~fallback.fb.isin(links.fb) & ~fallback.player_id.isin(official.player_id)
    ]
    return pd.concat(
        [official.assign(method="ID"), fallback.assign(method="Nom + année")]
    )[["fb", "player_id", "method"]]


def build(tables, players, path):
    keys = ["fb", "season", "Squad", "Comp"]
    for name, cols in STATS.items():
        d = tables[name]
        d = d[d.Season_End_Year.between(2018, 2024)].copy()
        d["fb"] = d.Url.str.extract(r"/players/([^/]+)", expand=False)
        d["season"] = d.Season_End_Year.astype(int) - 1
        d = d.drop(
            columns=[c for c in cols.values() if c in d and c not in cols]
        ).rename(columns=cols)
        if name == "standard":
            links = mapping(d, players, path)
            block = d[keys + ["Pos"] + list(cols.values())]
        else:
            # Keep only explicit xA rather than mixing historical definitions.
            block = block.merge(
                d[keys + list(cols.values())], on=keys, how="left", validate="1:1"
            )
    block = block.merge(links, on="fb", validate="m:1")
    block = block[block.fb_minutes.gt(0)]
    cols = [c for group in STATS.values() for c in group.values()]
    g = block.groupby(KEY)
    sums = g[cols].sum(min_count=1).where(g[cols].count().eq(g.size(), axis=0))
    main = (
        block.sort_values("fb_minutes").drop_duplicates(KEY, keep="last").set_index(KEY)
    )
    sums["role"] = main.Pos.str.split(",").str[0]
    sums["method"] = main.method
    for metric in METRICS + ["xA"]:
        sums[metric + "90"] = 90 * sums[metric] / sums.fb_minutes
    duels = sums.aerial_wins + sums.aerial_losses
    sums["aerial_pct"] = 100 * sums.aerial_wins / duels.where(duels >= 10)
    return sums.reset_index()


AVAILABILITY = ["reported_events", "reported_days"]


def availability(frame, events):
    """Count dated reports and union of documented days in a trailing year."""
    dates = events[["player_id", "from_date", "end_date"]].copy()
    for col in ["from_date", "end_date"]:
        dates[col] = pd.to_datetime(dates[col], errors="coerce")
    dates = dates.dropna(subset=["from_date"]).drop_duplicates()
    rows = frame[KEY + ["deadline"]].merge(dates, on="player_id")
    rows = rows.loc[rows.from_date <= rows.deadline].copy()
    rows["begin"] = rows.deadline - pd.Timedelta(days=364)
    starts = rows[rows.from_date >= rows.begin].groupby(KEY).size()
    # Missing end dates contribute to event counts only.
    days = rows[rows.end_date.notna()].copy()
    days["lo"] = days[["begin", "from_date"]].max(axis=1)
    days["hi"] = days[["deadline", "end_date"]].min(axis=1)
    days = days[days.hi >= days.lo].sort_values(KEY + ["lo", "hi"])
    days["last"] = days.groupby(KEY).hi.cummax()
    previous = days.groupby(KEY)["last"].shift() + pd.Timedelta(days=1)
    days["lo"] = days.lo.where(previous.isna() | (days.lo >= previous), previous)
    days["duration"] = ((days.hi - days.lo).dt.days + 1).clip(lower=0)
    totals = days.groupby(KEY).duration.sum()
    out = frame.join(starts.rename("reported_events"), on=KEY).join(
        totals.rename("reported_days"), on=KEY
    )
    out[AVAILABILITY] = out[AVAILABILITY].fillna(0).astype(int)
    return out
