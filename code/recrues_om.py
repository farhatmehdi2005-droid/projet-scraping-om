"""
Les recrues de l'OM sont-elles de bonnes recrues ?
Mercatos : été 2024, hiver 2025, été 2025. Toutes les saisons jouées à l'OM depuis l'arrivée comptent.

Sources (pages publiques autorisées par robots.txt, sans /ceapi/ ni /api/) :
  - Transfermarkt : recrues, prix, ventes, blessures, valeur marchande
  - FotMob        : une page par match de l'OM -> minutes, note, buts, passes, stats défensives
La page de stats de club de Transfermarkt est maintenant protégée par un contrôle anti-robot :
on ne le contourne pas, les matchs et les minutes viennent donc de FotMob.

Lancer :            python3 code/recrues_om.py
Quelques joueurs :  python3 code/recrues_om.py Højbjerg Rowe      (n'écrit pas les CSV)
"""

import csv
import gzip
import hashlib
import json
import re
import sys
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

# ===========================================================================
# RÉGLAGES : tout ce qui peut se discuter est ici
# ===========================================================================
MERCATOS = [                    # (saison Transfermarkt, s = été / w = hiver, nom, début du mercato)
    (2024, "s", "Été 2024", date(2024, 6, 1)),
    (2024, "w", "Hiver 2025", date(2025, 1, 1)),
    (2025, "s", "Été 2025", date(2025, 6, 1)),
]
# Mercatos suivants : seulement pour trouver les achats après prêt et les ventes
MERCATOS_SUIVANTS = [(2025, "w"), (2026, "s"), (2026, "w")]
SAISONS = [2024, 2025, 2026]    # 2026 = saison 2026/27
SAISON_EN_COURS = 2026

POIDS = {"note": 35, "temps_de_jeu": 25, "impact": 15, "disponibilite": 10, "plus_value": 10, "progression": 5}

# Chaque seuil = (valeur qui donne 0 point, valeur qui donne 100 points)
SEUIL_NOTE = (6.0, 7.5)
SEUIL_TEMPS = (0, 0.75)          # part des minutes possibles
SEUIL_DISPO = (0.5, 0)           # part des matchs manqués sur blessure
SEUIL_PLUS_VALUE = (0.5, 1.5)    # revente ou valeur actuelle / coût total
SEUIL_PROG_NOTE = (-0.5, 0.5)    # note de la dernière saison - note de la première
SEUIL_PROG_TEMPS = (-0.5, 0.5)   # idem pour la part de minutes jouées

# Impact : moyenne des points des stats du poste (par 90 min, sauf les parts)
SEUILS_IMPACT = {
    "Attaquant": {"ga_90": (0, 0.6)},
    "Milieu offensif": {"ga_90": (0, 0.45)},
    "Milieu": {"ga_90": (0, 0.3), "recuperations_90": (2, 7), "passes_cles_90": (0, 1.8)},
    "Défenseur": {"tacles_90": (0, 2.5), "interceptions_90": (0, 1.8),
                  "part_duels": (0.40, 0.65), "part_sans_but": (0, 0.45)},
    "Gardien": {"part_arrets": (0.55, 0.78), "part_sans_but": (0, 0.45)},
}

PRIX_ATTENDUS = [(0, 40), (5_000_000, 45), (15_000_000, 55), (30_000_000, 65), (float("inf"), 75)]

PART_MIN_MATCHS = 0.4            # minimum de matchs comptés, sur la première saison du joueur
MINUTES_FIABILITE_FAIBLE = 450
MINUTES_FIABILITE_ELEVEE = 1500
MATCHS_MIN_PROGRESSION = 10      # matchs possibles par saison pour comparer deux saisons
MINUTES_SANS_BUT = 60            # minutes jouées pour compter un match sans but encaissé

PAUSE = 2                        # secondes entre deux requêtes vers un même site
RACINE = Path(__file__).parent.parent
RESULTATS = RACINE / "resultats"          # scores et totaux calculés
DONNEES = RACINE / "donnees_scrapees"      # données lues sur les sites, avant calcul
CACHE = RACINE / "cache_om"
CACHE_JOURS = 1                  # les matchs terminés, eux, sont gardés sans limite

