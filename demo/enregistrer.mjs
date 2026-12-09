// Enregistre la démo dans un vrai navigateur (Playwright, vidéo native) :
//   1. le service local (API réelle, interface Swagger de démo) ;
//   2. des runs GitHub Actions réels (dépôt public).
// Les sections démarrent à des instants fixes (voir DEBUTS) pour que le commentaire reste valable.
// Usage : node demo/enregistrer.mjs <jetons.json> <cni.pdf> <facture.pdf> <dossier_sortie>
import { chromium } from "playwright";
import fs from "node:fs";

const [jetonsFichier, cni, facture, sortie] = process.argv.slice(2);
const jetons = JSON.parse(fs.readFileSync(jetonsFichier, "utf-8"));
const BASE = "http://127.0.0.1:8765";
const REPO = "https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3";
const RUN_ROUGE = `${REPO}/actions/runs/48100265457`;
const RUN_RELEASE = `${REPO}/actions/runs/48369810565`; // publication signée puis déploiement sur Azure
const AZURE = "https://projet-g3-coffre.wonderfulcliff-67725120.francecentral.azurecontainerapps.io";

// Débuts de section, en secondes depuis le début de la vidéo.
const DEBUTS = { etape1: 7, etape2: 22, etape3: 36, etape4: 50, etape5: 64, pr: 82, motif: 97, checks: 112, release: 126, sante: 142, refus: 154, fin: 166 };

const navigateur = await chromium.launch({ executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH, headless: true });
const contexte = await navigateur.newContext({
  viewport: { width: 1280, height: 720 },
  recordVideo: { dir: sortie, size: { width: 1280, height: 720 } },
  locale: "fr-FR",
});

// Chaque page démarre sur un fond sombre et n'apparaît qu'une fois chargée (fondu), pour ne pas filmer un écran blanc ou à moitié chargé.
await contexte.addInitScript(() => {
  const poser = () => {
    if (document.getElementById("__noir") || !document.head) return false;
    const st = document.createElement("style");
    st.id = "__noir";
    st.textContent = "html{background:#0f172a !important} body{opacity:0 !important}";
    document.head.appendChild(st);
    return true;
  };
  if (!poser()) {
    const obs = new MutationObserver(() => { if (poser()) obs.disconnect(); });
    obs.observe(document, { childList: true, subtree: true });
  }
});

const page = await contexte.newPage();
const t0 = Date.now();
const pause = (ms) => page.waitForTimeout(ms);
const jusqua = async (secondes) => {
  const reste = secondes * 1000 - (Date.now() - t0);
  if (reste > 0) await pause(reste);
};

async function reveler() {
  await page.evaluate(async () => {
    const st = document.getElementById("__noir");
    if (!st) return;
    document.body.style.transition = "opacity .7s";
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    st.remove();
  });
  await pause(800);
}

async function legende(texte) {
  await page.evaluate((t) => {
    let d = document.getElementById("__legende");
    if (!d) {
      d = document.createElement("div");
      d.id = "__legende";
      d.style.cssText = "position:fixed;left:0;right:0;bottom:0;z-index:99999;padding:14px 28px;font:600 24px 'Segoe UI',Arial,sans-serif;color:#fff;background:rgba(15,23,42,.93);border-top:3px solid #38bdf8";
      document.body.appendChild(d);
    }
    d.textContent = t;
  }, texte);
  await pause(2500);
}

async function autoriser(jeton) {
  await page.locator("button.authorize").first().click();
  await pause(700);
  const sortir = page.locator(".auth-btn-wrapper button:text-is('Logout')");
  if (await sortir.count()) await sortir.click();
  const champ = page.locator(".auth-container input[type=text], .auth-container input[type=password]").first();
  await champ.fill("");
  await champ.fill(jeton);
  await pause(700);
  await page.locator(".auth-btn-wrapper .authorize").click().catch(() => {});
  await pause(700);
  await page.locator(".modal-btn.auth.button.btn-done, .btn-done").first().click().catch(() => page.keyboard.press("Escape"));
  await pause(500);
}

function operation(methode, chemin) {
  return page.locator(".opblock", { has: page.locator(`.opblock-summary-path[data-path="${chemin}"]`) }).filter({ has: page.locator(`.opblock-summary-method:text-is("${methode}")`) });
}

async function ouvrir(op) {
  const ouvert = await op.locator(".opblock-body").count();
  if (!ouvert) await op.locator(".opblock-summary").click();
  await pause(400);
  const essai = op.locator("button.try-out__btn");
  if ((await essai.textContent()).includes("Try")) await essai.click();
  await pause(400);
}

async function executer(op) {
  await op.locator("button.execute").click();
  await op.locator(".live-responses-table .response-col_status").first().waitFor();
  await pause(600);
  await op.locator(".responses-wrapper").evaluate((el) => el.scrollIntoView({ block: "center", behavior: "smooth" }));
  await pause(1200);
}

