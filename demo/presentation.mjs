// Génère le support de présentation modifiable (.pptx), vidéo de la démo intégrée.
// Usage : node demo/presentation.mjs <demo.mp4> <architecture.png> <sortie.pptx>
import pptxgen from "pptxgenjs";

const [video, archi, sortie] = process.argv.slice(2);
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.title = "La chaîne DevSecOps du coffre Portelune";
pres.author = "Groupe 3";

const NUIT = "0F172A", CIEL = "38BDF8", TEXTE = "1E293B", CLAIR = "F1F5F9", BLANC = "FFFFFF";
const ROUGE = "DC2626", VERT = "16A34A", AMBRE = "B45309";
const TITRE = "Cambria", CORPS = "Calibri";

function base(titre, note) {
  const s = pres.addSlide();
  s.background = { color: BLANC };
  s.addText(titre, { x: 0.6, y: 0.4, w: 12.1, h: 0.9, fontFace: TITRE, fontSize: 36, bold: true, color: NUIT, margin: 0, isTextBox: true });
  if (note) s.addNotes(note);
  return s;
}

function carte(s, x, y, w, h, titre, lignes, couleur = CIEL) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, fill: { color: CLAIR }, line: { color: CLAIR }, rectRadius: 0.12 });
  s.addText(titre, { x: x + 0.25, y: y + 0.15, w: w - 0.5, h: 0.5, fontFace: CORPS, fontSize: 20, bold: true, color: couleur === CIEL ? "0369A1" : couleur, margin: 0, isTextBox: true });
  s.addText(
    lignes.map((l, i) => ({ text: l.t || l, options: { bullet: true, breakLine: i < lignes.length - 1, color: l.c || TEXTE, bold: !!l.b } })),
    { x: x + 0.25, y: y + 0.7, w: w - 0.5, h: h - 0.85, fontFace: CORPS, fontSize: 18, valign: "top", paraSpaceAfter: 8, margin: 0, isTextBox: true }
  );
}

// 1 — Titre
{
  const s = pres.addSlide();
  s.background = { color: NUIT };
  s.addText("La chaîne DevSecOps du coffre Portelune", { x: 0.8, y: 2.0, w: 11.7, h: 1.3, fontFace: TITRE, fontSize: 48, bold: true, color: BLANC, margin: 0, isTextBox: true });
  s.addText("ST2DSO · groupe 3 · soutenance du 10 décembre 2026", { x: 0.8, y: 3.4, w: 11.7, h: 0.5, fontFace: CORPS, fontSize: 22, color: CIEL, margin: 0, isTextBox: true });
  s.addText("Un coffre pour que les candidats déposent leurs pièces sans passer par e-mail, livré et exploité sans qu'une seule personne ou un seul secret puisse tout compromettre.", { x: 0.8, y: 4.3, w: 10.5, h: 1.0, fontFace: CORPS, fontSize: 20, color: "CBD5E1", margin: 0, isTextBox: true });
  s.addNotes("Présentation : John (diapos 1, 3, 4, 5). Léo : 6, 7, 8. Nicolas : 9, 10, 11. La diapo 2 (démo) est montrée pendant les 3 minutes de démo.");
}

// 2 — Démo (vidéo intégrée)
{
  const s = base("Démo : le service, puis un contrôle qui bloque", "Vidéo de 2 min 22 sans voix, à commenter en direct (voir PREPARATION_SOUTENANCE.md). John : service (0:00–1:22). Léo : contrôle en action (1:22–2:22).");
  s.addMedia({ type: "video", path: video, x: 1.9, y: 1.45, w: 9.5, h: 5.34 });
}

// 3 — Service et exigences
{
  const s = base("Le service et les exigences", "Le service est un support : la note porte sur la chaîne. E6 (détection d'attaque) est écartée par le formateur.");
  carte(s, 0.6, 1.6, 5.2, 4.8, "Le service", ["L'agent crée une demande et obtient un lien", "Le candidat dépose ses pièces par ce lien, sans compte", "Seul l'agent en charge lit et décide", "Suppression des documents 30 jours après la décision"]);
  carte(s, 6.1, 1.6, 6.6, 4.8, "Les exigences sur la chaîne", [
    { t: "E1  Personne seul en production ; l'ESN sans accès", b: false }, "E2  Aucun secret connu", "E3  Prouver quel code, quelles dépendances, quel pipeline",
    "E4  Critique corrigée en 72 h, week-end compris", "E5  Config dangereuse refusée, modification manuelle repérée",
    { t: "E6  Écartée par le formateur", c: AMBRE },
  ]);
}