TM = "https://www.transfermarkt.fr"
FOTMOB = "https://www.fotmob.com"
TM_ID, FM_ID = "244", 8592
# (id FotMob, nom dans l'adresse, saison dans l'adresse). La saison en cours vient de la page du club.
# Le Trophée des champions "2024-2025" a été joué en janvier 2026.
COMPETITIONS = [(53, "ligue-1", "2024-2025"), (53, "ligue-1", "2025-2026"),
                (134, "coupe-de-france", "2024-2025"), (134, "coupe-de-france", "2025-2026"),
                (42, "champions-league", "2025-2026"), (207, "trophee-des-champions", "2024-2025")]
MATCHS_AMICAUX = 489

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                         "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
AUJOURDHUI = date.today()
problemes = []                   # tout ce qui a échoué, affiché à la fin


# ===========================================================================
# 1. Petits outils
# ===========================================================================
verrous = {"www.transfermarkt.fr": threading.Lock(), "www.fotmob.com": threading.Lock()}


def telecharger(url, garder_toujours=False):
    """Renvoie le HTML, depuis le cache si possible."""
    fichier = CACHE / (hashlib.md5(url.encode()).hexdigest() + ".html.gz")
    if fichier.exists():
        age = (time.time() - fichier.stat().st_mtime) / 86400
        if garder_toujours or age < CACHE_JOURS:
            return gzip.decompress(fichier.read_bytes()).decode()
    with verrous[urlparse(url).netloc]:              # une seule requête à la fois par site
        time.sleep(PAUSE)
        reponse = requests.get(url, headers=HEADERS, timeout=20)
    reponse.raise_for_status()
    if reponse.status_code != 200 or not reponse.text:
        raise RuntimeError(f"page refusée ou vide (code {reponse.status_code})")
    CACHE.mkdir(exist_ok=True)
    fichier.write_bytes(gzip.compress(reponse.text.encode()))
    return reponse.text


def essayer(quoi, fonction, *args):
    """Lance une fonction ; si elle échoue, note le problème et renvoie None."""
    try:
        return fonction(*args)
    except Exception as erreur:
        problemes.append(f"{quoi} : {erreur!r}")
        return None


def montant(texte):
    """'30,00 mio. €' -> 30000000, '700 k. €' -> 700000, sinon 0"""
    texte = texte.lower().replace(" ", "").replace("\xa0", "")
    n = re.search(r"(\d+(?:,\d+)?)(mio|k)", texte)
    if not n:
        return 0
    return round(float(n.group(1).replace(",", ".")) * (1_000_000 if n.group(2) == "mio" else 1_000))


def nom_simple(nom):
    """'Højbjerg' -> 'hojbjerg'"""
    nom = unicodedata.normalize("NFKD", nom.lower().replace("ø", "o"))
    return "".join(c for c in nom if not unicodedata.combining(c)).replace("-", " ").strip()


MOIS = {"janv": 1, "févr": 2, "mars": 3, "avr": 4, "mai": 5, "juin": 6, "juil": 7,
        "août": 8, "sept": 9, "oct": 10, "nov": 11, "déc": 12}


def date_fr(texte):
    """'4 mars 2026' -> date, sinon None"""
    n = re.match(r"(\d+) (\S+?)\.? (\d{4})$", texte.strip())
    return date(int(n.group(3)), MOIS[n.group(2)], int(n.group(1))) if n and n.group(2) in MOIS else None


def points(x, seuil):
    """Place x entre les deux bornes du seuil : 0 à 100 points."""
    zero, cent = seuil
    return max(0, min(100, (x - zero) / (cent - zero) * 100))


def famille_poste(poste):
    p = poste.lower()
    if "gardien" in p:
        return "Gardien"
    if "défenseur" in p or "arrière" in p:
        return "Défenseur"
    if "milieu offensif" in p:
        return "Milieu offensif"
    return "Milieu" if "milieu" in p else "Attaquant"


