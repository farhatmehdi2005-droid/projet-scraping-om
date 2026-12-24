# Les recrues de l'OM valaient-elles leur prix ?

Projet de scraping en Python sur les 33 joueurs recrutés par l'OM entre l'été 2024 et l'hiver 2026.

**Résultat : 23 recrues sur 33 ont été à la hauteur de leur prix.**

📄 [Lire le rapport (PDF)](rapport_scraping_om.pdf) · 🗂️ [Voir les données scrapées](donnees_scrapees) · 📊 [Voir les résultats (CSV)](resultats/bilan_par_joueur.csv) · 💻 [Voir le script de scraping](code/recrues_om.py)

## Classement des recrues

Chaque joueur a un score sur 100, comparé au score attendu pour son prix. Le classement suit l'écart entre les deux.

| | Joueur | Mercato | Coût | Matchs | Score | Attendu | Verdict |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | Adrien Rabiot | Été 2024 | 0 M€ | 32 | 95 | 40 | 🟢 Très rentable |
| 2 | Pierre-Emerick Aubameyang | Été 2025 | 0 M€ | 41 | 89 | 40 | 🟢 Très rentable |
| 3 | Ismaël Bennacer | Hiver 2025 | 0,95 M€ | 12 | 83 | 45 | 🟢 Très rentable |
| 4 | Jeffrey de Lange | Été 2024 | 2 M€ | 31 | 81 | 45 | 🟢 Très rentable |
| 5 | Emerson | Été 2025 | 0,7 M€ | 49 | 80 | 45 | 🟢 Très rentable |
| 6 | Himad Abdelli | Hiver 2026 | 2,75 M€ | 30 | 79 | 45 | 🟢 Très rentable |
| 7 | Pierre-Emile Højbjerg | Été 2024 | 13,5 M€ | 91 | 88 | 55 | 🟢 Très rentable |
| 8 | Benjamin Pavard | Été 2025 | 2,5 M€ | 37 | 78 | 45 | 🟢 Très rentable |
| 9 | Matt O'Riley | Été 2025 | 2 M€ | 25 | 78 | 45 | 🟢 Très rentable |
| 10 | Angel Gomes | Été 2025 | 0 M€ | 38 | 70 | 40 | 🟢 Très rentable |
| 11 | CJ Egan-Riley | Été 2025 | 0 M€ | 36 | 70 | 40 | 🟢 Très rentable |
| 12 | Gerónimo Rulli | Été 2024 | 4 M€ | 73 | 72 | 45 | 🟢 Très rentable |
| 13 | Igor Paixão | Été 2025 | 30 M€ | 62 | 89 | 65 | 🟢 Très rentable |
| 14 | Amine Gouiri | Hiver 2025 | 19 M€ | 63 | 88 | 65 | 🟢 Très rentable |
| 15 | Mason Greenwood | Été 2024 | 38,4 M€ | 81 | 93 | 75 | 🟢 Très rentable |
| 16 | Arthur Vermeeren | Été 2025 | 3 M€ | 26 | 60 | 45 | 🟢 Très rentable |
| 17 | Timothy Weah | Été 2025 | 15,4 M€ | 60 | 80 | 65 | 🟢 Très rentable |
| 18 | Ethan Nwaneri | Hiver 2026 | 1,5 M€ | 11 | 58 | 45 | 🟢 Très rentable |
| 19 | Quinten Timber | Hiver 2026 | 6,5 M€ | 17 | 65 | 55 | 🟢 Très rentable |
| 20 | Lilian Brassier | Été 2024 | 0 M€ | 12 | 48 | 40 | 🔵 Rentabilisé |
| 21 | Neal Maupay | Été 2024 | 4,5 M€ | 43 | 49 | 45 | 🔵 Rentabilisé |
| 22 | Nayef Aguerd | Été 2025 | 23 M€ | 43 | 68 | 65 | 🔵 Rentabilisé |
| 23 | Tochukwu Nnadi | Hiver 2026 | 6 M€ | 24 | 57 | 55 | 🔵 Rentabilisé |
| 24 | Derek Cornelius | Été 2024 | 4 M€ | 29 | 43 | 45 | 🟠 Mitigé |
| 25 | Jonathan Rowe | Été 2024 | 16,5 M€ | 31 | 63 | 65 | 🟠 Mitigé |
| 26 | Hamed Traoré | Été 2025 | 7,7 M€ | 19 | 51 | 55 | 🟠 Mitigé |
| 27 | Facundo Medina | Été 2025 | 20 M€ | 26 | 59 | 65 | 🟠 Mitigé |
| 28 | Luiz Felipe | Hiver 2025 | 0 M€ | 4 | 33 | 40 | 🟠 Mitigé |
| 29 | Elye Wahi | Été 2024 | 27 M€ | 14 | 54 | 65 | 🔴 Flop |
| 30 | Amar Dedić | Hiver 2025 | 1,5 M€ | 10 | 31 | 45 | 🔴 Flop |
| 31 | Bamo Meïté | Été 2024 | 10,5 M€ | 7 | 39 | 55 | 🔴 Flop |
| 32 | Ismaël Koné | Été 2024 | 12 M€ | 9 | 33 | 55 | 🔴 Flop |
| 33 | Valentín Carboni | Été 2024 | 1 M€ | 4 | 9 | 45 | 🔴 Flop |