// 4 — Menaces
{
  const s = base("Menaces principales : 14 analysées, 11 de priorité P1", "STRIDE sur chaque flux, priorité = probabilité × impact. Détail dans menaces.md.");
  const h = (t) => ({ text: t, options: { bold: true, color: BLANC, fill: { color: NUIT }, fontFace: CORPS, fontSize: 16 } });
  const c = (t) => ({ text: t, options: { color: TEXTE, fontFace: CORPS, fontSize: 17 } });
  const lignes = [
    ["Un agent lit le dossier d'un autre", "Métier", "Tests de cloisonnement, 404 identique, trace"],
    ["Jeton d'agent volé ou forgé", "E2", "RS256 + audience, échec fermé"],
    ["Un développeur fait passer du code seul", "E1", "Relecture d'un salarié, approbation prod, ESN sans Azure"],
    ["Image substituée dans le registre", "E3", "Digest + signature + provenance vérifiées"],
    ["Dépendance vulnérable ou compromise", "E4, E3", "Revue, Trivy, scan nocturne, Dependabot, SBOM"],
    ["Configuration dangereuse, modification manuelle", "E5", "Rego sur le plan, Checkov, dérive nocturne"],
  ];
  s.addTable([[h("Menace"), h("Exigence"), h("Ce qui la couvre")], ...lignes.map((l) => l.map(c))], { x: 0.6, y: 1.6, w: 12.1, colW: [4.6, 1.5, 6.0], border: { type: "solid", color: "CBD5E1", pt: 0.75 }, rowH: 0.62, valign: "middle" });
}

// 5 — Architecture
{
  const s = base("Architecture en production", "Container App et job de purge (même image), stockage Blob privé sans clé, identités managées, pipeline par OIDC. Aucun secret.");
  s.addImage({ path: archi, x: 2.6, y: 1.3, w: 8.1, h: 5.51 });
}

// 6 — Chaîne
{
  const s = base("Du commit à l'exploitation", "PR : contrôles. Main : build, signature, SBOM, provenance. Déploiement : approbation + digest + Rego sur le plan. Exploitation : scan et dérive la nuit.");
  const w = 2.9, y = 1.6, h = 4.9, g = 0.17;
  carte(s, 0.6, y, w, h, "Pull request", ["Push protection, Gitleaks", "Tests, revue des dépendances", "Trivy, SBOM", "Checkov, règles Rego", "Relecture d'un salarié"]);
  carte(s, 0.6 + (w + g), y, w, h, "Main", ["Build de l'image", "Signature sans clé", "SBOM + provenance", "Vérification dans le run"]);
  carte(s, 0.6 + 2 * (w + g), y, w, h, "Déploiement", ["Approbation d'un salarié", "Vérification du digest", "Rego sur le plan réel", "Apply par digest"]);
  carte(s, 0.6 + 3 * (w + g), y, w, h, "Exploitation", ["Traces d'audit", "Scan des CVE chaque nuit", "Dérive Terraform chaque nuit"]);
}

// 7 — Bloquer, alerter, tourner la nuit
{
  const s = base("Bloquer, alerter, tourner la nuit", "Un contrôle qui bloque sans raison finit désactivé : chaque blocage est justifié dans chaine.md.");
  const h = (t) => ({ text: t, options: { bold: true, color: BLANC, fill: { color: NUIT }, fontFace: CORPS, fontSize: 16 } });
  const c = (t, col = TEXTE, b = false) => ({ text: t, options: { color: col, bold: b, fontFace: CORPS, fontSize: 17 } });
  s.addTable([
    [h("Mode"), h("Quand"), h("Exemples")],
    [c("Bloque", ROUGE, true), c("Le problème est vérifiable et corrigeable"), c("Secret, test rouge, dépendance HIGH, CRITICAL avec correctif, Checkov, Rego, signature absente")],
    [c("Alerte", AMBRE, true), c("Pas de correctif possible, ou fait déjà accompli"), c("CVE sans correctif (rapport), dérive")],
    [c("Périodique", VERT, true), c("La menace naît sans commit"), c("Scan nocturne des CVE, plan refresh-only")],
  ], { x: 0.6, y: 1.6, w: 12.1, colW: [1.9, 4.2, 6.0], border: { type: "solid", color: "CBD5E1", pt: 0.75 }, rowH: [0.55, 0.95, 0.8, 0.8], valign: "middle" });
}