def saison_de(jour):
    return jour.year if jour.month >= 7 else jour.year - 1


def nom_saison(s):
    return f"{s}/{str(s + 1)[2:]}"


# ===========================================================================
# 2. Transfermarkt : recrues, coûts, ventes, blessures, valeur
# ===========================================================================
def lire_mercato(saison, fenetre):
    """Renvoie (arrivées, départs). Le filtre w_s du site sépare l'été (s) de l'hiver (w)."""
    url = f"{TM}/olympique-marseille/transfers/verein/{TM_ID}/plus/0?saison_id={saison}&pos=&detailpos=&w_s={fenetre}"
    soup = BeautifulSoup(telecharger(url), "html.parser")
    resultat = []
    for titre in ("Arrivées", "Départs"):
        boite = next((b for b in soup.select("div.box") if b.select_one("h2")
                      and b.select_one("h2").get_text(strip=True).startswith(titre)), None)
        lignes = []
        for ligne in boite.select("table.items > tbody > tr") if boite else []:
            lien = ligne.select_one("a[href*='/profil/spieler/']")
            if not lien:
                continue
            cases = ligne.find_all("td", recursive=False)
            interne = lien.find_parent("table", class_="inline-table").select("tr")
            lignes.append({"joueur": lien["title"], "id_tm": lien["href"].split("/")[-1], "lien": lien["href"],
                           "poste": interne[-1].get_text(strip=True), "age": cases[2].get_text(strip=True),
                           "club": cases[-2].get_text(" ", strip=True), "texte": cases[-1].get_text(" ", strip=True)})
        resultat.append(lignes)
    return resultat


def type_mouvement(m):
    t = m["texte"].lower()
    if "fin du prêt" in t:
        return "fin de prêt"
    if "prêt" in t:
        return "prêt"
    if montant(t):
        return "transfert"
    if "libre" in t or "sans club" in m["club"].lower():
        return "libre"
    return "autre"                                   # jeunes du centre, montant inconnu


def recuperer_recrues():
    recrues, departs = {}, []
    fenetres = [(s, f, nom, debut) for s, f, nom, debut in MERCATOS] + \
               [(s, f, None, None) for s, f in MERCATOS_SUIVANTS]
    for ordre, (saison, fenetre, nom, debut) in enumerate(fenetres):
        page = essayer(f"mercato {saison}/{fenetre}", lire_mercato, saison, fenetre)
        if not page:
            continue
        for a in page[0]:
            genre = type_mouvement(a)
            if genre in ("fin de prêt", "autre"):
                continue
            r = recrues.get(a["id_tm"])
            if r is None:
                if nom is None:                      # recrue d'un mercato qu'on n'étudie pas
                    continue
                r = recrues[a["id_tm"]] = {**a, "mercato": nom, "debut": debut, "ordre": ordre,
                                           "famille": famille_poste(a["poste"]), "cout": 0, "etapes": [],
                                           "achete": False, "vente": None, "parti": False}
            r["cout"] += montant(a["texte"])
            r["etapes"].append(f"{genre} {montant(a['texte']) / 1e6:.2f} M€".replace(".", ",")
                               if montant(a["texte"]) else genre)
            r["achete"] = r["achete"] or genre in ("transfert", "libre")
        departs += [(ordre, d) for d in page[1]]

    for ordre, d in departs:                         # ventes et départs définitifs après l'arrivée
        r = recrues.get(d["id_tm"])
        if r and r["achete"] and ordre >= r["ordre"] and type_mouvement(d) not in ("prêt", "fin de prêt"):
            r["parti"], r["vente"] = True, montant(d["texte"])
    for r in recrues.values():
        r["statut"] = "vendu/parti" if r["parti"] else "à l'OM ou prêté" if r["achete"] else "prêt terminé"
    return list(recrues.values())


