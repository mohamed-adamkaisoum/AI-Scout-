import pandas as pd
import streamlit as st
from scouting import fit, metrics, nearest, report, shortlist, vectors

st.set_page_config(page_title="AI Scout", layout="wide")
data = pd.read_csv("profiles.csv").set_index("player_id")
young = shortlist(data)
pages = [
    "Talent Radar",
    "Hidden Gems",
    "Player Comparison",
    "Player Similarity",
    "Club Fit",
    "AI Scouting Report",
    "Validation",
]
st.sidebar.title("AI Scout")
st.sidebar.caption("FOOTBALL   /   2025–26")
page = st.sidebar.radio("Espace recrutement", pages)
st.sidebar.divider()
st.sidebar.caption(f"{len(data):,} joueurs · {data.club.nunique()} clubs · 8 ligues")
st.sidebar.markdown(
    "[Code et méthodologie](https://github.com/mohamed-adamkaisoum/AI-Scout-)"
)
st.caption("AI SCOUT    /    EUROPE    /    JUIN 2026")
st.title(page)


def choose(title, pool):
    return st.selectbox(
        title,
        pool.index,
        format_func=lambda i: f"{data.at[i, 'name']} · {data.at[i, 'club']} ({i})",
    )


def grid(pool, extra=None):
    columns = {
        "name": "Joueur",
        **(extra or {}),
        "score": "Projection",
        "club": "Club principal",
        "position": "Poste",
        "age": "Âge",
        "minutes": "Minutes",
        "value": "M€",
        "goals": "Buts",
        "assists": "Passes D.",
    }
    view = pool[list(columns)].rename(columns=columns).copy()
    view.Projection *= 100
    view["Âge"] = view["Âge"].astype(int)
    st.caption(
        f"{len(view)} résultats · Projection sur 100 pour atteindre 1 500 minutes en 2027–28."
    )
    st.dataframe(
        view.round(2),
        hide_index=True,
        column_config={
            "Projection": st.column_config.ProgressColumn(
                "Projection", min_value=0, max_value=100, format="%.1f"
            )
        },
    )
    st.download_button(
        "Exporter en CSV",
        view.round(3).to_csv(index=False, sep=";").encode("utf-8-sig"),
        "scout.csv",
    )


if page in pages[:2]:
    pool = young.copy()
    if page == pages[1]:
        st.write(
            "Joueurs mieux classés en projection qu’en valeur marchande parmi les jeunes du même poste. L’écart est exprimé en points de percentile."
        )
        cap = st.number_input("Valeur maximale en M€", 0.0, 500.0, 5.0)
        pool = pool[(pool.value <= cap) & (pool.gap > 0)].sort_values(
            "gap", ascending=False
        )
        st.caption(
            "Estimations disponibles sur la saison. Ce filtre ne prédit ni le prix de transfert ni une plus-value."
        )
    else:
        st.write("Repérer les 18–21 ans en phase d’intégration dans leur équipe.")
        for c, n, v in zip(
            st.columns(3),
            ["Jeunes suivis", "Minutes jouées", "Horizon"],
            [len(young), "270 – 1 499", "2027–28"],
        ):
            c.metric(n, v)
    a, b, c = st.columns(3)
    for col, key, title in [(a, "league", "Championnat"), (b, "position", "Poste")]:
        selected = col.multiselect(title, sorted(young[key].unique()))
        if selected:
            pool = pool[pool[key].isin(selected)]
    pool = pool[pool.age <= c.slider("Âge maximal", 18, 21, 21)]
    grid(pool, {"gap": "Écart", "date": "Cote au"} if page == pages[1] else {})
elif page == pages[2]:
    order = pd.concat([young, data.drop(young.index)])
    left, right = st.columns(2)
    with left:
        first = choose("Premier joueur", order)
    with right:
        second = choose("Deuxième joueur", order.drop(first))
    pair = data.loc[[first, second]].copy()
    pair.score *= 100
    fields = {
        "age": "Âge",
        "minutes": "Minutes",
        "apps": "Matchs",
        "recent": "Minutes de mars à juin",
        "goals": "Buts",
        "assists": "Passes D.",
        **metrics,
        "value": "Valeur en M€",
        "score": "Projection / 100",
    }
    pair.index = [f"{r['name']} · {i}" for i, r in pair.iterrows()]
    st.table(pair[list(fields)].rename(columns=fields).T.round(2).fillna("—"))
    st.caption(
        "Projection réservée aux jeunes éligibles. La part des matchs longs va de 0 à 1."
    )
elif page == pages[3]:
    ref = choose(
        "Référence · 23 ans ou plus et au moins 1 800 minutes",
        data[(data.age >= 23) & (data.minutes >= 1800)].sort_values(
            "goals", ascending=False
        ),
    )
    x = vectors(data)
    pool = young[young.position == data.at[ref, "position"]]
    st.write(
        "Proximité au même poste selon les buts et passes par 90 minutes, la durée moyenne et la fréquence des matchs longs."
    )
    st.caption(
        "Comparaison limitée pour les gardiens et défenseurs, faute de données sur les arrêts et duels."
    )
    grid(
        nearest(pool, x, x.loc[ref]).head(10),
        {"similarity": "Proximité / 100", **metrics},
    )
elif page == pages[4]:
    club = st.selectbox("Club à renforcer", sorted(data.club.unique()))
    system = data.loc[data.club == club, "formation"].iloc[0]
    st.write(f"Système le plus fréquent · **{system}**")
    st.caption(
        "80 % de proximité avec les joueurs du poste ayant au moins 900 minutes et 20 % de minutes dans ce système parmi les formations connues. Indicateur exploratoire, sans mesure du pressing."
    )
    pool = fit(data, young, club)
    role = st.selectbox("Besoin", ["Tous"] + sorted(pool.position.unique()))
    grid(
        pool if role == "Tous" else pool[pool.position == role],
        {"fit": "Compatibilité", "exposure": "Système (%)", "similarity": "Proximité"},
    )
elif page == pages[5]:
    i = choose("Joueur à observer", young)
    note = report(young.loc[i], young)
    st.markdown(note)
    st.caption(
        "Synthèse automatique par règles et contributions de la régression logistique."
    )
    st.download_button("Télécharger le rapport", note, f"scout-{i}.md")
else:
    scores = pd.read_csv("validation.csv")
    st.write(
        "Combien des 20 premiers choix par saison ont atteint 1 500 minutes deux saisons plus tard ?"
    )
    st.bar_chart(scores.set_index("Saison")[["AI Scout", "Minutes"]], stack=False)
    st.dataframe(scores, hide_index=True)
    st.write(
        "43 réussites sur 100 contre 40 pour les minutes seules. Sur la dernière saison, 7 contre 11. Ces cinq tests exploratoires ne suffisent pas à établir un avantage durable."
    )
    st.caption(
        "AUC et précision moyenne (AP) évaluent le classement. Le score de Brier mesure l’erreur quadratique des probabilités. Plus il est bas, mieux c’est. Les départs hors des huit ligues comptent comme des échecs."
    )
