// Browser smoke test: load index.html with a given board.json at phone width (iPhone 13, light and
// dark), open every view from the bottom bar and the More sheet, and fail on any JavaScript error,
// missing section, sideways scroll (also with every collapsed section opened), touch targets under
// 44px (bar, sheet, suggestions, trade controls), Sleeper's numbers outside How this works, or a view's
// decision (your lineup, the ranked waiver adds, the trade search) starting below the first screen, a lineup
// without Starters/Bench/IR headers, and stale advice on a played player (injury chip, close call, start/sit,
// late swap, "check news", or a small line under his score). The header shows only "Updated <time>".
// The Trades tab shows exactly when board.trades exists; its search box, analyser and chart are exercised.
//   node tests/smoke.mjs <site dir containing index.html and data/board.json> <case name> [expect json]
import { createRequire } from "module";
import http from "http";
import fs from "fs";
import path from "path";

const require = createRequire(import.meta.url);
const { chromium, devices } = require("playwright");
const [root, label = "board", expectJson = "{}"] = process.argv.slice(2);
// Optional extras: {"week": [more headings on This week], "count": {"css selector": minimum matches},
//   "views": [["league", [headings]]], "noLeague": true (League stays out of the menu),
//   "text": {"css selector": ["substring", ...]}, "notext": {"css selector": ["substring", ...]},
//   "shots": "dir" (save a full-page phone screenshot of each view, light and dark)}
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

const SLEEPER = /\bSlp\b|Sleeper(?:'s)? projects|Sleeper(?:'s)? (?:projection )?\d/;
const fail = [];
await new Promise(r => srv.listen(0, r));
const port = srv.address().port;
const browser = await chromium.launch();
const board = JSON.parse(fs.readFileSync(path.join(root, "data", "board.json"), "utf8"));
// A player whose game has kicked off (the page's rule): locked/live/final at the build, or kicked off since.
const BUILT = Date.parse(board.generated_at);
const PL = Object.fromEntries((board.players || []).map(p => [String(p.id), p]));
const played = p => !!p && (!!p.locked || p.game_state === "live" || p.game_state === "final"
  || (isFinite(BUILT) && !!p.kickoff_utc && Date.parse(p.kickoff_utc) > BUILT && Date.parse(p.kickoff_utc) <= Date.now()));
