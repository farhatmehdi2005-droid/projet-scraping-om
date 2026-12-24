import gzip
import hashlib
import json
import re
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup


# Réglages

MERCATOS = [
    (2024, "s", "Été 2024", date(2024, 6, 1)),
    (2024, "w", "Hiver 2025", date(2025, 1, 1)),
    (2025, "s", "Été 2025", date(2025, 6, 1)),
    (2025, "w", "Hiver 2026", date(2026, 1, 1)),
]
MERCATOS_SUIVANTS = [(2026, "s"), (2026, "w")]
SAISONS = [2024, 2025, 2026]
SAISON_EN_COURS = 2026

POIDS = {"note": 35, "temps_de_jeu": 25, "impact": 15, "disponibilite": 10, "plus_value": 10, "progression": 5}

SEUIL_NOTE = (6.0, 7.5)
SEUIL_TEMPS = (0, 0.75)
SEUIL_DISPO = (0.5, 0)
SEUIL_PLUS_VALUE = (0.5, 1.5)
SEUIL_PROG_NOTE = (-0.5, 0.5)
SEUIL_PROG_TEMPS = (-0.5, 0.5)

SEUILS_IMPACT = {
    "Attaquant": {"ga_90": (0, 0.6)},
    "Milieu offensif": {"ga_90": (0, 0.45)},
    "Milieu": {"ga_90": (0, 0.3), "recuperations_90": (2, 7), "passes_cles_90": (0, 1.8)},
    "Défenseur": {"tacles_90": (0, 2.5), "interceptions_90": (0, 1.8),
                  "part_duels": (0.40, 0.65), "part_sans_but": (0, 0.45)},
    "Gardien": {"part_arrets": (0.55, 0.78), "part_sans_but": (0, 0.45)},
}

PRIX_ATTENDUS = [(0, 40), (5_000_000, 45), (15_000_000, 55), (30_000_000, 65), (float("inf"), 75)]

PRIX_SELON_SCORE = [(40, 0), (45, 2_500_000), (55, 10_000_000), (65, 22_500_000), (75, 30_000_000), (100, 40_000_000)]

PART_MIN_MATCHS = 0.4
MINUTES_FIABILITE_FAIBLE = 450
MINUTES_FIABILITE_ELEVEE = 1500
MATCHS_MIN_PROGRESSION = 10
MINUTES_SANS_BUT = 60

PAUSE = 2
RACINE = Path(__file__).parent
FICHIER = RACINE / "donnees_consolidees.json"
CACHE = RACINE / "cache_om"
CACHE_JOURS = 1

TM = "https://www.transfermarkt.fr"
FOTMOB = "https://www.fotmob.com"
TM_ID, FM_ID = "244", 8592
COMPETITIONS = [(53, "ligue-1", "2024-2025"), (53, "ligue-1", "2025-2026"),
                (134, "coupe-de-france", "2024-2025"), (134, "coupe-de-france", "2025-2026"),
                (42, "champions-league", "2025-2026"), (207, "trophee-des-champions", "2024-2025")]
MATCHS_AMICAUX = 489

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                         "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
AUJOURDHUI = date.today()
problemes = []


# 1. Petits outils

verrous = {"www.transfermarkt.fr": threading.Lock(), "www.fotmob.com": threading.Lock()}


def telecharger(url, garder_toujours=False):
    fichier = CACHE / (hashlib.md5(url.encode()).hexdigest() + ".html.gz")
    if fichier.exists():
        age = (time.time() - fichier.stat().st_mtime) / 86400
        if garder_toujours or age < CACHE_JOURS:
            return gzip.decompress(fichier.read_bytes()).decode()
    with verrous[urlparse(url).netloc]:
        time.sleep(PAUSE)
        reponse = requests.get(url, headers=HEADERS, timeout=20)
    reponse.raise_for_status()
    if reponse.status_code != 200 or not reponse.text:
        raise RuntimeError(f"page refusée ou vide (code {reponse.status_code})")
    CACHE.mkdir(exist_ok=True)
    fichier.write_bytes(gzip.compress(reponse.text.encode()))
    return reponse.text


def essayer(quoi, fonction, *args):
    try:
        return fonction(*args)
    except Exception as erreur:
        problemes.append(f"{quoi} : {erreur!r}")
        return None


