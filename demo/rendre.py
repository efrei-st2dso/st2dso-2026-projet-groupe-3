"""Génère le support de présentation (PDF) et la vidéo de secours de la démo à partir des captures réelles.

Entrées : demo/captures/scenario.json (échanges réels avec le service), demo/captures/captures.json (journaux,
runs GitHub Actions). Sorties : docs/projet/presentation.pdf et, dans le dossier de travail, diaporama.mp4 (version diaporama, non livrée : la vidéo livrée est l'enregistrement réel de demo/enregistrer.mjs).
Outils : Playwright (npx playwright screenshot), Pillow, ffmpeg.

Usage : python demo/rendre.py <dossier_de_travail>
"""
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

RACINE = Path(__file__).resolve().parent.parent
TRAVAIL = Path(sys.argv[1]).resolve()
SCENES = TRAVAIL / "scenes"
SCENES.mkdir(parents=True, exist_ok=True)
SCENARIO = json.loads((RACINE / "demo/captures/scenario.json").read_text(encoding="utf-8"))
CAP = json.loads((RACINE / "demo/captures/captures.json").read_text(encoding="utf-8"))
ARCHI = (RACINE / "docs/projet/architecture.svg").resolve().as_uri()
NPX = shutil.which("npx") or "npx"

CSS = """
*{box-sizing:border-box} body{margin:0;width:1280px;height:720px;background:#0f172a;color:#e2e8f0;font-family:'Segoe UI',Arial,sans-serif;position:relative;overflow:hidden}
.bar{position:absolute;left:0;top:0;right:0;height:8px;background:linear-gradient(90deg,#38bdf8,#818cf8)}
.pad{padding:44px 64px}
h1{font-size:50px;margin:0 0 14px;line-height:1.15} h2{font-size:38px;margin:0 0 20px;color:#f8fafc} h3{font-size:24px;margin:0 0 8px;color:#7dd3fc}
p,li{font-size:25px;line-height:1.45;color:#cbd5e1} ul{margin:8px 0;padding-left:30px} li{margin:7px 0}
.sub{font-size:26px;color:#94a3b8} .foot{position:absolute;left:64px;bottom:26px;font-size:16px;color:#64748b}
.badge{display:inline-block;padding:4px 14px;border-radius:999px;background:#1e293b;color:#7dd3fc;font-size:20px;margin-bottom:12px}
.term{background:#020617;border:1px solid #334155;border-radius:10px;padding:18px 22px;font-family:Consolas,'Courier New',monospace;font-size:21px;line-height:1.4}
.cmd{color:#a5f3fc;margin-bottom:8px;word-break:break-all} .ok{color:#4ade80;font-weight:700} .ko{color:#f87171;font-weight:700} pre{margin:6px 0 0;color:#e2e8f0;white-space:pre-wrap;font-size:19px}
.note{margin-top:16px;font-size:24px;color:#fde68a}
table{border-collapse:collapse;width:100%;font-size:21px} td,th{border-bottom:1px solid #334155;padding:9px 12px;text-align:left;vertical-align:top} th{color:#7dd3fc}
.r{color:#f87171;font-weight:700}.g{color:#4ade80;font-weight:700}.y{color:#fbbf24;font-weight:700}
.cols{display:flex;gap:36px}.cols>div{flex:1}
.card{background:#1e293b;border-radius:12px;padding:16px 22px;margin-bottom:14px}.card p,.card li{font-size:22px;margin:3px 0}
.big{font-size:84px;font-weight:800;color:#38bdf8;line-height:1}
"""


def page(corps, pied=""):
    return f"<!doctype html><meta charset='utf-8'><style>{CSS}</style><body><div class='bar'></div><div class='pad'>{corps}</div><div class='foot'>{html.escape(pied)}</div></body>"


def e(t):
    return html.escape(str(t))


def terminal(etape):
    corps = etape["corps"].splitlines()
    if len(corps) > 13:
        corps = corps[:12] + ["…"]
    classe = "ok" if etape["statut"] in (0, 200, 201) else "ko"
    statut = "" if etape["statut"] == 0 else f"<div class='{classe}'>HTTP {etape['statut']}</div>"
    note = f"<div class='note'>→ {e(etape['note'])}</div>" if etape["note"] else ""
    return page(
        f"<span class='badge'>{e(etape['acteur'])}</span><h2>{e(etape['titre'])}</h2>"
        f"<div class='term'><div class='cmd'>$ {e(etape['commande'])}</div>{statut}<pre>{e(chr(10).join(corps))}</pre></div>{note}",
        "Échanges réels avec le service lancé en local (demo/scenario.py)",
    )


# --- Scènes de la vidéo ---------------------------------------------------------------------------
video = []  # (nom, html, durée)

