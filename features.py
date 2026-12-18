"""Season-end features. Only explicit feature lists enter model training."""

import numpy as np
import pandas as pd

KEY = ["player_id", "season"]
USAGE = [
    "monthly_slope",
    "active_share",
    "monthly_cv",
    "last_90_share",
    "long_share",
    "days_since_game",
]
RATES = [
    "goals90",
    "assists90",
    "involvement90_smoothed",
    "age_minutes_pct",
    "age_production_pct",
]
ROLE = ["role_minutes_pct", "role_production_pct"]


def deadlines(matches):
    last = pd.to_datetime(matches.groupby("season").date.max())
    june = pd.to_datetime((last.index + 1).astype(str) + "-06-30")
    return last.where(last > june, june)


def usage(matches, candidates):
    """Monthly totals from July to the common season deadline, including zeros."""
    end = deadlines(matches)
    m = matches.merge(candidates[KEY], on=KEY, validate="m:1")
    m["date"] = pd.to_datetime(m.date)
    m["month"] = (m.date.dt.year - m.season) * 12 + m.date.dt.month - 7
    if m.month.min() < 0:
        raise ValueError("Match before July of season start")
    m["days"] = (m.season.map(end) - m.date).dt.days
    m["last90"] = m.minutes_played.where(m.days < 90, 0)
    totals = m.groupby(KEY).agg(
        days_since_game=("days", "min"), last90=("last90", "sum")
    )
    monthly = m.pivot_table(
        index=KEY, columns="month", values="minutes_played", aggfunc="sum", fill_value=0
    )
    parts = []
    for year, group in monthly.groupby(level="season"):
        n = (end[year].year - year) * 12 + end[year].month - 6
        x = group.reindex(columns=range(n), fill_value=0)
        time = np.arange(n) - (n - 1) / 2
        parts.append(
            pd.DataFrame(
                {
                    "monthly_slope": x.to_numpy() @ time / (time @ time),
                    "active_share": x.gt(0).mean(axis=1),
                    "monthly_cv": x.std(axis=1, ddof=0) / x.mean(axis=1),
                },
                index=x.index,
            )
        )
    out = candidates.copy().join(pd.concat(parts).join(totals), on=KEY, validate="1:1")
    out["last_90_share"] = out.pop("last90") / out.minutes
    out["long_share"] = out.long_games / out.apps
    out["deadline"] = out.season.map(end)
    return out


def production(frame):
    out = frame.copy()
    out["goals90"] = 90 * out.goals / out.minutes
    out["assists90"] = 90 * out.assists / out.minutes
    groups = out.groupby("season")
    prior = (
        90
        * groups.goals.transform("sum").add(groups.assists.transform("sum"))
        / groups.minutes.transform("sum")
    )
    out["involvement90_smoothed"] = (90 * (out.goals + out.assists) + 450 * prior) / (
        out.minutes + 450
    )
    for name, keys in [
        ("age", ["season", "age"]),
        ("role", ["season", "age", "position"]),
    ]:
        peers = out.groupby(keys)
        out[name + "_minutes_pct"] = peers.minutes.rank(pct=True)
        out[name + "_production_pct"] = peers.involvement90_smoothed.rank(pct=True)
        out[name + "_n"] = peers.minutes.transform("size")
    out.loc[out.role_n < 10, ROLE] = np.nan
    return out


HISTORY = [
    "minutes_lag1",
    "minutes_lag2",
    "minutes_change",
    "apps_change",
    "prior_seasons",
    "prior_minutes",
]
MARKET = ["log_value", "value_age_days", "log_value_change", "quote_missing"]


def history(frame, stats):
    """Use all earlier appearances, including non-eligible seasons."""
    out = frame.copy()
    for lag in [1, 2]:
        prev = stats[KEY + ["minutes", "apps"]].copy()
        prev["season"] += lag
        prev = prev.rename(columns={c: f"{c}_lag{lag}" for c in ["minutes", "apps"]})
        out = out.merge(prev, on=KEY, how="left", validate="1:1")
    out["minutes_change"] = out.minutes - out.minutes_lag1
    out["apps_change"] = out.apps - out.apps_lag1
    ordered = stats.sort_values(KEY).copy()
    groups = ordered.groupby("player_id")
    ordered["prior_seasons"] = groups.cumcount()
    ordered["prior_minutes"] = groups.minutes.cumsum() - ordered.minutes
    return out.merge(
        ordered[KEY + ["prior_minutes", "prior_seasons"]],
        on=KEY,
        how="left",
        validate="1:1",
    )


def market(frame, quotes):
    prices = quotes[["player_id", "date", "market_value_in_eur"]].copy()
    prices["market_value_in_eur"] = prices.market_value_in_eur.astype(float)
    prices["date"] = pd.to_datetime(prices.date)
    prices = prices[prices.market_value_in_eur.gt(0)].sort_values("date")
    out = frame.copy()
    for lag in [0, 1]:
        out["asof"] = out.deadline - pd.DateOffset(years=lag)
        out = pd.merge_asof(
            out.sort_values("asof"),
            prices,
            by="player_id",
            left_on="asof",
            right_on="date",
            direction="backward",
            tolerance=pd.Timedelta(days=364),
        )
        out[f"quote_date_{lag}"] = out.pop("date")
        out[f"price_{lag}"] = out.pop("market_value_in_eur")
    out["value_age_days"] = (out.deadline - out.quote_date_0).dt.days.astype(float)
    out["log_value"] = np.log(out.price_0)
    out["log_value_change"] = out.log_value - np.log(out.price_1)
    out["quote_missing"] = out.price_0.isna().astype(int)
    return out.drop(columns="asof").sort_values(KEY).reset_index(drop=True)


