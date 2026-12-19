# AI Scout Web

Préparer les données et publier le modèle selon le [guide du projet](../README.md). Le serveur attend players.csv.gz, profiles.csv produit par train.py et le catalogue d’inférence .scout/current.json de la même saison. Redémarrer après chaque mise à jour des profils mis en cache.

Depuis la racine dans PowerShell, lancer la version de FastAPI incluant les routes de scouting.

```powershell
.\.venv\Scripts\python.exe -m uvicorn web_api:app --host 127.0.0.1 --port 8001
```

Dans un deuxième terminal avec Node.js et npm (testé avec Node 26).

```powershell
cd web
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

Ouvrir [AI Scout](http://127.0.0.1:5173) et la [documentation API](http://127.0.0.1:8001/docs). Vite redirige /v1 vers le serveur local configurable via SCOUT_API. Pour héberger dist après npm run build, configurer cette même redirection sur le serveur web.

## Vérification

### Actualisation gratuite des effectifs

Le service `web_api:app` vérifie les fichiers players et transfers de [Transfermarkt Datasets](https://www.kaggle.com/datasets/davidcariboo/player-scores) depuis le miroir public utilisé par download.py. Aucun jeton ni abonnement requis. Utiliser un seul processus Uvicorn. Le contrôle s’exécute toutes les 24 heures tant que le serveur tourne, avec rattrapage au démarrage et nouvelle tentative après une heure en cas d’échec. Si le serveur est éteint, aucun téléchargement ne tourne sur GitHub ou en arrière-plan sur Windows.

Pour charger les données avant la première visite ou forcer une vérification, exécuter depuis la racine `.\.venv\Scripts\python.exe football_updates.py` avec curl disponible. Recharger ensuite la page. Aucun redémarrage nécessaire pour cet import. Les tests unitaires s’exécutent avec `.\.venv\Scripts\python.exe -m unittest test_football_updates`.

Le cache local `.scout/football.json` est remplacé après validation de la couverture des profils (98 % minimum), des identifiants, des dates de publication et du volume des mouvements. Une erreur laisse le dernier cache intact. Sans cache, les données historiques restent visibles. Les transferts postérieurs à la date de publication du fichier sont ignorés. La source ne distingue pas systématiquement prêts et transferts définitifs.

Dans `GET /v1/scouting`, updates.checked_at indique le dernier import réussi. source_date et transfer_date proviennent des en-têtes HTTP Last-Modified. Une publication de plus de 30 jours déclenche un avertissement. Même une publication récente ne garantit pas la fraîcheur de chaque ligne. Les fiches affichent le dernier club connu, le pays de la compétition si reconnu, l’âge calculé, la valeur publiée et les mouvements disponibles. Les portraits utilisent les liens fournis par la source.

Pour documenter une exception, ajouter dans `club_confirmations.json` l’identifiant du joueur, son club, le pays, la date de confirmation et le lien officiel, puis relancer le serveur. Le champ facultatif move donne la date du transfert, le club de départ et celui d’arrivée. Une publication plus récente que la confirmation reprend la priorité pour le club. Exemple pour [le transfert de Carlos Espí](https://www.realmadrid.com/es-ES/noticias/club/comunicados/comunicado-oficial-carlos-espi-30-07-2026).

Les données d’entraînement, les scores et les routes historiques /v1/players restent inchangés. Les filtres de ligue utilisent les derniers clubs connus. La compatibilité tactique, les références de similarité et les écarts de valeur des pépites restent calculés sur la saison analysée.

### Tests du navigateur

Avec les deux serveurs actifs, depuis web, exécuter `npm run build` et `npx playwright test`. Les tests utilisent Chrome et la cohorte 2025/26. Pour Edge, définir `$env:CHANNEL="msedge"`.

## Lecture des résultats

- Le score Application estime la probabilité de jouer au moins 1 500 minutes en 2027/28. Le rapport imprimable présente les contributions du modèle. La simulation utilise POST /v1/predict.
- Le radar affiche des percentiles au même poste, avec mi-rang pour les ex æquo. Les filtres ne modifient pas le groupe de référence.
- Les pépites ont un rang relatif de score supérieur à celui de leur valeur marchande. Cette heuristique exclut les prix manquants et ne garantit aucune plus-value.
- La similarité compare production offensive et utilisation à poste égal. La compatibilité combine cette proximité avec le groupe du club (80 %) et l’expérience du système tactique (20 %) lorsque disponible.
- Les favoris sont locaux au navigateur. Les portraits sont chargés depuis les URL Transfermarkt du jeu de données. Les initiales prennent le relais en cas d’échec.
