import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

leagues = dict(GB1="Angleterre", FR1="France", L1="Allemagne", IT1="Italie",
               ES1="Espagne", PO1="Portugal", NL1="Pays-Bas", BE1="Belgique")
keys = ["player_id", "season"]
games = pd.read_csv("games.csv.gz", usecols=["game_id","season","competition_id"])
games = games[games.competition_id.isin(leagues) & games.season.between(2013,2025)]
players = pd.read_csv("players.csv.gz", usecols=["player_id","name","date_of_birth","position"])
cols = ["game_id","player_id","minutes_played","goals","assists"]
matches = pd.concat(chunk.merge(games) for chunk in pd.read_csv(
    "appearances.csv.gz", usecols=cols, chunksize=200000))
matches = matches[matches.minutes_played > 0]
main = (matches.groupby(keys+["competition_id"]).minutes_played.sum()
        .reset_index().sort_values("minutes_played").drop_duplicates(keys,keep="last"))
stats = matches.groupby(keys).agg(minutes=("minutes_played","sum"), goals=("goals","sum"),
                                 assists=("assists","sum"), apps=("game_id","size")).reset_index()
future = stats[keys+["minutes"]].rename(columns={"minutes":"future"})
future.season -= 2
df = stats.merge(main[keys+["competition_id"]]).merge(players).merge(future,how="left",on=keys)
birth = pd.to_datetime(df.date_of_birth, errors="coerce")
df["age"] = df.season + 1 - birth.dt.year - (birth.dt.month > 6)
df = df[df.age.between(18,21) & df.minutes.between(270,1499)].copy()
df["league"] = df.competition_id.map(leagues)
df["average"] = df.minutes / df.apps
df["success"] = df.future.fillna(0) >= 1500
features = ["age","minutes","apps","average","goals","assists"]

def rank(year):
    train = df[df.season <= year-2]
    test = df[df.season == year].copy()
    model = make_pipeline(StandardScaler(), LogisticRegression())
    model.fit(train[features], train.success)
    test["score"] = model.predict_proba(test[features])[:,1]
    return test.sort_values("score", ascending=False)

results = []
for year in range(2019,2024):
    test = rank(year)
    results.append([year,len(test),test.success.sum(),test.head(20).success.sum(),
                    test.nlargest(20,"minutes").success.sum()])
report = pd.DataFrame(results,columns=["Saison","Éligibles","Réussites","AI Scout","Minutes"])
print(report)
report.to_csv("validation.csv",index=False)
latest = rank(2025)
print(len(latest))
latest[["name","age","position","league","minutes","apps","goals","assists","score"]].to_csv(
    "scout.csv",index=False)
