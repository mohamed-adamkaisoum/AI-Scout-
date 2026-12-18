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


def forecast(train, test, cols):
    if train.season.max() + 2 > test.season.min():
        raise ValueError("Training outcomes unavailable on prediction date")
    model = b.fit_model(LogisticRegression(max_iter=1000), train, cols)
    return model.predict_proba(test[cols])[:, 1]


def field_predictions(data, scenarios, years=range(2020, 2024)):
    if set(data.role) != set(ROLES) or data.duplicated(p.KEY).any():
        raise ValueError("Expected unique outfield player-seasons and three roles")
    data = data.sort_values(p.KEY).copy()
    indicators = ["role_" + role for role in ROLES]
    for role, col in zip(ROLES, indicators):
        data[col] = data.role.eq(role).astype(int)
    rows = []
    for year in years:
        train, test = b.split(data, year)
        for scenario, base in scenarios.items():
            out = test[p.KEY + ["role", "success"]].copy()
            out["scenario"] = scenario
            out["Global"] = forecast(train, test, base + RANKS)
            out["Global + poste"] = forecast(train, test, base + RANKS + indicators)
            for role, metrics in ROLES.items():
                learn = train[train.role == role]
                hold = test[test.role == role]
                out.loc[hold.index, "Séparé"] = forecast(learn, hold, base + RANKS)
                chosen = [m + "90_pct" for m in metrics]
                out.loc[hold.index, "Spécialisé"] = forecast(learn, hold, base + chosen)
            rows.append(out)
    return pd.concat(rows, ignore_index=True)


def ranked(frame, k):
    if len(frame) < k:
        raise ValueError("Not enough players")
    return frame.sort_values(["score", "player_id"], ascending=[False, True]).head(k)


def score_lists(predictions):
    from sklearn.metrics import average_precision_score, brier_score_loss

    models = ["Global", "Global + poste", "Séparé", "Spécialisé"]
    long = predictions.melt(
        id_vars=p.KEY + ["scenario", "role", "success"],
        value_vars=models,
        var_name="model",
        value_name="score",
    )
    if not long.score.between(0, 1).all():
        raise ValueError("Invalid prediction")
    rows = []
    for (scenario, season, model), frame in long.groupby(
        ["scenario", "season", "model"]
    ):
        for role, k in [("Tous", 20), ("DF", 5), ("MF", 5), ("FW", 5)]:
            group = frame if role == "Tous" else frame[frame.role == role]
            hits = int(ranked(group, k).success.sum())
            rows.append(
                dict(
                    scenario=scenario,
                    season=season,
                    model=model,
                    role=role,
                    n=len(group),
                    k=k,
                    hits=hits,
                    precision=hits / k,
                    AP=average_precision_score(group.success, group.score),
                    Brier=brier_score_loss(group.success, group.score),
                )
            )
    return pd.DataFrame(rows)


def keeper_predictions(field, gk, years=range(2020, 2024)):
    base = ["age", "minutes", "apps", "average", "recent", "long_games"]
    rows = []
    for year in years:
        hold = gk[gk.season.eq(year) & gk.age.le(21)]
        if hold.empty:
            continue
        train = gk[gk.season <= year - 2]
        pooled = pd.concat(
            [field[field.season <= year - 2], train[train.age <= 21]], ignore_index=True
        )
        out = hold[p.KEY + ["success"]].copy()
        for label, learn, cols in [
            ("Global", pooled, base),
            ("GK volume", train, base),
            ("GK spécialisé", train, base + GK),
        ]:
            out[label] = forecast(learn, hold, cols)
        rows.append(out)
    return pd.concat(rows, ignore_index=True)
