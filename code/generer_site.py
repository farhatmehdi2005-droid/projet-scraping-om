"""Crée site/index.html, une page autonome, à partir des deux CSV."""
import csv
import json
from datetime import date
from pathlib import Path

CODE = Path(__file__).parent
RESULTATS = CODE.parent / "resultats"
SITE = CODE.parent / "site"
CRITERES = ["note", "temps_de_jeu", "impact", "disponibilite", "plus_value", "progression"]


def lire(nom):
    with open(RESULTATS / nom, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def decimal(x):
    return float(x.replace(",", ".")) if x else None


def main():
    saisons = {}
    for s in lire("detail_par_saison.csv"):
        saisons.setdefault(s["joueur"], []).append({
            "saison": s["saison"], "etat": s["etat"], "matchs": int(s["matchs"]), "possibles": int(s["matchs_possibles"]),
            "minutes": int(s["minutes"]), "note": decimal(s["note_fotmob"]), "buts": int(s["buts"]),
            "passes": int(s["passes_de"]), "manques": int(s["matchs_manques"])})
    joueurs = [{
        "i": i, "nom": r["joueur"], "poste": r["poste"], "mercato": r["mercato"], "cout": int(r["cout_total"]),
        "matchs": int(r["matchs"]), "note": decimal(r["note_fotmob"]), "bp": int(r["buts"]) + int(r["passes_de"]),
        "score": int(r["score"]), "attendu": int(r["score_attendu"]), "verdict": r["verdict"],
        "fiabilite": r["fiabilite"], "explication": r["explication"],
        "pts": {c: int(r[f"pts_{c}"]) if r[f"pts_{c}"] else None for c in CRITERES},
        "saisons": saisons[r["joueur"]]} for i, r in enumerate(lire("bilan_par_joueur.csv"))]
    argent = [{"nom": b["joueur"], "mercato": b["mercato"], "situation": b["situation"], "depense": int(b["depense"]),
               "encaisse": int(b["encaisse"]), "solde": int(b["gagne_ou_perdu"]) if b["gagne_ou_perdu"] else None,
               "valeur": int(b["valeur_actuelle"]) if b["valeur_actuelle"] else None,
               "estimation": int(b["estimation_si_vendu_aujourdhui"]) if b["estimation_si_vendu_aujourdhui"] else None}
              for b in lire("bilan_financier.csv")]
    recolte = date.fromtimestamp((RESULTATS / "bilan_par_joueur.csv").stat().st_mtime)
    page = (CODE / "modele_site.html").read_text(encoding="utf-8")
    page = (page.replace("__NB__", str(len(joueurs))).replace("__DATE__", recolte.strftime("%d/%m/%Y"))
            .replace("__ARGENT__", json.dumps(argent, ensure_ascii=False).replace("<", "\\u003c"))
            .replace("__DONNEES__", json.dumps(joueurs, ensure_ascii=False).replace("<", "\\u003c")))
    SITE.mkdir(exist_ok=True)
    (SITE / "index.html").write_text(page, encoding="utf-8")
    print(f"site/index.html créé ({len(joueurs)} joueurs)")


if __name__ == "__main__":
    main()
