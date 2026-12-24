"""Crée docs/index.html, une page autonome, à partir des deux CSV."""
import csv
import json
from datetime import date
from pathlib import Path

DOSSIER = Path(__file__).parent
CRITERES = ["note", "temps_de_jeu", "impact", "disponibilite", "plus_value", "progression"]


def lire(nom):
    with open(DOSSIER / nom, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def decimal(x):
    return float(x.replace(",", ".")) if x else None


def main():
    saisons = {}
    for s in lire("recrues_om_saisons.csv"):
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
        "saisons": saisons[r["joueur"]]} for i, r in enumerate(lire("recrues_om_bilan.csv"))]
    recolte = date.fromtimestamp((DOSSIER / "recrues_om_bilan.csv").stat().st_mtime)
    page = (DOSSIER / "modele_site.html").read_text(encoding="utf-8")
    page = (page.replace("__NB__", str(len(joueurs))).replace("__DATE__", recolte.strftime("%d/%m/%Y"))
            .replace("__DONNEES__", json.dumps(joueurs, ensure_ascii=False).replace("<", "\\u003c")))
    (DOSSIER / "docs").mkdir(exist_ok=True)
    (DOSSIER / "docs" / "index.html").write_text(page, encoding="utf-8")
    print(f"docs/index.html créé ({len(joueurs)} joueurs)")


if __name__ == "__main__":
    main()