def montant(texte):
    texte = texte.lower().replace(" ", "").replace("\xa0", "")
    n = re.search(r"(\d+(?:,\d+)?)(mio|k)", texte)
    if not n:
        return 0
    return round(float(n.group(1).replace(",", ".")) * (1_000_000 if n.group(2) == "mio" else 1_000))


def nom_simple(nom):
    nom = unicodedata.normalize("NFKD", nom.lower().replace("ø", "o"))
    return "".join(c for c in nom if not unicodedata.combining(c)).replace("-", " ").strip()


MOIS = {"janv": 1, "févr": 2, "mars": 3, "avr": 4, "mai": 5, "juin": 6, "juil": 7,
        "août": 8, "sept": 9, "oct": 10, "nov": 11, "déc": 12}


def date_fr(texte):
    n = re.match(r"(\d+) (\S+?)\.? (\d{4})$", texte.strip())
    return date(int(n.group(3)), MOIS[n.group(2)], int(n.group(1))) if n and n.group(2) in MOIS else None


def points(x, seuil):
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


# 2. Transfermarkt : recrues, coûts, ventes, blessures, valeur

def lire_mercato(saison, fenetre):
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
    return "autre"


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
                if nom is None:
                    continue
                r = recrues[a["id_tm"]] = {**a, "mercato": nom, "debut": debut, "ordre": ordre,
                                           "famille": famille_poste(a["poste"]), "cout": 0, "etapes": [],
                                           "achete": False, "vente": None, "parti": False, "prets_recus": 0}
            r["cout"] += montant(a["texte"])
            r["etapes"].append(f"{genre} {montant(a['texte']) / 1e6:.2f} M€".replace(".", ",")
                               if montant(a["texte"]) else genre)
            r["achete"] = r["achete"] or genre in ("transfert", "libre")
        departs += [(ordre, d) for d in page[1]]

    for ordre, d in departs:
        r = recrues.get(d["id_tm"])
        if not r or not r["achete"] or ordre < r["ordre"]:
            continue
        genre = type_mouvement(d)
        if genre == "prêt":
            r["prets_recus"] += montant(d["texte"])
        elif genre != "fin de prêt":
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
            blessures.append((debut, date_fr(cases[3]) or AUJOURDHUI))
    valeur = soup.select_one(".data-header__market-value-wrapper")
    return blessures, montant(valeur.get_text(" ", strip=True).split("Dernier")[0]) if valeur else 0


# 3. FotMob : les matchs de l'OM et la période au club de chaque joueur

def page_fotmob(chemin, garder_toujours=False):
    html = telecharger(FOTMOB + chemin, garder_toujours)
    return json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S).group(1))["props"]["pageProps"]


def liste_matchs():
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
    noms = {i: nom_simple(j["nom"]) for m in matchs for i, j in m["joueurs"].items()}
    cherche = nom_simple(nom)
    trouves = [i for i, n in noms.items() if n == cherche]
    if not trouves:
        trouves = [i for i, n in noms.items() if n.split()[-1] == cherche.split()[-1] and n[0] == cherche[0]]
    return trouves[0] if len(trouves) == 1 else None


def recuperer_periodes(r):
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


# 4. Stats d'un joueur : par saison, puis cumulées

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
    debut, fin = date(saison, 7, 1), min(date(saison + 1, 6, 30), AUJOURDHUI)
    s["jours_blesse"] = sum(any(a <= jour <= b for a, b in r["blessures"]) and any(a <= jour <= b for a, b in r["periodes"])
                            for jour in (debut + timedelta(n) for n in range((fin - debut).days + 1)))
    return completer(s)


def completer(s):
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


# 5. Score, prix estimé et verdict

def prix_estime(score):
    if score <= PRIX_SELON_SCORE[0][0]:
        return 0
    for (s1, p1), (s2, p2) in zip(PRIX_SELON_SCORE, PRIX_SELON_SCORE[1:]):
        if score <= s2:
            return round(p1 + (score - s1) / (s2 - s1) * (p2 - p1), -4)


