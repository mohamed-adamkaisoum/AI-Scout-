# AI Scout · Football analytics

**[Déploiement Docker et PostgreSQL avec accès recruteur](DEPLOYMENT.md)** · Guide de lancement, création des comptes, tests et publication HTTPS temporaire.

**Quels jeunes joueurs encore peu utilisés pourraient s’installer durablement en première division ?**

La [plateforme React, TypeScript et Tailwind CSS](web/README.md) utilise FastAPI pour classer les joueurs et expliquer chaque projection. Une application Streamlit est également disponible. Le modèle estime la probabilité de franchir un seuil de temps de jeu futur. Le talent individuel reste à évaluer sur le terrain.

**2025–26** · 3 249 joueurs adultes avec au moins 270 minutes · 148 clubs · 310 candidats de 18 à 21 ans · 303 candidats avec une cote disponible.

## Pipeline et API FastAPI

[Guide de lancement et exemples](API.md) · [Documentation interactive locale](http://127.0.0.1:8000/docs)

Le pipeline prépare les sources, valide les trois variantes dans MLflow et publie 930 prédictions vérifiées. L’API propose le classement, les profils, les explications et la prédiction à la demande. Les mises à jour sont chargées sans redémarrage.

## Résultats historiques

Chaque méthode sélectionne 20 joueurs en fin de saison. Une réussite correspond à au moins 1 500 minutes en championnat pendant la saison N+2, dans les huit ligues observées.

| Saison de sélection | Candidats | Réussites totales | Modèle / 20 | Minutes seules / 20 | ROC AUC | AP | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|
|2019–20|237|81|8|8|0,558|0,405|0,231|
|2020–21|264|69|13|10|0,696|0,472|0,178|
|2021–22|240|62|8|8|0,653|0,378|0,184|
|2022–23|269|84|7|3|0,602|0,382|0,211|
|2023–24|269|81|7|11|0,620|0,405|0,203|

**Précision à 20 de 43 % contre 40 %** sur cinq saisons, pour un taux de réussite global de 377/1 279 (29,5 %). La version initiale sans les deux variables d’utilisation supplémentaires obtenait 40 %. Deux saisons gagnées, deux égalités, une défaite. L’écart est fragile et les mêmes joueurs peuvent revenir. Ces saisons ont servi à explorer les variables. Une nouvelle cohorte indépendante est nécessaire pour confirmer le gain.

La ROC AUC moyenne de 0,626 mesure la capacité à ordonner les cas positifs devant les négatifs. AP désigne la précision moyenne sur la courbe précision-rappel. Brier mesure l’erreur quadratique des probabilités. La calibration par poste reste à étudier.

## Reproduire sous Windows

Python 3.12, Git et curl doivent être disponibles. Les données ne sont pas versionnées.

~~~powershell
git clone https://github.com/mohamed-adamkaisoum/AI-Scout-.git
Set-Location AI-Scout-
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe download.py
.\.venv\Scripts\python.exe train.py
.\.venv\Scripts\python.exe smoke.py
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8517
~~~

[Source Transfermarkt via dcaribou](https://github.com/dcaribou/transfermarkt-datasets). Les quatre tables sont players, appearances, games et player_valuations. Comparer les empreintes de Get-FileHash *.gz avec SHA256SUMS pour identifier un changement de données. Les téléchargements dépendent de la disponibilité de la source. Vérifier les conditions avant réutilisation ou diffusion.

## Méthode

- **Population** — Premières divisions d’Allemagne, Angleterre, Belgique, Espagne, France, Italie, Pays-Bas et Portugal. Une ligne par joueur et saison. Les minutes sont cumulées entre clubs. Le club et le championnat principaux sont ceux où le joueur a joué le plus.
- **Candidats** — 18 à 21 ans au 30 juin, 270 à 1 499 minutes. Les joueurs déjà installés, les mineurs et les joueurs hors périmètre sont exclus du classement.
- **Validation temporelle** — Pour chaque saison N, entraînement depuis 2013–14 jusqu’à N−2 inclus. Standardisation ajustée sur les données d’entraînement puis régression logistique. La projection de juin 2026 vise la saison 2027–28.
- **Variables** — Âge, minutes, matchs, minutes par match, buts, passes décisives, minutes de mars à juin et nombre de matchs d’au moins 60 minutes. Le modèle ne voit ni les cotes ni la fiche actuelle du club. La position de la fiche sert aux comparaisons et peut avoir évolué.
- **Biais** — Un départ vers une autre ligue, une blessure ou une donnée absente peut compter comme un échec. Le temps de jeu dépend de la concurrence et de l’entraîneur. Les indicateurs offensifs décrivent mal certains postes.

## Parcours recruteur

| Module | Méthode et interprétation |
|---|---|
| Talent Radar | Classement par sortie du modèle × 100, filtres et export CSV. |
| Hidden Gems | Écart entre percentiles de projection et de cote au même poste. Dernière estimation disponible entre juillet 2025 et juin 2026. Les valeurs absentes sont exclues. Hypothèse de sous-évaluation à vérifier. |
| Player Comparison | Comparaison de deux profils de la base avec totaux, volumes et ratios par 90 minutes. |
| Player Similarity | Référence de 23 ans ou plus avec au moins 1 800 minutes. Recherche des dix jeunes les plus proches au même poste. |
| Club Fit | 80 % de proximité avec le profil moyen du poste parmi les joueurs à 900 minutes ou plus du club principal et 20 % de part des minutes dans son système dominant. Les joueurs du club sont exclus. Pondération exploratoire sans validation sur les transferts. |
| AI Scouting Report | Rapport Markdown généré par règles. Les trois contributions principales sont les variables standardisées multipliées par leurs coefficients, en log-odds. Ces effets ne démontrent aucune causalité. |

La proximité utilise buts et passes par 90 minutes, durée moyenne et part des matchs de 60 minutes ou plus. Les ratios offensifs sont ramenés vers la moyenne du poste avec un poids individuel de minutes / (minutes + 450). Après standardisation par poste, la proximité vaut 100 / (1 + distance quadratique moyenne racine). La formation est celle déclarée au début du match. Elle ne décrit ni les changements tactiques ni le pressing.

## Pour le CV

Développement d’une application de scouting football sur huit championnats européens. Construction d’un pipeline de données, évaluation temporelle d’une régression logistique sur 1 279 observations joueur-saison, recherche de profils similaires et génération de rapports explicables avec Streamlit.

## Analyse exploratoire avec Jupyter

[Lire le notebook exécuté avec ses graphiques](EDA.ipynb) · [Historique de l’analyse](https://github.com/mohamed-adamkaisoum/AI-Scout-/commits/main/EDA.ipynb)

L’étude couvre 2 758 observations de 2 114 joueurs dont l’horizon N+2 est écoulé. Les cinq tests chronologiques utilisent 1 279 de ces observations. Le notebook audite la couverture des matchs, distingue les absences en N+2, rééchantillonne par joueur et compare plusieurs seuils de réussite.

**Résultat clé** — Ajouter les minutes de mars à juin au modèle initial fait passer le nombre de réussites de 40 à 43 sur 100 sélections. Ajouter ensuite le nombre de matchs longs ne change pas ce total. L’avantage varie selon la saison et reste à confirmer sur une nouvelle cohorte.

Depuis la racine du projet après téléchargement des données, ouvrir le notebook avec les commandes suivantes. Les exports de l’application restent intacts.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-eda.txt
.\.venv\Scripts\python.exe -m jupyterlab EDA.ipynb
~~~

## Feature engineering avancé

[Notebook 02 exécuté](Feature_Engineering.ipynb) · [Transformations réutilisables](features.py) · [Tests](test_features.py)

Dans le même environnement que l’EDA, lancer la commande suivante après téléchargement des données.

~~~powershell
.\.venv\Scripts\python.exe -m jupyterlab Feature_Engineering.ipynb
~~~

Le notebook construit 21 prédicteurs supplémentaires et deux rangs par âge et poste réservés à la description. Il exporte localement features_scout.csv (3 325 observations, deux clés et 29 prédicteurs sans cible) et features_validation.csv (35 évaluations). La date de sélection est le 30 juin ou, si la saison est prolongée, le dernier match des huit ligues. En 2019–20, elle tombe le 2 août 2020.

Sur cinq saisons, la référence enrichie des seules variables de marché atteint **53 réussites sur 100 sélections**, contre 45 pour un classement par cote et 43 pour la référence. Sans données de marché, l’ajout des historiques sportifs seuls atteint 47. Le modèle incluant toutes les variables atteint 48. Ces essais réutilisent les saisons explorées et demandent confirmation sur une cohorte indépendante. L’application conserve son modèle initial à huit variables.

## Entraînement et comparaison des modèles

[Notebook 03 exécuté](Model_Training_and_Comparison.ipynb) · [Protocole et modèles](benchmark.py) · [Tests](test_benchmark.py)

Depuis la racine, avec les quatre sources téléchargées et Python 3.12 dans l’environnement virtuel, lancer les commandes suivantes. Le notebook reconstruit les variables sans dépendre des CSV des étapes précédentes.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe -m jupyterlab Model_Training_and_Comparison.ipynb
~~~

**Réussites sur 100 places**, cinq sélections chronologiques de 20 joueurs.

| Modèle | Sport (25 variables) | Sport et marché (29 variables) |
|---|---:|---:|
| Régression logistique | 44 | 48 |
| Random Forest | 40 | 42 |
| Extra Trees | 43 | 46 |
| Gradient Boosting | 38 | 47 |
| XGBoost | 43 | 43 |
| LightGBM | 43 | 42 |
| CatBoost | 39 | 45 |

Les variantes logistiques à 14 variables sans cotes et à 12 variables avec cotes obtiennent respectivement 47 et 53 réussites. Ces comparaisons à paramètres fixes réutilisent les mêmes saisons. La généralisation à une nouvelle cohorte reste à évaluer. L’application reste inchangée.

Le notebook exporte localement les 70 évaluations principales dans model_metrics.csv et deux classements de la cohorte 2025–26 dans model_shortlists.csv. Les indicateurs de sélection désignent les 20 premiers de chaque classement. Aucun résultat 2027–28 ne figure dans ces projections.

## Optuna et budget de recrutement

[Notebook 04 exécuté](04_Hyperparameter_Optimization.ipynb) · [Recherche](tuning.py) · [Tests](test_tuning.py)

Depuis la racine après téléchargement des données, avec Python 3.12 dans l’environnement virtuel

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-optuna.txt
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe -m jupyterlab 04_Hyperparameter_Optimization.ipynb
~~~

Dix études de 28 essais, sept familles et trois saisons internes par essai. Chaque saison externe est évaluée après réentraînement du réglage retenu sur les cohortes disponibles. Les fichiers locaux optuna_trials.csv et optuna_results.csv contiennent les essais et les résultats externes.

| Scénario | Référence logistique | Sélection Optuna |
|---|---:|---:|
| Sport · 14 variables | 47/100 | 41/100 |
| Marché · 12 variables | 53/100 | 51/100 |

Les références restent préférables pour ces cinq saisons. La référence avec cotes obtient 20 réussites sur 25 en limitant la liste à cinq joueurs par an, contre 53 sur 100 pour vingt joueurs. Le rappel global passe de 14,1 % à 5,3 % quand la liste est réduite. Cette analyse exploratoire ne remplace pas une validation prospective.

## Compositions et trajectoires Golden Boy

[Notebook 05 exécuté](05_Advanced_Football_Data_Enrichment.ipynb) · [Identifiants et sources Tuttosport](golden_boy.json) · [Transformations](enrichment.py)

Depuis la racine, dans l’environnement du notebook 04 et après téléchargement des quatre tables principales, récupérer les compositions et relancer le notebook.

~~~powershell
.\.venv\Scripts\python.exe download_lineups.py
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe -m jupyterlab 05_Advanced_Football_Data_Enrichment.ipynb
~~~

Sur 34 541 matchs, 34 385 disposent de 22 titulaires sans doublons joueur-match. Sept variables décrivent l’utilisation sur les feuilles. Le notebook exporte localement lineup_features.csv, golden_boy_followup.csv et enrichment_scores.csv.

**Trajectoires.** Les listes de 20 finalistes de 2018 à 2021 regroupent 64 joueurs distincts. Dans les quatre saisons après la première édition observée, 48 atteignent 1 500 minutes au moins deux fois, 12 restent sous le seuil et 4 sont indéterminés. Cet indicateur de temps de jeu dans huit ligues ne juge pas toute une carrière.

**Entraînement.** Sur 59 premières nominations avec statistiques dans le périmètre, 24 observations sont déjà présentes. Les 35 autres sont ajoutées au fur et à mesure que la cible en N+2 devient observable. La nomination elle-même ne sert jamais de prédicteur.

| Réussites sur 100 places | Référence | Compositions | Finalistes ajoutés | Les deux |
|---|---:|---:|---:|---:|
| Sport | 47 | 53 | 46 | 53 |
| Marché | 53 | 56 | 53 | 55 |

Le gain du scénario marché avec compositions disparaît si on retire 2019–20. Les résultats restent exploratoires. L’application conserve son modèle précédent.

## Analyse avancée des performances

[Notebook 06 exécuté](06_Advanced_Performance_Analytics.ipynb) · [Calcul des indicateurs](performance.py) · [Tests](test_performance.py)

Depuis la racine avec Python 3.12 et les données du notebook 05 (download.py et download_lineups.py), exécuter les commandes suivantes.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-performance.txt
.\.venv\Scripts\python.exe download_performance.py
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe -m jupyterlab 06_Advanced_Performance_Analytics.ipynb
~~~

Les [statistiques FBref archivées](https://github.com/JaseZiv/worldfootballR_data/releases/tag/fb_big5_advanced_season_stats) couvrent sept saisons complètes communes entre 2017–18 et 2023–24 dans les cinq grands championnats. Les empreintes des fichiers figurent dans SHA256-PERFORMANCE. Les [indisponibilités signalées](https://github.com/salimt/football-datasets/tree/main/datalake/transfermarkt/player_injuries) sont étudiées séparément et ne figurent pas dans les exports individuels.

La comparaison porte sur 546 observations de joueurs de champ en test, avec 20 choix par saison de 2020–21 à 2023–24. Les références incluent les compositions. Les rangs comparent dix mesures par 90 minutes au même poste et dans la même saison.

| Réussites sur 80 | Référence | Actions par 90 | Rangs par poste | Absences | Rangs et absences |
|---|---:|---:|---:|---:|---:|
| Sport | 31 | 36 | 36 | 29 | 36 |
| Marché | 38 | 38 | 42 | 37 | 42 |

Le gain avec les rangs doit être confirmé sur une nouvelle cohorte. Les données récentes étant partielles, ces indicateurs ne sont pas appliqués à la sélection 2025–26. Le périmètre diffère des notebooks précédents.

## Modèles par poste

[Notebook 07 exécuté](07_Position_Specific_Models.ipynb) · [Modèles](position_models.py) · [Tests](test_positions.py)

Reprendre l’environnement du notebook 06. Les notebooks 02, 05 et 06 génèrent respectivement features_scout.csv, lineup_features.csv et performance_profiles.csv. Les données de départ de train.py doivent rester disponibles. Les [deux tables FBref des gardiens](https://github.com/JaseZiv/worldfootballR_data/releases/tag/fb_big5_advanced_season_stats) sont téléchargées séparément.

~~~powershell
.\.venv\Scripts\python.exe download_keepers.py
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe -m jupyterlab 07_Position_Specific_Models.ipynb
~~~

Sur 546 observations de test dans cinq championnats, le recrutement libre de 20 joueurs par saison donne les résultats suivants de 2020–21 à 2023–24.

| Réussites sur 80 | Global | Global avec poste | Séparé par poste | Spécialisé avec cinq indicateurs |
|---|---:|---:|---:|---:|
| Sans cotes | 36 | 40 | 34 | 35 |
| Avec cotes | 42 | 42 | 34 | 39 |

Pour cinq attaquants par saison sans cotes, la spécialisation atteint 8 réussites sur 20 contre 5 pour le modèle global. Avec les cotes elle tombe à 6 contre 9. Les gardiens sont évalués séparément avec seulement dix observations jeunes en test. Les résultats restent exploratoires et le modèle de l’application est inchangé.

Les sorties locales sont position_metrics.csv, position_predictions.csv et keeper_metrics.csv.

## Learning to Rank et Ensemble Learning

[Notebook 08 exécuté](08_Learning_to_Rank_and_Ensemble.ipynb) · [Fonctions de classement](ranking.py) · [Tests](test_ranking.py)

Utiliser les quatre sources principales de download.py et les exports des notebooks 02, 05 et 06 (features_scout.csv, lineup_features.csv, performance_profiles.csv). Les tables spécifiques aux gardiens ne sont pas requises.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-performance.txt
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe -m jupyterlab 08_Learning_to_Rank_and_Ensemble.ipynb
~~~

Chaque saison forme un groupe de classement. La cible est le seuil de 1 500 minutes en N+2. Les résultats disponibles pour apprendre s’arrêtent à N−2. Sur quatre saisons de joueurs de champ, la référence logistique avec poste obtient 40/80 sans cotes et 42/80 avec cotes. Aucun des trois modèles de classement ne la dépasse. Les métriques incluent les précisions et NDCG à 5, 10 et 20 ainsi que MAP@20.

Les ensembles apprennent à partir des prédictions hors entraînement de 2019 et des saisons suivantes. On les compare sur les trois saisons communes de 2021–22 à 2023–24, soit 407 observations.

| Réussites sur 60 | Référence avec poste | Moyenne uniforme | Pondération par NDCG | Stacking |
|---|---:|---:|---:|---:|
| Sans cotes | 29 | 28 | 27 | 27 |
| Avec cotes | 32 | 25 | 26 | 27 |

Les sorties locales ranking_metrics.csv, ranking_scores.csv et ranking_weights.csv contiennent les métriques par saison, les scores et les poids historiques. Les ensembles appris restent vides pour 2020. Les rangs ne sont pas des probabilités. L’application reste inchangée.

## Explicabilité des modèles avec SHAP

[Notebook 09 exécuté](09_Model_Explainability_SHAP.ipynb) · [Contributions et analyse des erreurs](explainability.py) · [Tests](test_explainability.py)

Conserver les sources principales de download.py et les exports features_scout.csv, lineup_features.csv, performance_profiles.csv et position_predictions.csv des notebooks 02, 05, 06 et 07. Depuis la racine du dépôt, utiliser Python 3.12.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-shap.txt
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe -m jupyterlab 09_Model_Explainability_SHAP.ipynb
~~~

LinearExplainer vérifie les 310 scores du modèle 2025–26 de l’application et 1 092 scores hors entraînement produits par les deux références avec poste. Chaque fenêtre utilise son propre historique. Les contributions sont additives en log-odds. Les variables corrélées peuvent partager le même signal. Les contributions expliquent le calcul et ne démontrent aucune causalité.

Le notebook contient un graphique d’importance globale, un beeswarm, une fiche waterfall modifiable via joueur_id, une comparaison des erreurs de sélection et une analyse des écarts au rang 20. Les exports shap_app.csv et shap_historical.csv restent locaux. Pour la promotion 2025–26, les résultats 2027–28 sont encore inconnus.

## MLflow et suivi des expériences

[Notebook 10 exécuté](10_MLflow_Experiment_Tracking.ipynb) · [Entraînements](experiment_runs.py) · [Registre](model_registry.py) · [Archives](archive_runs.py) · [Tests](test_tracking.py)

Avec Python 3.12 dans l’environnement virtuel du projet, depuis la racine, télécharger les sources si elles sont absentes puis exécuter le notebook.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-mlflow.txt
.\.venv\Scripts\python.exe download.py
.\.venv\Scripts\python.exe -m jupyterlab 10_MLflow_Experiment_Tracking.ipynb
~~~

Pour consulter les résultats, lancer le serveur dans un deuxième terminal puis ouvrir [MLflow local](http://127.0.0.1:5058).

~~~powershell
.\.venv\Scripts\python.exe tracking.py
~~~

- **AI Scout - validation temporelle** contient trois exécutions principales, quinze fenêtres annuelles et trois entraînements finaux. Dans Experiments, filtrer avec `tags.kind = 'backtest'` puis comparer les courbes annual_hits. Les manifestes conservent les empreintes des sources et du code, les variables et les versions des dépendances.
- **Models** contient les pipelines AI-Scout-Application, AI-Scout-Sport et AI-Scout-Marche. Chaque version est rechargée par URI. Le tag verified confirme que les deux colonnes de probabilités sont reproduites sur 310 candidats. La colonne 1 correspond au seuil de 1 500 minutes. Aucun déploiement automatique.
- **AI Scout - archives** importe les CSV agrégés des notebooks 02 à 08 lorsqu’ils existent. La première exécution complète a importé 663 lignes en 99 groupes, dont 280 essais Optuna. Ces résultats historiques ont des périmètres différents.

Les empreintes permettent de réutiliser les entraînements terminés. Pour répéter volontairement une expérience, utiliser force=True dans backtest. Le stockage SQLite et les artefacts sont locaux dans .mlflow et exclus du dépôt. Le serveur sert à consulter les résultats. Les entraînements sont exécutés dans Jupyter.