def recuperer_blessures_et_valeur(r):
    soup = BeautifulSoup(telecharger(TM + r["lien"].replace("/profil/", "/verletzungen/")), "html.parser")
    blessures = []
    tableau = soup.select_one("table.items")
    for ligne in tableau.select("tbody > tr") if tableau else []:
        cases = [c.get_text(" ", strip=True) for c in ligne.find_all("td", recursive=False)]
        debut = date_fr(cases[2]) if len(cases) >= 6 else None
        if debut:
            blessures.append((debut, date_fr(cases[3]) or AUJOURDHUI))    # pas de fin = encore blessé
    valeur = soup.select_one(".data-header__market-value-wrapper")
    return blessures, montant(valeur.get_text(" ", strip=True).split("Dernier")[0]) if valeur else 0


# ===========================================================================
# 3. FotMob : les matchs de l'OM, et la période au club de chaque joueur
# ===========================================================================
def page_fotmob(chemin, garder_toujours=False):
    """Les pages FotMob contiennent leurs données en JSON dans <script id="__NEXT_DATA__">"""
    html = telecharger(FOTMOB + chemin, garder_toujours)
    return json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S).group(1))["props"]["pageProps"]


def liste_matchs():
    """Identifiants des matchs officiels terminés de l'OM"""
    ids = set()
    for ligue, slug, saison in COMPETITIONS:
        page = essayer(f"calendrier {slug} {saison}", page_fotmob, f"/fr/leagues/{ligue}/matches/{slug}?season={saison}")
        for m in page["fixtures"]["allMatches"] if page else []:
            if str(FM_ID) in (str(m["home"]["id"]), str(m["away"]["id"])) and m["status"]["finished"]:
                ids.add(int(m["id"]))
    page = essayer("calendrier de la saison en cours", page_fotmob, f"/fr/teams/{FM_ID}/transfers/marseille")
    for m in page["fallback"][f"team-{FM_ID}"]["fixtures"]["allFixtures"]["fixtures"] if page else []:
        if m["status"]["finished"] and m["tournament"]["leagueId"] != MATCHS_AMICAUX:
            ids.add(int(m["id"]))
    return sorted(ids)


def lire_match(id_match):
    # /match/<id> et non l'adresse "marseille-vs-lyon", qui affiche toujours le dernier OM-Lyon
    page = page_fotmob(f"/match/{id_match}", garder_toujours=True)
    if int(page["general"]["matchId"]) != id_match:
        raise RuntimeError("FotMob a renvoyé un autre match")
    encaisses = next(t["score"] for t in page["header"]["teams"] if t["id"] != FM_ID)
    joueurs = {}
    for id_joueur, j in (page["content"].get("playerStats") or {}).items():
        if j["teamId"] != FM_ID:
            continue
        s = {x["key"]: x["stat"].get("value") for groupe in j["stats"] for x in groupe["stats"].values()}
        joueurs[int(id_joueur)] = {"nom": j["name"], **s}
    if not joueurs:
        raise RuntimeError("pas de stats de joueurs")
    return {"id": id_match, "date": date.fromisoformat(page["general"]["matchTimeUTCDate"][:10]),
            "competition": page["general"]["leagueName"], "encaisses": encaisses, "joueurs": joueurs}


def recuperer_matchs():
    matchs = []
    ids = liste_matchs()
    for i, id_match in enumerate(ids, 1):
        if i % 20 == 0:
            print(f"  matchs FotMob : {i}/{len(ids)}", flush=True)
        m = essayer(f"match FotMob {id_match}", lire_match, id_match)
        if m:
            matchs.append(m)
    return sorted(matchs, key=lambda m: m["date"])


def trouver_id_fotmob(nom, matchs):
    """L'identifiant vient des feuilles de match de l'OM : le passage au club est donc vérifié."""
    noms = {i: nom_simple(j["nom"]) for m in matchs for i, j in m["joueurs"].items()}
    cherche = nom_simple(nom)
    trouves = [i for i, n in noms.items() if n == cherche]
    if not trouves:                                  # "Matt O'Riley" / "Matthew O'Riley" : même nom, même initiale
        trouves = [i for i, n in noms.items() if n.split()[-1] == cherche.split()[-1] and n[0] == cherche[0]]
    return trouves[0] if len(trouves) == 1 else None


