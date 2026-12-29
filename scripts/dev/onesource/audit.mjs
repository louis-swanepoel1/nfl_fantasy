// One-source audit harvest: what each view of the page PRINTS, per board, so the same quantity can be compared
// across views (owner, 28 Dec 2026: "Same data displaying differently depending on location is inexcusable").
//   node scripts/dev/onesource/audit.mjs <site dir with index.html and data/> <out.json> [teams, e.g. "0,1,11"]
// Opens the owner's board (key "owner") and ?team=1..12 in a phone browser with the clock frozen at each board's
// generated_at (the page decides "kicked off" from the browser clock), goes to every view from the bottom bar and
// the More sheet, opens every folded row and every Future lineups tab, and writes per board, per view:
//   named  texts of fixed selectors (hero score, bar labels, win ring, Starters band, Wrap score, tiles, ...)
//   rows   every element carrying a player id (data-pid / data-id): its section, summary text and opened text
//   tabs   Future lineups: per week tab, the band totals and rows
//   text   the view's visible text (capped), for anything the selectors miss
// plus the More sheet's lines and, for Start/Sit, each rostered player's half as the page's own ssHalf draws it.
// It reads only; it checks nothing. Compare two runs (before / after) with any JSON diff.
import { createRequire } from "module";
import http from "http";
import fs from "fs";
import path from "path";

const require = createRequire(import.meta.url);
const { chromium, devices } = require("playwright");
const [root, out, only] = process.argv.slice(2);
if (!root || !out) { console.error("usage: node audit.mjs <site dir> <out.json> [teams]"); process.exit(2); }

const types = { ".html": "text/html", ".json": "application/json" };
const srv = http.createServer((req, res) => {
  const rel = decodeURIComponent(req.url.split("?")[0]);
  fs.readFile(path.join(root, rel === "/" ? "index.html" : rel), (err, data) => {
    if (err) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { "Content-Type": types[path.extname(rel)] || "text/html" });
    res.end(data);
  });
});
await new Promise(r => srv.listen(0, r));
const port = srv.address().port;
const browser = await chromium.launch();

const NAMED = {
  hero_score: "#matchup h2.score", hero_bar_num: "#matchup .hbar .num", hero_bar_label: "#matchup .hbar .span",
  hero_ring: "#matchup .ring b", hero_meta: "#matchup .meta", hero_eyebrow: "#matchup .eyebrow",
  starters_band: "#grp-start", bench_band: "#grp-bench", ir_band: "#grp-ir",
  wrap_eyebrow: ".wv-lede .eyebrow", wrap_head: ".wv-lede h2", wrap_score: ".wv-lede .sc", wrap_meta: ".wv-lede .meta",
  wrap_worm: ".wv-lede svg text", wrap_worm_label: ".wv-lede svg", suggestions: ".sugg .sg, .sugg details, .sugg > *",
  tiles: ".tile", card_heads: ".ch", flags: ".flag", mini_rows: "table tr", chips_week: "#matchup .chip",
};
const TEXT_CAP = 40000, ROW_CAP = 700;

