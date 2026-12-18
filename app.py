import pandas as pd
import streamlit as st

st.set_page_config(page_title="AI Scout", layout="wide")
st.caption("AI SCOUT   /   FOOTBALL    •    SAISON 2025–26")
st.title("Jeunes joueurs à observer")
st.write("Quels joueurs de 18 à 21 ans pourraient atteindre 1 500 minutes en championnat en 2027–28 ?")
df = pd.read_csv("scout.csv")
df.position = df.position.replace({"Attack":"Attaquant","Defender":"Défenseur",
    "Midfield":"Milieu","Goalkeeper":"Gardien"}).fillna("Inconnu")
a,b,c = st.columns(3)
countries = a.multiselect("Championnat principal", sorted(df.league.unique()))
roles = b.multiselect("Poste", sorted(df.position.unique()))
age = c.slider("Âge maximal au 30 juin 2026",18,21,21)
view = df[df.age <= age].copy()
if countries:
    view = view[view.league.isin(countries)]
if roles:
    view = view[view.position.isin(roles)]
view.age = view.age.astype(int)
view.score = (100*view.score).round(1)
view.columns = ["Joueur","Âge","Poste","Pays","Minutes","Matchs","Buts","Passes D.","Score"]
view = view[["Joueur","Score",*view.columns[1:-1]]]
st.subheader(f"{len(view)} profils")
st.caption("Score sur 100 issu du modèle de temps de jeu. Une blessure ou un départ hors des huit ligues peut modifier la trajectoire.")
st.dataframe(view, hide_index=True, column_config={"Score":st.column_config.ProgressColumn(
    "Score", min_value=0,max_value=100,format="%.1f")})
st.download_button("Exporter la sélection",view.to_csv(index=False,sep=";").encode("utf-8-sig"),"selection.csv")
with st.expander("Comment le modèle a-t-il été testé ?"):
    st.write("Chaque saison, combien des 20 joueurs retenus ont atteint le seuil deux saisons plus tard ? La colonne Minutes donne le résultat du classement par temps de jeu seul.")
    st.dataframe(pd.read_csv("validation.csv"),hide_index=True)
    st.write("La régression logistique utilise l’âge, les minutes, le nombre de matchs, les minutes par match, les buts et les passes décisives. Le poste sert uniquement au filtrage.")
st.markdown("[Données historiques Transfermarkt via dcaribou](https://github.com/dcaribou/transfermarkt-datasets)")
