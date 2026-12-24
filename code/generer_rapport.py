"""Remplit les statistiques du rapport à partir du CSV, puis crée le PDF avec Google Chrome (chemin macOS).
Usage : python3 code/generer_rapport.py [adresse du dépôt GitHub]"""
import csv
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

with open(ICI.parent / "resultats" / "bilan_par_joueur.csv", encoding="utf-8-sig") as f:
    J = list(csv.DictReader(f, delimiter=";"))
fr = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")
ecart = lambda j: int(j["score"]) - int(j["score_attendu"])
cout = lambda j: int(j["cout_total"]) / 1e6

lignes = ""
for m in ("Été 2024", "Hiver 2025", "Été 2025"):
    g = sorted((j for j in J if j["mercato"] == m), key=ecart, reverse=True)
    lignes += (f"<tr><td>{m}</td><td>{len(g)}</td><td>{fr(sum(map(cout, g)))} M€</td>"
               f"<td>{fr(sum(int(j['score']) for j in g) / len(g), 0)}</td><td>{sum(ecart(j) >= 0 for j in g)} sur {len(g)}</td>"
               f"<td>{g[0]['joueur']} ({ecart(g[0]):+d})</td><td>{g[-1]['joueur']} ({ecart(g[-1]):+d})</td></tr>")
chers = [j for j in J if cout(j) >= 15]
g = next(j for j in J if j["joueur"] == "Mason Greenwood")
stats = f"""<table><thead><tr><th>Mercato</th><th>Recrues</th><th>Dépenses</th><th>Score moyen</th><th>Niveau attendu atteint</th><th>Meilleur écart</th><th>Pire écart</th></tr></thead><tbody>{lignes}</tbody></table>
<ul><li>{sum(ecart(j) >= 0 for j in J)} recrues sur {len(J)} ont atteint ou dépassé le niveau attendu, pour {fr(sum(map(cout, J)), 2)} M€ dépensés au total.</li>
<li>Parmi les {len(chers)} recrues à 15 M€ ou plus, {sum(ecart(j) >= 0 for j in chers)} ont atteint ce niveau. La plus chère, Mason Greenwood ({fr(cout(g))} M€), compte {g['buts']} buts et {g['passes_de']} passes décisives en {g['matchs']} matchs.</li>
<li>L'été 2025 est le mercato le mieux noté en moyenne. La comparaison reste prudente, car l'hiver 2025 ne compte que quatre joueurs.</li></ul>"""
scores = {m: sum(int(j["score"]) for j in J if j["mercato"] == m) / sum(j["mercato"] == m for j in J) for m in {j["mercato"] for j in J}}
assert max(scores, key=scores.get) == "Été 2025", "la phrase sur le meilleur mercato n'est plus vraie"

html = (ICI / "modele_rapport.html").read_text(encoding="utf-8").replace("__STATS__", stats)
if len(sys.argv) > 1:
    html = re.sub("<!--LIEN-->.*?<!--/LIEN-->", f'<a href="{sys.argv[1]}">{sys.argv[1]}</a>', html)
style, corps = html.split("</style>")
for signe in (":", "?", "%", "M€", "»"):               # espaces insécables
    corps = corps.replace(f" {signe}", f"&nbsp;{signe}")
html = style + "</style>" + corps.replace("« ", "«&nbsp;")
tmp = ICI / "_rapport_rempli.html"
tmp.write_text(html, encoding="utf-8")
with tempfile.TemporaryDirectory() as profil:
    subprocess.run([CHROME, "--headless", "--disable-gpu", f"--user-data-dir={profil}", "--no-pdf-header-footer",
                    f"--print-to-pdf={ICI.parent / 'rapport_scraping_om.pdf'}", tmp.as_uri()], check=True, capture_output=True, timeout=60)
tmp.unlink()
print("rapport_scraping_om.pdf créé")