const playedIds = (board.players || []).filter(played).map(p => String(p.id));
try {
  for (const scheme of ["light", "dark"]) {
    const ctx = await browser.newContext({ ...devices["iPhone 13"], colorScheme: scheme, timezoneId: "Africa/Johannesburg" });
    const page = await ctx.newPage();
    page.on("pageerror", e => fail.push(`${scheme}: JS error: ${e.message}`));
    page.on("console", m => { if (m.type() === "error") fail.push(`${scheme}: console error: ${m.text()}`); });
    await page.goto(`http://127.0.0.1:${port}/`);
    await page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"));
    const sub = await page.textContent("#subtitle");
    if (sub.includes("Couldn't load")) fail.push(`${scheme}: ${sub}`);
    // Header: "Week N" then only when the board was built (no lock sentence).
    else if (!/^Updated \S/.test(sub) || /lock/i.test(sub)) fail.push(`${scheme}: subtitle "${sub}" isn't "Updated <time>"`);
    const partial = await page.$$eval("#alerts .flag.high", els => els.map(e => e.textContent));
    for (const t of partial) if (t.includes("failed to draw")) fail.push(`${scheme}: ${t}`);

    const hasTrades = !!(board.trades && typeof board.trades === "object");
    const tradesShown = await page.isVisible('nav [data-view="trades"]');
    if (hasTrades !== tradesShown) fail.push(`${scheme}: Trades tab ${tradesShown ? "shown without" : "hidden despite"} board.trades`);
    const tabs = (await page.$$eval("nav button", els => els.filter(e => !e.hidden).map(e => e.textContent.trim())));
    if (tabs.length > 5) fail.push(`${scheme}: ${tabs.length} buttons in the bottom bar (at most 5)`);
    if (!tabs.includes("More")) fail.push(`${scheme}: no More button in the bottom bar`);

    // Bottom bar and More sheet: every visible control at least 44px (Apple HIG 44pt; WCAG 2.5.8 asks 24px).
    const small = await page.$$eval("nav button, #infobtn", els => els.filter(e => !e.hidden).map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim() || e.id, r.width, r.height]; })
      .filter(([, w, h]) => w < 44 || h < 44));
    for (const [t, w, h] of small) fail.push(`${scheme}: bar button "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
    await page.click("#morebtn");
    if (!(await page.isVisible("#sheet"))) fail.push(`${scheme}: More doesn't open the menu`);
    const tinySheet = await page.$$eval("#sheet button", els => els.filter(e => e.offsetParent !== null).map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim().slice(0, 20), r.width, r.height]; })
      .filter(([, w, h]) => w < 44 || h < 44));
    for (const [t, w, h] of tinySheet) fail.push(`${scheme}: menu item "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
    const leagueShown = await page.isVisible('#sheet [data-go="league"]');
    const hasLeague = !!((board.league_odds && (board.league_odds.teams || []).length) || (board.keepers && (board.keepers.mine || []).length));
    if (leagueShown !== hasLeague) fail.push(`${scheme}: League ${leagueShown ? "in the menu without" : "missing from the menu despite"} league odds or keepers`);
    if (expect.noLeague && leagueShown) fail.push(`${scheme}: League in the menu without league odds`);
    // Theme switch: Dark then Auto.
    await page.click('#sheet [data-theme-pick="dark"]');
    if ((await page.getAttribute("html", "data-theme")) !== "dark") fail.push(`${scheme}: the Dark theme button doesn't switch`);
    await page.click('#sheet [data-theme-pick="auto"]');
    if (await page.getAttribute("html", "data-theme")) fail.push(`${scheme}: Auto doesn't follow the phone`);
    await page.click("#scrim");
    if (await page.isVisible("#sheet")) fail.push(`${scheme}: tapping outside doesn't close the menu`);

    const go = async v => {
      if (await page.isVisible(`nav [data-view="${v}"]`)) await page.click(`nav [data-view="${v}"]`);
      else { await page.click("#morebtn"); await page.click(`#sheet [data-go="${v}"]`); }
      await page.waitForFunction(id => !document.getElementById(id).hidden, v);
    };
    const views = [["week", ["Your lineup", "Late swap", ...(expect.week || [])]], ["waivers", []], ["wrap", []], ["coming", []], ["about", ["How this works"]]];
    if (hasLeague) views.push(["league", []]);
    if (hasTrades) views.push(["trades", []]);
    for (const [v, hs] of expect.views || []) {
      const x = views.find(y => y[0] === v);
      if (x) x[1] = x[1].concat(hs); else views.push([v, hs]);
    }
    for (const [view, mustHave] of views) {
      await go(view);
      const visible = await page.$$eval("main > .view:not([hidden]) h2", els => els.map(e => e.textContent.trim()));
      // A heading may lead with its week ("Week 11 player review").
      const bare = x => x.replace(/^Week \d+ /, "").toLowerCase();
      for (const h of mustHave) if (!visible.some(x => x.startsWith(h) || bare(x).startsWith(h.toLowerCase()))) fail.push(`${scheme}/${view}: missing "${h}"`);
      const txt = await page.$eval(`#${view}`, e => e.textContent.replace(/\s+/g, " "));
      if (!txt.trim()) fail.push(`${scheme}/${view}: blank view`);
      if (view !== "about" && SLEEPER.test(txt)) fail.push(`${scheme}/${view}: shows Sleeper's numbers ("${txt.match(SLEEPER)[0]}")`);
      if (view === "waivers") {
        if (!board.waivers) { if (!txt.includes("No waiver data")) fail.push(`${scheme}/waivers: no empty message`); }
        else {
          if (!visible[0] || !visible[0].startsWith("Best adds")) fail.push(`${scheme}/waivers: leads with "${visible[0]}", not "Best adds"`);
          if (!visible.some(x => x.startsWith("Your moves"))) fail.push(`${scheme}/waivers: no "Your moves"`);
          if (!visible.some(x => x.startsWith("Players to gamble on"))) fail.push(`${scheme}/waivers: no "Players to gamble on"`);
          // Tapping an add shows the drop and the decision.
          const add = await page.$("#adds details.row > summary");
          if (add) {
            await add.click();
            const body = await page.$eval("#adds details.row[open] .rowbody", e => e.textContent);
            if (!/Drop|No drop needed/.test(body)) fail.push(`${scheme}/waivers: an add opens without a drop`);
            if (!(await page.$("#adds details.row[open] .verdict"))) fail.push(`${scheme}/waivers: an add opens without a decision`);
            await add.click();
          }
        }
      }
      if (view === "week" && await page.$("#compare")) {
        // Starters / Bench / IR are labelled segments.
        if (!(await page.$("#compare #grp-start"))) fail.push(`${scheme}/week: no "Starters" header`);
        const inLineup = new Set((board.lineup || []).map(l => String(l.player_id)));
        const hasBench = (board.players || []).some(p => !inLineup.has(String(p.id)) && p.slot !== "IR" && !p.on_ir);
        if (hasBench && !(await page.$("#compare #grp-bench"))) fail.push(`${scheme}/week: no "Bench" header`);
        if ((board.players || []).some(p => p.slot === "IR" || p.on_ir) && !(await page.$("#compare #grp-ir"))) fail.push(`${scheme}/week: no "IR" header`);
        // Rows lead with the name and the number: no position · matchup · kickoff line.
        const metaLines = await page.$$eval("#compare details.row > summary .who > .meta", els => els.length);
        if (metaLines) fail.push(`${scheme}/week: ${metaLines} lineup rows still have a matchup line under the name`);
        // Played players: just the score, and no injury chip, close call, start/sit or "check news".
        const bad = await page.$$eval("#compare details.row", (els, ids) => els.filter(e => ids.includes(e.dataset.pid)).map(e => {
          const s = e.querySelector(":scope > summary");
          const chips = [...s.querySelectorAll(".chip")].map(c => c.textContent.trim()).filter(t => !/^(Final|Live)$/.test(t));
          return { name: e.querySelector(".n").textContent, chips, small: s.querySelectorAll(".pts small").length,
            closeCall: e.classList.contains("close-call") };
        }).filter(x => x.chips.length || x.small || x.closeCall), playedIds);
        for (const x of bad) fail.push(`${scheme}/week: played ${x.name} still shows ${x.chips.join(", ") || (x.small ? "a small line under his score" : "a close call")}`);
        // Last names as whole words: "Smith" (DeVonta, played) mustn't match "Lambert-Smith" on waivers.
        const names = (board.players || []).filter(played).map(p => String(p.name || "").split(" ").filter(w => !/^(Jr\.?|Sr\.?|II|III|IV|V)$/.test(w)).pop()).filter(Boolean);
        const adv = await page.$$eval("#week #sugg-week details.sg, #week .item", els => els.map(e => e.textContent.replace(/\s+/g, " ")));
        for (const t of adv) for (const n of names) if (new RegExp(`(?<![\\w'-])${n}(?![\\w'-])`).test(t) && !/^Favoured|^Underdog|^Coin flip/.test(t.trim()))
          fail.push(`${scheme}/week: advice names ${n}, who has played: "${t.trim().slice(0, 80)}"`);
      }
      // The review is last week's: its heading must say which week (owner, 28 Nov).
      if (view === "wrap" && board.wrap && !visible.some(x => x.startsWith(`Week ${board.wrap.week} player review`))) fail.push(`${scheme}/wrap: no "Week ${board.wrap.week} player review"`);
      if (view === "coming" && board.coming && !visible.some(x => x.startsWith("What you need"))) fail.push(`${scheme}/coming: no "What you need"`);
      // Future lineups (owner, 29 Nov): a tab per coming week; each shows that week's lineup.
      const fw = ((board.future || {}).weeks || []).filter(w => w && (w.lineup || []).length);
      if (view === "coming" && fw.length) {
        if (!visible.includes("Future lineups")) fail.push(`${scheme}/coming: no "Future lineups"`);
        const tabs = await page.$$eval("#future [data-fw]", els => els.length);
        if (tabs !== fw.length) fail.push(`${scheme}/coming: ${tabs} future week tabs, not ${fw.length}`);
        const last = fw[fw.length - 1];
        await page.click(`#future [data-fw="${last.week}"]`);
        const rows = await page.$$eval("#fw-body > .fw-list .fw-row", els => els.length);
        if (rows !== last.lineup.length) fail.push(`${scheme}/coming: Week ${last.week} shows ${rows} lineup rows, not ${last.lineup.length}`);
        await page.click(`#future [data-fw="${fw[0].week}"]`);
      }
      if (view === "week" && fw.length && !visible.some(x => x === `Week ${fw[0].week} lineup`)) fail.push(`${scheme}/week: no "Week ${fw[0].week} lineup" teaser`);

      if (view === "trades") {
        const tiny = await page.$$eval("#trades .tctl input, #trades .tctl select", els => els
          .map(e => { const r = e.getBoundingClientRect(); return [e.id, r.width, r.height]; }).filter(([, w, h]) => w > 0 && (w < 44 || h < 44)));
        for (const [t, w, h] of tiny) fail.push(`${scheme}/Trades: control "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
        // Get a pick (owner, 29 Nov): any round can be chosen, each shows the teams holding it.
        const ph = (board.trades || {}).pick_hunt;
        const phRounds = Object.values((ph && ph.rounds) || {}).filter(r => r && (r.teams || []).length);
        if (phRounds.length) {
          if (!(await page.$("#pick-hunt #ph-round"))) fail.push(`${scheme}/Trades: no "Get a pick" round selector`);
          else {
            for (const r of [phRounds[0], phRounds[phRounds.length - 1]]) {
              await page.selectOption("#ph-round", String(r.round));
              const n = await page.$$eval("#ph-body details.row", els => els.length);
              if (n !== r.teams.length) fail.push(`${scheme}/Trades: Get a pick round ${r.round} shows ${n} teams, not ${r.teams.length}`);
            }
            if (ph.default != null) await page.selectOption("#ph-round", String(ph.default));
          }
        }
        await page.evaluate(() => { const d = document.querySelector("#trade-chart"); if (d && d.tagName === "DETAILS") d.open = true; });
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
        await page.evaluate(() => { const d = document.querySelector("#trade-chart"); if (d && d.tagName === "DETAILS") d.open = false; window.scrollTo(0, 0); });
        if (await page.$("#trade-tools")) {
          const sugN = (board.trades.suggested || []).filter(o => o && o.partner != null).length;
          const shown = await page.$$eval("#trade-suggest .offer", els => els.length);
          if (shown !== Math.min(3, sugN)) fail.push(`${scheme}/Trades: ${shown} suggested trades shown, expected ${Math.min(3, sugN)}`);
          const firstName = ((board.trades.search || {}).players || []).map(p => p.n)[0] || "";
          if (firstName) {
            await page.fill("#tt-q", firstName.slice(0, 3));
            if (!(await page.$("#tt-sugg [data-pid]"))) fail.push(`${scheme}/Trades: search box suggests no player for "${firstName.slice(0, 3)}"`);
            else {
              await page.click("#tt-sugg [data-pid]");
              const t2 = await page.textContent("#tt-pick");
              if (!t2.includes("Worth to you")) fail.push(`${scheme}/Trades: picking a searched player shows no values`);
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
          await page.evaluate(() => { document.querySelector("#trade-analyse").open = false; window.scrollTo(0, 0); });
          await page.fill("#tt-q", "");
        }
      }
      // Suggestions (board.suggestions): at most 3, 44px rows, none when empty.
      const key = view;
      const sg = ((board.suggestions || {})[key] || (key === "coming" ? (board.suggestions || {}).byes : null) || [])
        .filter(x => x && x.text && !(x.players || []).some(id => played(PL[String(id)]))).length;
      const card = await page.$$eval(`#${view} > #sugg-${view}`, els => els.map(e => ({ n: e.querySelectorAll("details.sg").length,
        small: [...e.querySelectorAll("details.sg > summary")].filter(s => s.getBoundingClientRect().height < 44).length })));
      if (["week", "waivers", "trades", "wrap", "league", "coming"].includes(view)) {
        if (sg && !card.length) fail.push(`${scheme}/${view}: Suggestions card missing`);
        if (!sg && card.length) fail.push(`${scheme}/${view}: Suggestions card shown with no suggestions`);
      }
      for (const c of card) {
        if (c.n !== Math.min(sg, 3)) fail.push(`${scheme}/${view}: Suggestions shows ${c.n} items, expected ${Math.min(sg, 3)}`);
        if (c.small) fail.push(`${scheme}/${view}: ${c.small} suggestion rows under 44px`);
      }
      // The decision starts on the first screen.
      await page.evaluate(() => window.scrollTo(0, 0));
      const lead = { week: "#compare", waivers: "#adds", trades: (await page.$("#trade-search")) ? "#trade-search" : "#trade-chart" }[view];
      if (lead && await page.$(lead)) {
        const top = await page.$eval(lead, e => e.getBoundingClientRect().top + window.scrollY);
        const vh = await page.evaluate(() => window.innerHeight);
        if (top > vh * 0.75) fail.push(`${scheme}/${view}: ${lead} starts ${Math.round(top)}px down, below the first screen (${vh}px)`);
      }
      let overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (overflow > 1) fail.push(`${scheme}/${view}: page scrolls sideways by ${overflow}px`);
      if (expect.shots) await page.screenshot({ path: path.join(expect.shots, `${view}_${scheme}.png`), fullPage: false });
      await page.evaluate(() => document.querySelectorAll("main > .view:not([hidden]) details").forEach(d => { d.open = true; }));
      overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (overflow > 1) fail.push(`${scheme}/${view}: page scrolls sideways by ${overflow}px with every section open`);
      await page.evaluate(() => document.querySelectorAll("main > .view:not([hidden]) details").forEach(d => { d.open = false; }));
    }
    for (const [sel, min] of Object.entries(expect.count || {})) {
      const got = await page.$$eval(sel, els => els.length);
      if (got < min) fail.push(`${scheme}: ${got} × "${sel}", expected at least ${min}`);
    }
    for (const [sel, subs] of Object.entries(expect.text || {})) {
      const txt = await page.$$eval(sel, els => els.map(e => e.textContent.replace(/\s+/g, " ")).join(" | "));
      for (const s of subs) if (!txt.includes(s)) fail.push(`${scheme}: "${sel}" lacks "${s}"`);
    }
    for (const [sel, subs] of Object.entries(expect.notext || {})) {
      const txt = await page.$$eval(sel, els => els.map(e => e.textContent.replace(/\s+/g, " ")).join(" | "));
      for (const s of subs) if (txt.includes(s)) fail.push(`${scheme}: "${sel}" shows "${s}"`);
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
