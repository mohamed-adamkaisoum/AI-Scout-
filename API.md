# AI Scout · Pipeline et API FastAPI

## Installation

Dans le dossier du projet avec Python 3.12, PowerShell et curl, créer l’environnement si nécessaire puis exécuter les commandes suivantes.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-api.txt
.\.venv\Scripts\python.exe pipeline.py --fetch
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
~~~

Ouvrir [Swagger UI](http://127.0.0.1:8000/docs) ou [OpenAPI JSON](http://127.0.0.1:8000/openapi.json). Pour inspecter les expériences, lancer séparément `python tracking.py` dans le même environnement puis ouvrir [MLflow](http://127.0.0.1:5058).

## Cycle de publication

1. `--fetch` télécharge uniquement les sources absentes. Chaque empreinte est comparée à SHA256SUMS. Un fichier différent arrête le traitement. La disponibilité des archives dépend de l’hébergeur.
2. Le pipeline reconstruit les variables de jeu et les cotes datées sans notebook. Les candidats ont entre 18 et 21 ans et entre 270 et 1 499 minutes en 2025–26. La cible est de jouer au moins 1 500 minutes en 2027–28 dans les huit ligues.
3. Les validations couvrent cinq saisons de sélection avec un décalage de deux saisons. Les 2 758 observations étiquetées servent au réentraînement final. `python pipeline.py` réutilise les validations et versions identiques. `python pipeline.py --force` relance les validations et crée de nouvelles versions MLflow.
4. Chaque modèle est rechargé. Le pipeline extrait les médianes, les paramètres de standardisation et les coefficients logistiques. Il compare les 930 prédictions du calcul portable à MLflow, avec une tolérance absolue de 1e-10. Il contrôle aussi la variante Application par rapport à train.py.
5. Un verrou évite les exécutions simultanées. Le remplacement atomique de `.scout/current.json` se fait après validation. En cas d’échec avant publication, le service garde la dernière version. La nouvelle version est chargée à la prochaine requête. Ni les fichiers locaux ni la base du registre ne sont publiés sur GitHub.

La parité vérifie le calcul, pas la performance future. Le millésime et les effectifs sont fixés pour cette version. Une nouvelle saison demande une actualisation des sources, des fenêtres temporelles et des tests. Streamlit conserve ses propres exports.

## Routes

| Méthode | Route | Fonction |
|---|---|---|
| GET | /health | Processus actif |
| GET | /ready | Version et effectif disponibles ou erreur 503 |
| GET | /v1/models | Versions MLflow, variables et métriques historiques |
| GET | /v1/players | Liste triée, 20 joueurs par défaut |
| GET | /v1/players/{player_id} | Profil et trois classements |
| GET | /v1/players/{player_id}/explanation | Contributions au logit et champs imputés |
| POST | /v1/predict | Profil libre avec le modèle Application, sans sauvegarde |

La liste et les explications acceptent model=application (défaut), sport (historique de jeu) ou marche (cotes). Pour la liste, utiliser q pour le nom ou le club, league, position, max_age, offset et limit de 1 à 100. Le rang reste global après filtrage. Les égalités sont départagées par identifiant.

~~~powershell
$base = "http://127.0.0.1:8000"
Invoke-RestMethod "$base/v1/players?model=sport&league=France&max_age=20&limit=5"
Invoke-RestMethod "$base/v1/players/1105532/explanation?model=marche"
$body = @{age=18; minutes=1323; apps=26; goals=2; assists=2; recent=776; long_games=12} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/v1/predict" -ContentType "application/json" -Body $body
~~~

Les minutes récentes couvrent mars à juin. Les matchs longs durent au moins 60 minutes. Le serveur calcule les minutes moyennes. La probabilité est la sigmoïde de la somme de base_logit et des contributions. Multiplier cette probabilité par 100 pour obtenir le score affiché.

## Vérifications

~~~powershell
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe verify_service.py
~~~

Le second contrôle nécessite le serveur actif. Il vérifie les trois classements, les explications des premiers choix et les 310 profils via POST. Les identifiants absents renvoient 404 et les entrées invalides 422.

Usage local sans authentification. Avant toute exposition publique, prévoir contrôle des accès, HTTPS et limitation des requêtes.