def recuperer_periodes(r):
    """Dates de présence à l'OM (la période d'un prêt dans un autre club n'y est pas)."""
    joueur = page_fotmob(f"/fr/players/{r['id_fotmob']}")["data"]
    periodes = []
    for e in joueur["careerHistory"]["careerItems"]["senior"]["teamEntries"]:
        if e["teamId"] != FM_ID or not e["startDate"]:
            continue
        debut = max(date.fromisoformat(e["startDate"][:10]), r["debut"])
        fin = date.fromisoformat(e["endDate"][:10]) if e["endDate"] else AUJOURDHUI
        if debut <= fin:
            periodes.append((debut, fin))
    return periodes


# ===========================================================================
# 4. Stats d'un joueur : par saison, puis cumulées
# ===========================================================================
SOMMES = {"buts": "goals", "passes_de": "assists", "tacles": "matchstats.headers.tackles",
          "interceptions": "interceptions", "duels_gagnes": "duel_won", "duels_perdus": "duel_lost",
          "recuperations": "recoveries", "passes_cles": "chances_created",
          "arrets": "saves", "buts_encaisses": "goals_conceded"}


def stats_saison(r, saison, matchs):
    au_club = [m for m in matchs if saison_de(m["date"]) == saison
               and any(a <= m["date"] <= b for a, b in r["periodes"])]
    s = {"saison": saison, "possibles": len(au_club), "matchs": 0, "minutes": 0, "manques": 0,
         "matchs_60": 0, "sans_but": 0, "note_x_min": 0, "min_notees": 0, **{k: 0 for k in SOMMES}}
    for m in au_club:
        j = m["joueurs"].get(r["id_fotmob"], {})
        minutes = j.get("minutes_played") or 0
        if not minutes:
            s["manques"] += any(a <= m["date"] <= b for a, b in r["blessures"])
            continue
        s["matchs"] += 1
        s["minutes"] += minutes
        for cle, cle_fotmob in SOMMES.items():
            s[cle] += j.get(cle_fotmob) or 0
        if minutes >= MINUTES_SANS_BUT:
            s["matchs_60"] += 1
            s["sans_but"] += m["encaisses"] == 0
        if j.get("rating_title"):
            s["note_x_min"] += j["rating_title"] * minutes
            s["min_notees"] += minutes
    # jours de blessure pendant la présence au club, chaque jour compté une seule fois
    debut, fin = date(saison, 7, 1), min(date(saison + 1, 6, 30), AUJOURDHUI)
    s["jours_blesse"] = sum(any(a <= jour <= b for a, b in r["blessures"]) and any(a <= jour <= b for a, b in r["periodes"])
                            for jour in (debut + timedelta(n) for n in range((fin - debut).days + 1)))
    return completer(s)


def completer(s):
    """Ajoute la note moyenne (pondérée par les minutes) et les ratios."""
    s["note"] = s["note_x_min"] / s["min_notees"] if s["min_notees"] else None
    par_90 = lambda x: x / s["minutes"] * 90 if s["minutes"] else None
    part = lambda x, total: x / total if total else None
    s["ga_90"] = par_90(s["buts"] + s["passes_de"])
    for cle in ("tacles", "interceptions", "recuperations", "passes_cles"):
        s[f"{cle}_90"] = par_90(s[cle])
    s["part_duels"] = part(s["duels_gagnes"], s["duels_gagnes"] + s["duels_perdus"])
    s["part_sans_but"] = part(s["sans_but"], s["matchs_60"])
    s["part_arrets"] = part(s["arrets"], s["arrets"] + s["buts_encaisses"])
    s["pct_matchs"] = part(s["matchs"], s["possibles"])
    s["part_minutes"] = part(s["minutes"], s["possibles"] * 90)
    return s


def cumuler(saisons):
    cles = ["possibles", "matchs", "minutes", "manques", "matchs_60", "sans_but",
            "note_x_min", "min_notees", "jours_blesse", *SOMMES]
    return completer({k: sum(s[k] for s in saisons) for k in cles})


