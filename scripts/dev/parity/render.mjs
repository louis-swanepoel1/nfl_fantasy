// Board parity render (research; reports/board_parity.md section 1). After tests/smoke.mjs: serve index.html with a
// data dir (board.json, teams.json, boards/{id}.json, usage.json), open the owner's page, every other team's
// (?team=<id>), ?pick and Switch team at phone width 390x664, show every view and dump what is drawn: header, flags,
// section ids and classes, headings, fold summaries, legends, empty-state lines, the menu. Then diff the owner's page
// against each other team's: sections, headings, legends or lines on one side only (digits masked, so only wording
// counts). The page clock is pinned so every run reads the same ages.
//   node scripts/dev/parity/render.mjs <index.html> <data dir> <out.json> [hours after the owner's build, default 1]
// Also probes the age warnings: the header and flags at +1 h, +9 h and +20 h after the owner's build.
import { createRequire } from "module";
import http from "http";
import fs from "fs";
import path from "path";

const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require("playwright")); }
catch (e) { ({ chromium } = require("/opt/node-tools/node_modules/playwright")); }
const [indexHtml, dataDir, outFile, hoursArg = "1"] = process.argv.slice(2);
if (!indexHtml || !dataDir || !outFile) { console.error("usage: render.mjs <index.html> <data dir> <out.json> [hours]"); process.exit(2); }

const types = { ".html": "text/html", ".json": "application/json" };
const srv = http.createServer((req, res) => {
  const rel = decodeURIComponent(req.url.split("?")[0]);
  // index.html from the worktree; data/* from the data dir only (no path leaves it)
  const file = rel === "/" || rel === "/index.html" ? indexHtml
    : rel.startsWith("/data/") && !rel.includes("..") ? path.join(dataDir, rel.slice(6)) : null;
  if (!file) { res.writeHead(404); res.end(); return; }
  fs.readFile(file, (err, data) => {
    if (err) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { "Content-Type": types[path.extname(file)] || "text/plain" });
    res.end(data);
  });
});
await new Promise(r => srv.listen(0, r));
const base = `http://127.0.0.1:${srv.address().port}/`;
const owner = JSON.parse(fs.readFileSync(path.join(dataDir, "board.json"), "utf8"));
const idx = JSON.parse(fs.readFileSync(path.join(dataDir, "teams.json"), "utf8"));
const ownerId = String(idx.owner_roster_id);
const others = (idx.teams || []).map(t => String(t.roster_id)).filter(id => id !== ownerId);
const built = new Date(owner.generated_at).getTime();
const VIEWS = ["week", "waivers", "startsit", "trades", "wrap", "league", "keepers", "coming", "usage", "draft", "about", "teams"];

const browser = await chromium.launch();
async function open(query, hours) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 664 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await ctx.route(/sleepercdn\.com/, r => r.abort());
  const fixed = built + hours * 3600000;
  await ctx.addInitScript(f => {
    const R = Date;
    class D extends R { constructor(...a) { if (a.length) super(...a); else super(f); } static now() { return f; } }
    globalThis.Date = D;
  }, fixed);
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", e => errors.push(String(e.message)));
  await page.goto(base + query, { waitUntil: "networkidle" });
  return { ctx, page, errors };
}
const head = page => page.evaluate(() => {
  const t = id => { const e = document.getElementById(id); return e ? e.textContent.trim() : null; };
  return { eyebrow: t("eyebrow"), title: t("title"), subtitle: t("subtitle"),
    subtitleStale: !!document.getElementById("subtitle") && document.getElementById("subtitle").classList.contains("stale"),
    stale: t("stale"), noboard: t("noboard"),
    topFlags: [...document.querySelectorAll("main > .flag, #alerts .flag, header .flag")].map(e => e.textContent.trim().slice(0, 200)) };
});
async function dump(query, hours) {
  const { ctx, page, errors } = await open(query, hours);
  const out = { query, head: await head(page), views: {}, errors };
  out.mode = await page.evaluate(() => (document.body.classList.contains("picking") ? "picking" : "board"));
  out.menu = await page.evaluate(() => [...document.querySelectorAll(".sheet .mi")].map(b => ({ go: b.dataset.go || b.id, hidden: b.hidden, text: b.textContent.trim().replace(/\s+/g, " ").slice(0, 80) })));
  out.bar = await page.evaluate(() => [...document.querySelectorAll("nav [data-view]")].map(b => ({ view: b.dataset.view, hidden: b.hidden })));
  if (out.mode === "board") for (const v of VIEWS) {
    await page.evaluate(x => { location.hash = "#/" + x; }, v);
    await page.waitForTimeout(v === "usage" || v === "teams" ? 400 : 60);
    out.views[v] = await page.evaluate(x => {
      const el = document.getElementById(x), tx = e => e.textContent.trim().replace(/\s+/g, " ");
      const q = s => [...el.querySelectorAll(s)];
      return { shown: !el.hidden, off: el.dataset.off === "1", head: document.getElementById("title").textContent.trim(),
        sections: q("section, [id]").filter(e => e.id || e.tagName === "SECTION").map(e => `${e.tagName.toLowerCase()}${e.id ? "#" + e.id : ""}${e.className && typeof e.className === "string" ? "." + e.className.trim().split(/\s+/).join(".") : ""}`),
        headings: q("h2, h3").map(tx), folds: q("details > summary").map(e => tx(e).slice(0, 60)),
        legends: q(".legend").map(e => tx(e).slice(0, 240)), flags: q(".flag").map(e => tx(e).slice(0, 240)),
        empties: q(".empty").map(e => tx(e).slice(0, 240)), chars: el.textContent.length,
        classes: [...new Set(q("*").flatMap(e => (typeof e.className === "string" ? e.className.split(/\s+/) : [])).filter(Boolean))].sort() };
    }, v);
  } else {
    out.teams = await page.evaluate(() => ({ text: document.getElementById("teams").textContent.trim().replace(/\s+/g, " ").slice(0, 600),
      rows: document.querySelectorAll("#teams a[data-team]").length, legends: [...document.querySelectorAll("#teams .legend")].map(e => e.textContent.trim()) }));
  }
  await ctx.close();
  return out;
}

