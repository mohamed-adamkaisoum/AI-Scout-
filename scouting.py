import numpy as np
import pandas as pd

labels = dict(
    age="Âge",
    minutes="Minutes",
    apps="Matchs",
    average="Minutes par match",
    goals="Buts",
    assists="Passes décisives",
    recent="Minutes de mars à juin",
    long_games="Matchs de 60 min ou plus",
)
metrics = dict(
    g90="Buts / 90",
    a90="Passes D. / 90",
    average="Min / match",
    duration="Part de matchs ≥ 60 min",
)


def shortlist(data):
    youth = data.dropna(subset=["score"]).copy()
    priced = youth.value.gt(0)
    groups = youth[priced].groupby("position")
    youth["gap"] = 100 * (groups.score.rank(pct=True) - groups.value.rank(pct=True))
    return youth.sort_values("score", ascending=False)


def vectors(data):
    # Shrink noisy per-90 figures towards the positional mean.
    x = data[list(metrics)].copy()
    weight = data.minutes / (data.minutes + 450)
    for col in ["g90", "a90"]:
        x[col] = weight * x[col] + (1 - weight) * x[col].groupby(
            data.position
        ).transform("mean")
    groups = x.groupby(data.position)
    return (
        (x - groups.transform("mean")) / groups.transform("std").replace(0, 1)
    ).fillna(0)


def nearest(pool, vectors, reference):
    distance = np.sqrt(((vectors.loc[pool.index] - reference) ** 2).mean(axis=1))
    return pool.assign(similarity=100 / (1 + distance)).sort_values(
        "similarity", ascending=False
    )


def fit(data, youth, club):
    x = vectors(data)
    roster = data[(data.club == club) & (data.minutes >= 900)]
    candidates = youth[youth.club != club]
    parts = []
    for role, group in roster.groupby("position"):
        center = x.loc[group.index].mean()
        parts.append(nearest(candidates[candidates.position == role], x, center))
    if not parts:
        return candidates.head(0).assign(similarity=np.nan)
    result = pd.concat(parts)
    system = data.loc[data.club == club, "formation"].iloc[0]
    result["exposure"] = 100 * result.get("system_" + system, np.nan)
    result["fit"] = (0.8 * result.similarity + 0.2 * result.exposure).fillna(
        result.similarity
    )
    return result.sort_values("fit", ascending=False)


def report(row, peers):
    impacts = pd.Series({label: row["impact_" + key] for key, label in labels.items()})
    median = peers[peers.position == row.position].minutes.median()
    market = (
        f"{row.value:.2f} M€ au {row.date}" if pd.notna(row.value) else "indisponible"
    )
    lines = [
        f"# {row['name']} · {row.club}",
        f"{row.position} · {row.age:.0f} ans · {row.league} · 2025–26",
        f"**Projection 2027–28** — Score de {100 * row.score:.1f}/100 pour atteindre 1 500 minutes dans les huit ligues.",
        f"**Utilisation** — {row.minutes} minutes en {row.apps} matchs, contre {median:.0f} minutes en médiane chez les jeunes du même poste. {row.recent} minutes entre mars et juin.",
        f"**Production** — {row.goals} buts et {row.assists} passes décisives. Valeur estimée {market}.",
        "**Principaux effets sur le score** — Contributions au log-odds par rapport à la moyenne d’entraînement, sans interprétation causale.",
    ]
    lines.append(
        "\n".join(
            f"- {name} ({impacts[name]:+.3f})"
            for name in impacts.abs().nlargest(3).index
        )
    )
    check = {
        "Gardien": "les sorties aériennes et la relance sous pression",
        "Défenseur": "la couverture en transition et les duels",
        "Milieu": "les prises d’information et les passes sous pression",
        "Attaquant": "les appels sans ballon et la qualité des occasions",
    }
    lines.append(
        "**À vérifier en vidéo** — Observer "
        + check.get(row.position, "le rôle tactique")
        + " sur plusieurs matchs complets. Vérifier aussi la disponibilité physique et le contexte de sélection."
    )
    return "\n\n".join(lines)