// ---------- Partie 1 : le service ----------
await page.goto(`${BASE}/docs`);
await page.waitForSelector(".opblock");
await page.addStyleTag({ content: "body{zoom:1.3;padding-bottom:90px} .swagger-ui .scheme-container{padding:8px 0} .information-container{display:none} .swagger-ui .curl-command,.swagger-ui .request-url,.swagger-ui .response-controls,.swagger-ui tr[data-param-name=authorization],.swagger-ui .responses-inner h4,.swagger-ui table.responses-table:not(.live-responses-table){display:none !important} .swagger-ui .live-responses-table .response-col_links{display:none}" });
await reveler();
await legende("Le service Portelune tourne : voici son API (démo locale, authentification Entra ID simulée)");

await jusqua(DEBUTS.etape1);
await legende("1. L'agent s'authentifie avec son jeton Entra ID, puis crée une demande de dossier");
await autoriser(jetons.agent1);
const creer = operation("POST", "/dossiers");
await ouvrir(creer);
await creer.locator("textarea.body-param__text").fill('{"candidat": "Camille Test"}');
await pause(500);
await executer(creer);
const reponse = await creer.locator(".live-responses-table .microlight").first().textContent();
const dossier = JSON.parse(reponse.replace(/^[^{]*/, ""));
const jetonLien = dossier.lien_depot.split("/").pop();

await jusqua(DEBUTS.etape2);
await legende("2. Le candidat, sans compte, dépose sa pièce avec le lien reçu : un PDF est accepté");
const depot = operation("POST", "/depot/{token}");
await depot.scrollIntoViewIfNeeded();
await ouvrir(depot);
await depot.locator('input[placeholder="token"]').fill(jetonLien);
await depot.locator('input[type=file]').setInputFiles(cni);
await pause(600);
await executer(depot);

await jusqua(DEBUTS.etape3);
await legende("3. Un exécutable renommé en .pdf est refusé : le type est vérifié sur le contenu");
await depot.locator('input[type=file]').setInputFiles(facture);
await pause(600);
await executer(depot);

await jusqua(DEBUTS.etape4);
await legende("4. Un autre agent demande ce dossier : 404, comme s'il n'existait pas");
await autoriser(jetons.agent2);
const lire = operation("GET", "/dossiers/{dossier_id}");
await lire.scrollIntoViewIfNeeded();
await ouvrir(lire);
await lire.locator('input[placeholder="dossier_id"]').fill(dossier.id);
await executer(lire);

await jusqua(DEBUTS.etape5);
await legende("5. L'agent en charge, lui, voit le dossier et sa pièce");
await autoriser(jetons.agent1);
await executer(lire);

// ---------- Partie 2 : un contrôle de la chaîne en action ----------
// La page change 1,5 s avant le début de la section : fondu sur fond sombre, puis légende.
async function aller(url, texte, debut) {
  await jusqua(debut - 1.5);
  await page.goto(url, { waitUntil: "load" });
  await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});
  await reveler();
  await jusqua(debut);
  await legende(texte);
}

await aller(RUN_ROUGE, "Une PR volontairement dangereuse (dépendance vulnérable, conteneur public) : le run est rouge", DEBUTS.pr);

// Même page : on la fait défiler, sans la recharger.
await jusqua(DEBUTS.motif);
await page.evaluate((v) => window.scrollTo({ top: v, behavior: "smooth" }), 380);
await legende("La revue des dépendances, les tests et Checkov arrêtent la PR : le motif est écrit dans le run");

await aller(`${REPO}/pull/2/checks`, "Sur la PR : 4 contrôles sur 5 en échec, la fusion est refusée", DEBUTS.checks);
await aller(RUN_RELEASE, "Sur main : image signée, SBOM et provenance vérifiés, puis déploiement approuvé par un salarié : run vert", DEBUTS.release);

// ---------- Partie 3 : le service réellement déployé sur Azure ----------
// Réponses réelles du service déployé : on interroge l'adresse Azure pendant l'enregistrement et on affiche la réponse en grand.
async function reponseReelle(url, texte, debut, couleur) {
  await jusqua(debut - 1.5);
  const r = await page.request.get(url);
  const corps = (await r.text()).replace(/[<>&]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;" }[c]));
  await page.setContent(`<!doctype html><meta charset="utf-8"><body style="margin:0;background:#0f172a;color:#e2e8f0;font-family:Consolas,'Courier New',monospace">
    <div style="padding:70px 80px">
      <div style="color:#38bdf8;font-size:28px;word-break:break-all">GET ${url}</div>
      <div style="font-size:64px;font-weight:700;margin:34px 0;color:${couleur}">HTTP ${r.status()}</div>
      <pre style="font-size:46px;margin:0;color:#f8fafc">${corps}</pre>
      <div style="color:#94a3b8;font-size:24px;margin-top:50px;font-family:'Segoe UI',Arial,sans-serif">Réponse réelle du service déployé par le pipeline</div>
    </div></body>`);
  await jusqua(debut);
  await legende(texte);
}
await reponseReelle(`${AZURE}/health`, "Le service tourne sur Azure (projet-g3-coffre) : GET /health répond 200", DEBUTS.sante, "#4ade80");
await reponseReelle(`${AZURE}/dossiers`, "Sans jeton d'agent, l'API refuse : 401, « jeton manquant »", DEBUTS.refus, "#fbbf24");

await jusqua(DEBUTS.fin);
await contexte.close();
await navigateur.close();
console.log("ok");