// 8 — Décisions 1 et 2
{
  const s = base("Décisions 1 et 2", "1 : E1 et E4 tirent en sens contraire. 2 : aucun secret créé. Risques acceptés dits à voix haute.");
  carte(s, 0.6, 1.6, 5.95, 4.9, "1 · Ce qui bloque la prod (E1, E4)", [
    "Choix : 1 relecture d'un salarié + approbation de l'environnement production",
    "Voie rapide : Dependabot et fusion auto des correctifs non majeurs",
    "Écarté : 2 relectures (E4 intenable), tout automatique",
    { t: "Risque : 72 h le week-end dépend d'une astreinte", c: AMBRE },
  ]);
  carte(s, 6.75, 1.6, 5.95, 4.9, "2 · Pipeline et secrets (E2)", [
    "Choix : OIDC par environnement, identités managées, jetons Entra vérifiés par clé publique",
    "Aucun secret créé",
    "Écarté : secret client, Key Vault, clé de compte",
    { t: "Risque : un workflow fusionné s'exécute avec les droits de déploiement", c: AMBRE },
  ]);
}

// 9 — Décisions 3, 4, 5
{
  const s = base("Décisions 3, 4 et 5", "3 : preuve de ce qui tourne. 4 : configuration. 5 : données (E6 écartée, décision libre sur la protection des données).");
  const w = 3.9, g = 0.2, y = 1.6, h = 4.9;
  carte(s, 0.6, y, w, h, "3 · Preuve (E3)", ["Signature sans clé + SBOM + provenance", "Déploiement du digest vérifié", { t: "Risque : Container Apps ne vérifie rien", c: AMBRE }]);
  carte(s, 0.6 + w + g, y, w, h, "4 · Config (E5)", ["6 règles Rego sur le plan réel", "Checkov, 7 exceptions justifiées", "Dérive nocturne", { t: "Risque : dérive vue le lendemain", c: AMBRE }]);
  carte(s, 0.6 + 2 * (w + g), y, w, h, "5 · Données (libre)", ["Lien à jeton haché, 14 jours", "Cloisonnement par agent", "Purge à J+30", { t: "Risque : lien non nominatif, dossier jamais décidé non purgé", c: AMBRE }]);
}

// 10 — Résultats
{
  const s = base("Ce que les contrôles ont trouvé", "Trivy 86 → 80 ; Checkov 9 échecs → 0 avec 7 exceptions justifiées ; revue des dépendances corrigée ; Gitleaks 0 secret ; 21 tests Python.");
  const stat = (x, nombre, texte) => {
    s.addText(nombre, { x, y: 1.6, w: 5.8, h: 1.2, fontFace: TITRE, fontSize: 64, bold: true, color: "0369A1", margin: 0, isTextBox: true });
    s.addText(texte, { x, y: 2.85, w: 5.6, h: 1.5, fontFace: CORPS, fontSize: 16, color: TEXTE, valign: "top", margin: 0, isTextBox: true });
  };
  stat(0.6, "86 → 80", "vulnérabilités Trivy, toutes dans Debian, 0 en Python. 3 corrigées (apt upgrade), 2 critiques sans correctif acceptées, 78 HIGH suivies.");
  stat(6.9, "9 → 0", "échecs Checkov : 7 contrôles acceptés un par un dans .checkov.yaml ; une trace d'audit ajoutée pour les lectures.");
  s.addText("Revue des dépendances en échec au premier run (graphe désactivé) : corrigé. Gitleaks : 0 secret. 21 tests applicatifs et 11 tests Rego verts. Une PR dangereuse volontaire a été bloquée. Publication signée et déploiement sur Azure réussis.", { x: 0.6, y: 4.9, w: 12.1, h: 1.4, fontFace: CORPS, fontSize: 18, color: TEXTE, valign: "top", margin: 0, isTextBox: true });
}

// 11 — Coûts et limites
{
  const s = base("Ce que ça coûte, et ce qui reste", "Honnêteté : pas d'application Entra ID pour les agents, et le plan de dérive de nuit échoue (identité de lecture insuffisante).");
  carte(s, 0.6, 1.6, 3.9, 4.9, "Coût", ["Une astreinte pour approuver les déploiements", "Des exceptions Checkov à relire", "Une PR à relire pour chaque montée majeure"]);
  carte(s, 4.7, 1.6, 3.9, 4.9, "Prouvé", [{ t: "Publication signée, SBOM et provenance vérifiés (run vert)", c: VERT }, { t: "Déploiement sur Azure par digest, approuvé par un salarié : le service répond (/health 200)", c: VERT }, "PR dangereuse bloquée par les contrôles"], VERT);
  carte(s, 8.8, 1.6, 3.9, 4.9, "Limites", [{ t: "Pas d'application Entra ID : aucun agent ne peut encore obtenir de jeton", c: AMBRE }, { t: "Dérive de nuit en échec : l'identité de lecture ne suffit pas", c: AMBRE }, "E6 écartée : traces d'audit seulement"], AMBRE);
}

await pres.writeFile({ fileName: sortie });
console.log("ok", sortie);