video.append(("v00", page("<h1 style='margin-top:150px'>Coffre Portelune</h1><div class='sub'>Démonstration de secours · projet ST2DSO · groupe 3</div><p style='margin-top:40px'>Vidéo sans voix : chaque écran montre un échange réel avec le service ou un run réel.</p>"), 5))
video.append(("v01", page("<h2>Ce que montre cette démo</h2><ul><li><b>1.</b> Le service en fonctionnement : parcours complet, refus, traces</li><li><b>2.</b> Un contrôle de la chaîne en action : une pull request qui introduit une dépendance vulnérable et un stockage public est <span class='r'>bloquée</span></li><li><b>3.</b> L'architecture et la chaîne, du commit à l'exploitation</li></ul>", "Rien n'est lancé en direct en soutenance : tout vient de runs préparés."), 6))
for i, etape in enumerate(SCENARIO):
    video.append((f"v1{i:02d}", terminal(etape), 6 if i not in (1, 4, 7, 9) else 7))
video.append(("v200", page("<span class='badge'>Journal du service</span><h2>Ce que le service a tracé</h2><div class='term'><pre>" + e("\n".join(l.replace("dossier=4fe7e200be74459c9f9c44bb09f3d191", "dossier=4fe7…").replace("document=400ed11b9d134f38a6f92820e640638b", "document=400e…") for l in CAP["journal_service"])) + "</pre></div><div class='note'>→ Ces événements alimentent l'enquête ; les 4xx en rafale déclenchent l'alerte Azure Monitor vers l'astreinte.</div>"), 8))
rouge = CAP["pr_rouge"]
lignes = "".join(f"<tr><td class='{'g' if j[1] == 'réussi' else 'r'}'>{'✔' if j[1] == 'réussi' else '✘'}</td><td>{e(j[0])}</td><td>{e(j[2])}</td></tr>" for j in rouge["jobs"])
video.append(("v300", page("<span class='badge'>Contrôle en action</span><h2>Une PR dangereuse est bloquée</h2><div class='term'><pre>" + e("\n".join(rouge["diff"])) + "</pre></div><div class='note'>→ Deux changements : une dépendance ancienne et un conteneur de documents public.</div>", "PR n°2 de démonstration, jamais fusionnée"), 7))
video.append(("v301", page(f"<span class='badge'>Contrôle en action</span><h2>Résultat de la CI sur cette PR</h2><table>{lignes}</table><p style='margin-top:18px'>Tests et build échouent aussi : la version ancienne est incompatible avec le reste des dépendances (effet de bord).</p>", rouge["url"]), 9))
video.append(("v302", page("<span class='badge'>Contrôle en action</span><h2>Revue des dépendances</h2><div class='term'><pre class='r'>Dependency review detected vulnerable packages.</pre></div><p style='margin-top:18px'>La dépendance vulnérable est refusée <b>avant</b> d'entrer dans le code : c'est le moment où elle coûte le moins cher (E4).</p>", rouge["url"]), 7))
video.append(("v303", page("<span class='badge'>Contrôle en action</span><h2>Checkov refuse le stockage public</h2><div class='term'><pre>" + e("\n".join(rouge["checkov"])) + "</pre></div><p style='margin-top:18px'>Les pièces d'identité ne doivent jamais être lisibles anonymement. La même règle existe en Rego, sur le plan réel (R3).</p>", rouge["url"]), 8))
verte = CAP["pr_verte"]
video.append(("v304", page("<span class='badge'>Pour comparaison</span><h2>La PR légitime passe</h2><table>" + "".join(f"<tr><td class='g'>✔</td><td>{e(j)}</td></tr>" for j in verte["jobs"]) + "</table><p style='margin-top:18px'>Tests, Gitleaks, revue des dépendances, image + Trivy + SBOM, Terraform + Checkov + règles Rego.</p>", verte["url"]), 7))
video.append(("v400", page(f"<span class='badge'>Architecture</span><div style='display:flex;justify-content:center'><img src='{ARCHI}' style='width:1100px;border-radius:10px;background:#fff'></div>"), 9))
video.append(("v401", page("<span class='badge'>La chaîne</span><h2>Du commit à l'exploitation</h2><ul><li><b>Commit / PR</b> : push protection, relecture d'un salarié, tests, Gitleaks, revue des dépendances, Trivy, Checkov, règles Rego</li><li><b>Main</b> : build, SBOM, signature sans clé, provenance, vérification dans le run</li><li><b>Déploiement</b> : approbation d'un salarié, vérification du digest, règles Rego sur le plan, apply par digest</li><li><b>Exploitation</b> : alertes 4xx/5xx, traces d'audit, scan nocturne des CVE, dérive Terraform</li></ul>"), 10))
video.append(("v402", page("<span class='badge'>Limites, dites franchement</span><h2>Ce que cette vidéo ne montre pas</h2><ul><li>La publication, la signature et le déploiement sur Azure : ils ne tournent que sur <b>main</b> et demandent les identités Azure du formateur (<i>mise-en-service.md</i>). Le même mécanisme a été prouvé au TP 4.</li><li>Le déclenchement réel d'une alerte Azure Monitor.</li></ul>"), 8))

