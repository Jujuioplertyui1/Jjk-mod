// node render.mjs out.png spec.json|spec.mjs   Draws a contact sheet of pack files.
import { createRequire } from "node:module"; import http from "node:http"; import fs from "node:fs"; import path from "node:path"; import { fileURLToPath, pathToFileURL } from "node:url";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../..");
const { chromium } = createRequire(import.meta.url)("playwright");
const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".png": "image/png" };
let server, browser, page;
export async function open(html = "viewer.html") {
  server = http.createServer((q, s) => { const f = path.join(root, decodeURIComponent(new URL(q.url, "http://x").pathname)); if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { s.writeHead(404); return s.end(); } s.writeHead(200, { "content-type": types[path.extname(f)] ?? "application/octet-stream" }); fs.createReadStream(f).pipe(s); });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  browser = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  page = await browser.newPage(); page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") { const t = m.text(); if (!/GPU stall|GL Driver|favicon|404/.test(t)) console.error("[page]", t.slice(0, 500)); } }); page.on("pageerror", (e) => console.error("[pageerror]", e.message));
  await page.goto(`http://127.0.0.1:${server.address().port}/graveshift/dev/preview/${html}`); await page.waitForFunction("window.ready === true", null, { timeout: 20000 });
  return page;
}
export async function close() { await browser?.close(); server?.close(); }
export async function sheet(out, spec) { if (!page) await open(); const url = await page.evaluate((s) => window.renderSheet(s), spec); fs.mkdirSync(path.dirname(out), { recursive: true }); fs.writeFileSync(out, Buffer.from(url.split(",")[1], "base64")); return out; }
if (process.argv[1] === fileURLToPath(import.meta.url)) { const [, , out, file] = process.argv; const spec = file.endsWith(".mjs") ? (await import(pathToFileURL(path.resolve(file)))).default : JSON.parse(fs.readFileSync(file, "utf8")); await sheet(out, spec); await close(); console.log("wrote", out); }
