# Les recrues de l'OM valaient-elles leur prix ?

Projet de scraping en Python sur les 29 joueurs recrutés par l'OM entre l'été 2024 et l'été 2025.

**Résultat : 19 recrues sur 29 ont été à la hauteur de leur prix.**

📄 [Lire le rapport (PDF)](rapport_scraping_om.pdf) · 🗂️ [Voir les données scrapées](donnees_scrapees) · 📊 [Voir les résultats (CSV)](resultats/bilan_par_joueur.csv) · 💻 [Voir le script de scraping](code/recrues_om.py)

![Aperçu du site](images/capture_site.png)

## Classement des recrues

Chaque joueur a un score sur 100, comparé au score attendu pour son prix. Le classement suit l'écart entre les deux.

| | Joueur | Mercato | Coût | Matchs | Score | Attendu | Verdict |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | Adrien Rabiot | Été 2024 | 0 M€ | 32 | 95 | 40 | 🟢 Très rentable |
| 2 | Pierre-Emerick Aubameyang | Été 2025 | 0 M€ | 41 | 89 | 40 | 🟢 Très rentable |
| 3 | Ismaël Bennacer | Hiver 2025 | 0,95 M€ | 12 | 83 | 45 | 🟢 Très rentable |
| 4 | Jeffrey de Lange | Été 2024 | 2 M€ | 31 | 81 | 45 | 🟢 Très rentable |
| 5 | Emerson | Été 2025 | 0,7 M€ | 49 | 80 | 45 | 🟢 Très rentable |
| 6 | Pierre-Emile Højbjerg | Été 2024 | 13,5 M€ | 91 | 88 | 55 | 🟢 Très rentable |
| 7 | Benjamin Pavard | Été 2025 | 2,5 M€ | 37 | 78 | 45 | 🟢 Très rentable |
| 8 | Matt O'Riley | Été 2025 | 2 M€ | 25 | 78 | 45 | 🟢 Très rentable |
| 9 | Angel Gomes | Été 2025 | 0 M€ | 38 | 70 | 40 | 🟢 Très rentable |
| 10 | CJ Egan-Riley | Été 2025 | 0 M€ | 36 | 70 | 40 | 🟢 Très rentable |
| 11 | Gerónimo Rulli | Été 2024 | 4 M€ | 73 | 72 | 45 | 🟢 Très rentable |
| 12 | Igor Paixão | Été 2025 | 30 M€ | 62 | 89 | 65 | 🟢 Très rentable |
| 13 | Amine Gouiri | Hiver 2025 | 19 M€ | 63 | 88 | 65 | 🟢 Très rentable |
| 14 | Mason Greenwood | Été 2024 | 38,4 M€ | 81 | 93 | 75 | 🟢 Très rentable |
| 15 | Arthur Vermeeren | Été 2025 | 3 M€ | 26 | 60 | 45 | 🟢 Très rentable |
| 16 | Timothy Weah | Été 2025 | 15,4 M€ | 60 | 80 | 65 | 🟢 Très rentable |
| 17 | Lilian Brassier | Été 2024 | 0 M€ | 12 | 48 | 40 | 🔵 Rentabilisé |
| 18 | Neal Maupay | Été 2024 | 4,5 M€ | 43 | 49 | 45 | 🔵 Rentabilisé |
| 19 | Nayef Aguerd | Été 2025 | 23 M€ | 43 | 68 | 65 | 🔵 Rentabilisé |
| 20 | Derek Cornelius | Été 2024 | 4 M€ | 29 | 43 | 45 | 🟠 Mitigé |
| 21 | Jonathan Rowe | Été 2024 | 16,5 M€ | 31 | 63 | 65 | 🟠 Mitigé |
| 22 | Hamed Traoré | Été 2025 | 7,7 M€ | 19 | 51 | 55 | 🟠 Mitigé |
| 23 | Facundo Medina | Été 2025 | 20 M€ | 26 | 59 | 65 | 🟠 Mitigé |
| 24 | Luiz Felipe | Hiver 2025 | 0 M€ | 4 | 33 | 40 | 🟠 Mitigé |
| 25 | Elye Wahi | Été 2024 | 27 M€ | 14 | 54 | 65 | 🔴 Flop |
| 26 | Amar Dedić | Hiver 2025 | 1,5 M€ | 10 | 31 | 45 | 🔴 Flop |
| 27 | Bamo Meïté | Été 2024 | 10,5 M€ | 7 | 39 | 55 | 🔴 Flop |
| 28 | Ismaël Koné | Été 2024 | 12 M€ | 9 | 33 | 55 | 🔴 Flop |
| 29 | Valentín Carboni | Été 2024 | 1 M€ | 4 | 9 | 45 | 🔴 Flop |

Données du 24 décembre 2026. La saison 2026/27 est en cours.

## Comment le score est calculé

| Critère | Poids |
|---|---:|
| Note FotMob | 35 % |
| Temps de jeu | 25 % |
| Impact selon le poste | 15 % |
| Disponibilité (blessures) | 10 % |
| Plus-value | 10 % |
| Progression d'une saison à l'autre | 5 % |

Le score mesure le rendement sur le terrain par rapport au prix, pas le bénéfice financier du club. Les poids sont des choix personnels.

## Organisation du dépôt

```
rapport_scraping_om.pdf        le rapport
donnees_scrapees/              les données lues sur les sites, avant calcul
    transferts.csv             une ligne par recrue : prix, étapes, vente, valeur
    blessures.csv              une ligne par blessure : début et fin
    feuilles_de_match.csv      une ligne par joueur de l'OM et par match
resultats/                     les scores et totaux calculés
    bilan_par_joueur.csv       une ligne par joueur : score, verdict, explication
    detail_par_saison.csv      une ligne par joueur et par saison
site/
    index.html                 le site (à télécharger puis ouvrir dans un navigateur)
code/
    recrues_om.py              1. scraping et calcul des scores
    verifier.py                2. contrôle des totaux avec ceux de FotMob
    generer_site.py            3. création du site
    generer_rapport.py         4. création du PDF
```

## Lancer le projet

```bash
python3 -m pip install -r requirements.txt
python3 code/recrues_om.py      # plusieurs minutes la première fois
python3 code/verifier.py
python3 code/generer_site.py
```

## Sources

- **Transfermarkt** : transferts, prix, blessures, valeurs marchandes
- **FotMob** : feuilles de match (minutes, notes, statistiques)

Le script attend 2 secondes entre deux requêtes vers un même site et ne contourne aucune protection.
