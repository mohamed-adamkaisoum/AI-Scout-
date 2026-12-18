# AI Scout

Prototype de détection de jeunes footballeurs. Depuis PowerShell dans ce dossier, lancer le tableau de bord déjà préparé avec

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

## Reproduire le calcul sous Windows avec Python 3.12

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe download.py
.\.venv\Scripts\python.exe train.py
```

[Source et état des mises à jour](https://github.com/dcaribou/transfermarkt-datasets). Les trois fichiers téléchargés sont conservés localement. Vérifier les conditions de réutilisation avant diffusion.

## Lecture

Une ligne représente un joueur sur une saison. On additionne les minutes en première division en France, Allemagne, Italie, Espagne, Angleterre, Belgique, aux Pays-Bas et au Portugal. En cas de transfert, le pays affiché est celui où le joueur a cumulé le plus de minutes. Le poste provient de la fiche disponible et peut avoir changé.

On retient les joueurs âgés de 18 à 21 ans au 30 juin en fin de saison avec 270 à 1 499 minutes. La cible est de jouer au moins 1 500 minutes dans ces ligues pendant la saison N+2. Une absence de la base compte comme un échec, même en cas de réussite ailleurs. Les blessures, la concurrence et les choix des entraîneurs influencent cette mesure.

Pour prédire à la fin de la saison N, les exemples commencent en 2013–14 et vont jusqu’à N−2 inclus. Les variables sont standardisées sur cet historique. Le score est la sortie de la régression logistique multipliée par 100. Sa calibration reste à vérifier. Chaque test compare deux listes de 20 sur la même population. Un joueur peut revenir plusieurs saisons.

Prochaine expérience envisagée : ajouter les titularisations et la progression des minutes sur les derniers mois, puis mesurer le gain sur une nouvelle saison réservée au test.
