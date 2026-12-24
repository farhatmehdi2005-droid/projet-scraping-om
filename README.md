# Les recrues de l'OM valaient-elles leur prix ?

Projet de scraping en Python. Il note les 29 joueurs recrutés par l'OM entre l'été 2024 et l'été 2025 sur toutes leurs saisons au club, puis compare ce score à leur prix.

## Lancer le projet

```bash
python3 -m pip install -r requirements.txt
python3 recrues_om.py        # scraping : plusieurs minutes la première fois, puis cache
python3 verifier.py          # compare nos totaux à ceux de FotMob
python3 generer_site.py      # crée docs/index.html
```

Le site s'ouvre directement en double-cliquant sur `docs/index.html`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `recrues_om.py` | Scraping, calcul du score, export CSV. Les réglages sont en haut du fichier |
| `verifier.py` | Contrôle des totaux par joueur et par saison |
| `generer_site.py`, `modele_site.html` | Création du site |
| `recrues_om_bilan.csv` | Une ligne par joueur |
| `recrues_om_saisons.csv` | Une ligne par joueur et par saison |
| `rapport/` | Rapport en PDF et ses sources |

## Sources

Transfermarkt (transferts, blessures, valeurs) et FotMob (feuilles de match). Le programme attend 2 secondes entre deux requêtes vers un même site, n'utilise pas les adresses interdites par `robots.txt` et ne contourne aucune protection.