# --- Diapositives ---------------------------------------------------------------------------------
diapos = []
diapos.append(("d01", page("<h1 style='margin-top:120px'>La chaîne DevSecOps du coffre Portelune</h1><div class='sub'>ST2DSO · groupe 3 · soutenance du 10 décembre 2026</div><p style='margin-top:36px'>Un coffre pour que les candidats déposent leurs pièces sans passer par e-mail,<br>livré et exploité sans qu'une seule personne ou un seul secret puisse tout compromettre.</p>")))
diapos.append(("d02", page("<h2>Le service et les six exigences</h2><div class='cols'><div><h3>Le service</h3><ul><li>L'agent crée une demande et obtient un lien</li><li>Le candidat dépose par ce lien, sans compte</li><li>Seul l'agent en charge lit ; suppression à J+30 après la décision</li></ul></div><div><h3>Les exigences sur la chaîne</h3><ul><li><b>E1</b> personne seul ; ESN sans accès prod</li><li><b>E2</b> aucun secret connu</li><li><b>E3</b> quel code, quelles dépendances, quel pipeline</li><li><b>E4</b> critique corrigée en 72 h</li><li><b>E5</b> config dangereuse refusée, modif manuelle vue</li><li><b>E6</b> attaque détectée, une personne prévenue</li></ul></div></div>")))
diapos.append(("d03", page("<h2>Menaces principales (14 analysées, 11 de priorité P1)</h2><table><tr><th>Menace</th><th>Exigence</th><th>Ce qui la couvre</th></tr><tr><td>Agent qui lit le dossier d'un autre</td><td>métier, E6</td><td>tests de cloisonnement, 404 identique, trace</td></tr><tr><td>Jeton d'agent volé ou forgé</td><td>E2, E6</td><td>RS256 + audience, échec fermé, alerte 4xx</td></tr><tr><td>Un développeur fait passer du code seul</td><td>E1</td><td>relecture d'un salarié, approbation prod, ESN sans Azure</td></tr><tr><td>Image substituée dans le registre</td><td>E3</td><td>digest + signature + provenance vérifiées</td></tr><tr><td>Dépendance vulnérable ou compromise</td><td>E4, E3</td><td>revue, Trivy, scan nocturne, Dependabot, SBOM</td></tr><tr><td>Config dangereuse / modif manuelle</td><td>E5</td><td>Rego sur le plan, Checkov, dérive nocturne</td></tr></table>")))
diapos.append(("d04", page(f"<h2>Architecture en production</h2><div style='display:flex;justify-content:center'><img src='{ARCHI}' style='height:560px;border-radius:10px;background:#fff'></div>")))
diapos.append(("d05", page("<h2>Du commit à l'exploitation</h2><div class='cols'><div class='card'><h3>Pull request</h3><ul><li>push protection, Gitleaks</li><li>tests, revue des dépendances</li><li>Trivy, SBOM</li><li>Checkov, règles Rego</li></ul></div><div class='card'><h3>Main</h3><ul><li>relecture d'un salarié</li><li>build, signature sans clé</li><li>SBOM + provenance</li></ul></div><div class='card'><h3>Déploiement</h3><ul><li>approbation d'un salarié</li><li>vérif. du digest, Rego sur le plan</li><li>apply par digest</li></ul></div><div class='card'><h3>Exploitation</h3><ul><li>alertes 4xx / 5xx</li><li>traces d'audit</li><li>scan CVE et dérive la nuit</li></ul></div></div>")))
diapos.append(("d06", page("<h2>Bloquer, alerter, tourner la nuit</h2><table><tr><th>Mode</th><th>Quand</th><th>Exemples</th></tr><tr><td class='r'>Bloque</td><td>le problème est vérifiable et corrigeable</td><td>secret, test rouge, dépendance HIGH, CRITICAL avec correctif, Checkov, Rego, signature absente</td></tr><tr><td class='y'>Alerte</td><td>pas de correctif possible, ou fait déjà accompli</td><td>CVE sans correctif (rapport), dérive, rafale de 4xx</td></tr><tr><td class='g'>Périodique</td><td>la menace naît sans commit</td><td>scan nocturne des CVE, plan refresh-only</td></tr></table><p style='margin-top:20px'>Un contrôle qui bloque sans raison finit désactivé : chaque blocage est justifié dans <i>chaine.md</i>.</p>")))
diapos.append(("d07", page("<h2>Décisions 1 et 2</h2><div class='cols'><div class='card'><h3>1 · Ce qui bloque la prod (E1, E4)</h3><ul><li>Choix : 1 relecture d'un salarié + approbation de l'environnement <i>production</i> ; Dependabot et fusion auto pour les correctifs non majeurs</li><li>Écarté : 2 relectures (E4 intenable), tout automatique</li><li class='y'>Risque : 72 h le week-end dépend d'une astreinte</li></ul></div><div class='card'><h3>2 · Pipeline et secrets (E2)</h3><ul><li>Choix : OIDC par environnement, identités managées, jetons Entra vérifiés par clé publique, aucun secret créé</li><li>Écarté : secret client, Key Vault, clé de compte</li><li class='y'>Risque : un workflow fusionné s'exécute avec les droits de déploiement</li></ul></div></div>")))
diapos.append(("d08", page("<h2>Décisions 3, 4 et 5</h2><div class='cols'><div class='card'><h3>3 · Preuve (E3)</h3><ul><li>Signature sans clé + SBOM + provenance, déploiement du digest vérifié</li><li class='y'>Risque : Container Apps ne vérifie rien</li></ul></div><div class='card'><h3>4 · Config (E5)</h3><ul><li>7 règles Rego sur le plan + Checkov + dérive</li><li class='y'>Risque : dérive vue le lendemain</li></ul></div><div class='card'><h3>5 · Détection (E6)</h3><ul><li>Alertes Monitor 4xx / 5xx + traces d'audit</li><li class='y'>Risque : seuils non calibrés, token volé discret</li></ul></div></div>")))
diapos.append(("d09", page("<h2>Ce que les contrôles ont trouvé</h2><div class='cols'><div class='card'><div class='big'>86 → 80</div><p>vulnérabilités Trivy, toutes dans Debian, 0 en Python. 3 corrigées (apt upgrade), 2 critiques sans correctif acceptées, 78 HIGH suivies</p></div><div class='card'><div class='big'>9 → 0</div><p>échecs Checkov : 7 contrôles acceptés un par un dans .checkov.yaml, une trace d'audit ajoutée pour les lectures</p></div></div><div class='card'><p>Revue des dépendances en échec au premier run (graphe désactivé) : corrigé. Gitleaks : 0 secret. 21 tests et 12 tests Rego verts.</p></div>")))
diapos.append(("d10", page("<h2>Ce que ça coûte, et ce qui reste</h2><ul><li><b>Coût :</b> une astreinte pour approuver les déploiements, des exceptions Checkov à relire, une PR de plus à relire pour chaque montée majeure</li><li><b>Pas encore prouvé dans ce dépôt :</b> publication, signature et déploiement (ils ne tournent que sur main et exigent les identités Azure du formateur) ; déclenchement réel d'une alerte</li><li><b>Prérequis :</b> protections de main et de l'environnement (script), variables Azure, application Entra ID, e-mail d'astreinte</li></ul>")))


