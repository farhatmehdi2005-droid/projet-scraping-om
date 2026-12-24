# Les recrues de l'OM valaient-elles leur prix ?

Projet de scraping en Python sur les 33 joueurs recrutés par l'OM entre l'été 2024 et l'hiver 2026.

**Résultat : 23 recrues sur 33 ont été à la hauteur de leur prix.**

📄 [Lire le rapport (PDF)](rapport_scraping_om.pdf) · 💻 [Voir le code (notebook)](projet_scraping_om.ipynb) · 🗂️ [Voir les données scrapées (JSON)](donnees_scrapees/donnees_scrapees.json) · 📊 [Voir les résultats (JSON)](resultats/resultats.json)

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

## Prix payé et prix estimé selon les prestations

Le **prix estimé** est celui que le joueur méritait d'après ses prestations (son score, sans la plus-value). La **différence** est le prix estimé moins le prix payé.
L'**argent réel** est ce que l'OM a gagné ou perdu, hors salaires. * Pas encore vendu : estimation avec sa valeur actuelle.

| Joueur | Prestations | Prix payé | Prix estimé | Différence | Argent réel |
|---|---:|---:|---:|---:|---:|
| Adrien Rabiot | 95 | 0 M€ | 38 M€ | **+38 M€** | +7,4 M€ |
| Pierre-Emerick Aubameyang | 88 | 0 M€ | 35,2 M€ | **+35,2 M€** | +1,5 M€ |
| Ismaël Bennacer | 83 | 0,95 M€ | 33,2 M€ | **+32,25 M€** | −0,95 M€ |
| Emerson | 77 | 0,7 M€ | 30,8 M€ | **+30,1 M€** | +7,3 M€ * |
| Jeffrey de Lange | 79 | 2 M€ | 31,6 M€ | **+29,6 M€** | +2 M€ * |
| Matt O'Riley | 78 | 2 M€ | 31,2 M€ | **+29,2 M€** | −2 M€ |
| Benjamin Pavard | 78 | 2,5 M€ | 31,2 M€ | **+28,7 M€** | −2,5 M€ |
| Himad Abdelli | 77 | 2,75 M€ | 30,8 M€ | **+28,05 M€** | +5,25 M€ * |
| Gerónimo Rulli | 76 | 4 M€ | 30,4 M€ | **+26,4 M€** | −0,5 M€ |
| Angel Gomes | 70 | 0 M€ | 26,25 M€ | **+26,25 M€** | +11 M€ * |
| CJ Egan-Riley | 70 | 0 M€ | 26,25 M€ | **+26,25 M€** | +12 M€ * |
| Pierre-Emile Højbjerg | 91 | 13,5 M€ | 36,4 M€ | **+22,9 M€** | +0,5 M€ * |
| Timothy Weah | 80 | 15,4 M€ | 32 M€ | **+16,6 M€** | +4,6 M€ * |
| Amine Gouiri | 87 | 19 M€ | 34,8 M€ | **+15,8 M€** | +21 M€ * |
| Arthur Vermeeren | 60 | 3 M€ | 16,25 M€ | **+13,25 M€** | −3 M€ |
| Ethan Nwaneri | 58 | 1,5 M€ | 13,75 M€ | **+12,25 M€** | −1,5 M€ |
| Quinten Timber | 61 | 6,5 M€ | 17,5 M€ | **+11 M€** | +13,5 M€ |
| Tochukwu Nnadi | 58 | 6 M€ | 13,75 M€ | **+7,75 M€** | 0 M€ * |
| Nayef Aguerd | 75 | 23 M€ | 30 M€ | **+7 M€** | −9 M€ * |
| Igor Paixão | 91 | 30 M€ | 36,4 M€ | **+6,4 M€** | +5 M€ * |
| Lilian Brassier | 48 | 0 M€ | 4,75 M€ | **+4,75 M€** | 0 M€ |
| Jonathan Rowe | 63 | 16,5 M€ | 20 M€ | **+3,5 M€** | +2,4 M€ |
| Neal Maupay | 52 | 4,5 M€ | 7,75 M€ | **+3,25 M€** | −1,5 M€ * |
| Derek Cornelius | 48 | 4 M€ | 4,75 M€ | **+0,75 M€** | −2 M€ * |
| Mason Greenwood | 97 | 38,4 M€ | 38,8 M€ | **+0,4 M€** | +0,6 M€ |
| Luiz Felipe | 33 | 0 M€ | 0 M€ | **0 M€** | 0 M€ |
| Valentín Carboni | 9 | 1 M€ | 0 M€ | **−1 M€** | −1 M€ |
| Amar Dedić | 34 | 1,5 M€ | 0 M€ | **−1,5 M€** | −1,4 M€ |
| Hamed Traoré | 47 | 7,7 M€ | 4 M€ | **−3,7 M€** | +4,3 M€ * |
| Facundo Medina | 58 | 20 M€ | 13,75 M€ | **−6,25 M€** | +3 M€ |
| Bamo Meïté | 43 | 10,5 M€ | 1,5 M€ | **−9 M€** | −4,5 M€ * |
| Ismaël Koné | 33 | 12 M€ | 0 M€ | **−12 M€** | +1,5 M€ |
| Elye Wahi | 55 | 27 M€ | 10 M€ | **−17 M€** | −1 M€ |
| **Total** | | **275,9 M€** | **681,05 M€** | **+405,15 M€** | **+72 M€** * |

## Comment le score est calculé

| Critère | Poids |
|---|---:|
| Note FotMob | 35 % |
| Temps de jeu | 25 % |
| Impact selon le poste | 15 % |
| Disponibilité (blessures) | 10 % |
| Plus-value | 10 % |
| Progression d'une saison à l'autre | 5 % |

Les poids sont des choix personnels.

## Organisation du dépôt

```
projet_scraping_om.ipynb       tout le code, avec ses résultats
donnees_scrapees/
    donnees_scrapees.json      les données lues sur les sites : transferts, blessures, matchs
resultats/
    resultats.json             une fiche par joueur : score, prix estimé, argent, saisons
site/
    index.html                 le site (à télécharger puis ouvrir dans un navigateur)
rapport_scraping_om.pdf        le rapport
```

## Lancer le projet

```bash
python3 -m pip install -r requirements.txt
jupyter notebook projet_scraping_om.ipynb
```

Puis « Exécuter tout ». Le premier lancement prend plusieurs minutes.

## Sources

- **Transfermarkt** : transferts, prix, blessures, valeurs marchandes
- **FotMob** : feuilles de match (minutes, notes, statistiques)

Le script attend 2 secondes entre deux requêtes vers un même site et ne contourne aucune protection.
