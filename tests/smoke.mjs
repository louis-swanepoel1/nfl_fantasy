// Browser smoke test: load index.html with a given board.json at phone width,
// open every tab, and fail on any JavaScript error, missing section or sideways scroll
// (also with every collapsed section opened), tab-bar touch targets under 44px, or the
// tab's decision (lineup vs bench, your waiver moves, trade offers) starting below the first screen.
// The Trades tab must show exactly when board.trades exists; its offer filter, chart search,
// position filter, sorting and "why" rows are exercised, and with trade tools the search box and analyser
// (suggested trades then lead the tab).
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
    // Trades tab: shown exactly when the board has board.trades.
    const hasTrades = await page.evaluate(() => fetch("data/board.json", { cache: "no-store" }).then(r => r.json())
      .then(b => !!(b.trades && typeof b.trades === "object")));
    const tradesShown = await page.isVisible('nav [data-tab="trades"]');
    if (hasTrades !== tradesShown) fail.push(`${scheme}: Trades tab ${tradesShown ? "shown without" : "hidden despite"} board.trades`);
    const tabs = [...(expect.tabs || [])];
    if (hasTrades && !tabs.some(([t]) => t === "Trades")) tabs.push(["Trades", []]);
    for (const t of tabs) if (t[0] === "Trades") t[1] = ["Offers for your targets", "Trade ideas", "Your keepers for next season",
                                                          "Trade value chart", "Past trades", ...t[1]];

    // Tab bar: every visible tab at least 44px tall and wide (Apple HIG 44pt; WCAG 2.5.8 asks 24px).
    const small = await page.$$eval("nav button", els => els.filter(e => !e.hidden).map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim(), r.width, r.height]; })
      .filter(([, w, h]) => w < 44 || h < 44));
    for (const [t, w, h] of small) fail.push(`${scheme}: tab "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);

    for (const [tab, mustHave] of [["This week", ["Lineup vs bench", "Late swap", ...(expect.week || [])]],
                                   ["Byes", ["Bye clashes", "Weeks"]],
                                   ["Waivers", []], ["Wrap", []], ...tabs]) {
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
      if (tab === "Trades") {
        // Offer filter: "players only" shows no picks or FAAB, "with picks" only offers with a pick.
        for (const f of ["players", "picks", "all"]) {
          await page.click(`#trades [data-tf="${f}"]`);
          const bad = await page.$$eval("#trades .offer:not([hidden])", (els, f) => els.filter(o =>
            f === "players" ? o.querySelector("li.pk, li.fa") : f === "picks" ? !o.querySelector("li.pk") : false).length, f);
          if (bad) fail.push(`${scheme}/Trades: ${bad} offers shown under the "${f}" filter that don't belong`);
        }
        // Touch targets on the filters and chart controls.
        await page.evaluate(() => { const d = document.querySelector("#trade-chart"); if (d) d.open = true; });
        const tiny = await page.$$eval("#trades .seg button, #trades .tctl input, #trades .tctl select", els => els
          .map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim() || e.id, r.width, r.height]; })
          .filter(([, w, h]) => w < 44 || h < 44));
        for (const [t, w, h] of tiny) fail.push(`${scheme}/Trades: control "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
        if (await page.$("#tc-q")) {
          await page.fill("#tc-q", "zzzz-no-such-player");
          if (!(await page.textContent("#tc-body")).includes("No players match")) fail.push(`${scheme}/Trades: chart search doesn't filter`);
          await page.fill("#tc-q", "");
          const posOpts = await page.$$eval("#tc-pos option", os => os.map(o => o.value));
          if (posOpts.includes("WR")) {
            await page.selectOption("#tc-pos", "WR");
            const off = await page.$$eval("#tc-body tr.pr td.lt .meta", ms => ms.filter(m => !m.textContent.startsWith("WR")).length);
            if (off) fail.push(`${scheme}/Trades: position filter WR still shows ${off} other players`);
            await page.selectOption("#tc-pos", "ALL");
          }
          for (const k of ["ros", "keeper", "value"]) await page.click(`#trades [data-ts="${k}"]`);
          const first = await page.$("#tc-body tr.pr");
          if (first) {
            await first.click();
            if (!(await page.isVisible("#tc-body tr.whyrow"))) fail.push(`${scheme}/Trades: tapping a chart row doesn't show why`);
          }
          const all = await page.$('#trades [data-tm="all"]');
          if (all) await all.click();
        }
        await page.evaluate(() => { const d = document.querySelector("#trade-chart"); if (d) d.open = false; window.scrollTo(0, 0); });
        // Trade tools (board.trades.engine): suggested trades, the search box and the analyser.
        if (await page.$("#trade-tools")) {
          const first = await page.evaluate(() => fetch("data/board.json", { cache: "no-store" }).then(r => r.json())
            .then(b => ((b.trades.search || {}).players || []).map(p => p.n)[0] || ""));
          if (first) {
            await page.fill("#tt-q", first.slice(0, 3));
            if (!(await page.$("#tt-sugg [data-pid]"))) fail.push(`${scheme}/Trades: search box suggests no player for "${first.slice(0, 3)}"`);
            else {
              await page.click("#tt-sugg [data-pid]");
              const txt = await page.textContent("#tt-pick");
              if (!txt.includes("Worth to you")) fail.push(`${scheme}/Trades: picking a searched player shows no values`);
            }
          }
          await page.evaluate(() => { document.querySelector("#trade-analyse").open = true; });
          const opt = await page.$$eval("#tt-team option", os => os.map(o => o.value).filter(Boolean));
          if (!opt.length) fail.push(`${scheme}/Trades: analyser has no teams to pick`);
          else {
            await page.selectOption("#tt-team", opt[0]);
            const give = await page.$$('#tt-sides .tt-tog[data-side="give"][data-kind="p"]');
            const get = await page.$$('#tt-sides .tt-tog[data-side="get"][data-kind="p"]');
            if (!give.length || !get.length) fail.push(`${scheme}/Trades: analyser lists no players to trade`);
            else {
              await give[1 % give.length].click();
              await get[0].click();
              const r = await page.textContent("#tt-result");
              if (!/Accept|Counter|Decline|Not a legal trade/.test(r)) fail.push(`${scheme}/Trades: analyser shows no verdict ("${r.slice(0, 80)}")`);
            }
          }
          const load = await page.$("#trade-tools [data-tt-load]");
          if (load) {
            await load.click();
            const r = await page.textContent("#tt-result");
            if (!/Accept|Counter|Decline/.test(r)) fail.push(`${scheme}/Trades: "Analyse this trade" shows no verdict`);
          }
          const tiny2 = await page.$$eval("#trade-tools .tt-tog, #trade-tools .tt-opt, #trade-tools .tt-btn, #tt-q, #tt-team", els => els
            .filter(e => e.offsetParent !== null).map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim().slice(0, 30) || e.id, r.width, r.height]; })
            .filter(([, w, h]) => w < 44 || h < 44));
          for (const [t, w, h] of tiny2) fail.push(`${scheme}/Trades: trade tools control "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
          const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
          if (over > 1) fail.push(`${scheme}/Trades: page scrolls sideways by ${over}px with the analyser open`);
          await page.evaluate(() => { document.querySelector("#trade-analyse").open = false; window.scrollTo(0, 0); });
        }
      }
      // "What I'd do" (board.suggestions): first card under the tab, at most 3 items, 44px rows; none when empty.
      const tabId = { "This week": "week", "Byes": "byes", "Waivers": "waivers", "Wrap": "wrap", "League": "league", "Trades": "trades" }[tab];
      const sg = await page.evaluate(id => fetch("data/board.json", { cache: "no-store" }).then(r => r.json())
        .then(b => ((b.suggestions || {})[id] || []).filter(x => x && x.text).length), tabId);
      const card = await page.$$eval(`#${tabId} > #sugg-${tabId}`, els => els.map(e => ({
        first: e.parentElement.firstElementChild === e, n: e.querySelectorAll("details.sg").length,
        small: [...e.querySelectorAll("details.sg > summary")].filter(s => s.getBoundingClientRect().height < 44).length })));
      if (sg && !card.length) fail.push(`${scheme}/${tab}: "What I'd do" card missing`);
      if (!sg && card.length) fail.push(`${scheme}/${tab}: "What I'd do" card shown with no suggestions`);
      for (const c of card) {
        if (!c.first) fail.push(`${scheme}/${tab}: "What I'd do" isn't the first card`);
        if (c.n !== Math.min(sg, 3)) fail.push(`${scheme}/${tab}: "What I'd do" shows ${c.n} items, expected ${Math.min(sg, 3)}`);
        if (c.small) fail.push(`${scheme}/${tab}: ${c.small} "What I'd do" rows under 44px`);
      }
      const lead = { "This week": "#compare", "Waivers": "#plan",
                     "Trades": (await page.$("#trade-suggest")) ? "#trade-suggest" : "#trade-offers" }[tab];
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
