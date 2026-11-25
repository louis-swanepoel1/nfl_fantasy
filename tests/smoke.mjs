// Browser smoke test: load index.html with a given board.json at phone width,
// open every tab, and fail on any JavaScript error, missing section or sideways scroll
// (also with every collapsed section opened), tab-bar touch targets under 44px, or the
// tab's decision (lineup vs bench, your waiver moves) starting below the first screen.
//   node tests/smoke.mjs <site dir containing index.html and data/board.json> <case name> [expect json]
import { createRequire } from "module";
import http from "http";
import fs from "fs";
import path from "path";

const require = createRequire(import.meta.url);
const { chromium, devices } = require("playwright");
const [root, label = "board", expectJson = "{}"] = process.argv.slice(2);
// Optional extras: {"week": [more headings on This week], "count": {"css selector": minimum matches},
//   "tabs": [["League", [headings]]], "noLeague": true (the League tab must stay hidden),
//   "text": {"css selector": ["substring", ...]} (text the element must contain)}
const expect = JSON.parse(expectJson);

const types = { ".html": "text/html", ".json": "application/json" };
const srv = http.createServer((req, res) => {
  const rel = decodeURIComponent(req.url.split("?")[0]);
  const file = path.join(root, rel === "/" ? "index.html" : rel);
  fs.readFile(file, (err, data) => {
    if (err) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { "Content-Type": types[path.extname(file)] || "text/plain" });
    res.end(data);
  });
});

const fail = [];
await new Promise(r => srv.listen(0, r));
const port = srv.address().port;
const browser = await chromium.launch();
try {
  for (const scheme of ["light", "dark"]) {
    const ctx = await browser.newContext({ ...devices["iPhone 13"], colorScheme: scheme });
    const page = await ctx.newPage();
    page.on("pageerror", e => fail.push(`${scheme}: JS error: ${e.message}`));
    page.on("console", m => { if (m.type() === "error") fail.push(`${scheme}: console error: ${m.text()}`); });
    await page.goto(`http://127.0.0.1:${port}/`);
    await page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"));
    const sub = await page.textContent("#subtitle");
    if (sub.includes("Couldn't load")) fail.push(`${scheme}: ${sub}`);
    const partial = await page.$$eval("#alerts .flag.high", els => els.map(e => e.textContent));
    for (const t of partial) if (t.includes("failed to draw")) fail.push(`${scheme}: ${t}`);
    if (expect.noLeague && await page.isVisible('nav [data-tab="league"]')) fail.push(`${scheme}: League tab shown without league odds`);

    // Tab bar: every visible tab at least 44px tall and wide (Apple HIG 44pt; WCAG 2.5.8 asks 24px).
    const small = await page.$$eval("nav button", els => els.filter(e => !e.hidden).map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim(), r.width, r.height]; })
      .filter(([, w, h]) => w < 44 || h < 44));
    for (const [t, w, h] of small) fail.push(`${scheme}: tab "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);

    for (const [tab, mustHave] of [["This week", ["Lineup vs bench", "Late swap", ...(expect.week || [])]],
                                   ["Byes", ["Bye clashes", "Weeks"]],
                                   ["Waivers", []], ["Wrap", []], ...(expect.tabs || [])]) {
      if (tab === "League") {
        // Only shown when the board has league odds; hidden otherwise.
        const shown = await page.isVisible('nav [data-tab="league"]');
        if (!shown) { fail.push(`${scheme}: League tab hidden although expected`); continue; }
      }
      await page.click(`nav >> text=${tab}`);
      const visible = await page.$$eval("main > div:not([hidden]) h2", els => els.map(e => e.textContent));
      for (const h of mustHave) if (!visible.some(v => v.startsWith(h))) fail.push(`${scheme}/${tab}: missing "${h}"`);
      if (tab === "Wrap" && visible.length === 0) {
        const empty = await page.textContent("#wrap");
        if (!empty.includes("No wrap yet")) fail.push(`${scheme}/Wrap: blank tab`);
      }
      if (tab === "Waivers") {
        if (visible.length === 0) {
          const empty = await page.textContent("#waivers");
          if (!empty.includes("No waiver data")) fail.push(`${scheme}/Waivers: blank tab`);
        } else if (!visible[0].startsWith("Your moves")) fail.push(`${scheme}/Waivers: leads with "${visible[0]}", not "Your moves"`);
      }
      // The decision starts on the first screen.
      const lead = { "This week": "#compare", "Waivers": "#plan" }[tab];
      if (lead && await page.$(lead)) {
        const top = await page.$eval(lead, e => e.getBoundingClientRect().top + window.scrollY);
        const vh = await page.evaluate(() => window.innerHeight);
        if (top > vh * 0.75) fail.push(`${scheme}/${tab}: ${lead} starts ${Math.round(top)}px down, below the first screen (${vh}px)`);
      }
      let overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (overflow > 1) fail.push(`${scheme}/${tab}: page scrolls sideways by ${overflow}px`);
      // Open every collapsed section in this tab: still no sideways scroll.
      await page.evaluate(() => document.querySelectorAll("main > div:not([hidden]) details").forEach(d => { d.open = true; }));
      overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (overflow > 1) fail.push(`${scheme}/${tab}: page scrolls sideways by ${overflow}px with every section open`);
      await page.evaluate(() => document.querySelectorAll("main > div:not([hidden]) details").forEach(d => { d.open = false; }));
    }
    for (const [sel, min] of Object.entries(expect.count || {})) {
      const got = await page.$$eval(sel, els => els.length);
      if (got < min) fail.push(`${scheme}: ${got} × "${sel}", expected at least ${min}`);
    }
    for (const [sel, subs] of Object.entries(expect.text || {})) {
      const txt = await page.$$eval(sel, els => els.map(e => e.textContent.replace(/\s+/g, " ")).join(" | "));
      for (const s of subs) if (!txt.includes(s)) fail.push(`${scheme}: "${sel}" lacks "${s}"`);
    }
    await ctx.close();
  }
} finally {
  await browser.close();
  srv.close();
}
if (fail.length) {
  console.error(`smoke [${label}] FAILED:\n  ` + fail.join("\n  "));
  process.exit(1);
}
console.log(`smoke [${label}] ok`);
