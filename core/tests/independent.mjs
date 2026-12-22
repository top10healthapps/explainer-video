// The bundled studio must work with the network restricted to its loopback server.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { REPO_ROOT, startStaticServer } from "../render/server.mjs";
import { launchHeadlessBrowser } from "../render/browser.mjs";

const blocked = [];
const errors = [];
const read = file => fs.readFileSync(path.join(REPO_ROOT, file), "utf8");
const repo = "top10healthapps/explainer-video";
for (const file of ["package.json", "plugin.json", ".claude-plugin/plugin.json"]) {
  const data = JSON.parse(read(file));
  assert.equal(data.homepage, "https://github.com/" + repo);
  assert.equal((data.repository.url || data.repository).replace(/\.git$/, ""), data.homepage);
}
assert.ok(read("skills/explainer-video/SKILL.md").includes("https://github.com/" + repo + ".git"));
assert.ok(read("skills/explainer-video/references/thumbnails.md").includes(".cache/" + repo));
const server = await startStaticServer();
let browser;
try {
  browser = await launchHeadlessBrowser();
  const context = await browser.newContext({ serviceWorkers: "block" });
  await context.route("**/*", route => {
    const url = new URL(route.request().url());
    if (url.origin === server.baseUrl || ["data:", "blob:"].includes(url.protocol)) return route.continue();
    blocked.push(url.origin);
    return route.abort();
  });
  const page = await context.newPage();
  page.on("pageerror", error => errors.push(error.message));
  page.on("response", response => {
    if (response.status() >= 400) errors.push(response.status() + " " + response.url());
  });
  await page.goto(server.baseUrl + "/docs/index.html", {waitUntil:"networkidle",timeout:60000});
  const ids = await page.evaluate(() => window.EXPLAINER_GALLERY_DATA.styles.map(style => style.id));
  assert.equal(ids.length, 133);
  for (const id of ids) assert.ok(fs.existsSync(path.join(REPO_ROOT,"docs/demos",id,"index.html")), id);
  for (const id of ["spotlight-map-flyover", "spotlight-map-flyover-wendover-productions-30min", "macbook-3d-showcase"]) {
    await page.goto(server.baseUrl + "/docs/demos/" + id + "/index.html?capture=1", {waitUntil:"networkidle",timeout:60000});
    await page.waitForFunction(() => window.READY && document.querySelector("canvas"), null, {timeout:60000});
  }
  assert.deepEqual(blocked, []);
  assert.deepEqual(errors, []);
  console.log("Local studio, 133 demo paths and three playable previews verified without external requests.");
} finally {
  await browser?.close();
  await server.close();
}
