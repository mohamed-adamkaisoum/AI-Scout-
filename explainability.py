"""SHAP explanations for the binary logistic pipelines in AI Scout."""

import numpy as np
import pandas as pd
import shap
from scipy.special import expit

LABELS = dict(
    age="Âge",
    minutes="Minutes",
    apps="Apparitions",
    average="Minutes par match",
    goals="Buts",
    assists="Passes décisives",
    recent="Minutes de mars à juin",
    long_games="Matchs de 60 min ou plus",
    log_value="Log de la cote",
    value_age_days="Ancienneté de la cote",
    log_value_change="Variation de log-cote",
    quote_missing="Cote absente",
    starts="Titularisations",
    start_share="Part de titularisations",
    unused_share="Part de banc sans minute",
    late_start_share="Titularisations au printemps (part)",
    captain_share="Part avec brassard",
    role_concentration="Stabilité du poste",
    bench_entries="Entrées en jeu",
    minutes_lag1="Minutes N−1",
    minutes_lag2="Minutes N−2",
    minutes_change="Évolution des minutes",
    apps_change="Évolution des apparitions",
    prior_seasons="Saisons précédentes",
    prior_minutes="Minutes cumulées avant N",
    role_DF="Défenseur",
    role_MF="Milieu",
    role_FW="Attaquant",
)
for key, label in zip(
    [
        "xG",
        "xAG",
        "key_passes",
        "progressive_passes",
        "take_ons",
        "progressive_carries",
        "tackles_won",
        "interceptions",
        "recoveries",
        "aerial_wins",
    ],
    [
        "xG",
        "xAG",
        "Passes clés",
        "Passes progressives",
        "Dribbles réussis",
        "Courses progressives",
        "Tacles gagnés",
        "Interceptions",
        "Récupérations",
        "Duels aériens gagnés",
    ],
):
    LABELS[key + "90_pct"] = label + " (rang)"


def explain(pipe, train, test, cols):
    if train.season.max() + 2 > test.season.min():
        raise ValueError("Unavailable training outcomes")
    transform = pipe[:-1]
    model = pipe[-1]
    if list(pipe.feature_names_in_) != list(cols) or list(model.classes_) != [
        False,
        True,
    ]:
        raise ValueError("Unexpected predictors or class order")
    background = np.asarray(transform.transform(train[cols]))
    z = np.asarray(transform.transform(test[cols]))
    if z.shape[1] != len(cols):
        raise ValueError("A predictor was dropped")
    mask = shap.maskers.Independent(background, max_samples=len(background))
    result = shap.LinearExplainer(model, mask)(z)
    logits = result.base_values + result.values.sum(axis=1)
    np.testing.assert_allclose(
        logits, pipe.decision_function(test[cols]), atol=1e-9, rtol=0
    )
    np.testing.assert_allclose(
        expit(logits), pipe.predict_proba(test[cols])[:, 1], atol=1e-10, rtol=0
    )
    raw = pipe[-2].inverse_transform(z)
    return shap.Explanation(
        values=result.values,
        base_values=result.base_values,
        data=raw,
        feature_names=[LABELS.get(c, c) for c in cols],
    )


def importance(explanation):
    return pd.Series(
        np.abs(explanation.values).mean(axis=0), index=explanation.feature_names
    ).sort_values(ascending=False)


def historical(data, scenarios, years=range(2020, 2024)):
    import benchmark as b
    from sklearn.linear_model import LogisticRegression

    outputs = []
    for year in years:
        train, test = b.split(data, year)
        for scenario, cols in scenarios.items():
            model = b.fit_model(LogisticRegression(max_iter=1000), train, cols)
            values = explain(model, train, test, cols)
            frame = test[["player_id", "season", "role", "success"]].copy()
            frame["scenario"] = scenario
            frame["score"] = model.predict_proba(test[cols])[:, 1]
            frame["base_logit"] = values.base_values
            frame[["shap_" + c for c in cols]] = values.values
            outputs.append(classify(frame))
    return pd.concat(outputs, ignore_index=True)


def classify(frame, k=20):
    if (
        len(frame) < k
        or frame.season.nunique() != 1
        or frame.player_id.duplicated().any()
        or frame.scenario.nunique() != 1
        or frame.success.isna().any()
        or not frame.score.between(0, 1).all()
    ):
        raise ValueError("One complete ranking required")
    out = frame.sort_values(["score", "player_id"], ascending=[False, True]).copy()
    out["rank"] = np.arange(1, len(out) + 1)
    chosen = out["rank"] <= k
    out["case"] = np.select(
        [chosen & out.success, chosen, out.success], ["VP", "FP", "FN"], default="VN"
    )
    return out