Données du 24 décembre 2026. La saison 2026/27 est en cours.

## Argent gagné ou perdu

Argent encaissé (vente et prêts payants) moins argent dépensé (achat et prêts payants), hors salaires, primes et pourcentages à la revente.

### Joueurs partis : résultat définitif

| Joueur | Mercato | Dépensé | Encaissé | Gagné ou perdu |
|---|---|---:|---:|---:|
| Quinten Timber | Hiver 2026 | 6,5 M€ | 20 M€ | +13,5 M€ |
| Adrien Rabiot | Été 2024 | 0 M€ | 7,4 M€ | +7,4 M€ |
| Facundo Medina | Été 2025 | 20 M€ | 23 M€ | +3 M€ |
| Jonathan Rowe | Été 2024 | 16,5 M€ | 18,9 M€ | +2,4 M€ |
| Ismaël Koné | Été 2024 | 12 M€ | 13,5 M€ | +1,5 M€ |
| Pierre-Emerick Aubameyang | Été 2025 | 0 M€ | 1,5 M€ | +1,5 M€ |
| Mason Greenwood | Été 2024 | 38,4 M€ | 39 M€ | +0,6 M€ |
| Lilian Brassier | Été 2024 | 0 M€ | 0 M€ | 0 M€ |
| Luiz Felipe | Hiver 2025 | 0 M€ | 0 M€ | 0 M€ |
| Gerónimo Rulli | Été 2024 | 4 M€ | 3,5 M€ | −0,5 M€ |
| Ismaël Bennacer | Hiver 2025 | 0,95 M€ | 0 M€ | −0,95 M€ |
| Elye Wahi | Été 2024 | 27 M€ | 26 M€ | −1 M€ |
| Valentín Carboni | Été 2024 | 1 M€ | 0 M€ | −1 M€ |
| Amar Dedić | Hiver 2025 | 1,5 M€ | 0,1 M€ | −1,4 M€ |
| Ethan Nwaneri | Hiver 2026 | 1,5 M€ | 0 M€ | −1,5 M€ |
| Matt O'Riley | Été 2025 | 2 M€ | 0 M€ | −2 M€ |
| Benjamin Pavard | Été 2025 | 2,5 M€ | 0 M€ | −2,5 M€ |
| Arthur Vermeeren | Été 2025 | 3 M€ | 0 M€ | −3 M€ |
| **Total** | | **136,85 M€** | **152,9 M€** | **+16,05 M€** |

### Joueurs encore sous contrat : estimation s'ils étaient vendus à leur valeur actuelle

| Joueur | Mercato | Dépensé | Encaissé (prêts) | Valeur actuelle | Gain ou perte estimé |
|---|---|---:|---:|---:|---:|
| Amine Gouiri | Hiver 2025 | 19 M€ | 0 M€ | 40 M€ | +21 M€ |
| CJ Egan-Riley | Été 2025 | 0 M€ | 0 M€ | 12 M€ | +12 M€ |
| Angel Gomes | Été 2025 | 0 M€ | 1 M€ | 10 M€ | +11 M€ |
| Emerson | Été 2025 | 0,7 M€ | 0 M€ | 8 M€ | +7,3 M€ |
| Himad Abdelli | Hiver 2026 | 2,75 M€ | 0 M€ | 8 M€ | +5,25 M€ |
| Igor Paixão | Été 2025 | 30 M€ | 0 M€ | 35 M€ | +5 M€ |
| Timothy Weah | Été 2025 | 15,4 M€ | 0 M€ | 20 M€ | +4,6 M€ |
| Hamed Traoré | Été 2025 | 7,7 M€ | 2 M€ | 10 M€ | +4,3 M€ |
| Jeffrey de Lange | Été 2024 | 2 M€ | 0 M€ | 4 M€ | +2 M€ |
| Pierre-Emile Højbjerg | Été 2024 | 13,5 M€ | 0 M€ | 14 M€ | +0,5 M€ |
| Tochukwu Nnadi | Hiver 2026 | 6 M€ | 0 M€ | 6 M€ | 0 M€ |
| Neal Maupay | Été 2024 | 4,5 M€ | 0 M€ | 3 M€ | −1,5 M€ |
| Derek Cornelius | Été 2024 | 4 M€ | 0 M€ | 2 M€ | −2 M€ |
| Bamo Meïté | Été 2024 | 10,5 M€ | 0 M€ | 6 M€ | −4,5 M€ |
| Nayef Aguerd | Été 2025 | 23 M€ | 0 M€ | 14 M€ | −9 M€ |
| **Total** | | **139,05 M€** | **3 M€** | **192 M€** | **+55,95 M€** |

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
    bilan_financier.csv        une ligne par joueur : dépensé, encaissé, gagné ou perdu
    detail_par_saison.csv      une ligne par joueur et par saison
site/
    index.html                 le site (à télécharger puis ouvrir dans un navigateur)
code/
    recrues_om.py              1. scraping et calcul des scores
    verifier.py                2. contrôle des totaux avec ceux de FotMob
    generer_site.py            3. création du site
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