async function harvest(key, url, boardFile) {
  const board = JSON.parse(fs.readFileSync(path.join(root, "data", boardFile), "utf8"));
  const fixed = Date.parse(board.generated_at);
  const ctx = await browser.newContext({ ...devices["iPhone 13"], timezoneId: "Africa/Johannesburg" });
  await ctx.route(/sleepercdn\.com/, r => r.abort());
  await ctx.addInitScript(t => {
    const R = Date;
    class FD extends R { constructor(...a) { if (a.length === 0) super(t); else super(...a); } static now() { return t; } }
    window.Date = FD;
  }, fixed);
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.goto(`http://127.0.0.1:${port}/${url}`);
  await page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"), null, { timeout: 30000 });
  const res = { board: boardFile, generated_at: board.generated_at, week: board.week, team: board.team, header: {}, views: {}, errors };
  res.header = await page.evaluate(() => ({ title: document.querySelector("h1")?.innerText, subtitle: document.getElementById("subtitle")?.innerText,
    warnings: [...document.querySelectorAll("#warnings, .warn")].map(e => e.innerText) }));
  const views = await page.evaluate(() => VIEWS.filter(v => v !== "teams" && available(v)));
  for (const v of views) {
    // The way a thumb gets there: the bottom bar, else the More sheet, else the address (a view with no button).
    const how = await page.evaluate(v => {
      const nav = document.querySelector(`nav [data-view="${v}"]`);
      if (nav && !nav.hidden) { nav.click(); return "bar"; }
      const go = document.querySelector(`[data-go="${v}"]`);
      if (go && !go.hidden) { document.getElementById("morebtn")?.click(); go.click(); return "more"; }
      if (v === "about") { document.getElementById("infobtn").click(); return "info"; }
      location.hash = "#/" + v; return "hash";
    }, v);
    await page.waitForTimeout(60);
    const shown = await page.evaluate(v => !document.getElementById(v).hidden, v);
    if (!shown) { res.views[v] = { how, shown: false }; continue; }
    if (v === "usage") await page.waitForTimeout(400);
    res.views[v] = await page.evaluate(async ({ v, NAMED, TEXT_CAP, ROW_CAP }) => {
      const el = document.getElementById(v), T = e => (e.innerText || e.textContent || "").replace(/\s+/g, " ").trim();
      const tabs = {};
      const rowsOf = root => [...root.querySelectorAll("[data-pid], [data-id]")].map(e => ({
        id: e.dataset.pid || e.dataset.id, kind: e.dataset.kind || e.dataset.side || "", cls: e.className,
        section: (e.closest("section[id], div.card[id]") || {}).id || "", sum: T(e.querySelector("summary") || e).slice(0, 240),
        text: T(e).slice(0, ROW_CAP), label: [...e.querySelectorAll("[aria-label]")].map(a => a.getAttribute("aria-label")).join(" | ").slice(0, 400) }));
      el.querySelectorAll("details").forEach(d => { d.open = true; });
      await new Promise(r => setTimeout(r, 30));
      for (const t of [...el.querySelectorAll(".fw-tab")]) {
        t.click(); await new Promise(r => setTimeout(r, 20));
        const body = el.querySelector("#fw-body"); if (!body) continue;
        body.querySelectorAll("details").forEach(d => { d.open = true; });
        tabs[t.dataset.fw] = { head: [...body.querySelectorAll(".ch, .grp")].map(T), sugg: [...body.querySelectorAll(".sg")].map(T), rows: rowsOf(body) };
      }
      const named = {};
      for (const [k, sel] of Object.entries(NAMED)) {
        const xs = [...el.querySelectorAll(sel)].map(e => k.endsWith("_label") ? (e.getAttribute("aria-label") || "") : T(e)).filter(Boolean);
        if (xs.length) named[k] = xs.slice(0, 400).map(x => x.slice(0, 300));
      }
      return { shown: true, named, rows: rowsOf(el), tabs, text: T(el).slice(0, TEXT_CAP) };
    }, { v, NAMED, TEXT_CAP, ROW_CAP });
    res.views[v].how = how;
  }
  // The More sheet's own lines (League's "#3 · playoffs 82%"), and Start/Sit as the page draws each rostered player.
  res.sheet = await page.evaluate(() => [...document.querySelectorAll("#sheet [data-go], #sheet button, #sheet a")].map(e => (e.innerText || "").replace(/\s+/g, " ").trim()).filter(Boolean));
  res.startsit = await page.evaluate(ids => {
    try {
      if (!SS.S) return { off: true };
      const o = {};
      for (const r0 of SS.rows) { if (!ids.includes(String(r0.id))) continue;
        const d = document.createElement("div"); d.innerHTML = ssHalf("a", ssEff(r0), null, 40, []);
        o[r0.id] = { text: d.textContent.replace(/\s+/g, " ").trim(), label: [...d.querySelectorAll("[aria-label]")].map(a => a.getAttribute("aria-label")).join(" | ") }; }
      return o;
    } catch (e) { return { error: String(e) }; }
  }, (board.players || []).map(p => String(p.id)));
  await ctx.close();
  return res;
}

const want = only ? only.split(",") : ["owner", ...Array.from({ length: 12 }, (_, i) => String(i + 1))];
const all = {};
for (const k of want) {
  const owner = k === "owner" || k === "0";
  const file = owner ? "board.json" : `boards/${k}.json`;
  if (!fs.existsSync(path.join(root, "data", file))) { all[owner ? "owner" : k] = { missing: file }; continue; }
  try { all[owner ? "owner" : k] = await harvest(k, owner ? "" : `?team=${k}`, file); }
  catch (e) { all[owner ? "owner" : k] = { error: String(e) }; }
  const r = all[owner ? "owner" : k];
  console.log(`${owner ? "owner" : "team " + k}: ${r.error || r.missing || Object.keys(r.views).filter(v => r.views[v].shown).join(" ")}${r.errors && r.errors.length ? " | JS errors: " + r.errors.length : ""}`);
}
fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
fs.writeFileSync(out, JSON.stringify(all, null, 1));
console.log(`wrote ${out}`);
await browser.close(); srv.close();