# ===========================================================================
# 5. Score, verdict, fiabilité, explication
# ===========================================================================
def calculer_score(r, matchs):
    c, pts = r["cumul"], {}
    # Minimum de 40 % des matchs de l'OM sur la première saison (joueurs vite repartis)
    premiere = r["saisons"][0]
    total_premiere = sum(saison_de(m["date"]) == premiere["saison"] for m in matchs)
    r["possibles_retenus"] = c["possibles"] + max(0, round(total_premiere * PART_MIN_MATCHS) - premiere["possibles"])

    if c["note"]:
        pts["note"] = points(c["note"], SEUIL_NOTE)
    pts["temps_de_jeu"] = points(c["minutes"] / (r["possibles_retenus"] * 90), SEUIL_TEMPS)
    impact = [points(c[k], seuil) for k, seuil in SEUILS_IMPACT[r["famille"]].items() if c[k] is not None]
    if impact and c["minutes"] >= 90:
        pts["impact"] = sum(impact) / len(impact)
    if c["possibles"] and r["blessures_ok"]:
        pts["disponibilite"] = points(c["manques"] / c["possibles"], SEUIL_DISPO)

    # Plus-value : sans objet pour un simple prêt (le joueur n'a jamais appartenu à l'OM)
    r["reference"] = r["vente"] if r["parti"] else r["valeur"] if r["achete"] else None
    if r["reference"] is not None and r["cout"]:
        pts["plus_value"] = points(r["reference"] / r["cout"], SEUIL_PLUS_VALUE)
    elif r["parti"] and r["vente"]:                  # arrivé libre puis vendu : que du bénéfice
        pts["plus_value"] = 100

    comparables = [s for s in r["saisons"] if s["possibles"] >= MATCHS_MIN_PROGRESSION and s["note"]]
    if len(comparables) >= 2:
        a, b = comparables[0], comparables[-1]
        pts["progression"] = (points(b["note"] - a["note"], SEUIL_PROG_NOTE)
                              + points(b["part_minutes"] - a["part_minutes"], SEUIL_PROG_TEMPS)) / 2

    r["points"] = pts
    r["score"] = round(sum(p * POIDS[k] for k, p in pts.items()) / sum(POIDS[k] for k in pts))
    r["attendu"] = next(s for limite, s in PRIX_ATTENDUS if r["cout"] <= limite)
    ecart = r["score"] - r["attendu"]
    r["verdict"] = ("Très rentable" if ecart >= 10 else "Rentabilisé" if ecart >= 0
                    else "Mitigé" if ecart >= -10 else "Flop")
    if c["minutes"] < MINUTES_FIABILITE_FAIBLE or "note" not in pts:
        r["fiabilite"] = "faible"
    elif c["minutes"] >= MINUTES_FIABILITE_ELEVEE and {"impact", "disponibilite"} <= set(pts):
        r["fiabilite"] = "élevée"
    else:
        r["fiabilite"] = "moyenne"


def fr(x, decimales=2):
    return "" if x is None else f"{x:.{decimales}f}".replace(".", ",")


def millions(x):
    """950000 -> '0,95 M€'"""
    return f"{x / 1e6:.2f}".rstrip("0").rstrip(".").replace(".", ",") + " M€"


def pluriel(n, mot, complement=""):
    """2, 'but' -> '2 buts'"""
    return f"{n} " + " ".join(m + ("s" if n > 1 else "") for m in mot.split()) + complement


def expliquer(r):
    c = r["cumul"]
    cout = millions(r["cout"]) if r["cout"] else "0 € (aucune indemnité indiquée)"
    morceaux = [f"{pluriel(c['matchs'], 'match')} sur {c['possibles']} possibles ({c['minutes']} min)"]
    if c["note"]:
        morceaux.append(f"note {fr(c['note'])}")
    if r["famille"] in ("Attaquant", "Milieu offensif", "Milieu"):
        morceaux.append(f"{pluriel(c['buts'], 'but')} et {pluriel(c['passes_de'], 'passe décisive')}")
    elif c["matchs_60"]:
        morceaux.append(f"{pluriel(c['sans_but'], 'match', ' sans but encaissé')} sur {c['matchs_60']}")
    if c["manques"]:
        morceaux.append(f"{pluriel(c['manques'], 'match manqué', ' sur blessure')}")
    if r["parti"] and r["vente"]:
        morceaux.append(f"revendu {millions(r['vente'])}")
    return f"Coût {cout} : " + ", ".join(morceaux) + f". Score {r['score']} pour {r['attendu']} attendu."