def calculer_score(r, matchs):
    c, pts = r["cumul"], {}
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

    r["reference"] = r["vente"] if r["parti"] else r["valeur"] if r["achete"] else None
    if r["reference"] is not None and r["cout"]:
        pts["plus_value"] = points(r["reference"] / r["cout"], SEUIL_PLUS_VALUE)
    elif r["parti"] and r["vente"]:
        pts["plus_value"] = 100

    comparables = [s for s in r["saisons"] if s["possibles"] >= MATCHS_MIN_PROGRESSION and s["note"]]
    if len(comparables) >= 2:
        a, b = comparables[0], comparables[-1]
        pts["progression"] = (points(b["note"] - a["note"], SEUIL_PROG_NOTE)
                              + points(b["part_minutes"] - a["part_minutes"], SEUIL_PROG_TEMPS)) / 2

    r["points"] = pts
    r["score"] = round(sum(p * POIDS[k] for k, p in pts.items()) / sum(POIDS[k] for k in pts))
    terrain = {k: p for k, p in pts.items() if k != "plus_value"}
    r["score_prestations"] = round(sum(p * POIDS[k] for k, p in terrain.items()) / sum(POIDS[k] for k in terrain))
    r["prix_estime"] = int(prix_estime(r["score_prestations"]))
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
    return f"{x / 1e6:.2f}".rstrip("0").rstrip(".").replace(".", ",") + " M€"


def pluriel(n, mot, complement=""):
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


# 6. Résultats et fichier JSON consolidé

