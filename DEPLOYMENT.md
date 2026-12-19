# Déployer AI Scout avec Docker Compose

Cette version utilise une page de connexion React et une API FastAPI sur la même origine. PostgreSQL conserve les comptes, les sessions et les favoris dans un volume Docker. Les routes de recherche sans authentification sur les ports 5173, 8000 et 8001 doivent rester locales. Publier uniquement le service app de Compose.

## Démarrage sur une nouvelle machine

Installer Docker Compose v2 et Python. Préparer les fichiers locaux selon le [README](README.md). Les fichiers profiles.csv, players.csv.gz et .scout/current.json proviennent du même pipeline et restent hors de Git et de l’image. La machine hôte doit posséder ces trois fichiers avant de démarrer. Utiliser le même répertoire pour toutes les commandes.

```powershell
python setup_env.py
docker compose up --build -d --wait
docker compose exec app python accounts.py recruteur
```

Le premier appel crée .env une seule fois. Conserver ses secrets dans un endroit sûr. Le compte PostgreSQL scout a des droits limités à la base applicative. Le port de la base n’est pas publié. L’image exécute l’API sous un utilisateur non privilégié.

Ouvrir [localhost](http://localhost:8080). Utiliser HTTPS pour un accès distant. Les sessions durent 12 heures et utilisent un cookie Secure, HttpOnly et SameSite=Lax. Les requêtes de modification doivent envoyer X-Scout avec la valeur 1. Les comptes sont créés par l’opérateur. Aucune inscription publique. Les mots de passe sont hachés avec Argon2id. Les favoris du navigateur de développement ne sont pas importés.

## Gestion des accès

Relancer la commande accounts.py avec un identifiant existant remplace son mot de passe et révoque ses sessions. Choisir entre 12 et 256 caractères. Sur le poste Windows initial uniquement, copier-acces.cmd déchiffre le mot de passe initial du compte adam à partir de .scout/adam.dpapi dans la session Windows propriétaire et le place dans le presse-papiers. Ce fichier local n’est pas distribué. Après changement du mot de passe, le raccourci initial ne sera plus valable. Effacer le presse-papiers après utilisation.

## Démonstration publique gratuite

```powershell
docker compose --profile preview up -d tunnel
docker compose logs tunnel | Select-String 'https://[a-z-]+\.trycloudflare.com'
```

Un [Quick Tunnel Cloudflare](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/) donne une adresse HTTPS temporaire. Le PC, Docker, la connexion Internet et le tunnel doivent rester actifs. L’adresse peut changer après un redémarrage. Ne pas utiliser ce lien comme adresse permanente sur un CV. Pour une adresse stable, prévoir un hébergement persistant avec les fichiers du modèle, une base sauvegardée et un domaine HTTPS.

Fermer l’accès public avec `docker compose --profile preview stop tunnel`. Arrêter les services avec `docker compose --profile preview down`. Conserver les volumes et le fichier .env pour retrouver les comptes. La suppression des volumes efface les données PostgreSQL. Un volume persistant ne remplace pas une sauvegarde.

## Tests

Exécuter depuis PowerShell après le démarrage. Avec Chrome et les dépendances npm installées, le deuxième test vérifie aussi l’interface. Les deux tests créent puis suppriment des comptes aléatoires. Pour tester le lien public, fournir son URL en argument de deployment.mjs uniquement si elle pointe vers cette instance.

```powershell
Get-Content check_deployment.py -Raw | docker compose exec -T app python -
node web/deployment.mjs
```