const H = Number(hoursArg);
const pages = { owner: await dump("", H) };
for (const id of others) pages["team" + id] = await dump("?team=" + id, H);
pages.ownerViaTeam = await dump("?team=" + ownerId, H);
pages.pick = await dump("?pick", H);
pages.missing = await dump("?team=99", H);

// Switch team: from the owner's page, tap another team; the URL and the header must follow.
const sw = await open("", H);
await sw.page.evaluate(() => { location.hash = "#/teams"; });
await sw.page.waitForSelector("#teams a[data-team]");
const target = others[0];
await Promise.all([sw.page.waitForNavigation(), sw.page.click(`#teams a[data-team="${target}"]`)]);
await sw.page.waitForLoadState("networkidle");
const switched = { to: target, url: sw.page.url().replace(base, ""), head: await head(sw.page),
  remembered: await sw.page.evaluate(() => localStorage.getItem("team")) };
await sw.ctx.close();

// Age warnings: header and flags as the board ages (hours after the owner's build).
const ages = [];
for (const h of [1, 9, 20, 44]) for (const q of ["", "?team=" + others[0]]) {
  const o = await open(q, h);
  await o.page.waitForTimeout(50);
  const hd = await head(o.page);
  const fl = await o.page.evaluate(() => [...document.querySelectorAll(".flag")].filter(e => /old|ago|unknown|Check Sleeper/.test(e.textContent)).map(e => e.textContent.trim().slice(0, 200)));
  ages.push({ hours_after_owner_build: h, page: q || "owner", subtitle: hd.subtitle, subtitleStale: hd.subtitleStale, stale: hd.stale, ageFlags: [...new Set(fl)] });
  await o.ctx.close();
}
await browser.close();
srv.close();

// ---- diff: the owner's page against each other team's (digits masked) ----
const mask = s => String(s).replace(/\d+(?:[.,]\d+)?/g, "#");
const KEYS = ["sections", "headings", "legends", "empties", "flags", "classes"];
const diff = {};   // key -> view -> item -> {ownerOnly: n teams, otherOnly: n teams}
for (const id of others) {
  const t = pages["team" + id];
  for (const v of VIEWS) for (const k of KEYS) {
    const a = new Set((pages.owner.views[v]?.[k] || []).map(mask)), b = new Set((t.views[v]?.[k] || []).map(mask));
    for (const x of a) if (!b.has(x)) { const d = ((diff[k] ??= {})[v] ??= {})[x] ??= { ownerOnly: 0, otherOnly: 0, teams: [] }; d.ownerOnly++; d.teams.push(id); }
    for (const x of b) if (!a.has(x)) { const d = ((diff[k] ??= {})[v] ??= {})[x] ??= { ownerOnly: 0, otherOnly: 0, teams: [] }; d.otherOnly++; d.teams.push(id); }
  }
}
const menuDiff = others.filter(id => JSON.stringify(pages["team" + id].menu.map(m => [m.go, m.hidden])) !== JSON.stringify(pages.owner.menu.map(m => [m.go, m.hidden])));
const barDiff = others.filter(id => JSON.stringify(pages["team" + id].bar) !== JSON.stringify(pages.owner.bar));
const viewsOff = Object.fromEntries(VIEWS.map(v => [v, { owner: !!pages.owner.views[v]?.off, othersOff: others.filter(id => pages["team" + id].views[v]?.off).length }]));
const errs = Object.fromEntries(Object.entries(pages).map(([k, p]) => [k, p.errors.length]).filter(([, n]) => n));
const result = { ownerId, others: others.length, hours_after_owner_build: H, ages, switched, menuDiff, barDiff, viewsOff, jsErrors: errs, diff,
  heads: Object.fromEntries(Object.entries(pages).map(([k, p]) => [k, p.head])), pick: pages.pick.teams, missing: pages.missing.teams, pages };
fs.writeFileSync(outFile, JSON.stringify(result, null, 1));

console.log(`rendered ${Object.keys(pages).length} pages at 390x664, ${VIEWS.length} views each, clock ${H} h after the owner's build`);
console.log(`JS errors: ${JSON.stringify(errs)}; menu differs on ${menuDiff.length} of ${others.length}; bar differs on ${barDiff.length}`);
console.log(`views off: ${JSON.stringify(viewsOff)}`);
for (const a of ages) console.log(`+${a.hours_after_owner_build} h ${a.page}: "${a.subtitle}"${a.subtitleStale ? " [stale]" : ""} ${JSON.stringify(a.ageFlags)}`);
console.log(`switch team -> ${JSON.stringify(switched)}`);
for (const k of KEYS.filter(k => k !== "classes" && k !== "sections")) for (const [v, items] of Object.entries(diff[k] || {}))
  for (const [x, d] of Object.entries(items)) console.log(`${k} | ${v} | owner only on ${d.ownerOnly}, other only on ${d.otherOnly} | ${x.slice(0, 150)}`);
for (const k of ["sections", "classes"]) for (const [v, items] of Object.entries(diff[k] || {}))
  console.log(`${k} | ${v} | ${Object.entries(items).map(([x, d]) => `${x.slice(0, 60)} (o${d.ownerOnly}/t${d.otherOnly})`).join("; ").slice(0, 1500)}`);