def consolider(recrues, matchs):
    contenu = {
        "joueurs": [fiche_joueur(r) for r in recrues],
        "matchs": [
            {"id_match": m["id"], "date": m["date"], "competition": m["competition"], "buts_encaisses_om": m["encaisses"],
             "joueurs": [{"id_fotmob": i, "joueur": j["nom"], "minutes": j["minutes_played"], "note": j.get("rating_title"),
                          **{nom: j.get(cle) for nom, cle in SOMMES.items()}}
                         for i, j in m["joueurs"].items() if j.get("minutes_played")]} for m in matchs]}
    FICHIER.write_text(json.dumps(contenu, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def bilan_argent(r):
    encaisse = (r["vente"] or 0) + r["prets_recus"]
    encore_au_club = r["achete"] and not r["parti"]
    revente = r["valeur"] if encore_au_club else 0
    return {"prix_paye": r["cout"], "score_prestations": r["score_prestations"], "prix_estime": r["prix_estime"],
            "difference": r["prix_estime"] - r["cout"], "prix_vente": r["vente"], "prets_recus": r["prets_recus"],
            "valeur_actuelle": r["valeur"], "argent_reel": None if revente is None else encaisse + revente - r["cout"],
            "argent_reel_definitif": not encore_au_club}


def statistiques(r, s):
    pct = lambda x: None if x is None else round(x * 100)
    arrondi = lambda x: None if x is None else round(x, 2)
    return {"matchs": s["matchs"], "matchs_possibles": s["possibles"], "pct_matchs_joues": pct(s["pct_matchs"]),
            "minutes": s["minutes"], "note_fotmob": arrondi(s["note"]), "buts": s["buts"], "passes_de": s["passes_de"],
            "ga_par_90": arrondi(s["ga_90"]), "tacles_90": arrondi(s["tacles_90"]),
            "interceptions_90": arrondi(s["interceptions_90"]), "pct_duels_gagnes": pct(s["part_duels"]),
            "recuperations_90": arrondi(s["recuperations_90"]), "passes_cles_90": arrondi(s["passes_cles_90"]),
            "pct_matchs_sans_but": pct(s["part_sans_but"]) if r["famille"] in ("Défenseur", "Gardien") else None,
            "pct_arrets": pct(s["part_arrets"]) if r["famille"] == "Gardien" else None,
            "jours_blesse": s["jours_blesse"], "matchs_manques": s["manques"]}


def fiche_joueur(r):
    return {"id_transfermarkt": r["id_tm"], "id_fotmob": r["id_fotmob"], "joueur": r["joueur"], "poste": r["poste"],
            "mercato": r["mercato"], "age_arrivee": int(r["age"]),
            "etapes": r["etapes"], "statut": r["statut"], "score": r["score"], "score_attendu": r["attendu"],
            "verdict": r["verdict"], "fiabilite": r["fiabilite"], "explication": r["explication"],
            "argent": bilan_argent(r), "points": {k: round(r["points"][k]) if k in r["points"] else None for k in POIDS},
            "periodes_au_club": [{"debut": debut, "fin": fin} for debut, fin in r["periodes"]],
            "blessures": [{"debut": debut, "fin": fin} for debut, fin in r["blessures"]],
            "statistiques": statistiques(r, r["cumul"]),
            "saisons": [{"saison": nom_saison(s["saison"]), "etat": "en cours" if s["saison"] == SAISON_EN_COURS else "terminée",
                         **statistiques(r, s)} for s in r["saisons"]]}


def afficher(recrues):
    print(f"\n{'':>3} {'Joueur':<27}{'Mercato':<12}{'Matchs':>7} {'Note':>5} {'B+P':>6} {'Score':>6} {'Attendu':>8}  {'Verdict':<14}Fiabilité")
    for i, r in enumerate(recrues, 1):
        c = r["cumul"]
        print(f"{i:>3} {r['joueur']:<27}{r['mercato']:<12}{c['matchs']:>3}/{c['possibles']:<3} "
              f"{fr(c['note']) or '-':>5} {str(c['buts']) + '+' + str(c['passes_de']):>6} {r['score']:>6} {r['attendu']:>8}  "
              f"{r['verdict']:<14}{r['fiabilite']}")


def afficher_argent(recrues):
    signe = lambda x: "inconnu" if x is None else f"{x / 1e6:+.2f}".replace(".", ",")
    print(f"En M€   (* = pas encore vendu, estimation avec sa valeur actuelle)\n\n{'Joueur':<27}{'Prestations':>12}{'Prix payé':>11}"
          f"{'Prix estimé':>13}{'Différence':>12}{'Argent réel':>13}")
    for r in sorted(recrues, key=lambda r: r["cout"] - r["prix_estime"]):
        b = bilan_argent(r)
        print(f"{r['joueur']:<27}{b['score_prestations']:>12}{fr(b['prix_paye'] / 1e6):>11}{fr(b['prix_estime'] / 1e6):>13}"
              f"{signe(b['difference']):>12}{signe(b['argent_reel']) + (' ' if b['argent_reel_definitif'] else '*'):>13}")


# 7. Lancer le scraping

def collecter():
    print("Collecte (environ 7 minutes la première fois, quelques secondes avec le cache)", flush=True)

    def cote_transfermarkt():
        recrues = recuperer_recrues()
        for r in recrues:
            resultat = essayer(f"blessures de {r['joueur']}", recuperer_blessures_et_valeur, r)
            r["blessures_ok"] = resultat is not None
            r["blessures"], valeur = resultat or ([], 0)
            r["valeur"] = valeur or None
        return recrues

    with ThreadPoolExecutor(2) as pool:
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
    consolider(gardees, matchs)
    print(f"  Fichier écrit : {FICHIER.name}")
    print("\nProblèmes rencontrés : " + ("aucun" if not problemes else ""))
    for p in problemes:
        print("  -", p)
    return gardees


recrues = collecter()


# 8. Classement selon le score

afficher(recrues)


# 9. Prix payé, prix estimé selon les prestations et argent réel

afficher_argent(recrues)


# 10. Contrôle des totaux avec ceux de FotMob

def verifier(recrues):
    ecarts = 0
    for r in recrues:
        entrees = page_fotmob(f"/fr/players/{r['id_fotmob']}")["data"]["careerHistory"]["careerItems"]["senior"]["seasonEntries"]
        for s in r["saisons"]:
            nom = f"{s['saison']}/{s['saison'] + 1}"
            site = [e for e in entrees if e["seasonName"] == nom and e["teamId"] == FM_ID]
            attendu = tuple(sum(int(e[k] or 0) for e in site) for k in ("appearances", "goals", "assists"))
            calcule = (s["matchs"], s["buts"], s["passes_de"])
            ecarts += attendu != calcule
            print(f"{'OK   ' if attendu == calcule else 'ÉCART'} {r['joueur']:<26}{nom}  calculé {calcule}  FotMob {attendu}")
    print(f"\n{ecarts} écart(s) (matchs, buts, passes décisives)")


verifier(recrues)


# 11. Création du site

MODELE_SITE = r'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Les recrues de l'OM au banc d'essai</title>
<style>
:root{--fond:#f4f7fa;--carte:#fff;--encre:#14202b;--gris:#5b6875;--trait:#dfe6ec;--bleu:#257de0;--orange:#f47230;--ciel:#009ddc}
*{box-sizing:border-box}
body{margin:0;background:var(--fond);color:var(--encre);font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main,.tete>div{max-width:1080px;margin:auto;padding:0 20px}
.tete{background:#0b2a40;color:#fff;border-bottom:6px solid var(--ciel);padding:36px 0 30px}
h1{font-size:clamp(28px,5vw,42px);line-height:1.1;margin:0 0 10px;letter-spacing:-.02em}
.tete p{margin:0;max-width:62ch;color:#cfe0ec}
h2{font-size:22px;margin:0 0 4px}
.aide{color:var(--gris);margin:0 0 14px;max-width:70ch}
section{background:var(--carte);border:1px solid var(--trait);border-radius:10px;padding:22px;margin:20px 0}
.chiffres{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:18px}
.chiffres b{display:block;font-size:28px;line-height:1.15}.chiffres span{color:var(--gris);font-size:14px}
.filtres{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0 0}
button{font:inherit;cursor:pointer}
.filtres button{border:1px solid #b9c6d1;background:#fff;border-radius:6px;padding:8px 14px;min-height:44px;color:var(--encre)}
.filtres button[aria-pressed=true]{background:#0b2a40;color:#fff;border-color:#0b2a40}
:focus-visible{outline:3px solid var(--ciel);outline-offset:2px}
.legende{display:flex;gap:18px;flex-wrap:wrap;font-size:14px;color:var(--gris);margin-bottom:6px}
.legende i{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:6px}
.legende i.ligne{width:20px;height:0;border-top:2px dashed #5b6875;border-radius:0;vertical-align:middle}
.defile{overflow-x:auto}svg{display:block;width:100%;min-width:640px;height:auto}
svg text{font:13px system-ui,sans-serif;fill:var(--gris)}svg text.nom{fill:var(--encre)}
svg .cible{cursor:pointer}
table{border-collapse:collapse;width:100%;font-size:15px;min-width:760px}
th,td{text-align:left;padding:9px 10px;border-bottom:1px solid var(--trait);white-space:nowrap}
th button{border:0;background:none;padding:0;font-weight:600;color:var(--gris);font-size:14px}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
td button{border:0;background:none;padding:0;color:#1757ac;text-decoration:underline;text-underline-offset:3px}
#bulle{position:fixed;pointer-events:none;background:#0b2a40;color:#fff;padding:8px 11px;border-radius:6px;font-size:14px;max-width:270px;display:none;z-index:9}
.criteres{display:grid;grid-template-columns:auto 1fr auto;gap:8px 14px;align-items:center;max-width:620px;font-size:15px;margin:14px 0}
.piste{background:#e8eef3;height:10px;border-radius:5px;overflow:hidden}.piste div{height:100%;background:var(--bleu);border-radius:0 4px 4px 0}
footer{color:var(--gris);font-size:14px;padding:0 0 40px}
</style>
</head>
<body>
<div class="tete"><div>
<h1>Les recrues de l'OM valaient-elles leur prix ?</h1>
<p>__NB__ joueurs arrivés entre l'été 2024 et l'hiver 2026, notés sur toutes leurs saisons à Marseille puis comparés à ce que leur prix laissait espérer.</p>
</div></div>
<main>
<div class="filtres" role="group" aria-label="Filtrer par mercato"></div>
<section class="chiffres" aria-live="polite"></section>
<section><h2>Prix payé et score obtenu</h2>
<p class="aide">Au-dessus de la ligne pointillée, le joueur a fait mieux qu'attendu pour son prix. Cliquez sur un point pour voir le détail.</p>
<div class="legende"><span><i style="background:var(--bleu)"></i>Au niveau attendu ou mieux</span><span><i style="background:var(--orange)"></i>Sous le niveau attendu</span><span><i class="ligne"></i>Score attendu</span></div>
<div class="defile" id="nuage"></div></section>
<section id="detail" tabindex="-1"></section>
<section><h2>Écart avec le score attendu</h2>
<p class="aide">En points. À droite de zéro, la recrue a dépassé les attentes.</p>
<div class="defile" id="barres"></div></section>
<section><h2>Prix payé et prix estimé selon les prestations</h2>
<p class="aide">Le prix estimé est celui que le joueur méritait d'après son score de prestations (sans la plus-value). Différence positive : il a rapporté plus que son prix. L'argent réel est ce que l'OM a gagné ou perdu, hors salaires. * Pas encore vendu : estimation avec sa valeur actuelle.</p>
<div class="defile" id="argent"></div></section>
<section><h2>Toutes les données</h2><p class="aide">Cliquez sur un titre de colonne pour trier. B+P : buts et passes décisives.</p>
<div class="defile"><table id="donnees"><thead><tr></tr></thead><tbody></tbody></table></div></section>
<section><h2>Comment le score est calculé</h2>
<p class="aide">Note FotMob 35 %, temps de jeu 25 %, impact selon le poste 15 %, disponibilité 10 %, plus-value 10 %, progression 5 %. Si une donnée manque, son poids est réparti sur les autres. Les poids et les seuils sont nos propres choix : ce score mesure un rendement sportif, pas un bénéfice financier.</p></section>
<footer>Données : Transfermarkt et FotMob, récupérées le __DATE__. La saison 2026/27 est en cours. Projet étudiant, sans lien avec l'OM.</footer>
</main>
<div id="bulle" role="status"></div>
<script>
const J=__DONNEES__;
const PALIERS=[[0,40],[5,45],[15,55],[30,65],[42,75]];
const CRIT={note:"Note FotMob",temps_de_jeu:"Temps de jeu",impact:"Impact",disponibilite:"Disponibilité",plus_value:"Plus-value",progression:"Progression"};
const $=s=>document.querySelector(s), fr=(x,d=0)=>x==null?"–":x.toLocaleString("fr-FR",{minimumFractionDigits:d,maximumFractionDigits:d});
const prix=x=>x?(x/1e6).toLocaleString("fr-FR",{maximumFractionDigits:2})+" M€":"0 €";
const ecart=j=>j.score-j.attendu, signe=x=>(x>0?"+":x<0?"−":"")+Math.abs(x), coul=j=>ecart(j)>=0?"var(--bleu)":"var(--orange)";
const court=j=>j.nom.split(" ").slice(-1)[0];
let filtre="Tous", choisi=J[0].nom, tri=["ecart",-1];
const liste=()=>J.filter(j=>filtre=="Tous"||j.mercato==filtre);
function chiffres(l){const ok=l.filter(j=>ecart(j)>=0).length, m=[...l].sort((a,b)=>ecart(b)-ecart(a));
 $(".chiffres").innerHTML=[[l.length,"recrues étudiées"],[prix(l.reduce((s,j)=>s+j.cout,0)),"dépensés, prêts compris"],[ok+" sur "+l.length,"au niveau attendu ou mieux"],[m[0].nom,"plus gros écart positif"]].map(([a,b])=>`<div><b>${a}</b><span>${b}</span></div>`).join("")}
function nuage(l){const W=1000,H=440,x=v=>52+v/42*(W-80),y=v=>H-42-v/100*(H-64);let s="";
 for(let v=0;v<=100;v+=25)s+=`<line x1="52" x2="${W-28}" y1="${y(v)}" y2="${y(v)}" stroke="#e6ecf1"/><text x="42" y="${y(v)+4}" text-anchor="end">${v}</text>`;
 for(let v=0;v<=40;v+=10)s+=`<text x="${x(v)}" y="${H-18}" text-anchor="middle">${v} M€</text>`;
 let d=`M${x(0)} ${y(45)}`,p=0;for(const[m,a]of PALIERS.slice(1)){d+=`L${x(p)} ${y(a)}L${x(m)} ${y(a)}`;p=m}
 s+=`<path d="${d}" fill="none" stroke="#5b6875" stroke-width="2" stroke-dasharray="5 5"/>`;
 const poses=[];[...l].sort((a,b)=>b.cout-a.cout||b.score-a.score).forEach(j=>{const X=x(j.cout/1e6),Y=y(j.score),w=court(j).length*7.2;
  s+=`<g class="cible" data-n="${j.i}"><circle cx="${X}" cy="${Y}" r="15" fill="transparent"/><circle cx="${X}" cy="${Y}" r="${j.nom==choisi?9:6.5}" fill="${coul(j)}" stroke="#fff" stroke-width="2"/></g>`;
  const g=X+w+12>W-28,a=g?X-w-11:X+11,b={x:a,y:Y-7,w,h:14};
  const libre=!poses.some(q=>b.x<q.x+q.w+4&&q.x<b.x+b.w+4&&b.y<q.y+q.h&&q.y<b.y+b.h)&&!l.some(k=>k!=j&&Math.abs(y(k.score)-Y)<13&&x(k.cout/1e6)>a-9&&x(k.cout/1e6)<a+w+9);
  if(libre){poses.push(b);s+=`<text class="nom" x="${a}" y="${Y+4}" pointer-events="none">${court(j)}</text>`}});
 $("#nuage").innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Score de chaque recrue selon son coût total">${s}</svg>`}
function barres(l){const m=[...l].sort((a,b)=>ecart(b)-ecart(a)),h=24,W=1000,H=m.length*h+10,x=v=>460+v*8;let s="";
 m.forEach((j,i)=>{const e=ecart(j),y=i*h+5,a=Math.min(x(0),x(e)),w=Math.abs(x(e)-x(0));
  s+=`<g class="cible" data-n="${j.i}"><rect x="0" y="${y-3}" width="${W}" height="${h}" fill="transparent"/><text class="nom" x="0" y="${y+14}">${j.nom}</text><rect x="${a}" y="${y+3}" width="${Math.max(w,1)}" height="13" rx="3" fill="${coul(j)}"/><text x="${e>=0?x(e)+7:x(e)-7}" y="${y+14}" text-anchor="${e>=0?"start":"end"}">${signe(e)}</text></g>`});
 s+=`<line x1="${x(0)}" x2="${x(0)}" y1="0" y2="${H}" stroke="#8b98a4"/>`;
 $("#barres").innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Écart entre score obtenu et score attendu">${s}</svg>`}
function detail(){const j=J.find(j=>j.nom==choisi);
 $("#detail").innerHTML=`<h2>${j.nom} : ${j.verdict.toLowerCase()}</h2><p class="aide">${j.poste}, ${j.mercato.toLowerCase()}. ${j.explication} Fiabilité ${j.fiabilite}.</p><div class="criteres">${Object.entries(CRIT).map(([k,n])=>`<span>${n}</span>`+(j.pts[k]==null?`<span style="color:var(--gris)">non calculé</span><span></span>`:`<div class="piste"><div style="width:${j.pts[k]}%"></div></div><span>${j.pts[k]}</span>`)).join("")}</div>
 <div class="defile"><table><tr><th>Saison</th><th class="n">Matchs</th><th class="n">Minutes</th><th class="n">Note</th><th class="n">Buts</th><th class="n">Passes déc.</th><th class="n">Manqués (blessure)</th></tr>${j.saisons.map(s=>`<tr><td>${s.saison}${s.etat=="en cours"?" (en cours)":""}</td><td class="n">${s.matchs} / ${s.possibles}</td><td class="n">${fr(s.minutes)}</td><td class="n">${fr(s.note,2)}</td><td class="n">${s.buts}</td><td class="n">${s.passes}</td><td class="n">${s.manques}</td></tr>`).join("")}</table></div>`}
const COL=[["nom","Joueur"],["mercato","Mercato"],["cout","Coût",1],["matchs","Matchs",1],["note","Note",1],["bp","B+P",1],["score","Score",1],["attendu","Attendu",1],["ecart","Écart",1],["verdict","Verdict"],["fiabilite","Fiabilité"]];
function tableau(l){const v=(j,k)=>k=="ecart"?ecart(j):j[k];
 $("#donnees thead tr").innerHTML=COL.map(([k,n,d])=>`<th class="${d?"n":""}" aria-sort="${tri[0]==k?(tri[1]>0?"ascending":"descending"):"none"}"><button data-k="${k}">${n}${tri[0]==k?(tri[1]>0?" ↑":" ↓"):""}</button></th>`).join("");
 $("#donnees tbody").innerHTML=[...l].sort((a,b)=>{const x=v(a,tri[0]),y=v(b,tri[0]);return tri[1]*(typeof x=="string"?x.localeCompare(y,"fr"):x-y)}).map(j=>`<tr><td><button data-n="${j.i}">${j.nom}</button></td><td>${j.mercato}</td><td class="n">${prix(j.cout)}</td><td class="n">${j.matchs}</td><td class="n">${fr(j.note,2)}</td><td class="n">${j.bp}</td><td class="n">${j.score}</td><td class="n">${j.attendu}</td><td class="n">${signe(ecart(j))}</td><td>${j.verdict}</td><td>${j.fiabilite}</td></tr>`).join("")}
const solde=x=>x==null?"inconnu":(x>0?"+":x<0?"−":"")+prix(Math.abs(x));
function argent(){const l=liste().slice().sort((a,b)=>b.difference-a.difference),som=k=>l.reduce((s,j)=>s+(j[k]||0),0);
 $("#argent").innerHTML=`<table><tr><th>Joueur</th><th class="n">Prestations</th><th class="n">Prix payé</th><th class="n">Prix estimé</th><th class="n">Différence</th><th class="n">Argent réel</th></tr>${l.map(j=>`<tr><td>${j.nom}</td><td class="n">${j.presta}</td><td class="n">${prix(j.cout)}</td><td class="n">${prix(j.estime)}</td><td class="n"><b>${solde(j.difference)}</b></td><td class="n">${solde(j.reel)}${j.definitif?"":" *"}</td></tr>`).join("")}<tr><th>Total</th><th></th><th class="n">${prix(som("cout"))}</th><th class="n">${prix(som("estime"))}</th><th class="n">${solde(som("difference"))}</th><th class="n">${solde(som("reel"))} *</th></tr></table>`}
function tout(){const l=liste();if(!l.some(j=>j.nom==choisi))choisi=l[0].nom;
 $(".filtres").innerHTML=["Tous",...["Été 2024","Hiver 2025","Été 2025","Hiver 2026"].filter(m=>J.some(j=>j.mercato==m))].map(m=>`<button aria-pressed="${m==filtre}" data-m="${m}">${m}</button>`).join("");
 chiffres(l);nuage(l);barres(l);detail();argent();tableau(l)}
document.addEventListener("click",e=>{const n=e.target.closest("[data-n]"),m=e.target.closest("[data-m]"),k=e.target.closest("[data-k]");
 if(n){choisi=J[n.dataset.n].nom;tout();$("#detail").scrollIntoView({block:"nearest"});$("#detail").focus({preventScroll:true})}
 if(m){filtre=m.dataset.m;tout();$(`[data-m="${filtre}"]`).focus()}
 if(k){tri=[k.dataset.k,tri[0]==k.dataset.k?-tri[1]:-1];tableau(liste());$(`[data-k="${tri[0]}"]`).focus()}});
document.addEventListener("mousemove",e=>{const g=e.target.closest(".cible"),b=$("#bulle");if(!g){b.style.display="none";return}
 const j=J[g.dataset.n];b.innerHTML=`<b>${j.nom}</b><br>${prix(j.cout)}, score ${j.score} pour ${j.attendu} attendu<br>${j.verdict}`;b.style.display="block";
 b.style.left=Math.min(e.clientX+14,innerWidth-285)+"px";b.style.top=Math.min(e.clientY+14,innerHeight-90)+"px"});
tout();
</script>
</body>
</html>
'''

def generer_site():
    joueurs = []
    for i, r in enumerate(json.loads(FICHIER.read_text(encoding="utf-8"))["joueurs"]):
        s, a = r["statistiques"], r["argent"]
        joueurs.append({
            "i": i, "nom": r["joueur"], "poste": r["poste"], "mercato": r["mercato"], "cout": a["prix_paye"],
            "matchs": s["matchs"], "note": s["note_fotmob"], "bp": s["buts"] + s["passes_de"], "score": r["score"],
            "attendu": r["score_attendu"], "verdict": r["verdict"], "fiabilite": r["fiabilite"],
            "explication": r["explication"], "pts": r["points"], "presta": a["score_prestations"],
            "estime": a["prix_estime"], "difference": a["difference"], "reel": a["argent_reel"],
            "definitif": a["argent_reel_definitif"],
            "saisons": [{"saison": x["saison"], "etat": x["etat"], "matchs": x["matchs"], "possibles": x["matchs_possibles"],
                         "minutes": x["minutes"], "note": x["note_fotmob"], "buts": x["buts"], "passes": x["passes_de"],
                         "manques": x["matchs_manques"]} for x in r["saisons"]]})
    page = (MODELE_SITE.replace("__NB__", str(len(joueurs))).replace("__DATE__", AUJOURDHUI.strftime("%d/%m/%Y"))
            .replace("__DONNEES__", json.dumps(joueurs, ensure_ascii=False).replace("<", "\\u003c")))
    (RACINE / "site").mkdir(exist_ok=True)
    (RACINE / "site" / "index.html").write_text(page, encoding="utf-8")
    print(f"site/index.html créé ({len(joueurs)} joueurs)")


generer_site()