# ===========================================================================
# 6. Résultats
# ===========================================================================
def ecrire_csv(fichier, lignes, dossier=RESULTATS):
    dossier.mkdir(exist_ok=True)
    with open(dossier / fichier, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=";")
        w.writeheader()
        w.writerows(lignes)


def exporter_donnees(recrues, matchs):
    """Enregistre ce qui a été lu sur les sites, avant tout calcul de score."""
    ecrire_csv("transferts.csv", [
        {"id_transfermarkt": r["id_tm"], "joueur": r["joueur"], "poste": r["poste"], "age_arrivee": r["age"],
         "mercato": r["mercato"], "etapes": " puis ".join(r["etapes"]), "cout_total": r["cout"], "statut": r["statut"],
         "prix_vente": r["vente"] if r["parti"] else "", "valeur_actuelle": r["valeur"] or ""} for r in recrues], DONNEES)
    ecrire_csv("blessures.csv", [
        {"id_transfermarkt": r["id_tm"], "joueur": r["joueur"], "debut": debut, "fin": fin}
        for r in recrues for debut, fin in r["blessures"]], DONNEES)
    ecrire_csv("feuilles_de_match.csv", [
        {"id_match": m["id"], "date": m["date"], "competition": m["competition"], "buts_encaisses_om": m["encaisses"],
         "id_fotmob": i, "joueur": j["nom"], "minutes": j["minutes_played"], "note": fr(j.get("rating_title")),
         **{nom: "" if j.get(cle) is None else j[cle] for nom, cle in SOMMES.items()}}
        for m in matchs for i, j in m["joueurs"].items() if j.get("minutes_played")], DONNEES)


def colonnes_stats(r, s):
    pct = lambda x: "" if x is None else round(x * 100)
    offensif = r["famille"] in ("Attaquant", "Milieu offensif")
    return {"matchs": s["matchs"], "matchs_possibles": s["possibles"], "pct_matchs_joues": pct(s["pct_matchs"]),
            "minutes": s["minutes"], "note_fotmob": fr(s["note"]), "buts": s["buts"], "passes_de": s["passes_de"],
            "buts_plus_passes": s["buts"] + s["passes_de"] if offensif else "", "ga_par_90": fr(s["ga_90"]) if offensif else "",
            "tacles_90": fr(s["tacles_90"]), "interceptions_90": fr(s["interceptions_90"]),
            "pct_duels_gagnes": pct(s["part_duels"]), "recuperations_90": fr(s["recuperations_90"]),
            "passes_cles_90": fr(s["passes_cles_90"]),
            "pct_matchs_sans_but": pct(s["part_sans_but"]) if r["famille"] in ("Défenseur", "Gardien") else "",
            "pct_arrets": pct(s["part_arrets"]) if r["famille"] == "Gardien" else "",
            "jours_blesse": s["jours_blesse"], "matchs_manques": s["manques"]}


def afficher(recrues):
    print(f"\n{'':>3} {'Joueur':<27}{'Mercato':<12}{'Coût':>8} {'Matchs':>7} {'Note':>5} {'B+P':>6} "
          f"{'Score':>6} {'Attendu':>8}  {'Verdict':<14}Fiabilité")
    for i, r in enumerate(recrues, 1):
        c = r["cumul"]
        print(f"{i:>3} {r['joueur']:<27}{r['mercato']:<12}{fr(r['cout'] / 1e6, 1):>6}M€ {c['matchs']:>3}/{c['possibles']:<3} "
              f"{fr(c['note']) or '-':>5} {str(c['buts']) + '+' + str(c['passes_de']):>6} {r['score']:>6} {r['attendu']:>8}  "
              f"{r['verdict']:<14}{r['fiabilite']}")
    print("\nBilan par mercato")
    for _, _, nom, _ in MERCATOS:
        groupe = [r for r in recrues if r["mercato"] == nom]      # déjà triées par écart au score attendu
        if groupe:
            print(f"  {nom:<11} {len(groupe):>2} recrues | {fr(sum(r['cout'] for r in groupe) / 1e6, 1)} M€ | "
                  f"score moyen {fr(sum(r['score'] for r in groupe) / len(groupe), 0)} | "
                  f"meilleure : {groupe[0]['joueur']} | pire : {groupe[-1]['joueur']}")


