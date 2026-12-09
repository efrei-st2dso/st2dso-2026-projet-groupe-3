// Enregistre la démo dans un vrai navigateur (Playwright, vidéo native) :
//   1. le service local (API réelle, interface Swagger de démo) ;
//   2. des runs GitHub Actions réels (dépôt public).
// Usage : node demo/enregistrer.mjs <jetons.json> <cni.pdf> <facture.pdf> <dossier_sortie>
import { chromium } from "playwright";
import fs from "node:fs";

const [jetonsFichier, cni, facture, sortie] = process.argv.slice(2);
const jetons = JSON.parse(fs.readFileSync(jetonsFichier, "utf-8"));
const BASE = "http://127.0.0.1:8765";
const REPO = "https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-3";
const RUN_ROUGE = `${REPO}/actions/runs/48100265457`;
const RUN_RELEASE = `${REPO}/actions/runs/48121415027`;

const navigateur = await chromium.launch({ executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH, headless: true });
const contexte = await navigateur.newContext({
  viewport: { width: 1280, height: 720 },
  recordVideo: { dir: sortie, size: { width: 1280, height: 720 } },
  locale: "fr-FR",
});
const page = await contexte.newPage();
const pause = (ms) => page.waitForTimeout(ms);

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
  const sortir = page.locator(".auth-btn-wrapper button:text-is('Logout')");
  if (await sortir.count()) await sortir.click();
  const champ = page.locator(".auth-container input[type=text], .auth-container input[type=password]").first();
  await champ.fill("");
  await champ.fill(jeton);
  await page.locator(".auth-btn-wrapper .authorize").click().catch(() => {});
  await pause(500);
  await page.locator(".modal-btn.auth.button.btn-done, .btn-done").first().click().catch(() => page.keyboard.press("Escape"));
  await pause(300);
}

function operation(methode, chemin) {
  return page.locator(".opblock", { has: page.locator(`.opblock-summary-path[data-path="${chemin}"]`) }).filter({ has: page.locator(`.opblock-summary-method:text-is("${methode}")`) });
}

async function ouvrir(op) {
  const ouvert = await op.locator(".opblock-body").count();
  if (!ouvert) await op.locator(".opblock-summary").click();
  await pause(300);
  const essai = op.locator("button.try-out__btn");
  if ((await essai.textContent()).includes("Try")) await essai.click();
  await pause(300);
}

async function executer(op) {
  await op.locator("button.execute").click();
  await op.locator(".live-responses-table .response-col_status").first().waitFor();
  await pause(600);
  await op.locator(".responses-wrapper").evaluate((el) => el.scrollIntoView({ block: "center" }));
  await pause(500);
}

// ---------- Partie 1 : le service ----------
await page.goto(`${BASE}/docs`);
await page.waitForSelector(".opblock");
await page.addStyleTag({ content: "body{zoom:1.3;padding-bottom:90px} .swagger-ui .scheme-container{padding:8px 0} .information-container{display:none} .swagger-ui .curl-command,.swagger-ui .request-url,.swagger-ui .response-controls,.swagger-ui tr[data-param-name=authorization],.swagger-ui .responses-inner h4,.swagger-ui table.responses-table:not(.live-responses-table){display:none !important} .swagger-ui .live-responses-table .response-col_links{display:none}" });
await legende("Le service Portelune tourne : voici son API (démo locale, authentification Entra ID simulée)");
await pause(5000);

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
await pause(9000);

await legende("2. Le candidat, sans compte, dépose sa pièce avec le lien reçu : un PDF est accepté");
const depot = operation("POST", "/depot/{token}");
await depot.scrollIntoViewIfNeeded();
await ouvrir(depot);
await depot.locator('input[placeholder="token"]').fill(jetonLien);
await depot.locator('input[type=file]').setInputFiles(cni);
await pause(600);
await executer(depot);
await pause(9000);

await legende("3. Un exécutable renommé en .pdf est refusé : le type est vérifié sur le contenu");
await depot.locator('input[type=file]').setInputFiles(facture);
await pause(600);
await executer(depot);
await pause(9000);

await legende("4. Un autre agent demande ce dossier : 404, comme s'il n'existait pas");
await autoriser(jetons.agent2);
const lire = operation("GET", "/dossiers/{dossier_id}");
await lire.scrollIntoViewIfNeeded();
await ouvrir(lire);
await lire.locator('input[placeholder="dossier_id"]').fill(dossier.id);
await executer(lire);
await pause(9000);

await legende("5. L'agent en charge, lui, voit le dossier et sa pièce");
await autoriser(jetons.agent1);
await executer(lire);
await pause(9000);

// ---------- Partie 2 : un contrôle de la chaîne en action ----------
async function aller(url, texte, y = 0, attente = 2600) {
  await page.goto(url, { waitUntil: "domcontentloaded" });
  await pause(1200);
  await legende(texte);
  if (y) await page.evaluate((v) => window.scrollTo({ top: v, behavior: "smooth" }), y);
  await pause(attente);
}
await aller(RUN_ROUGE, "Une PR volontairement dangereuse (dépendance vulnérable, conteneur public) : le run est rouge", 0, 8500);
await aller(RUN_ROUGE, "La revue des dépendances, les tests et Checkov arrêtent la PR : le motif est écrit dans le run", 380, 9500);
await aller(`${REPO}/pull/2/checks`, "Sur la PR : 4 contrôles sur 5 en échec, la fusion est refusée", 0, 8500);
await aller(RUN_RELEASE, "Sur main, après fusion : l'image est signée, le SBOM et la provenance sont attachés et vérifiés (run vert)", 0, 9500);

await contexte.close();
await navigateur.close();
console.log("ok");
