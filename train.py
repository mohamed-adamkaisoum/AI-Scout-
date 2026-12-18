import pandas as pd
from sklearn.metrics import roc_auc_score, brier_score_loss, average_precision_score
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

leagues = dict(
    GB1="Angleterre",
    FR1="France",
    L1="Allemagne",
    IT1="Italie",
    ES1="Espagne",
    PO1="Portugal",
    NL1="Pays-Bas",
    BE1="Belgique",
)
keys = ["player_id", "season"]
games = pd.read_csv(
    "games.csv.gz",
    usecols=[
        "game_id",
        "season",
        "competition_id",
        "home_club_id",
        "home_club_name",
        "home_club_formation",
        "away_club_formation",
        "away_club_id",
    ],
    low_memory=False,
)
games = games[games.competition_id.isin(leagues) & games.season.between(2013, 2025)]
players = pd.read_csv(
    "players.csv.gz", usecols=["player_id", "name", "date_of_birth", "position"]
)
season_games = games[games.season == 2025]
systems = pd.concat(
    [
        season_games[["game_id", side + "_club_id", side + "_club_formation"]].set_axis(
            ["game_id", "player_club_id", "system"], axis=1
        )
        for side in ["home", "away"]
    ]
)
systems["home_club_name"] = systems.player_club_id.map(
    season_games.groupby("home_club_id").home_club_name.first()
)
clubs = systems.groupby("player_club_id").agg(
    club=("home_club_name", "first"),
    formation=(
        "system",
        lambda x: x.value_counts().index[0] if x.count() else "ND",
    ),
)
games = games[["game_id", "season", "competition_id"]]
cols = [
    "date",
    "player_club_id",
    "game_id",
    "player_id",
    "minutes_played",
    "goals",
    "assists",
]
matches = pd.concat(
    chunk.merge(games)
    for chunk in pd.read_csv("appearances.csv.gz", usecols=cols, chunksize=200000)
)
matches = matches[matches.minutes_played > 0]
matches["recent"] = matches.minutes_played.where(
    matches.date.str[5:7].isin(["03", "04", "05", "06"]), 0
)
matches["long_game"] = matches.minutes_played >= 60
main = (
    matches.groupby(keys + ["competition_id"])
    .minutes_played.sum()
    .reset_index()
    .sort_values("minutes_played")
    .drop_duplicates(keys, keep="last")
)
stats = (
    matches.groupby(keys)
    .agg(
        recent=("recent", "sum"),
        long_games=("long_game", "sum"),
        minutes=("minutes_played", "sum"),
        goals=("goals", "sum"),
        assists=("assists", "sum"),
        apps=("game_id", "size"),
    )
    .reset_index()
)
future = stats[keys + ["minutes"]].rename(columns={"minutes": "future"})
future.season -= 2
df = (
    stats.merge(main[keys + ["competition_id"]])
    .merge(players)
    .merge(future, how="left", on=keys)
)
birth = pd.to_datetime(df.date_of_birth, errors="coerce")
df["age"] = df.season + 1 - birth.dt.year - (birth.dt.month > 6)
df["average"] = df.minutes / df.apps
df["league"] = df.competition_id.map(leagues)
df["position"] = df.position.replace(
    {
        "Attack": "Attaquant",
        "Defender": "Défenseur",
        "Midfield": "Milieu",
        "Goalkeeper": "Gardien",
    }
).fillna("Inconnu")
current = matches[matches.season == 2025]
usage = current.merge(systems, on=["game_id", "player_club_id"], validate="m:1")
shares = usage.pivot_table(
    index="player_id",
    columns="system",
    values="minutes_played",
    aggfunc="sum",
    fill_value=0,
)
shares = shares.div(shares.sum(axis=1), axis=0).add_prefix("system_")
primary = (
    current.groupby(["player_id", "player_club_id"])
    .minutes_played.sum()
    .reset_index()
    .sort_values("minutes_played")
    .drop_duplicates("player_id", keep="last")
)
profiles = (
    df[(df.season == 2025) & (df.minutes >= 270) & (df.age >= 18)]
    .merge(primary[["player_id", "player_club_id"]])
    .join(clubs, on="player_club_id")
)
values = pd.read_csv(
    "player_valuations.csv.gz", usecols=["player_id", "date", "market_value_in_eur"]
)
values = values[values.date.between("2025-07-01", "2026-06-30")].sort_values("date")
profiles = profiles.merge(
    values.drop_duplicates("player_id", keep="last"), how="left", on="player_id"
)
profiles = profiles.join(shares, on="player_id")
profiles["value"] = profiles.market_value_in_eur / 1e6
profiles["g90"] = 90 * profiles.goals / profiles.minutes
profiles["a90"] = 90 * profiles.assists / profiles.minutes
profiles["duration"] = profiles.long_games / profiles.apps
population = df
df = df[df.age.between(18, 21) & df.minutes.between(270, 1499)].copy()

df["success"] = df.future.fillna(0) >= 1500
features = [
    "age",
    "minutes",
    "apps",
    "average",
    "goals",
    "assists",
    "recent",
    "long_games",
]


def rank(year):
    train = df[df.season <= year - 2]
    test = df[df.season == year].copy()
    model = make_pipeline(StandardScaler(), LogisticRegression())
    model.fit(train[features], train.success)
    test["score"] = model.predict_proba(test[features])[:, 1]
    contributions = model[0].transform(test[features]) * model[1].coef_[0]
    for i, feature in enumerate(features):
        test["impact_" + feature] = contributions[:, i]
    return test.sort_values("score", ascending=False)


if __name__ == "__main__":
    results = []
    for year in range(2019, 2024):
        test = rank(year)
        results.append(
            [
                year,
                len(test),
                test.success.sum(),
                test.head(20).success.sum(),
                test.nlargest(20, "minutes").success.sum(),
                roc_auc_score(test.success, test.score),
                average_precision_score(test.success, test.score),
                brier_score_loss(test.success, test.score),
            ]
        )
    report = pd.DataFrame(
        results,
        columns=[
            "Saison",
            "Éligibles",
            "Réussites",
            "AI Scout",
            "Minutes",
            "AUC",
            "AP",
            "Brier",
        ],
    ).round(4)
    print(report)
    report.to_csv("validation.csv", index=False)
    latest = rank(2025)
    print(len(latest))
    profiles = profiles.merge(
        latest[["player_id", "score"] + ["impact_" + f for f in features]],
        how="left",
        on="player_id",
        validate="1:1",
    )
    profiles.drop(columns=["future", "date_of_birth"]).to_csv("profiles.csv", index=False)
    latest[
        [
            "name",
            "age",
            "position",
            "league",
            "minutes",
            "apps",
            "goals",
            "assists",
            "score",
        ]
    ].to_csv("scout.csv", index=False)
