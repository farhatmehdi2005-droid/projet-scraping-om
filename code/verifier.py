"""Contrôle : compare nos totaux (additionnés match par match) aux totaux affichés par FotMob sur la page de chaque joueur."""
import contextlib
import io
import sys

import recrues_om as om


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        recrues, _ = om.main()
    ecarts = 0
    for r in recrues:
        entrees = om.page_fotmob(f"/fr/players/{r['id_fotmob']}")["data"]["careerHistory"]["careerItems"]["senior"]["seasonEntries"]
        for s in r["saisons"]:
            nom = f"{s['saison']}/{s['saison'] + 1}"
            site = [e for e in entrees if e["seasonName"] == nom and e["teamId"] == om.FM_ID]
            attendu = tuple(sum(int(e[k] or 0) for e in site) for k in ("appearances", "goals", "assists"))
            calcule = (s["matchs"], s["buts"], s["passes_de"])
            if attendu != calcule:
                ecarts += 1
            print(f"{'OK   ' if attendu == calcule else 'ÉCART'} {r['joueur']:<26}{nom}  calculé {calcule}  FotMob {attendu}")
    print(f"\n{ecarts} écart(s) (matchs, buts, passes décisives)")


if __name__ == "__main__":
    sys.exit(main())
