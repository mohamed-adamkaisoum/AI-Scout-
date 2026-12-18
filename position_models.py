"""Position-aware evaluation using historical FBref positions."""

import pandas as pd
import performance as p
from download_performance import ROOT
from sklearn.linear_model import LogisticRegression
import benchmark as b

ROLES = {
    "DF": [
        "tackles_won",
        "interceptions",
        "aerial_wins",
        "recoveries",
        "progressive_passes",
    ],
    "MF": [
        "key_passes",
        "progressive_passes",
        "progressive_carries",
        "recoveries",
        "tackles_won",
    ],
    "FW": ["xG", "xAG", "key_passes", "take_ons", "progressive_carries"],
}
RANKS = [c + "_pct" for c in p.RATES]
GK = ["save_rate", "psxg_delta90", "cross_rate", "sweep90", "launch_rate"]


def keeper_panel(standard, advanced, players, population):
    keys = ["fb", "season", "Squad", "Comp"]

    def clean(d):
        x = d[d.Season_End_Year.between(2018, 2024)].copy()
        x["season"] = x.Season_End_Year.astype(int) - 1
        x["fb"] = x.Url.str.extract(r"/players/([^/]+)", expand=False)
        return x

    sheets = clean(standard)
    ids = p.mapping(sheets, players, ROOT / "ids.csv")
    extra = [
        "PSxG_Expected",
        "OG_Goals",
        "Opp_Crosses",
        "Stp_Crosses",
        "#OPA_Sweeper",
        "Cmp_Launched",
        "Att_Launched",
    ]
    df = sheets.merge(clean(advanced)[keys + extra], on=keys, validate="1:1").merge(
        ids, on="fb", validate="m:1"
    )
    cols = ["Min_Playing", "GA", "SoTA", "Saves"] + extra
    group = df[df.Min_Playing.gt(0)].groupby(p.KEY)
    out = (
        group[cols].sum(min_count=1).where(group[cols].count().eq(group.size(), axis=0))
    )
    out["save_rate"] = out.Saves / out.SoTA.where(out.SoTA > 0)
    out["psxg_delta90"] = (
        90 * (out.PSxG_Expected - out.GA + out.OG_Goals) / out.Min_Playing
    )
    out["cross_rate"] = out.Stp_Crosses / out.Opp_Crosses.where(out.Opp_Crosses > 0)
    out["launch_rate"] = out.Cmp_Launched / out.Att_Launched.where(out.Att_Launched > 0)
    out["sweep90"] = 90 * out["#OPA_Sweeper"] / out.Min_Playing
    out = out.reset_index().merge(population, on=p.KEY, validate="1:1")
    keep = (
        out.age.between(18, 27)
        & out.minutes.between(270, 1499)
        & out.competition_id.isin(p.BIG5)
        & out.Min_Playing.sub(out.minutes).abs().le(90)
    )
    out = out[keep].copy()
    out["success"] = out.future.fillna(0).ge(1500)
    return out
