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

Avec les deux serveurs actifs, depuis web, exécuter `npm run build` et `npx playwright test`. Les tests utilisent Chrome et la cohorte 2025/26. Pour Edge, définir `$env:CHANNEL="msedge"`.

## Lecture des résultats

- Le score Application estime la probabilité de jouer au moins 1 500 minutes en 2027/28. Le rapport imprimable présente les contributions du modèle. La simulation utilise POST /v1/predict.
- Le radar affiche des percentiles au même poste, avec mi-rang pour les ex æquo. Les filtres ne modifient pas le groupe de référence.
- Les pépites ont un rang relatif de score supérieur à celui de leur valeur marchande. Cette heuristique exclut les prix manquants et ne garantit aucune plus-value.
- La similarité compare production offensive et utilisation à poste égal. La compatibilité combine cette proximité avec le groupe du club (80 %) et l’expérience du système tactique (20 %) lorsque disponible.
- Les favoris sont locaux au navigateur. Les portraits sont chargés depuis les URL Transfermarkt du jeu de données. Les initiales prennent le relais en cas d’échec.
