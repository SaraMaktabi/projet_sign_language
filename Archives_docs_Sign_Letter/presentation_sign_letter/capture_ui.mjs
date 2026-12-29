// Capture l’application locale dans une instance de Chrome avec débogage activé.
import { mkdir, readdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { setTimeout as sleep } from "node:timers/promises";

const root = path.dirname(fileURLToPath(import.meta.url));
const assets = path.join(root, "assets");
const project = path.resolve(process.argv[2] || path.join(root, "../.."));
const site = new URL(process.env.SIGN_LETTER_URL || "http://127.0.0.1:5173/");
if (!["127.0.0.1", "localhost"].includes(site.hostname)) {
  throw new Error("Les captures utilisent l’application locale.");
}
const origin = "http://127.0.0.1:9223";
const response = await fetch(origin + "/json/new?about:blank", { method: "PUT" });
if (!response.ok) throw new Error("Chrome CDP indisponible");
const target = await response.json();
const socket = new WebSocket(target.webSocketDebuggerUrl);
const pending = new Map();
let commandId = 0;
await new Promise((resolve, reject) => {
  socket.addEventListener("open", resolve, { once: true });
  socket.addEventListener("error", reject, { once: true });
});
socket.addEventListener("message", ({ data }) => {
  const { id, error, result } = JSON.parse(data);
  if (!pending.has(id)) return;
  const { resolve, reject } = pending.get(id);
  pending.delete(id);
  if (error) reject(new Error(error.message)); else resolve(result);
});
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const id = ++commandId;
  pending.set(id, { resolve, reject });
  socket.send(JSON.stringify({ id, method, params }));
});

async function run(expression) {
  const reply = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (reply.exceptionDetails) throw new Error(reply.exceptionDetails.exception?.description || "Erreur DOM");
  return reply.result.value;
}

async function waitFor(expression, label, attempts = 75) {
  for (let i = 0; i < attempts; i += 1) {
    try { if (await run(expression)) return; } catch { /* Le document peut être en cours de navigation. */ }
    await sleep(220);
  }
  throw new Error(label);
}

async function navigate(hash, ready) {
  const page = new URL(site);
  page.hash = hash;
  await send("Page.navigate", { url: page.toString() });
  await waitFor(ready, `Page ${hash} indisponible`);
  await run("document.fonts.ready.then(() => true)");
  await sleep(400);
}

async function click(label) {
  await run(`(() => {
    const button = [...document.querySelectorAll('button')]
      .find(b => b.textContent.trim() === ${JSON.stringify(label)} && !b.disabled);
    if (!button) throw new Error('Bouton introuvable');
    button.click();
  })()`);
}

async function upload(photo) {
  const { root: document } = await send("DOM.getDocument");
  const { nodeId } = await send("DOM.querySelector", {
    nodeId: document.nodeId, selector: 'input[type="file"]',
  });
  if (!nodeId) throw new Error("Import de photo introuvable");
  await send("DOM.setFileInputFiles", { nodeId, files: [photo] });
  await waitFor("Boolean(document.querySelector('.photo-stage img'))", "Aperçu d’image indisponible");
}

async function screenshot(name, selector) {
  let clip;
  if (selector) {
    clip = await run(`(() => {
      const box = document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect();
      return { x: Math.max(0, box.left + scrollX), y: Math.max(0, box.top + scrollY),
        width: Math.min(innerWidth, box.width), height: box.height, scale: 1 };
    })()`);
  }
  const shot = await send("Page.captureScreenshot", {
    format: "png", captureBeyondViewport: Boolean(clip), ...(clip ? { clip } : {}),
  });
  await writeFile(path.join(assets, name + ".png"), Buffer.from(shot.data, "base64"));
  process.stdout.write(name + "\n");
}

try {
  await mkdir(assets, { recursive: true });
  await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", {
    width: 1440, height: 900, deviceScaleFactor: 1.5, mobile: false,
  });
  await navigate("", "Boolean(document.querySelector('.site-header') && document.querySelector('main h1'))");
  await screenshot("ui-home");

  const directory = path.join(project, "data", "real", "sara", "A");
  const sample = path.join(directory, (await readdir(directory)).sort()
    .find(name => /\.(?:jpg|jpeg|png)$/i.test(name)));
  await navigate("alphabet/A", "Boolean(document.querySelector('#practice-studio'))");
  await waitFor("document.querySelector('.guide-card-title, #guide-card-title')?.textContent === 'How to sign A'",
    "Fiche de la lettre A indisponible");
  await run("document.querySelector('.guide-card a.landing-cta').click()");
  await waitFor("document.querySelector('.letter-tile')?.textContent.trim() === 'A'",
    "Lettre cible de l’exercice inconnue");
  await run("window.scrollTo(0, document.querySelector('#practice-studio').offsetTop - 110)");
  await upload(sample);
  await click("Check my sign");
  await waitFor("Boolean(document.querySelector('.result-body .notice.success'))", "Résultat de l’exercice indisponible");
  await screenshot("ui-practice", "#practice-studio");

  await navigate("spell", "Boolean(document.querySelector('.spell-page'))");
  await upload(sample);
  await click("Check letter");
  await waitFor("Boolean([...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Add A'))",
    "L’épellation de A a échoué");
  await click("Add A");
  await upload(sample);
  await screenshot("ui-spell", ".spell-workspace");

  await run("document.querySelector('.assistant-launcher').click()");
  await waitFor("Boolean(document.querySelector('.assistant-dialog'))", "Assistant indisponible");
  await run(`(() => {
    const suggestion = document.querySelector('.assistant-suggestions button');
    if (suggestion) suggestion.click();
  })()`);
  await waitFor("Boolean(document.querySelector('.assistant-response'))", "Réponse de l’assistant indisponible", 120);
  await screenshot("ui-assistant", ".assistant-dialog");
} finally {
  socket.close();
  await fetch(origin + "/json/close/" + target.id);
}