def main():
    filtres = [nom_simple(a) for a in sys.argv[1:]]
    print("Collecte (environ 7 minutes la première fois, quelques secondes avec le cache)", flush=True)

    def cote_transfermarkt():
        recrues = [r for r in recuperer_recrues()
                   if not filtres or any(f in nom_simple(r["joueur"]) for f in filtres)]
        for r in recrues:
            resultat = essayer(f"blessures de {r['joueur']}", recuperer_blessures_et_valeur, r)
            r["blessures_ok"] = resultat is not None
            r["blessures"], valeur = resultat or ([], 0)
            r["valeur"] = valeur or None
        return recrues

    with ThreadPoolExecutor(2) as pool:              # les deux sites en parallèle, chacun avec ses pauses
        a, b = pool.submit(cote_transfermarkt), pool.submit(recuperer_matchs)
        recrues, matchs = a.result(), b.result()
    print(f"  {len(recrues)} recrues, {len(matchs)} matchs officiels de l'OM")

    gardees = []
    for r in recrues:
        r["id_fotmob"] = trouver_id_fotmob(r["joueur"], matchs)
        if not r["id_fotmob"]:
            problemes.append(f"{r['joueur']} : introuvable dans les feuilles de match de l'OM, non classé")
            continue
        r["periodes"] = essayer(f"période au club de {r['joueur']}", recuperer_periodes, r) or []
        r["saisons"] = [s for s in (stats_saison(r, x, matchs) for x in SAISONS) if s["possibles"]]
        if not r["saisons"]:
            problemes.append(f"{r['joueur']} : aucun match possible pendant sa période au club, non classé")
            continue
        r["cumul"] = cumuler(r["saisons"])
        calculer_score(r, matchs)
        r["explication"] = expliquer(r)
        gardees.append(r)

    gardees.sort(key=lambda r: r["score"] - r["attendu"], reverse=True)
    if gardees and not filtres:
        exporter_donnees(recrues, matchs)
        ecrire_csv("detail_par_saison.csv", [
            {"joueur": r["joueur"], "poste": r["poste"], "mercato": r["mercato"], "saison": nom_saison(s["saison"]),
             "etat": "en cours" if s["saison"] == SAISON_EN_COURS else "terminée", **colonnes_stats(r, s)}
            for r in gardees for s in r["saisons"]])
        ecrire_csv("bilan_par_joueur.csv", [
            {"joueur": r["joueur"], "poste": r["poste"], "mercato": r["mercato"], "age_arrivee": r["age"],
             "etapes": " puis ".join(r["etapes"]), "cout_total": r["cout"], "statut": r["statut"],
             "prix_vente": r["vente"] if r["parti"] else "", "valeur_actuelle": r["valeur"] or "",
             "saisons": len(r["saisons"]), **colonnes_stats(r, r["cumul"]),
             **{f"pts_{k}": round(r["points"][k]) if k in r["points"] else "" for k in POIDS},
             "score": r["score"], "score_attendu": r["attendu"], "verdict": r["verdict"],
             "fiabilite": r["fiabilite"], "explication": r["explication"]} for r in gardees])
        print("  Fichiers écrits dans donnees_scrapees/ et resultats/")

    afficher(gardees)
    print("\nExplications")
    for r in gardees:
        print(f"  {r['joueur']} : {r['explication']}")
    print("\nProblèmes rencontrés : " + ("aucun" if not problemes else ""))
    for p in problemes:
        print("  -", p)
    return gardees, matchs


if __name__ == "__main__":
    main()