def rendre(nom, contenu):
    fichier = SCENES / f"{nom}.html"
    fichier.write_text(contenu, encoding="utf-8")
    png = SCENES / f"{nom}.png"
    subprocess.run([NPX, "playwright", "screenshot", "--viewport-size=1280,720", "--wait-for-timeout=300", fichier.as_uri(), str(png)], check=True, capture_output=True, shell=sys.platform == "win32")
    return png


# Support de présentation : un PDF d'images, une diapositive par page.
pngs = [rendre(nom, contenu) for nom, contenu in diapos]
images = [Image.open(p).convert("RGB") for p in pngs]
pdf = RACINE / "docs/projet/presentation.pdf"
images[0].save(pdf, save_all=True, append_images=images[1:], resolution=96)
print("PDF :", pdf, f"({len(images)} diapositives)")

# Vidéo : une image par scène, assemblées avec ffmpeg.
liste = []
for nom, contenu, duree in video:
    png = rendre(nom, contenu)
    liste.append((png, duree))
concat = SCENES / "liste.txt"
concat.write_text("".join(f"file '{p.as_posix()}'\nduration {d}\n" for p, d in liste) + f"file '{liste[-1][0].as_posix()}'\n", encoding="utf-8")
mp4 = TRAVAIL / "diaporama.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat), "-vf", "fps=10,format=yuv420p", "-c:v", "libx264", "-crf", "30", "-preset", "slow", "-movflags", "+faststart", str(mp4)], check=True)
print("Vidéo :", mp4, f"({sum(d for _, d in liste)} s)")
