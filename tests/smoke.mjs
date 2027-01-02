// Browser smoke test: load index.html with a given board.json at phone width (iPhone 13, light and
// dark), open every view from the bottom bar and the More sheet, and fail on any JavaScript error,
// missing section, sideways scroll (also with every collapsed section opened), touch targets under
// 44px (bar, sheet, suggestions and their "N more" control, trade controls), Sleeper's numbers outside How this
// works, a waiver importance class without a label, QB-changes rows out of line with their header, or a view's
// decision (your lineup, the ranked waiver adds, the trade search) starting below the first screen, a lineup
// without Starters/Bench/IR headers, and stale advice on a played player (injury chip, close call, start/sit,
// late swap, "check news", or a small line under his score but his projection, opened only), and on Waivers "free now" / "Add now" or a K/DEF
// stream for a free agent whose game has kicked off since the build. The header shows only "Updated <time>".
// The Trades tab shows exactly when board.trades exists; its search box, analyser and chart are exercised.
//   node tests/smoke.mjs <site dir containing index.html and data/board.json> <case name> [expect json]
import { createRequire } from "module";
import http from "http";
import fs from "fs";
import path from "path";
import { timingFlow } from "./smoke_timing.mjs";
import { extraFlow } from "./smoke_extra.mjs";

const require = createRequire(import.meta.url);
const { chromium, devices } = require("playwright");
const [root, label = "board", expectJson = "{}"] = process.argv.slice(2);
// Playoff weeks (Weeks 15-17; board.bracket, board.league_odds.bracket): a week with no game (a bye, the season over)
// draws a card that says so and no lineup or lineup advice; a game says which bracket it is in and what it decides;
// League stays in the menu with title or last-place odds and no Playoffs/Bye column or path; Future lineups and
// Coming weeks list the no-game weeks with their reason; the menu line reads "title N%" or "last place N%".
// Optional extras: {"week": [more headings on This week], "count": {"css selector": minimum matches},
//   "views": [["league", [headings]]], "noLeague": true (League stays out of the menu),
//   "exact": {"css selector": exact number of matches},
//   "text": {"css selector": ["substring", ...]}, "notext": {"css selector": ["substring", ...]},
//   "buildStatus": {"want": "good"|"warn"|"bad", "shots": dir, "colour": "green"} (the build status flow; with
//   "buildStatusOnly": true the full view loop is skipped; "bsWordsAny": true skips the words pattern),
//   "bsSame": {"team": id, "names": [...], "prefixes": [...]} (the owner's page and ?team=<id> show the same build
//     status, notices and header line; see sameStatusFlow),
//   "shots": "dir" (save a full-page phone screenshot of each view, light and dark),
//   "url": "?team=4" (open the page with this query; default the plain page),
//   "board": "boards/4.json" (the board the checks read, under data/; default board.json),
//   "multi": {...} (the team picker flow; see multiFlow below),
//   "firstScreen": {"boards": ["boards/1.json", ...], "sizes": [[360, 640], [390, 664]], "folded": true|false} (each
//     board under data/ served as data/board.json at each phone size: Your lineup starts on the first screen, and
//     the suggestions fold to the first and "N more" only where they must; folded: what they must do; see firstScreen),
//   "firstScreenOnly": true (run only that)}
const expect = JSON.parse(expectJson);
const qbRowsSeen = new Set();   // QB Best adds rows checked for the receiver-only tile (expect.qbRows)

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
// Our weighting is never shown, on any view, folded text included (owner, 5 Dec 2026: "remove the "why 13.5 pts"
// etc from all locations. It basically gives our entire weighting system away"): no "Why N pts" control or factor
// table, no coefficient or points-per-SD list, no factor's points or decimal % on a chip (its whole % with a tone is
// shown: owner, 6 Dec 2026), no QB rating multiplier, no
// component totals; and nothing from the retired expert ranks ("Experts:" but the keeper row's experts' round, dynasty ranks,
// buy low / sell high).
const WEIGHTS = new RegExp([
  String.raw`\b[Ww]hy [\d.]+\*? pts\b`, String.raw`Average (?:QB|RB|WR|TE|K|DEF) who plays`, String.raw`\bFactorValuePoints\b`,
  String.raw`standard deviation\) change in that factor`, String.raw`(?:Game script|Matchup|Weather|Injuries around him|QB change) [+−-]\d+\.\d+%`, String.raw`Teammates out:? [+−-]\d`, String.raw`Teammates out:[^|]*\((?:[A-Z]{2,3}, )?(?:Out|IR|Doubtful)\)`, String.raw`This week vs `, String.raw`Coin flip`, String.raw`Game by game`, String.raw`\b[Oo]urs\b`,
  String.raw`[+−-]\d+(?:\.\d+)? pts from teammates`, String.raw`\bQB [A-Z][\w'.-]* \d\.\d\d×`, String.raw`Built from (?:components|his stats)`,
  String.raw`Points-allowed tier(?!s)`, String.raw`keeper points ×`, String.raw`\bExperts:(?! (?:\d+(?:st|nd|rd|th)-round price|undrafted)\b)`, String.raw`\b[Dd]ynasty\b`, String.raw`\b[Bb]uy low\b`, String.raw`\b[Ss]ell high\b`,
].join("|"));   // case-sensitive: a challenger named "matchup" in the Wrap model check is not a chip
const fail = [];
await new Promise(r => srv.listen(0, r));
const port = srv.address().port;
const browser = await chromium.launch();
// Offline test: Sleeper's photo CDN is never reached; every photo takes its initials fallback (smoke_extra.mjs checks that).
const _newContext = browser.newContext.bind(browser);
browser.newContext = async (...a) => { const c = await _newContext(...a); await c.route(/sleepercdn\.com/, r => r.abort()); return c; };
const board = JSON.parse(fs.readFileSync(path.join(root, "data", expect.board || "board.json"), "utf8"));
const NOW = (board.bracket && board.bracket.now) || null;
// The build's in-doubt cut by position (board.in_doubt_p, status.in_doubt_cuts), as the page's fallback reads it for a
// row without in_doubt; a board from before the cut: 95% for everyone.
const DOUBT_P = board.in_doubt_p && typeof board.in_doubt_p === "object" ? board.in_doubt_p : {};
const doubtCut = pos => (typeof DOUBT_P[pos] === "number" ? DOUBT_P[pos] : typeof DOUBT_P.default === "number" ? DOUBT_P.default : 0.95);
const NOGAME = !!NOW && (NOW.state === "bye" || NOW.state === "out");
const INBRACKET = !!(board.league_odds && board.league_odds.bracket);
const MY_ODDS = INBRACKET ? (board.league_odds.teams || []).find(t => t.me) : null;
// No built text says "if active" or "if he plays" (owner, 2 Dec 2026): a player in doubt has an asterisk on his
// number and one "72% to play" line; a text that needs his number if he plays says "12.1 healthy".
const IF_PLAYS = /\bif active\b|\bif he (?:plays|does)\b|\bif he(?:'s| is) active\b/i;
function ifPlaysTexts(o, where = "board", out = []) {
  if (typeof o === "string") { if (IF_PLAYS.test(o)) out.push(`${where}: "${o.slice(0, 80)}"`); }
  else if (Array.isArray(o)) o.forEach((v, i) => ifPlaysTexts(v, `${where}[${i}]`, out));
  else if (o && typeof o === "object") for (const [k, v] of Object.entries(o)) ifPlaysTexts(v, `${where}.${k}`, out);
  return out;
}
// A player whose game has kicked off (the page's rule): locked/live/final at the build, or kicked off since.
const BUILT = Date.parse(board.generated_at);
const PL = Object.fromEntries((board.players || []).map(p => [String(p.id), p]));
const played = p => !!p && (!!p.locked || p.game_state === "live" || p.game_state === "final"
  || (isFinite(BUILT) && !!p.kickoff_utc && Date.parse(p.kickoff_utc) > BUILT && Date.parse(p.kickoff_utc) <= Date.now()));
const playedIds = (board.players || []).filter(played).map(p => String(p.id));
// What the page draws of one suggestion (index.html renderSuggestions): an item goes stale on its own
// expires_utc (kickoff_utc on a board from before the field), never on the players it names; null never
// expires; after it, the item's after_kickoff words, else nothing. An expiry before the build is the build's own.
// Null: not drawn. Every count of a view's suggestions reads this, so the smoke expects what the rule says in
// every state (before, during and after a slate).
const shownSugg = x => {
  if (!x || !x.text) return null;
  const ex = "expires_utc" in x ? x.expires_utc : x.kickoff_utc;
  const at = Date.parse(ex);
  if (ex == null || !isFinite(at) || at > Date.now() || at <= BUILT) return x;
  const a = x.after_kickoff ? { ...x, ...x.after_kickoff } : null;
  return a && a.text ? a : null;
};
// A view's suggestions as the page draws them (index.html renderSuggestions), before the cap of 3: while a week
// is under way (wrap.live, a build flag) the Wrap drops its lines about the finished earlier week (WRAP_PAST),
// then each item reads shownSugg. Every count of a view's suggestions reads this.
const WRAP_PAST = new Set(["wrap_bench", "wrap_lesson"]);
// A line the view's own card says is left out there (index.html SAID): the League bracket card's odds, the no-game card.
const SAID_BY_CARD = view => view === "league" && INBRACKET ? new Set(["bracket", "odds"]) : view === "week" && NOGAME ? new Set(["no_game"]) : null;
const viewSugg = (view, items) => (items || [])
  .filter(x => !(view === "wrap" && board.wrap && board.wrap.live && x && WRAP_PAST.has(x.kind)))
  .filter(x => !(x && SAID_BY_CARD(view) && SAID_BY_CARD(view).has(x.kind)))
  .map(shownSugg).filter(Boolean);

// Range bars shaded by likelihood (owner, 2 Dec 2026: "Colour on the bar indicating likelihood?"). Each bar
// (.span > i, with its median tick b) is masked by a linear-gradient: strongest at the median's position
// (within 1% of the track), never rising again on the way to either end, weaker at both ends than at the
// median (so one flat colour fails), and still running from the floor (p10) to the ceiling (p90) of a range
// the board holds, on the track's scale.
const one = v => (+v).toFixed(1);
// (the whole week's, or a player in doubt's range if he plays: range.plays; which one a row draws is checked per row)
const RANGES = new Set((board.players || []).filter(p => p.range).flatMap(p => [p.range, p.range.plays].filter(Boolean)).map(r => [r.p10, r.p50, r.p90].map(one).join("|")));
function rangeBarFaults(bars) {
  const out = [];
  for (const b of bars) {
    const m = b.label.match(/^Floor ([\d.]+), median ([\d.]+), ceiling ([\d.]+)/);
    if (!m || b.tick === null) continue;   // a range without a median has nothing to peak at
    const who = `range bar "${m[0]}"`, [F, M, C] = m.slice(1).map(Number);
    if (!(C > 0 && C > F)) { out.push(`${who} is drawn for a range with no width`); continue; }
    if (!RANGES.has(m.slice(1).join("|"))) out.push(`${who} isn't a range on the board`);
    const stops = [...b.mask.matchAll(/rgba?\(([^)]+)\)\s+([\d.]+)%/g)].map(x => {
      const c = x[1].split(/[,\s\/]+/).filter(Boolean).map(Number);
      return { at: +x[2], a: c.length > 3 ? c[3] : 1 };
    });
    const peak = Math.max(...stops.map(s => s.a)), pk = stops.findIndex(s => s.a === peak);
    if (!/linear-gradient/.test(b.mask) || stops.length < 3 || !(stops[0].a < peak) || !(stops[stops.length - 1].a < peak)) {
      out.push(`${who} is one flat colour, not shaded by likelihood`); continue;
    }
    const at = b.left + b.width * stops[pk].at / 100;
    if (Math.abs(at - b.tick) > 1) out.push(`${who} is strongest at ${at.toFixed(1)}% of the track, the median tick is at ${b.tick.toFixed(1)}%`);
    if (stops.some((s, i) => i && (s.at < stops[i - 1].at || (i <= pk ? s.a < stops[i - 1].a : s.a > stops[i - 1].a)))) out.push(`${who}: the shading doesn't fade steadily from the median to each end`);
    // Ends: the scale is the ceiling's place on the track (unless clipped at its end, or a 1%-wide stub).
    const right = b.left + b.width;
    if (C > 0 && right < 99.9 && b.width > 1.01) {
      const s = right / C;
      if (Math.abs(b.left - F * s) > 1.5) out.push(`${who} starts at ${b.left.toFixed(1)}% of the track, its floor is at ${(F * s).toFixed(1)}%`);
      if (Math.abs(b.tick - M * s) > 1.5) out.push(`${who}: the tick is at ${b.tick.toFixed(1)}% of the track, its median at ${(M * s).toFixed(1)}%`);
    }
  }
  return out;
}

// Schedule tags (board.sched; owner, 1 Dec 2026: "upcoming schedule makes me think Okonkwo can be dropped next
// week instead of Strange"): wherever the page shows a later week's number, the opponent and its rank against
// his position show beside it, e.g. "@DAL 22nd". What a tag must read is worked out here from the board, not
// from the page's own helpers: a row with an opponent and no tag fails, and so does a tag without its rank.
const ord = n => n + (n % 100 >= 11 && n % 100 <= 13 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th");
const TEAMS_N = Object.keys((board.sched || {}).games || {}).length || 32;
const tierOf = r => {
  const k = Math.floor(TEAMS_N / 3), f = ((board.sched || {}).toughest ?? 1) === 1 ? r : TEAMS_N + 1 - r;
  return f <= k ? "tough" : f > TEAMS_N - k ? "soft" : "mid";
};
const wantTag = c => !c || c.bye || !c.opp ? null : {
  t: (c.home === false && !String(c.opp).startsWith("@") ? "@" : "") + c.opp + (Number.isFinite(c.rank) ? " " + ord(c.rank) : ""),
  tier: Number.isFinite(c.rank) ? tierOf(c.rank) : "" };
// In the page: a tag element as {t: its text, tier: its colour class, fs: its font size}.
const READ_TAG = `e => e ? { t: e.textContent.replace(/\\s+/g, " ").trim(), tier: ["tough", "mid", "soft"].find(k => e.classList.contains(k)) || "", fs: getComputedStyle(e).fontSize } : null`;
function checkTag(where, who, c, got) {
  const want = wantTag(c);
  if (!want) return;
  if (!got) return void fail.push(`${where}: ${who} plays ${want.t.split(" ")[0]} but shows no opponent tag`);
  if (Number.isFinite(c.rank) && !/\d+(st|nd|rd|th)$/.test(got.t)) return void fail.push(`${where}: ${who}'s tag "${got.t}" has no rank number (the board ranks that opponent ${ord(c.rank)})`);
  if (got.t !== want.t) return void fail.push(`${where}: ${who}'s tag reads "${got.t}", not "${want.t}"`);
  if (got.tier !== want.tier) fail.push(`${where}: ${who}'s tag "${got.t}" is coloured "${got.tier || "none"}", not "${want.tier}" (thirds of ${TEAMS_N} teams)`);
  if (got.fs !== "12px") fail.push(`${where}: ${who}'s tag "${got.t}" is ${got.fs}, not the 12px secondary size`);
}
// A row's {next, playoffs} summary as the strip's cells: one a week, in week order.
const stripCells = s => {
  const seen = new Set();
  return [...((s || {}).next || []), ...((s || {}).playoffs || [])].filter(c => c && Number.isFinite(c.week) && !seen.has(c.week) && seen.add(c.week)).sort((a, c) => a.week - c.week);
};
function checkStrip(where, who, sum, got) {
  const cells = stripCells(sum);
  if (!cells.some(wantTag)) return;
  if (!got) return void fail.push(`${where}: ${who} shows no schedule strip (the board has his next weeks' opponents)`);
  if (got.length !== cells.length) return void fail.push(`${where}: ${who}'s schedule strip has ${got.length} weeks, not ${cells.length}`);
  cells.forEach((c, i) => {
    if (got[i].wk !== `W${c.week}`) fail.push(`${where}: ${who}'s strip cell ${i + 1} is labelled "${got[i].wk}", not "W${c.week}"`);
    checkTag(where, `${who} Week ${c.week}`, c, got[i].tag);
  });
}
// Every suggestion's line and why on the loaded board is within the cap (140 characters). The build
// holds them to it by rule (model.say_cap), so one over it is a composer that went round the rule.
for (const [where, list] of [...Object.entries(board.suggestions || {}),
  ...(((board.future || {}).weeks) || []).map((w, i) => [`future week ${w.week ?? i}`, w.suggestions])]) {
  for (const x of Array.isArray(list) ? list : []) {
    for (const k of ["text", "why"]) {
      const t = String((x || {})[k] || "");
      if (t.length > 140) fail.push(`board/${where}: a suggestion's ${k} is over the cap (${t.length} characters): "${t}"`);
    }
  }
}

// What a page looks like apart from its roster (board parity, test 16): every heading the page drew (all views),
// the bottom bar, the More menu and the build status line, with team names (M.names) and the fixture's player
// prefixes (M.prefixes) taken out.
async function lookOf(page, M) {
  return page.evaluate(({ names, prefixes }) => {
    const norm = s => { let t = s.replace(/\s+/g, " ").trim(); for (const n of names) t = t.split(n).join("<team>"); for (const x of prefixes) t = t.split(x).join(""); return t; };
    const vis = e => e && !e.hidden && getComputedStyle(e).display !== "none";
    return {
      headings: [...document.querySelectorAll("main h2, main h3")].map(e => `${(e.closest("main > [id]") || {}).id || ""}: ${norm(e.textContent)}`),
      nav: [...document.querySelectorAll("nav [data-view]")].filter(vis).map(e => `${e.dataset.view}: ${norm(e.textContent)}`),
      more: [...document.querySelectorAll("#sheet .mi")].filter(e => !e.hidden).map(e => `${e.dataset.go || e.id}: ${norm((e.querySelector("b") || e).textContent)}`),
      status: (() => { const e = document.querySelector("#about #build-status"); return e ? `${e.className}: ${norm(e.textContent)}` : "none"; })(),
      why: norm((document.querySelector("#about #build-why") || {}).textContent || ""),
      alerts: norm(document.getElementById("alerts").textContent),
      subtitle: norm(document.getElementById("subtitle").textContent),
      stale: document.getElementById("subtitle").classList.contains("stale"),
    };
  }, { names: M.names || [], prefixes: M.prefixes || [] });
}
async function sameLook(scheme, M) {
  for (const [vw, vh] of [[360, 640], [390, 664]]) {
    const ctx = await browser.newContext({ ...devices["iPhone 13"], viewport: { width: vw, height: vh }, colorScheme: scheme, timezoneId: "Africa/Johannesburg" });
    const page = await ctx.newPage();
    const tag = `${scheme}/${vw}/same-look`;
    page.on("pageerror", e => fail.push(`${tag}: JS error: ${e.message}`));
    const base = `http://127.0.0.1:${port}/`;
    const ready = () => page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"));
    await page.goto(base); await ready();
    const own = await lookOf(page, M);
    await page.goto(`${base}?team=${M.other.id}`); await ready();
    const oth = await lookOf(page, M);
    for (const k of Object.keys(own)) {
      const a = JSON.stringify(own[k]), b = JSON.stringify(oth[k]);
      if (a !== b) fail.push(`${tag}: ${k} differs from the owner's page: owner ${a.slice(0, 300)} vs team ${M.other.id} ${b.slice(0, 300)}`);
    }
    if (!own.headings.length || !own.nav.length || !own.more.length) fail.push(`${tag}: nothing to compare (${own.headings.length} headings, ${own.nav.length} tabs, ${own.more.length} menu items)`);
    await ctx.close();
  }
}
// expect.bsSame = {team: id}: the owner's page and ?team=<id>, from boards with the same build time, show the same
// build status, notices and header line (test_one_build_status_for_every_board), at 390x664, light.
async function sameStatusFlow(S) {
  const ctx = await browser.newContext({ ...devices["iPhone 13"], viewport: { width: 390, height: 664 }, colorScheme: "light", timezoneId: "Africa/Johannesburg" });
  const page = await ctx.newPage();
  const tag = `same-status`;
  page.on("pageerror", e => fail.push(`${tag}: JS error: ${e.message}`));
  const base = `http://127.0.0.1:${port}/`;
  const ready = () => page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"));
  const M = { names: S.names || [], prefixes: S.prefixes || [] };
  await page.goto(base); await ready();
  const own = await lookOf(page, M);
  await page.goto(`${base}?team=${S.team}`); await ready();
  const oth = await lookOf(page, M);
  for (const k of ["status", "why", "alerts", "subtitle", "stale"]) {
    if (JSON.stringify(own[k]) !== JSON.stringify(oth[k])) fail.push(`${tag}: ${k}: owner ${JSON.stringify(own[k])} vs team ${S.team} ${JSON.stringify(oth[k])}`);
  }
  if (await page.$("#stale")) fail.push(`${tag}: team ${S.team} shows an age notice`);
  console.log(`same-status: ${JSON.stringify({ owner: own.status, team: oth.status })}`);
  await ctx.close();
}

// The team picker (multi-user; data/teams.json + data/boards/{roster_id}.json). M = {n: teams,
//   owner/other: {id, name, starter}, stale: {id, name, days}, missing: {id, name}, records: bool, shots: dir,
//   names: every team name, prefixes: the fixture's player-name prefixes (sameLook takes them out)}.
// Default = the owner's board with no picker; More → Switch team (first, "Now: <team>"); switching shows
// that team's name and lineup and is remembered; the same look as the owner's (sameLook); a kept board's reason; a missing board's message and
// the list; ?pick lists every team and picking the owner's team clears the choice.
async function multiFlow(scheme, M) {
  const ctx = await browser.newContext({ ...devices["iPhone 13"], colorScheme: scheme, timezoneId: "Africa/Johannesburg" });
  const page = await ctx.newPage();
  const tag = `${scheme}/teams`;
  const missingUrl = `/data/boards/${M.missing.id}.json`;   // its 404 is expected
  page.on("pageerror", e => fail.push(`${tag}: JS error: ${e.message}`));
  page.on("console", m => { if (m.type() === "error" && !/sleepercdn\.com/.test(m.location().url || "") && !String((m.location() || {}).url || "").endsWith(missingUrl)) fail.push(`${tag}: console error: ${m.text()}`); });
  const base = `http://127.0.0.1:${port}/`;
  const ready = () => page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"));
  const shot = async name => { if (M.shots) await page.screenshot({ path: path.join(M.shots, `${name}_${scheme}.png`) }); };
  const sideways = async where => {
    const o = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    if (o > 1) fail.push(`${tag}/${where}: page scrolls sideways by ${o}px`);
  };
  const small = async where => {
    const t = await page.$$eval("#teams a.tm, #backbtn", els => els.filter(e => e.offsetParent !== null).map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim().slice(0, 24) || e.id, r.width, r.height]; })
      .filter(([, w, h]) => w < 44 || h < 44));
    for (const [x, w, h] of t) fail.push(`${tag}/${where}: "${x}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
  };
  const title = () => page.textContent("#title");
  const compare = () => page.$eval("#compare", e => e.textContent).catch(() => "");
  const stored = () => page.evaluate(() => { try { return localStorage.getItem("team"); } catch (e) { return "?"; } });
  const navShown = () => page.isVisible("nav");

  // 1. Default: the owner's board, no picker, and only board.json fetched (teams.json is lazy).
  const fetched = [];
  const onReq = r => fetched.push(new URL(r.url()).pathname);
  page.on("request", onReq);
  await page.goto(base); await ready();
  await page.waitForTimeout(300);
  page.off("request", onReq);
  const data = fetched.filter(u => u.startsWith("/data/"));
  if (data.join() !== "/data/board.json") fail.push(`${tag}: the owner's default load fetched ${data.join(", ") || "nothing"}, not just data/board.json`);
  if ((await title()) !== M.owner.name) fail.push(`${tag}: default title "${await title()}", not the owner's team`);
  if (await page.isVisible("#teams")) fail.push(`${tag}: the default page shows the team list`);
  if (!(await compare()).includes(M.owner.starter)) fail.push(`${tag}: the default lineup lacks ${M.owner.starter}`);
  await shot("week_owner");
  // 2. More: "Switch team" first with "Now: <team>"; the list marks the current team.
  await page.click("#morebtn");
  if ((await page.$eval("#sheet .mi:not([hidden])", e => e.id)) !== "mi-switch") fail.push(`${tag}: "Switch team" isn't first in More`);
  const now = (await page.textContent("#mi-switch")).replace(/\s+/g, " ");
  if (!now.includes(`Now: ${M.owner.name}`)) fail.push(`${tag}: Switch team says "${now.trim()}"`);
  await shot("more");
  await page.click("#mi-switch");
  await page.waitForSelector("#teams a.tm");
  const rows = await page.$$eval("#teams a.tm", els => els.length);
  if (rows !== M.n) fail.push(`${tag}: the switch list has ${rows} teams, not ${M.n}`);
  const cur = await page.$$eval('#teams a.tm[aria-current="true"]', els => els.map(e => e.textContent));
  if (cur.length !== 1 || !cur[0].includes(M.owner.name) || !cur[0].includes("Current")) fail.push(`${tag}: the switch list doesn't mark ${M.owner.name} as current`);
  if ((await title()) !== "Switch team") fail.push(`${tag}: the switch screen's title is "${await title()}"`);
  if (M.records && !(await page.$("#teams [data-rec]:not(:empty)"))) fail.push(`${tag}: the switch list shows no records`);
  await small("switch"); await sideways("switch"); await shot("switch");
  await page.click("#backbtn");
  if (await page.isVisible("#teams")) fail.push(`${tag}: Back doesn't leave the switch screen`);
  if ((await title()) !== M.owner.name) fail.push(`${tag}: after Back the title is "${await title()}"`);
  // 3. Switch to another team: its name and lineup, remembered on this device.
  await page.click("#morebtn"); await page.click("#mi-switch");
  await page.waitForSelector(`#teams a.tm[data-team="${M.other.id}"]`);
  await Promise.all([page.waitForNavigation(), page.click(`#teams a.tm[data-team="${M.other.id}"]`)]);
  await ready();
  if ((await title()) !== M.other.name) fail.push(`${tag}: after switching the title is "${await title()}", not ${M.other.name}`);
  const c2 = await compare();
  if (!c2.includes(M.other.starter) || c2.split(M.other.starter).join("").includes(M.owner.starter)) fail.push(`${tag}: after switching the lineup isn't ${M.other.name}'s`);
  if (String(await stored()) !== String(M.other.id)) fail.push(`${tag}: the choice isn't remembered (${await stored()})`);
  if ((await page.$eval("header", e => e.textContent)).includes(M.owner.name)) fail.push(`${tag}: ${M.other.name}'s header names the owner's team`);
  if (await page.$("#stale")) fail.push(`${tag}: another team's board shows an age notice of its own`);
  await page.click("#morebtn");
  if (!(await page.textContent("#mi-switch")).includes(M.other.name)) fail.push(`${tag}: More doesn't say "Now: ${M.other.name}"`);
  await page.click("#scrim", { position: { x: 20, y: 20 } });
  await sideways("other");
  await page.goto(base); await ready();
  if ((await title()) !== M.other.name) fail.push(`${tag}: the plain link doesn't open the remembered team`);
  // 4. Same look (board parity, owner 29 Dec 2026: "Other teams' boars should look the same as mine"): for the same
  //    fixture state and build time, ?team=<other> has the owner's headings, bottom bar, More menu and build status,
  //    at 360x640 and 390x664. Then a team that kept its last good board: no age notice of its own, the build status
  //    with the teams.json reason in words under it.
  await sameLook(scheme, M);
  await page.goto(`${base}?team=${M.stale.id}`); await ready();
  if ((await title()) !== M.stale.name) fail.push(`${tag}: ?team=${M.stale.id} shows "${await title()}"`);
  if (await page.$("#stale")) fail.push(`${tag}: a board that kept its last good copy shows an age notice of its own`);
  if (/ago$/.test(await page.textContent("#subtitle"))) fail.push(`${tag}: the header of a kept board says how old ("${await page.textContent("#subtitle")}")`);
  const why = await page.textContent("#about #build-why").catch(() => "");
  if (!why.includes("Its last update didn't finish.")) fail.push(`${tag}: a kept board's reason under the build status reads "${why}"`);
  const top = await page.$eval("#compare", e => e.getBoundingClientRect().top + window.scrollY).catch(() => 1e9);
  if (top > (await page.evaluate(() => window.innerHeight)) * 0.75) fail.push(`${tag}: on a kept board the lineup starts ${Math.round(top)}px down`);
  await sideways("stale"); await shot("week_stale");
  // 5. A team without a board: the message and the list, never the owner's board.
  await page.goto(`${base}?team=${M.missing.id}`); await page.waitForSelector("#noboard");
  if (!(await page.textContent("#noboard")).includes(M.missing.name)) fail.push(`${tag}: the missing-board message doesn't name ${M.missing.name}`);
  if ((await page.$$eval("#teams a.tm", els => els.length)) !== M.n) fail.push(`${tag}: the missing-board page doesn't list the teams`);
  if (await page.$("#compare")) fail.push(`${tag}: a missing board shows a lineup`);
  if (await navShown()) fail.push(`${tag}: a missing board shows the bottom bar`);
  if (M.records) await page.waitForSelector("#teams [data-rec]:not(:empty)", { timeout: 5000 }).catch(() => fail.push(`${tag}: the missing-board list shows no records`));
  await small("missing"); await sideways("missing"); await shot("missing");
  // 6. ?pick: the first-visit list; picking the owner's team opens his board and clears the choice.
  await page.goto(`${base}?pick`); await page.waitForSelector("#teams a.tm");
  if ((await title()) !== "Which team is yours?") fail.push(`${tag}: ?pick title "${await title()}"`);
  if (await navShown()) fail.push(`${tag}: the first-visit list shows the bottom bar`);
  if ((await page.$$eval("#teams a.tm", els => els.length)) !== M.n) fail.push(`${tag}: ?pick doesn't list ${M.n} teams`);
  if (!(await page.textContent("#teams")).includes("switch team later from More")) fail.push(`${tag}: ?pick lacks the switch-later note`);
  if (M.records) await page.waitForSelector("#teams [data-rec]:not(:empty)", { timeout: 5000 }).catch(() => fail.push(`${tag}: ?pick shows no records`));
  await small("pick"); await sideways("pick"); await shot("pick");
  await Promise.all([page.waitForNavigation(), page.click(`#teams a.tm[data-team="${M.owner.id}"]`)]);
  await ready();
  if ((await title()) !== M.owner.name) fail.push(`${tag}: picking the owner's team shows "${await title()}"`);
  if ((await stored()) !== null) fail.push(`${tag}: picking the owner's team leaves a stored choice (${await stored()})`);
  await ctx.close();
}
// Good stashes (owner, 24 Dec 2026: "Good stashes spacing is wrong"): each row in the Waivers row layout, padded
// inside the card (16px each side, the other lists' padding), the big number on the name's line and stated once,
// 44px+ rows with a divider between them; the line reads "<Lead>'s backup, if he sits" and never names the stash
// himself as the lead ("Robinson's backup" under Brian Robinson Jr. behind Bijan Robinson). Run on the open page.
const GS_SUFFIX = new Set(["jr", "sr", "ii", "iii", "iv", "v"]);
const gsLast = n => { const w = String(n || "").split(/\s+/).filter(x => x && !GS_SUFFIX.has(x.replace(/\./g, "").toLowerCase())); return w.length ? w[w.length - 1] : ""; };
// ---- Build status (owner, 28 Dec 2026: "Remove the warning from the main page and add it in the info tab at the top
// ... green ... Orange for a little behind and red for faaar behind"). The smoke's own twin of the page's rule, so a
// moved cut-off fails: board.build_due_utc (scripts/build_due.py) is when the schedule makes the next build; green
// while now <= due + 1 h, orange to due + 6 h, red beyond or when the field is missing or unreadable. The line is the
// first thing in How this works (role=status, a dot plus words, never colour alone), within the cap, its words at
// 4.5:1 and its dot at 3:1 against its own background; no view of the main page carries the old warning.
const BS_OK_H = 1, BS_FAR_H = 6;
const OLD_WARN = /update may have failed|Build time unknown/;
const bsWant = (b, now) => {
  const due = b && typeof b.build_due_utc === "string" ? Date.parse(b.build_due_utc) : NaN;
  const late = (now - due) / 3600000;
  return !isFinite(late) ? "bad" : late <= BS_OK_H ? "good" : late <= BS_FAR_H ? "warn" : "bad";
};
// The words carry the state without colour: the owner's "a little behind" / "far behind", then the build time in SAST.
const BS_WORDS = { good: /^Up to date$/, warn: /^A little behind · (\S.* SAST|build time unknown)$/, bad: /^Far behind · (\S.* SAST|build time unknown)$/ };
const lum = rgb => { const c = rgb.map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
async function buildStatusCheck(page, tag, b, want) {
  const got = await page.evaluate(() => {
    const el = document.querySelector("#about > :first-child");
    if (!el) return null;
    const rgb = s => (s.match(/[\d.]+/g) || []).slice(0, 4).map(Number);
    let bgEl = el, bg = rgb(getComputedStyle(el).backgroundColor);
    while (bgEl && (bg.length === 4 && bg[3] === 0)) { bgEl = bgEl.parentElement; bg = bgEl ? rgb(getComputedStyle(bgEl).backgroundColor) : [255, 255, 255]; }
    const dot = el.querySelector(".bdot");
    return { id: el.id, role: el.getAttribute("role"), cls: el.className, text: el.textContent.replace(/\s+/g, " ").trim(),
      color: rgb(getComputedStyle(el).color), bg: bg.slice(0, 3), dot: dot ? rgb(getComputedStyle(dot).backgroundColor).slice(0, 3) : null,
      dotHidden: dot ? dot.getAttribute("aria-hidden") : null, h: el.getBoundingClientRect().height, w: el.getBoundingClientRect().width,
      ...(() => {   // one line: the text's line boxes (distinct tops of a range over it) and the box's height vs one line
        const cs = getComputedStyle(el), texts = [...el.childNodes].filter(n => n.nodeType === 3);
        const rects = texts.flatMap(n => { const r = document.createRange(); r.selectNodeContents(n); return [...r.getClientRects()]; }).filter(r => r.width > 0 && r.height > 0);
        const lines = new Set(rects.map(r => Math.round(r.top))).size;
        const pad = parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom) + parseFloat(cs.borderTopWidth) + parseFloat(cs.borderBottomWidth);
        const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.4;
        const textW = texts.reduce((w, n) => { const r = document.createRange(); r.selectNodeContents(n); return w + r.getBoundingClientRect().width; }, 0);
        const inner = el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
        const used = textW + (dot ? dot.getBoundingClientRect().width + (parseFloat(cs.columnGap) || 0) : 0);
        return { lines, oneLineH: lh + pad, fontPx: parseFloat(cs.fontSize), spare: Math.round(inner - used), vw: window.innerWidth };
      })() };
  });
  if (!got || got.id !== "build-status") { fail.push(`${tag}: How this works doesn't start with the build status line (${got ? got.id || got.cls : "empty"})`); return; }
  const exp = want || bsWant(b, Date.now());
  const state = ["good", "warn", "bad"].find(s => got.cls.split(/\s+/).includes(s));
  if (state !== exp) fail.push(`${tag}: build status is "${state}" ("${got.text}"), expected "${exp}" (due ${b && b.build_due_utc})`);
  // expect.bsWordsAny (test_build_status_breaks only): skip the words pattern so the one-line check alone must catch a break
  if (!expect.bsWordsAny && !BS_WORDS[exp].test(got.text)) fail.push(`${tag}: build status words "${got.text}" don't say "${exp}"`);
  if (got.role !== "status") fail.push(`${tag}: the build status line has no role=status`);
  if (!got.dot || got.dotHidden !== "true") fail.push(`${tag}: the build status line has no aria-hidden dot`);
  // one line at every width (360 and 390 px): taller than line-height plus padding, or two line boxes, fails
  if (got.lines > 1 || got.h > got.oneLineH + 1) fail.push(`${tag}: the build status line is taller than one line at ${got.vw}px (${got.lines} lines, ${got.h.toFixed(1)}px vs ${got.oneLineH.toFixed(1)}px): "${got.text}"`);
  if (got.fontPx !== 13) fail.push(`${tag}: the build status line is ${got.fontPx}px, not 13px`);
  if (got.text.length > 140 || (got.text.match(/[.!?](\s|$)/g) || []).length > 2) fail.push(`${tag}: the build status line is over the cap: "${got.text}"`);
  const tr = ratio(got.color.slice(0, 3), got.bg), dr = got.dot ? ratio(got.dot, got.bg) : 0;
  if (tr < 4.5) fail.push(`${tag}: build status words at ${tr.toFixed(2)}:1, under 4.5:1`);
  if (dr < 3) fail.push(`${tag}: build status dot at ${dr.toFixed(2)}:1, under 3:1`);
  return { state, text: got.text, text_ratio: +tr.toFixed(2), dot_ratio: +dr.toFixed(2), width: got.vw, lines: got.lines, spare_px: got.spare };
}
// The main page's views (This week, Waivers, Start/Sit, Wrap, League, Trades) never carry the old warning.
async function noOldWarning(page, tag) {
  const t = await page.evaluate(() => document.querySelector("main").innerText.replace(/\s+/g, " "));
  if (OLD_WARN.test(t)) fail.push(`${tag}: the main page still shows "${t.match(OLD_WARN)[0]}"`);
}
// expect.buildStatus = {want: "good"|"warn"|"bad", shots: dir, colour: name}: a quick flow, both themes: every main
// view without the old warning, then How this works' first line (screenshot status-<colour>-<theme>-<width>.png).
// Both phone widths (360x640, 390x664), both themes; the line must stay one line at each.
async function buildStatusFlow(B) {
  for (const [vw, vh] of [[360, 640], [390, 664]]) for (const scheme of ["light", "dark"]) {
    const ctx = await browser.newContext({ ...devices["iPhone 13"], viewport: { width: vw, height: vh }, colorScheme: scheme, timezoneId: "Africa/Johannesburg" });
    const page = await ctx.newPage();
    const tag = `${scheme}/${vw}/build-status`;
    page.on("pageerror", e => fail.push(`${tag}: JS error: ${e.message}`));
    await page.goto(`http://127.0.0.1:${port}/`);
    await page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"));
    for (const v of ["week", "waivers", "startsit", "wrap", "league", "trades"]) {
      if (await page.isVisible(`nav [data-view="${v}"]`)) await page.click(`nav [data-view="${v}"]`);
      else if (await page.$(`#sheet [data-go="${v}"]:not([hidden])`)) { await page.click("#morebtn"); await page.click(`#sheet [data-go="${v}"]`); }
      else continue;
      await page.waitForFunction(id => !document.getElementById(id).hidden, v, { timeout: 3000 }).catch(() => {});
      await noOldWarning(page, `${tag}/${v}`);
    }
    await page.click("#infobtn");
    await page.waitForFunction(() => !document.getElementById("about").hidden);
    await page.evaluate(() => window.scrollTo(0, 0));
    const r = await buildStatusCheck(page, tag, board, B.want);
    const o = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    if (o > 1) fail.push(`${tag}: page scrolls sideways by ${o}px`);
    if (r) console.log(`build-status ${scheme} ${vw}: ${JSON.stringify(r)}`);
    if (B.shots) await page.screenshot({ path: path.join(B.shots, `status-${B.colour || (r && r.state)}-${scheme}-${vw}.png`) });
    await ctx.close();
  }
}

async function goodStashCheck(page, tag, B) {
  const GS = (((B || {}).waivers || {}).good_stashes || []).filter(Boolean).slice(0, 5);
  const rows = await page.evaluate(() => {
    const card = [...document.querySelectorAll("#waivers details.fold")].find(d => /^Good stashes/.test((d.querySelector("summary") || {}).textContent || ""));
    if (!card) return null;
    const was = card.open; card.open = true; const cb = card.getBoundingClientRect();
    const out = [...card.querySelectorAll(".fbody .row")].map(r => {
      const b = r.getBoundingClientRect(), n = r.querySelector(".n"), num = r.querySelector(".pts b");
      const nb = n ? n.getBoundingClientRect() : null, mb = num ? num.getBoundingClientRect() : null;
      return { name: n ? n.textContent.trim() : "", num: num ? num.textContent.trim() : "", text: r.textContent.replace(/\s+/g, " ").trim(), h: b.height,
        padL: nb ? nb.left - cb.left : 0, padR: mb ? cb.right - mb.right : 0, same: !!(nb && mb && mb.top < nb.bottom && mb.bottom > nb.top),
        border: parseFloat(getComputedStyle(r).borderTopWidth) || 0 };
    });
    card.open = was;   // measured, then left as the page had it (the later checks see the page as a user does)
    return out;
  });
  if (!GS.length) { if (rows && rows.length) fail.push(`${tag}: Good stashes rows with no good_stashes on the board`); return; }
  if (!rows) { fail.push(`${tag}: no Good stashes card for ${GS.length} row(s)`); return; }
  if (rows.length !== GS.length) fail.push(`${tag}: Good stashes shows ${rows.length} rows for ${GS.length}`);
  rows.forEach((r, i) => {
    const say = `${tag}: Good stashes row ${r.name || i}`;
    if (!r.num) { fail.push(`${say} has no number`); return; }
    const times = r.text.split(r.num).length - 1;
    if (times !== 1) fail.push(`${say} states its number ${r.num} ${times} times ("${r.text.slice(0, 90)}")`);
    if (!r.same) fail.push(`${say}: the number sits off the name's line`);
    if (r.h < 44) fail.push(`${say} is ${Math.round(r.h)}px tall`);
    if (r.padL < 8 || r.padR < 8) fail.push(`${say} sits against the card edge (left ${Math.round(r.padL)}px, right ${Math.round(r.padR)}px)`);
    if (i > 0 && !(r.border > 0)) fail.push(`${say} has no divider above it`);
    const m = r.text.match(/(?:^|· )([^·]+?)'s backup, if he sits/);
    if (!m) fail.push(`${say} doesn't read "<Lead>'s backup, if he sits" ("${r.text.slice(0, 90)}")`);
    else if (m[1].trim() === gsLast(r.name)) fail.push(`${say} names himself as the lead ("${m[1].trim()}'s backup")`);
  });
}
// Teammate out (waivers.mate_out; owner, 24 Dec 2026): folded and closed, right after Players to gamble on, titled
// "Teammate out (N)"; each row in the Good stashes layout (same classes, same computed padding and grid), the number
// stated once on the name's line and none after his kickoff; no "start", "slot" or "if he plays"; each line within the
// cap; 44px rows; nobody both here and in Players to gamble on; no card without rows. Run on the open page.
async function mateOutCheck(page, tag, B) {
  const MO = (((B || {}).waivers || {}).mate_out || []).filter(Boolean);
  const got = await page.evaluate(() => {
    const card = document.getElementById("mateout");
    if (!card) return null;
    const sib = card.previousElementSibling, open0 = card.open;
    card.open = true; const cb = card.getBoundingClientRect();
    const gs = [...document.querySelectorAll("#waivers details.fold")].find(d => /^Good stashes/.test((d.querySelector("summary") || {}).textContent || ""));
    let gsRow = null;
    if (gs) { const was = gs.open; gs.open = true; const r = gs.querySelector(".fbody .row"); if (r) { const cs = getComputedStyle(r);
      gsRow = { cls: r.className, pad: [cs.paddingTop, cs.paddingRight, cs.paddingBottom, cs.paddingLeft].join(" "), grid: cs.gridTemplateColumns.split(" ").length, disp: cs.display }; } gs.open = was; }
    const rows = [...card.querySelectorAll(".fbody .row")].map(r => {
      const b = r.getBoundingClientRect(), n = r.querySelector(".n"), num = r.querySelector(".pts b"), cs = getComputedStyle(r);
      const nb = n ? n.getBoundingClientRect() : null, mb = num ? num.getBoundingClientRect() : null;
      return { id: r.dataset.mateout, name: n ? n.textContent.trim() : "", num: num ? num.textContent.trim() : "",
        line: (r.querySelector(".meta") || {}).textContent || "", text: r.textContent.replace(/\s+/g, " ").trim(), h: b.height,
        cls: r.className, pad: [cs.paddingTop, cs.paddingRight, cs.paddingBottom, cs.paddingLeft].join(" "), grid: cs.gridTemplateColumns.split(" ").length, disp: cs.display,
        padL: nb ? nb.left - cb.left : 0, same: !mb || !!(nb && mb.top < nb.bottom && mb.bottom > nb.top) };
    });
    card.open = open0;
    const spikes = [...document.querySelectorAll("#spikes [data-pid]")].map(e => e.dataset.pid);
    return { open: open0, after: sib ? sib.id : "", title: (card.querySelector("summary h2") || {}).textContent || "", card: card.textContent, rows, gsRow, spikes };
  });
  if (!MO.length) { if (got) fail.push(`${tag}: a Teammate out card with no waivers.mate_out rows`); return; }
  if (!got) { fail.push(`${tag}: no Teammate out card for ${MO.length} row(s)`); return; }
  const say = `${tag}: Teammate out`;
  if (got.open) fail.push(`${say} is open by default`);
  if (got.after !== "spikes") fail.push(`${say} sits after #${got.after || "?"}, not Players to gamble on`);
  if (got.title !== `Teammate out (${MO.length})`) fail.push(`${say} is titled "${got.title}"`);
  if (/\bstart/i.test(got.card)) fail.push(`${say} says "start"`);
  if (/\bslot\b/i.test(got.card) || /if he plays/i.test(got.card)) fail.push(`${say} says "slot" or "if he plays"`);
  if (got.rows.length !== MO.length) fail.push(`${say} shows ${got.rows.length} rows for ${MO.length}`);
  const both = got.rows.filter(r => got.spikes.includes(r.id));
  if (both.length) fail.push(`${say}: ${both.map(r => r.name).join(", ")} also in Players to gamble on`);
  got.rows.forEach((r, i) => {
    const s2 = `${say} row ${r.name || i}`;
    if (r.cls !== "row static noslot") fail.push(`${s2} has classes "${r.cls}", not the Good stashes row's`);
    if (got.gsRow && (r.pad !== got.gsRow.pad || r.grid !== got.gsRow.grid || r.disp !== got.gsRow.disp)) fail.push(`${s2}: padding/grid ${r.pad} ${r.grid} differs from a Good stashes row's ${got.gsRow.pad} ${got.gsRow.grid}`);
    if (r.h < 44) fail.push(`${s2} is ${Math.round(r.h)}px tall`);
    if (r.padL < 8) fail.push(`${s2} sits against the card edge`);
    if (!r.same) fail.push(`${s2}: the number sits off the name's line`);
    const line = r.line.trim(), sents = line.split(/[.!?](\s|$)/).filter(x => x && x.trim()).length;
    if (line.length > 140 || sents > 2) fail.push(`${s2}: line over the cap ("${line.slice(0, 90)}")`);
    const x = MO.find(m => String(m.player_id) === String(r.id)) || {};
    if (x.this_week_played === true && r.num) fail.push(`${s2} shows a number after his kickoff`);
    if (x.this_week_played === false && !x.kickoff_utc && typeof x.this_week === "number" && !r.num) fail.push(`${s2} has no number`);
    if (r.num) { const times = r.text.split(r.num).length - 1; if (times !== 1) fail.push(`${s2} states its number ${r.num} ${times} times`); }
  });
}
// Your lineup starts on the first screen for every team's board and on a small phone, not only for the
// owner's at iPhone width (review, 2 Dec 2026: five teams' boards had it 507px down, under three
// suggestions). Each board is served as data/board.json, so an old one carries its age warning too.
async function firstScreen(F) {
  for (const [w, h] of F.sizes || [[360, 640], [390, 664]]) {
    for (const rel of F.boards || ["board.json"]) {
      const tag = `first screen/${rel} at ${w}×${h}`;
      const body = fs.readFileSync(path.join(root, "data", rel));
      const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, timezoneId: "Africa/Johannesburg" });
      const page = await ctx.newPage();
      page.on("pageerror", e => fail.push(`${tag}: JS error: ${e.message}`));
      await page.route("**/data/board.json*", r => r.fulfill({ status: 200, contentType: "application/json", body }));
      await page.goto(`http://127.0.0.1:${port}/`);
      await page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"));
      const top = await page.$eval("#compare", e => e.getBoundingClientRect().top + window.scrollY).catch(() => null);
      if (top === null) fail.push(`${tag}: no lineup (#compare)`);
      else if (top > h * 0.75) fail.push(`${tag}: #compare starts ${Math.round(top)}px down, below the first screen (${h}px)`);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (overflow > 1) fail.push(`${tag}: page scrolls sideways by ${overflow}px`);
      {   // Good stashes at each size (owner, 24 Dec 2026)
        const B = JSON.parse(body);
        if (((B.waivers || {}).good_stashes || []).length) {
          await page.evaluate(() => { location.hash = "#/waivers"; });
          await page.waitForTimeout(150);
          await goodStashCheck(page, tag, B);
        }
        if (B.waivers) {   // Teammate out (owner, 24 Dec 2026): rows or none; the view is put back for the checks below
          const was = await page.evaluate(() => location.hash);
          await page.evaluate(() => { location.hash = "#/waivers"; });
          await page.waitForTimeout(150);
          await mateOutCheck(page, tag, B);
          await page.evaluate(h => { location.hash = h; }, was);
          await page.waitForTimeout(150);
        }
      }
      // Lineup rows (owner, 4 Dec 2026): the opponent on the name's line, long names truncated; no chevron.
      const wrapped = await page.$$eval("#compare details.row > summary .nm", els => els.map(nm => {
        const n = nm.querySelector(".n"), o = nm.querySelector(".opp");
        if (!n || !o) return null;
        const a = n.getBoundingClientRect(), b = o.getBoundingClientRect();
        return Math.abs((a.top + a.bottom) / 2 - (b.top + b.bottom) / 2) > 4 || b.right > nm.getBoundingClientRect().right + 1 ? n.textContent : null;
      }).filter(Boolean));
      for (const n of wrapped) fail.push(`${tag}: ${n}'s opponent isn't on his name's line`);
      const chev = await page.$$eval("#compare details.row .chev", els => els.length);
      if (chev) fail.push(`${tag}: ${chev} lineup rows still have a chevron`);
      // Suggestions: all of them show, with no "more" control, unless the lineup would then start below
      // the first screen; only then the first shows and "N more" (44px or more) opens the rest.
      // F.folded (true or false): what this board must do.
      const sgs = () => page.$$eval("#week > #sugg-week", els => els.map(e => ({ n: e.querySelectorAll("details.sg").length,
        shown: [...e.querySelectorAll("details.sg")].filter(d => d.offsetParent !== null).length,
        more: [...e.querySelectorAll(".sg-more")].filter(b => b.offsetParent !== null).map(b => { const r = b.getBoundingClientRect(); return [b.textContent.trim(), r.width, r.height]; }) }))[0] || null);
      const sg = await sgs(), folded = !!sg && sg.more.length > 0;
      console.log(`${tag}: #compare ${top === null ? "missing" : Math.round(top) + "px"} (limit ${h * 0.75}px), ${sg ? `${sg.shown} of ${sg.n} suggestions showing${folded ? `, "${sg.more[0][0]}"` : ""}` : "no suggestions"}`);
      if (F.folded !== undefined && folded !== F.folded) fail.push(`${tag}: suggestions ${folded ? "folded" : "not folded"}, expected ${F.folded ? "the first and a \"more\" control" : "all showing and no \"more\" control"}`);
      if (sg && !folded && sg.shown !== sg.n) fail.push(`${tag}: ${sg.shown} of ${sg.n} suggestions show with no "more" control`);
      if (F.shots) await page.screenshot({ path: path.join(F.shots, `${rel.replace(/[^A-Za-z0-9]+/g, "_")}_${w}x${h}.png`) });
      if (folded) {
        if (sg.shown !== 1 || sg.more[0][0] !== `${sg.n - 1} more`) fail.push(`${tag}: ${sg.shown} of ${sg.n} suggestions show beside "${sg.more[0][0]}"`);
        if (sg.more[0][1] < 44 || sg.more[0][2] < 44) fail.push(`${tag}: the suggestions' "more" control is under 44px`);
        await page.click("#sugg-week .sg-more");
        const open = await sgs(), all = await page.$eval("#compare", e => e.getBoundingClientRect().top + window.scrollY).catch(() => null);
        if (open.shown !== sg.n) fail.push(`${tag}: "more" opens ${open.shown} of ${sg.n} suggestions`);
        if (all !== null && all <= h * 0.75) fail.push(`${tag}: suggestions folded though #compare starts ${Math.round(all)}px down with all ${sg.n} showing, on the first screen`);
      }
      await ctx.close();
    }
  }
}
// Start/Sit (owner, 14 Dec 2026: "any two players can be selected and one is lit green to show you should start him";
// "No preselected players"; "same timing as 'this week'"). The tab is in the bar, Trades is in More and its old hash
// still opens it; the view opens with both halves empty (also after a reload: nothing is remembered); the chooser
// searches every row (accents, team, position chips, at most 50 shown, 44px targets); two players chosen light
// exactly one half green with "Start" (the other "Sit"), or none: equal, no number, ruled out loses, no shared slot.
// expect.startSit = {"pairs": [{"a": id, "b": id, "win": "a"|"b"|null, "notes": [...], "aText": [...], "bText": [...]}]}
const isNum0 = x => typeof x === "number" && isFinite(x);
// Each row is the player's next game still to play (owner, 14 Dec 2026: "These matchups have passed already ... This
// should never happen"). A row whose game this week is over (the build moved it: wk; or it ended after the build: a
// kickoff after generated_at and 4 hours gone, or a kicked-off row 4 hours on) must never show that game as the matchup.
// Final follow-up R3: a team in board.clock.unconfirmed is held confirm_wait_h more at this week's kickoff.
const SS_GAME_MS = 4 * 3600e3;
function ssHoldMs(R, ko) {
  const c = board.clock || {}, k = (c.kickoffs || {})[R.t];
  return (c.unconfirmed || []).map(String).includes(String(R.t)) && k && Date.parse(k) === ko && +c.confirm_wait_h > 0 ? +c.confirm_wait_h * 3600e3 : 0;
}
function ssOver(S, R) {
  if (R.wk != null) return R.wk !== S.week;
  const g = (S.g || {})[R.t], ko = g && Date.parse(g.ko), built = Date.parse(board.generated_at);
  return !!g && isFinite(ko) && ko + SS_GAME_MS + ssHoldMs(R, ko) <= Date.now() && (!!R.lk || !(ko <= built));
}
const ssMatch = op => !op ? "" : String(op).startsWith("@") ? String(op) : "vs " + op;
const ssEffV = (S, R) => R.wk == null && ssOver(S, R) ? (R.nx ? R.nx.v : null) : R.v;
async function startSitFlow(page, scheme, hasTrades) {
  const tag = `${scheme}/startsit`, S = board.start_sit, X = expect.startSit || {};
  const sideways = async where => {
    const o = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    if (o > 1) fail.push(`${tag}/${where}: page scrolls sideways by ${o}px`);
  };
  const small = async (where, sel) => {
    const t = await page.$$eval(sel, els => els.filter(e => e.offsetParent !== null).map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim().slice(0, 24) || e.id, r.width, r.height]; }).filter(([, w, h]) => w < 44 || h < 44));
    for (const [x, w, h] of t) fail.push(`${tag}/${where}: "${x}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
  };
  // The old Trades link still opens it, from More.
  if (hasTrades) {
    await page.evaluate(() => { location.hash = "#trades"; });
    await page.waitForFunction(() => !document.getElementById("trades").hidden).catch(() => fail.push(`${tag}: #trades doesn't open Trades`));
    if (!(await page.getAttribute("#morebtn", "aria-current"))) fail.push(`${tag}: Trades doesn't light More`);
  }
  await page.click('nav [data-view="startsit"]');
  await page.waitForFunction(() => !document.getElementById("startsit").hidden);
  const ssOpenText = (await page.textContent("#startsit")).replace(/\s+/g, " ");
  for (const n of ["lit green", "Spread and total are our estimate", "chance to play times"]) if (ssOpenText.includes(n)) fail.push(`${tag}: the view explains itself ("${n}")`);
  if (!(await page.evaluate(() => location.hash)).endsWith("startsit")) fail.push(`${tag}: the hash isn't #/startsit`);
  if (await page.getAttribute("#morebtn", "aria-current")) fail.push(`${tag}: Start/Sit lights More`);
  const usable = S && Array.isArray(S.rows) && S.rows.length && S.week === board.week;
  const txt0 = await page.textContent("#startsit");
  if (!usable) {
    if (!txt0.includes("Start/Sit isn't available on this board yet")) fail.push(`${tag}: no plain message for a missing section ("${txt0.trim().slice(0, 60)}")`);
    if (await page.$("#startsit .ss-half")) fail.push(`${tag}: halves shown without a usable start_sit section`);
    return;
  }
  // Empty on load.
  const empty = async where => {
    const h = await page.$$eval("#startsit .ss-half", els => els.map(e => ({ empty: e.dataset.empty === "1", id: e.dataset.id || null, svg: !!e.querySelector("svg"), t: e.textContent.replace(/\s+/g, " ").trim(), win: e.classList.contains("win") })));
    if (h.length !== 2) fail.push(`${tag}/${where}: ${h.length} halves, expected 2`);
    h.forEach((x, i) => {
      if (!x.empty || x.id) fail.push(`${tag}/${where}: half ${i + 1} is preselected (${x.id})`);
      if (!x.svg) fail.push(`${tag}/${where}: half ${i + 1} has no placeholder`);
      if (!x.t.includes(`Player ${i + 1}`.toUpperCase()) && !x.t.toLowerCase().includes(`player ${i + 1}`)) fail.push(`${tag}/${where}: half ${i + 1} has no "Player ${i + 1}" label`);
      if (!x.t.includes("Tap to Choose")) fail.push(`${tag}/${where}: half ${i + 1} has no "Tap to Choose"`);
      if (x.win) fail.push(`${tag}/${where}: half ${i + 1} is lit green with nothing chosen`);
    });
    if (await page.$("#startsit img")) fail.push(`${tag}/${where}: an image on the view (placeholders are inline SVG)`);
  };
  await empty("empty");
  await small("empty", "#startsit button, #startsit a");
  await sideways("empty");
  // The chooser.
  const rows = S.rows, fold = x => x.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  await page.click('#startsit [data-pick="a"]');
  if (!(await page.isVisible("#ssp"))) fail.push(`${tag}: Tap to Choose doesn't open the chooser`);
  await small("chooser", "#ssp button");
  const qh = await page.$eval("#ssp-q", e => e.getBoundingClientRect().height);
  if (qh < 44) fail.push(`${tag}/chooser: the search box is ${Math.round(qh)}px high, under 44px`);
  const count = () => page.$$eval("#ssp .ssp-r", e => e.length);
  const n0 = await count();
  if (n0 !== Math.min(50, rows.length)) fail.push(`${tag}/chooser: ${n0} results with nothing typed, expected ${Math.min(50, rows.length)}`);
  const chips = await page.$$eval("#ssp-c button", e => e.map(b => b.textContent));
  if (chips.join(",") !== "All,QB,RB,WR,TE,K,DEF") fail.push(`${tag}/chooser: position chips ${chips.join(",")}`);
  await page.fill("#ssp-q", "zzqqxx");
  if ((await count()) !== 0 || !(await page.textContent("#ssp-l")).includes("No player matches")) fail.push(`${tag}/chooser: a search with no match doesn't say so`);
  const fancy = rows.find(r => fold(r.n) !== r.n.toLowerCase() || /[.'-]/.test(r.n));
  if (fancy) {
    await page.fill("#ssp-q", fold(fancy.n).replace(/[.'-]/g, " "));
    const names = await page.$$eval("#ssp .ssp-r b", e => e.map(b => b.textContent));
    if (!names.includes(fancy.n)) fail.push(`${tag}/chooser: typing "${fold(fancy.n)}" doesn't find ${fancy.n}`);
  }
  const wr = rows.find(r => r.t && r.p);
  if (wr) {
    await page.fill("#ssp-q", wr.t.toLowerCase());
    const ids = await page.$$eval("#ssp .ssp-r", e => e.map(b => b.dataset.id));
    if (!ids.includes(String(wr.id))) fail.push(`${tag}/chooser: searching the team "${wr.t}" doesn't find ${wr.n}`);
    await page.fill("#ssp-q", "");
    await page.click(`#ssp-c [data-pos="${wr.p}"]`);
    const pos = await page.$$eval("#ssp .ssp-r .pos", e => e.map(b => b.textContent));
    if (!pos.length || pos.some(x => x !== wr.p)) fail.push(`${tag}/chooser: the ${wr.p} chip shows ${[...new Set(pos)].join(",")}`);
  }
  // The chooser never offers a game that is over as the matchup; a later week's game says its week.
  for (const R of rows.filter(r => ssOver(S, r)).slice(0, 12)) {
    await page.fill("#ssp-q", R.n);
    await page.click('#ssp-c [data-pos="All"]');
    const m = await page.$eval(`#ssp .ssp-r[data-id="${String(R.id).replace(/"/g, "")}"] .meta`, e => e.textContent).catch(() => null);
    if (m == null) { fail.push(`${tag}/chooser: ${R.n} isn't offered`); continue; }
    const old = ssMatch(((S.g || {})[R.t] || {}).op), nxt = ssMatch(((S.gn || {})[R.t] || {}).op);
    if (old && old !== nxt && m.includes(old)) fail.push(`${tag}/chooser: ${R.n} is offered against ${old}, a game that is over ("${m.trim()}")`);
    if ((S.gn || {})[R.t] && !m.includes(`Week ${S.wn}`)) fail.push(`${tag}/chooser: ${R.n}'s next game doesn't say Week ${S.wn} ("${m.trim()}")`);
  }
  await page.fill("#ssp-q", "");
  await page.keyboard.press("Escape");
  if (await page.isVisible("#ssp")) fail.push(`${tag}: Escape doesn't close the chooser`);
  await empty("after closing");
  // Choose by typing the name, tapping the row with that id.
  const choose = async (side, id) => {
    const r = rows.find(x => String(x.id) === String(id));
    await page.click(`#startsit [data-pick="${side}"]`);
    await page.fill("#ssp-q", r.n);
    await page.click(`#ssp .ssp-r[data-id="${String(id).replace(/"/g, "")}"]`);
    if (await page.isVisible("#ssp")) fail.push(`${tag}: the chooser stays open after a pick`);
    return r;
  };
  for (const pr of X.pairs || []) {
    await page.evaluate(() => { SS.a = SS.b = null; ssDraw(); });   // a fresh pair (the same player can't sit in both halves)
    const A = await choose("a", pr.a), B = await choose("b", pr.b), lbl = `${A.n} v ${B.n}`;
    const half = side => page.$eval(`#startsit .ss-half[data-side="${side}"]`, e => ({ t: e.textContent.replace(/\s+/g, " ").trim(), win: e.classList.contains("win"), tag: (e.querySelector(".ss-tag") || {}).textContent || "", id: e.dataset.id }));
    const ha = await half("a"), hb = await half("b");
    if (ha.id !== String(A.id) || hb.id !== String(B.id)) fail.push(`${tag}/${lbl}: halves hold ${ha.id}, ${hb.id}`);
    const greens = await page.$$eval("#startsit .ss-half.win", e => e.length);
    if (greens !== (pr.win ? 1 : 0)) fail.push(`${tag}/${lbl}: ${greens} halves lit green, expected ${pr.win ? 1 : 0}`);
    if (pr.win) {
      const w = pr.win === "a" ? ha : hb, l = pr.win === "a" ? hb : ha;
      if (!w.win || w.tag !== "Start") fail.push(`${tag}/${lbl}: the winner isn't lit green with "Start" (${w.tag})`);
      if (l.win || l.tag !== "Sit") fail.push(`${tag}/${lbl}: the other half isn't neutral with "Sit" (${l.tag})`);
      // The winner's whole column is green: header solid, cells tinted; the other column's header is neutral (owner, 16 Dec).
      const gc = await page.$eval(`#startsit .ss-half.win`, e => ({ col: getComputedStyle(e).backgroundColor, head: getComputedStyle(e.querySelector(".ss-head")).backgroundColor }));
      const lh = await page.$eval(`#startsit .ss-half:not(.win).filled .ss-head`, e => getComputedStyle(e).backgroundColor).catch(() => null);
      if (!gc.col || /rgba\(0, 0, 0, 0\)/.test(gc.col) || !gc.head || /rgba\(0, 0, 0, 0\)/.test(gc.head)) fail.push(`${tag}/${lbl}: the green column has no fill (${JSON.stringify(gc)})`);
      if (lh && lh === gc.head) fail.push(`${tag}/${lbl}: the losing header is the winner's colour`);
      if (!gc || /^none/.test(gc)) fail.push(`${tag}/${lbl}: the green half has no outline or fill`);
    } else if (ha.tag === "Start" || hb.tag === "Start" || ha.tag === "Sit" || hb.tag === "Sit") fail.push(`${tag}/${lbl}: a Start/Sit label with no pick (${ha.tag}, ${hb.tag})`);
    const vt = await page.textContent("#startsit .ss-verdict");
    // No method note under the halves (owner, 24 Dec 2026: "Remove the explanation below. The "week 16" things. KISS").
    const sv = (await page.textContent("#startsit")).replace(/\s+/g, " ");
    for (const n of ["lit green", "Spread and total are our estimate", "chance to play times"]) if (sv.includes(n)) fail.push(`${tag}/${lbl}: the view explains itself again ("${n}")`);
    for (const n of pr.notes || []) if (!vt.includes(n)) fail.push(`${tag}/${lbl}: the verdict lacks "${n}" (${vt.trim()})`);
    for (const n of pr.notNotes || []) if (vt.includes(n)) fail.push(`${tag}/${lbl}: the verdict says "${n}"`);
    if (!pr.notes && !pr.notNotes && vt.trim()) fail.push(`${tag}/${lbl}: a note under a plain pick: "${vt.trim()}"`);
    for (const n of pr.aText || []) if (!ha.t.includes(n)) fail.push(`${tag}/${lbl}: the first half lacks "${n}" (${ha.t})`);
    for (const n of pr.bText || []) if (!hb.t.includes(n)) fail.push(`${tag}/${lbl}: the second half lacks "${n}" (${hb.t})`);
    for (const n of pr.aNotText || []) if (ha.t.includes(n)) fail.push(`${tag}/${lbl}: the first half says "${n}" (${ha.t})`);
    for (const n of pr.bNotText || []) if (hb.t.includes(n)) fail.push(`${tag}/${lbl}: the second half says "${n}" (${hb.t})`);
    // No kickoff date or time in a half (owner, 14 Dec 2026): the game's context is the script, total, weather and usage.
    for (const [R, H] of [[A, ha], [B, hb]]) {
      if (/\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b|\b\d{1,2}:\d{2}\b|SAST|\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b/.test(H.t)) fail.push(`${tag}/${lbl}: ${R.n}'s half shows a kickoff date or time (${H.t})`);
      const g = ((ssOver(S, R) ? S.gn : S.g) || {})[R.t] || {};
      if (ssEffV(S, R) != null && isNum0(g.spr) && !(await page.$(`#startsit .ss-half[data-id="${String(R.id)}"] .ss-row[data-k="line"]`))) fail.push(`${tag}/${lbl}: ${R.n}'s column has no Matchup table rows`);
    }
    const nl = await page.$$eval("#startsit .ss-half.filled", e => e.map(h => h.querySelectorAll(".ss-row").length));
    if (nl.length === 2 && nl[0] !== nl[1]) fail.push(`${tag}/${lbl}: the columns' table rows don't line up (${nl.join(" v ")})`);
    const ys = await page.$$eval("#startsit .ss-half.filled", e => e.map(h => [...h.querySelectorAll(".ss-row, .ss-band")].map(c => Math.round(c.getBoundingClientRect().top))));
    if (ys.length === 2 && ys[0].some((y, i) => Math.abs(y - ys[1][i]) > 1)) fail.push(`${tag}/${lbl}: the table rows start at different heights (${ys.map(y => y.join(",")).join(" v ")})`);
    if (ys.length === 2 && ys[0].length && !(await page.textContent("#startsit")).includes("Matchup")) fail.push(`${tag}/${lbl}: the table has no Matchup band`);
    // Each number once: a half's own number shows one time (his next game's, when this week's is over).
    // A player in doubt reads as on his lineup row: his healthy number with the asterisk (the page's ssShown), once.
    for (const [R, H] of [[A, ha], [B, hb]]) { const v0 = ssEffV(S, R); if (typeof v0 === "number" && !R.lk && !R.why) {
      const dbt = !!R.d && typeof R.h === "number" && v0 === R.v, v = dbt ? R.h : v0;
      const k = (H.t.match(new RegExp(`(?<![\\d.])${v.toFixed(1).replace(".", "\\.")}${dbt ? "\\*" : ""}(?![\\d.])`, "g")) || []).length;
      if (k !== 1) fail.push(`${tag}/${lbl}: ${R.n}'s number ${v.toFixed(1)}${dbt ? "*" : ""} shows ${k} times`);
    } }
    // A game that is over is never the matchup in a half; his next game says its week; two weeks say so in one line.
    for (const [R, H] of [[A, ha], [B, hb]]) if (ssOver(S, R)) {
      const old = ssMatch(((S.g || {})[R.t] || {}).op), nxt = ssMatch(((S.gn || {})[R.t] || {}).op);
      if (old && old !== nxt && H.t.includes(old)) fail.push(`${tag}/${lbl}: ${R.n}'s half shows ${old}, a game that is over`);
      if ((S.gn || {})[R.t] && !H.t.includes(`Week ${S.wn}`)) fail.push(`${tag}/${lbl}: ${R.n}'s half doesn't say Week ${S.wn}`);
      if (/Final|Game on/.test(H.t)) fail.push(`${tag}/${lbl}: ${R.n}'s half shows this week's game state`);
    }
    if (ssOver(S, A) !== ssOver(S, B) && [A, B].every(R => ssEffV(S, R) != null) && !vt.includes("Different weeks")) fail.push(`${tag}/${lbl}: two weeks compared with no "Different weeks" line`);
    await small(lbl, "#startsit button");
    await sideways(lbl);
    const all = await page.textContent("#startsit");
    if (SLEEPER.test(all)) fail.push(`${tag}/${lbl}: shows Sleeper's numbers`);
    // The view's own rules with two players chosen (the per-view checks run before anyone is picked): no "slot"
    // (owner, 3 Dec), and every line of words at most 2 sentences and 140 characters (CLAUDE.md, words are capped).
    if (/\bslots?\b/i.test(all)) fail.push(`${tag}/${lbl}: says "slot"`);
    for (const t of await page.$$eval("#startsit .ss-verdict div, #startsit > p", e => e.map(x => x.textContent.replace(/\s+/g, " ").trim())))
      if (t.length > 140 || (t.match(/[.!?](\s|$)/g) || []).length > 2) fail.push(`${tag}/${lbl}: a line over the cap: "${t}"`);
    if (WEIGHTS.test(all)) fail.push(`${tag}/${lbl}: shows our weighting`);
    if (board.team && board.team.name && all.includes(board.team.name)) fail.push(`${tag}/${lbl}: names the team "${board.team.name}"`);
    if (X.shots && pr.shot) await page.screenshot({ path: path.join(X.shots, `startsit_${pr.shot}_${scheme}.png`) });
    // Change reopens the chooser with the other player kept; nothing is remembered across a reload.
    await page.click('#startsit [data-pick="a"]');
    const offered = await page.$$eval("#ssp .ssp-r", e => e.map(b => b.dataset.id));
    if (offered.includes(String(B.id))) fail.push(`${tag}/${lbl}: the other half's player is offered again`);
    await page.keyboard.press("Escape");
    if ((await half("b")).id !== String(B.id)) fail.push(`${tag}/${lbl}: closing the chooser lost the other half`);
  }
  if ((X.pairs || []).length) {
    await page.reload();
    await page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"));
    await page.click('nav [data-view="startsit"]');
    await empty("after a reload");
  }
}
try {
  // The week-timing flow (tests/smoke_timing.mjs): the page read at given moments with a fake clock, nothing else.
  if (expect.timing) await timingFlow({ browser, devices, port, board, T: expect.timing, fail });
  if (expect.extra) await extraFlow({ browser, devices, port, board, X: expect.extra, fail });
  if (expect.buildStatus) await buildStatusFlow(expect.buildStatus);
  if (expect.bsSame) await sameStatusFlow(expect.bsSame);
  for (const scheme of expect.firstScreenOnly || expect.timing || expect.buildStatusOnly ? [] : ["light", "dark"]) {
    const ctx = await browser.newContext({ ...devices["iPhone 13"], colorScheme: scheme, timezoneId: "Africa/Johannesburg" });
    const page = await ctx.newPage();
    page.on("pageerror", e => fail.push(`${scheme}: JS error: ${e.message}`));
    page.on("console", m => { if (m.type() === "error" && !/sleepercdn\.com/.test(m.location().url || "")) fail.push(`${scheme}: console error: ${m.text()}`); });
    await page.goto(`http://127.0.0.1:${port}/${expect.url || ""}`);
    await page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"));
    // Header (owner-reviewed mockup): "Week N" small above, the board's team as the title; no picker.
    const head = [await page.textContent("#eyebrow"), await page.textContent("#title")];
    if (head[0] !== `Week ${board.week}`) fail.push(`${scheme}: eyebrow "${head[0]}" isn't "Week ${board.week}"`);
    if (board.team && board.team.name && head[1] !== board.team.name) fail.push(`${scheme}: title "${head[1]}" isn't the team "${board.team.name}"`);
    if (await page.isVisible("#teams")) fail.push(`${scheme}: the team list shows on a board page`);
    const sub = await page.textContent("#subtitle");
    if (sub.includes("Couldn't load")) fail.push(`${scheme}: ${sub}`);
    // Header: "Week N" then only when the board was built (no lock sentence).
    else if (!/^Updated \S/.test(sub) || /lock/i.test(sub)) fail.push(`${scheme}: subtitle "${sub}" isn't "Updated <time>"`);
    const partial = await page.$$eval("#alerts .flag.high", els => els.map(e => e.textContent));
    for (const t of partial) if (t.includes("failed to draw")) fail.push(`${scheme}: ${t}`);
    // Waivers: every importance class on the board has a label on the page (IMP_LABEL); without one the
    // chip shows the build's raw word ("auto-sub").
    const labels = await page.evaluate(() => Object.keys(IMP_LABEL));
    const classes = new Set();
    (function walk(o) {
      if (Array.isArray(o)) o.forEach(walk);
      else if (o && typeof o === "object") {
        if (o.importance && typeof o.importance === "object" && o.importance.class) classes.add(String(o.importance.class));
        Object.values(o).forEach(walk);
      }
    })(board.waivers);
    for (const c of classes) if (!labels.includes(c)) fail.push(`${scheme}/waivers: importance class "${c}" has no label (IMP_LABEL): its chip would show the raw word`);
    // One label (sweep, 3 Dec 2026): every importance why on the board leads with its chip's words
    // (auto-sub leads with its cover line instead), and no second-look note carries a Sleeper number.
    const leads = await page.evaluate(() => Object.fromEntries(Object.entries(IMP_LABEL).map(([k, v]) => [k, v[0]])));
    (function walkWhy(o, path) {
      if (Array.isArray(o)) o.forEach((x, i) => walkWhy(x, `${path}[${i}]`));
      else if (o && typeof o === "object") {
        if (o.class && typeof o.why === "string" && leads[o.class] && o.class !== "auto-sub" && !o.why.startsWith(leads[o.class]))
          fail.push(`${scheme}/waivers: ${path} why "${o.why.slice(0, 40)}" doesn't lead with its chip "${leads[o.class]}"`);
        for (const [k, v] of Object.entries(o)) walkWhy(v, `${path}.${k}`);
      }
    })(board.waivers, "waivers");
    for (const x of (board.waivers && board.waivers.second_look) || [])
      if (/Sleeper/.test(String(x.note || "")))
        fail.push(`${scheme}/waivers: second_look note for ${x.name} carries a Sleeper number: "${x.note}"`);

    const hasTrades = !!(board.trades && typeof board.trades === "object");
    // Trades sits in More (owner, 14 Dec 2026), never in the bottom bar; the bar is This week, Waivers, Start/Sit, Wrap, More.
    if (await page.$('nav [data-view="trades"]')) fail.push(`${scheme}: Trades is still in the bottom bar`);
    const tabs = (await page.$$eval("nav button", els => els.filter(e => !e.hidden).map(e => e.textContent.trim())));
    if (tabs.length > 5) fail.push(`${scheme}: ${tabs.length} buttons in the bottom bar (at most 5)`);
    if (tabs.join("|") !== "This week|Waivers|Start/Sit|Wrap|More") fail.push(`${scheme}: the bottom bar reads ${JSON.stringify(tabs)}, expected This week, Waivers, Start/Sit, Wrap, More`);

    // Bottom bar and More sheet: every visible control at least 44px (Apple HIG 44pt; WCAG 2.5.8 asks 24px).
    const small = await page.$$eval("nav button, #infobtn", els => els.filter(e => !e.hidden).map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim() || e.id, r.width, r.height]; })
      .filter(([, w, h]) => w < 44 || h < 44));
    for (const [t, w, h] of small) fail.push(`${scheme}: bar button "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
    await page.click("#morebtn");
    if (!(await page.isVisible("#sheet"))) fail.push(`${scheme}: More doesn't open the menu`);
    const tinySheet = await page.$$eval("#sheet button", els => els.filter(e => e.offsetParent !== null).map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim().slice(0, 20), r.width, r.height]; })
      .filter(([, w, h]) => w < 44 || h < 44));
    for (const [t, w, h] of tinySheet) fail.push(`${scheme}: menu item "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
    const tradesShown = await page.isVisible('#sheet [data-go="trades"]');
    if (hasTrades !== tradesShown) fail.push(`${scheme}: Trades ${tradesShown ? "in the menu without" : "missing from the menu despite"} board.trades`);
    const leagueShown = await page.isVisible('#sheet [data-go="league"]');
    const hasLeague = !!(board.league_odds && (board.league_odds.teams || []).length);
    if (leagueShown !== hasLeague) fail.push(`${scheme}: League ${leagueShown ? "in the menu without" : "missing from the menu despite"} league odds`);
    // Keepers have their own view under More (owner, 4 Dec 2026), shown exactly when the board has my keepers.
    const keepersShown = await page.isVisible('#sheet [data-go="keepers"]');
    const hasKeepers = !!(board.keepers && (board.keepers.mine || []).length);
    if (keepersShown !== hasKeepers) fail.push(`${scheme}: Keepers ${keepersShown ? "in the menu without" : "missing from the menu despite"} keepers`);
    // Draft board under More (owner, 7 Dec 2026), shown exactly when the board has board.draft players.
    const draftShown = await page.isVisible('#sheet [data-go="draft"]');
    const hasDraft = !!(board.draft && (board.draft.players || []).length);
    if (draftShown !== hasDraft) fail.push(`${scheme}: Draft board ${draftShown ? "in the menu without" : "missing from the menu despite"} board.draft`);
    if (expect.noLeague && leagueShown) fail.push(`${scheme}: League in the menu without league odds`);
    // Theme switch: Dark then Auto.
    await page.click('#sheet [data-theme-pick="dark"]');
    if ((await page.getAttribute("html", "data-theme")) !== "dark") fail.push(`${scheme}: the Dark theme button doesn't switch`);
    await page.click('#sheet [data-theme-pick="auto"]');
    if (await page.getAttribute("html", "data-theme")) fail.push(`${scheme}: Auto doesn't follow the phone`);
    if (await page.$('#sheet [data-go="about"]')) fail.push(`${scheme}: More still lists How this works (the ⓘ button opens it)`);
    // Owner, 14 Dec 2026: "I want coming weeks name changed to future weeks". The menu item reads "Future weeks", no
    // text on the page says "Coming weeks", and both #/future-weeks and the old #/coming open the view.
    const fwLabel = await page.$eval('#sheet [data-go="coming"] b', e => e.textContent.trim()).catch(() => null);
    if (fwLabel !== "Future weeks") fail.push(`${scheme}: the More item for the weeks ahead reads "${fwLabel}", not "Future weeks"`);
    await page.click("#scrim", { position: { x: 20, y: 20 } });
    if (await page.isVisible("#sheet")) fail.push(`${scheme}: tapping outside doesn't close the menu`);
    const oldName = await page.evaluate(() => { const c = document.body.cloneNode(true); c.querySelectorAll("script, style").forEach(e => e.remove()); return /Coming weeks/i.test(c.textContent); });
    if (oldName) fail.push(`${scheme}: the page still says "Coming weeks" (renamed Future weeks)`);
    for (const h of ["#/future-weeks", "#/coming"]) {
      await page.evaluate(x => { location.hash = x; }, h);
      const ok = await page.waitForFunction(() => !document.getElementById("coming").hidden, null, { timeout: 3000 }).then(() => true).catch(() => false);
      if (!ok) fail.push(`${scheme}: ${h} doesn't open Future weeks`);
      // The page writes the new name: the old hash still opens the view, the URL then reads #/future-weeks.
      const now = await page.evaluate(() => location.hash);
      if (ok && now !== "#/future-weeks") fail.push(`${scheme}: ${h} leaves the URL at ${now}, not #/future-weeks`);
      await page.evaluate(() => { location.hash = "#/week"; });
      await page.waitForFunction(() => !document.getElementById("week").hidden, null, { timeout: 3000 }).catch(() => {});
    }

    const go = async v => {
      if (await page.isVisible(`nav [data-view="${v}"]`)) await page.click(`nav [data-view="${v}"]`);
      else if (v === "about") await page.click("#infobtn");   // How this works is the ⓘ button only (owner, 4 Dec 2026)
      else { await page.click("#morebtn"); await page.click(`#sheet [data-go="${v}"]`); }
      await page.waitForFunction(id => !document.getElementById(id).hidden, v);
    };
    // Opening Future weeks from More writes #/future-weeks, never the old #/coming.
    await page.click("#morebtn"); await page.click('#sheet [data-go="coming"]');
    await page.waitForFunction(() => !document.getElementById("coming").hidden, null, { timeout: 3000 }).catch(() => {});
    const fwHash = await page.evaluate(() => location.hash);
    if (fwHash !== "#/future-weeks") fail.push(`${scheme}: opening Future weeks writes ${fwHash}, not #/future-weeks`);
    await page.evaluate(() => { location.hash = "#/week"; });
    await page.waitForFunction(() => !document.getElementById("week").hidden, null, { timeout: 3000 }).catch(() => {});
    // Rule 5's card: "Auto-subs" while an auto-sub entry (Sleeper's AutoSubs) is still to play, else "Late swap".
    const autoSubs = (board.late_swap || []).filter(s => s.kind === "auto_sub" && s.sub && !played(PL[String(s.player_id)] || { kickoff_utc: s.kickoff_utc })
      && !played(PL[String(s.sub.player_id)] || { kickoff_utc: s.sub.kickoff_utc }));
    const views = [["week", NOGAME ? [NOW.state === "bye" ? "Bye this week" : "Your season is over", ...(expect.week || [])] : ["Your lineup", autoSubs.length ? "Auto-subs" : "Late swap", ...(expect.week || [])]], ["waivers", []], ["wrap", []], ["coming", []], ["about", ["How this works"]]];
    if (hasLeague) views.push(["league", []]);
    if (hasKeepers) views.push(["keepers", ["Your candidates"]]);
    views.splice(2, 0, ["startsit", [board.start_sit && (board.start_sit.rows || []).length && board.start_sit.week === board.week ? "Start or sit" : "Start/Sit"]]);
    if (hasTrades) views.push(["trades", []]);
    if (hasDraft) views.push(["draft", ["Draft board"]]);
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
      // The draft board's one source line (#draft-src) is the page's labelled exception: it names Sleeper's ADP and
      // the expert list ("dynasty" until a redraft list exists) with their dates. Only that element is left out of
      // the Sleeper and weighting rules, and only on the draft view; the rest of the view is held to both, and the
      // line itself to its own form (the draft block below). The ADP is named on no other view.
      const txt = await page.$eval(`#${view}`, (e, src) => {
        const c = e.cloneNode(true);
        if (src) c.querySelectorAll("#draft-src").forEach(x => x.remove());
        return c.textContent.replace(/\s+/g, " ");
      }, view === "draft");
      if (!txt.trim()) fail.push(`${scheme}/${view}: blank view`);
      // ---- Playoff weeks ----
      if (view === "week" && NOGAME) {
        // No game: the card says why, and nothing is left to set (no lineup, auto-sub, late swap or start/sit chip).
        if (!(await page.$("#week #no-game"))) fail.push(`${scheme}/week: no card for a week with no game`);
        if (await page.$("#week #compare, #week #late-swap, #week #qb-changes, #week details.row")) fail.push(`${scheme}/week: lineup or lineup advice shown on a week with no game`);
        if (/Start:|Sit:|Close call|Auto-sub|Late swap/.test(txt)) fail.push(`${scheme}/week: lineup advice words on a week with no game`);
        if (NOW.state === "bye" && !/Bye this week/.test(txt)) fail.push(`${scheme}/week: a bye isn't called a bye`);
        if (NOW.state === "out" && !/season is over/i.test(txt)) fail.push(`${scheme}/week: an eliminated team isn't told its season is over`);
        if (NOW.state === "bye") {
          const nx = Object.values(board.bracket.weeks || {}).filter(x => x && x.week > NOW.week && (x.state === "game" || x.state === "tbd"));
          if (nx.length && !/Next game: Week \d+/.test(txt)) fail.push(`${scheme}/week: a bye card doesn't say what comes next`);
        }
      }
      if (view === "week" && NOW && NOW.state === "game" && board.matchup && board.matchup.win_prob != null) {
        const lab = await page.$eval("#week #bracket-label", e => e.textContent.replace(/\s+/g, " ")).catch(() => null);
        const want = NOW.bracket === "losers" ? (NOW.stakes === "place" ? /Toilet bowl place game/ : NOW.place === 1 ? /Toilet bowl final/ : /Toilet bowl, round \d/)
          : NOW.stakes === "place" ? /-place game/ : NOW.place === 1 ? /Title game/ : /Playoffs, round \d/;
        if (lab === null) fail.push(`${scheme}/week: a bracket game with no label saying which bracket and what it decides`);
        else if (!want.test(lab)) fail.push(`${scheme}/week: the bracket label reads "${lab}", expected ${want}`);
        if (/loser|decides none|win it and/.test(lab || "")) fail.push(`${scheme}/week: the bracket label explains what losing means ("${lab}")`);
        const eb = await page.$$eval("#matchup .eyebrow", els => els.map(e => e.textContent));
        if (eb.some(t => /This week vs/i.test(t))) fail.push(`${scheme}/week: the hero still carries a "This week vs" eyebrow`);
      }
      if (view === "week" && NOW && NOW.state === "tbd" && !(await page.$("#week #no-game"))) fail.push(`${scheme}/week: a game that isn't set yet has no card saying so`);
      // "Each week on its own" follows the page's one clock (owner, 14 Dec 2026): this week's row is gone once the week is
      // over, and says it is under way while it is (its odds are as of the last update, never "to come").
      if (view === "league" && board.league_odds && isNum0(board.week)) {
        const st = await page.evaluate(b => matchStates(b).now, board);
        const rows = await page.$$eval("#league details.fold .item", els => els.map(e => e.textContent.replace(/\s+/g, " ").trim()));
        const mine = rows.filter(t => t.startsWith(`Week ${board.week} `));
        if ((st === "over" || st === "settled") && mine.length) fail.push(`${scheme}/league: Each week on its own shows Week ${board.week}, which is over ("${mine[0].slice(0, 60)}")`);
        if ((st === "live" || st === "decided") && mine.some(t => !t.includes("Under way"))) fail.push(`${scheme}/league: Week ${board.week} is under way but its row doesn't say so ("${mine[0].slice(0, 60)}")`);
      }
      if (view === "league" && INBRACKET) {
        if (!(await page.$("#league #bracket-odds"))) fail.push(`${scheme}/league: no bracket odds card in the playoff weeks`);
        const heads = await page.$$eval("#league table.league th", els => els.map(e => e.textContent.trim()));
        if (heads.some(h => h === "Playoffs" || h === "Bye" || h === "Wins")) fail.push(`${scheme}/league: Playoffs/Bye/Wins columns shown once seeding is fixed (${heads.join(", ")})`);
        if (await page.$("#league #path")) fail.push(`${scheme}/league: "Your path to the playoffs" shown once seeding is fixed`);
        if (MY_ODDS && MY_ODDS.bracket === "winners" && !/Title/.test(txt)) fail.push(`${scheme}/league: a playoff team's title odds aren't shown`);
        if (MY_ODDS && MY_ODDS.bracket === "losers" && !/Last place/.test(txt)) fail.push(`${scheme}/league: a toilet-bowl team's last-place odds aren't shown`);
        if (MY_ODDS && MY_ODDS.bracket) {
          const sw = (board.league_odds.playoff_swing || []).find(x => x.week === board.league_odds.week);
          const over = await page.evaluate(b => ["over", "settled"].includes(matchStates(b).now), board);   // a game that is over or settled has no win/lose line
          if (sw && sw.p_play && !over && !(await page.$("#league #week-line"))) fail.push(`${scheme}/league: this week's win/lose line from playoff_swing is missing`);
          if (over && (await page.$("#league #week-line"))) fail.push(`${scheme}/league: a win/lose line for Week ${board.week}, which is over`);
        }
        for (const t of board.league_odds.teams || []) if (t.bracket && !txt.includes(String(t.team).slice(0, 12))) { fail.push(`${scheme}/league: the bracket list is missing ${t.team}`); break; }
        // Never the same fact twice on one screen: the card's odds tile, its week line and its "settled" note are not
        // said again by a suggestion or by the "Each week on its own" fold.
        const tile = await page.$eval("#league #bracket-odds .tile b", e => e.textContent.trim()).catch(() => null);
        const sg = await page.$eval("#league #sugg-league", e => e.textContent.replace(/\s+/g, " ")).catch(() => "");
        if (tile && new RegExp(`(^|[^\\d.])${tile.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`).test(sg)) fail.push(`${scheme}/league: a suggestion repeats the card's odds (${tile})`);
        for (const re of [/goals are settled/gi, /neither the title nor last place/gi]) if ((txt.match(re) || []).length > 1) fail.push(`${scheme}/league: "${re.source}" said twice`);
        const sw0 = (board.league_odds.playoff_swing || []).find(x => x.week === board.league_odds.week);
        if (sw0 && sw0.p_play && (await page.$("#league #week-line"))) {
          const k = MY_ODDS && MY_ODDS.bracket === "losers" ? "last" : "title", r = x => `${Math.round((x || 0) * 100)}%`;
          // Another week's row in "Each week on its own" is its own fact, even when its odds round to the same
          // whole percents (Week 16: "the title 19% with a win, 0% with a loss" beside Week 15's 19%/0%; owner,
          // 17 Dec 2026): only those rows are left out; this week's row, a suggestion or any other line still fails.
          const own = await page.$eval("#league", (e, wk) => {
            const c = e.cloneNode(true);
            c.querySelectorAll("details.fold .item").forEach(x => {
              const m = x.textContent.replace(/\s+/g, " ").trim().match(/^Week (\d+)\b/);
              if (m && Number(m[1]) !== wk) x.remove();
            });
            return c.textContent.replace(/\s+/g, " ");
          }, sw0.week);
          if (own.includes(`${r(sw0[k + "_if_win"])} with a win, ${r(sw0[k + "_if_lose"])} with a loss`))
            fail.push(`${scheme}/league: this week's win/lose odds appear again under the card's week line`);
        }
      }
      if (view === "week" && NOW) {
        // A week with no game: its card is the one place that says so (no suggestion or Coming weeks line repeating it).
        for (const re of [/lineup doesn't count/gi, /season is over/gi, /no games? (?:left|for you)\b/gi]) if ((txt.match(re) || []).length > 1) fail.push(`${scheme}/week: "${re.source}" said twice`);
      }
      if (INBRACKET && MY_ODDS && view === "week") {
        await page.click("#morebtn");
        const ml = await page.$eval("#mi-league", e => e.textContent.trim());
        await page.click("#scrim", { position: { x: 20, y: 20 } });
        const wantMenu = MY_ODDS.bracket === "winners" ? /^title \d+%$/ : MY_ODDS.bracket === "losers" ? /^last place \d+%$/ : /^Season settled$/;
        if (!wantMenu.test(ml)) fail.push(`${scheme}: the League menu line reads "${ml}" in the playoff weeks, expected ${wantMenu}`);
      }
      if (view === "coming") {
        for (const ng of (board.future && board.future.no_game) || []) {
          await page.click(`#future [data-fw="${ng.week}"]`).catch(() => fail.push(`${scheme}/coming: no Future lineups tab for no-game Week ${ng.week}`));
          const body = await page.$eval("#fw-body", e => ({ t: e.textContent.replace(/\s+/g, " "), list: !!e.querySelector(".fw-list, details.row") })).catch(() => null);
          if (!body || !body.t.includes(ng.why)) fail.push(`${scheme}/coming: Future lineups' Week ${ng.week} tab doesn't give its reason ("${ng.why}")`);
          if (body && body.list) fail.push(`${scheme}/coming: Future lineups shows a lineup for Week ${ng.week}, a week with no game`);
        }
        for (const ng of (board.coming && board.coming.no_game) || []) {
          const t = await page.$eval(`#coming [data-nogame="${ng.week}"]`, e => e.textContent.replace(/\s+/g, " ")).catch(() => null);
          if (t === null || !t.includes(ng.why)) fail.push(`${scheme}/coming: Coming weeks doesn't list Week ${ng.week} as no game with its reason ("${ng.why}")`);
        }
      }
      if (view === "waivers" && board.waivers && board.waivers.plan && board.waivers.plan.decided === "no_stakes") {
        const t = await page.$eval("#waivers #decided", e => e.textContent.replace(/\s+/g, " ")).catch(() => null);
        const why = board.waivers.plan.decided_why || "";
        if (t === null) fail.push(`${scheme}/waivers: a no-stakes week has no line saying so`);
        else if (!/No moves needed this week/.test(t) || (why && !t.toLowerCase().includes(why.slice(0, 20).toLowerCase()))) fail.push(`${scheme}/waivers: the no-stakes line reads "${t}", not "No moves needed this week" and its reason`);
      }
      // The one exception: How this works names the keeper row's experts' price source (owner, 29 Dec 2026), no number.
      const txtAdp = view === "about" ? txt.replace("the round where FantasyPros' consensus ADP has him", "") : txt;
      if (view !== "draft" && /\bADP\b|average (?:draft )?pick/i.test(txtAdp)) fail.push(`${scheme}/${view}: shows the ADP outside the draft board`);
      // The free-agent check is the benchmark's neighbour: it exists once, inside How this works, and nowhere else.
      if (view !== "about" && (await page.$(`#${view} #fa-check`) || /Free agents Sleeper projects highest/.test(txt))) fail.push(`${scheme}/${view}: shows the free-agent check outside How this works`);
      if (view !== "about") await noOldWarning(page, `${scheme}/${view}`);
      else await buildStatusCheck(page, `${scheme}/about`, board, expect.buildStatus && expect.buildStatus.want);
      if (view === "about") {
        const faN = (board.waivers && board.waivers.fa_check || []).length;
        const inAbout = await page.$$eval("#about #fa-check li", e => e.length);
        const all = await page.$$eval("#fa-check", e => e.length);
        if (faN && (inAbout !== faN || all !== 1)) fail.push(`${scheme}/about: the free-agent check has ${inAbout} of ${faN} rows in How this works (${all} on the page)`);
        if (!faN && all) fail.push(`${scheme}/about: a free-agent check with no rows`);
        for (const li of await page.$$eval("#fa-check li", e => e.map(x => x.textContent.replace(/\s+/g, " ").trim())))
          if (li.length > 140 || /\d+(?:\.\d)? ?(?:pts|points)/i.test(li)) fail.push(`${scheme}/about: free-agent check row too long or carries a number: "${li}"`);
      }
      // Method sentences live behind How this works (round 3, 24 Dec 2026: KISS): the pick hunt's notes (FAAB worth, pick
      // swap, the off-season keeper basis), the keepers' surplus_basis and the play-caller research line are in no view
      // and exactly once in How this works on every board that carries them; the play-caller note is one sentence.
      const MOVED = [...new Set([...(((board.trades || {}).pick_hunt || {}).notes || []), (board.keepers || {}).surplus_basis,
        ...(board.caller_changes || []).map(c => c && c.history)].filter(x => typeof x === "string" && x.trim().length > 20).map(x => x.replace(/\s+/g, " ").trim()))];
      for (const m of MOVED) {
        const n = txt.split(m).length - 1;
        if (view === "about" ? n !== 1 : n) fail.push(`${scheme}/${view}: a method sentence is here ${n} times, ${view === "about" ? "not once" : "not only in How this works"} ("${m.slice(0, 50)}")`);
      }
      if (/Our number still counts the earlier games/.test(txt)) fail.push(`${scheme}/${view}: the play-caller note keeps its second sentence`);
      if (view !== "about" && SLEEPER.test(txt)) fail.push(`${scheme}/${view}: shows Sleeper's numbers ("${txt.match(SLEEPER)[0]}")`);
      if (WEIGHTS.test(txt)) fail.push(`${scheme}/${view}: shows our weighting ("${txt.match(WEIGHTS)[0]}")`);
      if (await page.$(`#${view} tr.whyrow, #${view} table.mini th + th + th`) && /<th>Factor<\/th>/.test(await page.$eval(`#${view}`, e => e.innerHTML)))
        fail.push(`${scheme}/${view}: a factor table`);
      // Traded or released players (def_gone, ol_gone) show on their own "No longer on" line, never under
      // "Defenders out" / "Line starters out".
      if (view === "week") {
        const gone = [];
        for (const p of board.players || []) {
          for (const x of (p.qb_matchup && p.qb_matchup.def_gone) || []) gone.push(x.name);
          for (const x of (p.def_card && p.def_card.defense && p.def_card.defense.def_gone) || []) gone.push(x.name);
          for (const x of (p.def_card && p.def_card.opp_line && p.def_card.opp_line.ol_gone) || []) gone.push(x.name);
        }
        const outLis = await page.$$eval("#week .qbm li", els => els.map(e => e.textContent));
        const goneTxt = (await page.$$eval("#week .qbm .gone", els => els.map(e => e.textContent))).join(" | ");
        for (const n of gone.filter(Boolean)) {
          if (outLis.some(t => t.includes(n))) fail.push(`${scheme}/week: ${n} (no longer on the team) is listed as out`);
          if (txt.includes(n) && !goneTxt.includes(n)) fail.push(`${scheme}/week: ${n} (no longer on the team) has no "No longer on" line`);
        }
        if (gone.length && expect.goneShown && !/No longer on /.test(goneTxt)) fail.push(`${scheme}/week: no "No longer on" line`);
      }
      // No "Low total" (or "High total") mark anywhere (owner, 4 Dec 2026: beside a game-script gain it confused;
      // the O/U tile has the total and the projection prices it).
      const lowTotal = txt.match(/\b(?:low|high)[ -]total\b/i);
      if (lowTotal) fail.push(`${scheme}/${view}: says "${lowTotal[0]}"`);
      // Owner, 3 Dec 2026: "slot" reads as a slot receiver; no user-facing text says it (an auto-sub's
      // worth is "with Etienne 11.0"). Folded text counts too (textContent).
      const SLOTW = /\bslots?\b/i;
      if (SLOTW.test(txt)) fail.push(`${scheme}/${view}: says "slot" ("…${txt.slice(Math.max(0, txt.search(SLOTW) - 40), txt.search(SLOTW) + 30)}…")`);
      if (view === "waivers") {
        // A waiver row's This week tile: a player in doubt (t.in_doubt, status.in_doubt) shows his number if he
        // plays with the asterisk (this_week_healthy; an older board: this_week), anyone else this_week.
        {
          const tiles = await page.$$eval("#adds details.row", els => els.map(e => {
            const t = [...e.querySelectorAll(".rowbody .tile")].find(x => /This week$/.test(x.textContent.trim()));
            const ax = e.querySelector(".rowbody .astx");
            return { pid: e.dataset.pid, name: e.querySelector(".n").textContent, v: t ? t.querySelector("b").textContent.replace(/\s+/g, " ").trim() : null,
              astx: ax ? ax.textContent.replace(/\s+/g, " ").trim() : null };
          }));
          const TG = Object.fromEntries((((board.waivers || {}).targets) || []).map(t => [String(t.player_id), t]));
          for (const r of tiles) {
            const t = TG[r.pid];
            if (!t || r.v === null || typeof t.this_week !== "number") continue;
            // In doubt: the board's flag (status.in_doubt), else the page's fallback: listed or under his position's cut.
            const d = typeof t.in_doubt === "boolean" ? t.in_doubt
              : typeof t.this_week_p_play === "number" ? t.this_week_p_play > 0 && (t.this_week_p_play < doubtCut(t.pos) || !!t.injury)
              : /^(Questionable|Doubtful)$/.test(t.injury || "");
            const want = d ? `${(typeof t.this_week_healthy === "number" ? t.this_week_healthy : t.this_week).toFixed(1)}* in doubt` : t.this_week.toFixed(1);
            if (r.v !== want) fail.push(`${scheme}/waivers: ${r.name}'s This week tile shows "${r.v}", not "${want}"`);
            // Starred, opened: the asterisk in words (owner, 4 Dec 2026), "* 72% to play; 8.4 is his healthy number":
            // his chance (this_week_p_play; an older board: his listing) and, only when the board has it, his healthy number.
            const ch = typeof t.this_week_p_play === "number" ? `${Math.round(t.this_week_p_play * 100)}% to play` : t.injury;
            const ax = d ? `* ${ch}${typeof t.this_week_healthy === "number" ? `; ${t.this_week_healthy.toFixed(1)} is his healthy number` : ""}` : null;
            if (r.v.includes("*") && r.astx !== ax) fail.push(`${scheme}/waivers: ${r.name}'s starred row, opened, explains the asterisk as "${r.astx}", not "${ax}"`);
            if (!r.v.includes("*") && r.astx) fail.push(`${scheme}/waivers: ${r.name}'s row explains an asterisk it doesn't carry`);
          }
          // A QB row has no receiver-only tile (BACKLOG M4): no "Target share L4" (it would read "–").
          const shares = await page.$$eval("#adds details.row", els => els.map(e => ({ pid: e.dataset.pid,
            name: (e.querySelector(".n") || {}).textContent,
            share: [...e.querySelectorAll(".rowbody .tile")].some(x => /Target share L4$/.test(x.textContent.trim())) })));
          for (const r of shares) {
            const t = TG[r.pid];
            if (t && t.pos === "QB" && r.share) fail.push(`${scheme}/waivers: QB ${r.name}'s row shows a "Target share L4" tile`);
            if (t && t.pos === "QB") qbRowsSeen.add(r.pid);
          }
        }
        if (!board.waivers) { if (!txt.includes("No waiver data")) fail.push(`${scheme}/waivers: no empty message`); }
        else {
          if (!visible[0] || !visible[0].startsWith("Best adds")) fail.push(`${scheme}/waivers: leads with "${visible[0]}", not "Best adds"`);
          await goodStashCheck(page, `${scheme}/waivers`, board);
          if (!visible.some(x => x.startsWith("Your moves"))) fail.push(`${scheme}/waivers: no "Your moves"`);
          if (!visible.some(x => x.startsWith("Players to gamble on"))) fail.push(`${scheme}/waivers: no "Players to gamble on"`);
          // Go for it (waivers.go_for_it, scripts/go_for_it.py): the band shows exactly when the board has rows, inside Best adds
          // above its ranked list; each dollar figure is said once in a row, opened included; and a player whose bid the
          // band says shows "Go for it" in his Best adds box, never the bid a second time.
          {
            const GB = (board.waivers.go_for_it || []).filter(x => x && x.name);
            const band = await page.$("#adds #goforit");
            if (GB.length && !band) fail.push(`${scheme}/waivers: ${GB.length} Go for it row(s) but no Go for it band`);
            if (!GB.length && band) fail.push(`${scheme}/waivers: a Go for it band with no Go for it rows`);
            if (band) {
              const seen = await page.$$eval("#goforit details.gbrow", els => els.map(e => {
                const was = e.open; e.open = true;
                const t = e.textContent.replace(/\s+/g, " "); e.open = was;
                return { pid: e.dataset.pid, t };
              }));
              if (seen.length !== GB.length) fail.push(`${scheme}/waivers: the Go for it band has ${seen.length} rows for ${GB.length}`);
              for (const r of seen) {
                const d = r.t.match(/\$\d+/g) || [];
                if (new Set(d).size !== d.length) fail.push(`${scheme}/waivers: a Go for it row repeats a figure (${r.t.trim().slice(0, 90)})`);
              }
              // Go big research (owner, 14 Dec 2026): a rookie row carries the Higher ceiling mark on its line and sits
              // above every other row; each row's All in opens the record (a 44px target) and never names an amount.
              const marks = await page.$$eval("#goforit details.gbrow", els => els.map(e => ({
                pid: e.dataset.pid, mark: !!e.querySelector(":scope > summary .gbmark")
                  && /Higher ceiling/.test(e.querySelector(":scope > summary .gbmark").textContent) })));
              const rook = new Set(GB.filter(x => x.rookie).map(x => String(x.player_id)));
              for (const m of marks) {
                if (rook.has(m.pid) && !m.mark) fail.push(`${scheme}/waivers: rookie Go for it row ${m.pid} has no Higher ceiling mark`);
                if (!rook.has(m.pid) && m.mark) fail.push(`${scheme}/waivers: Go for it row ${m.pid} is marked Higher ceiling but is no rookie`);
              }
              const firstOther = marks.findIndex(m => !rook.has(m.pid)), lastRook = marks.map(m => rook.has(m.pid)).lastIndexOf(true);
              if (firstOther >= 0 && lastRook > firstOther) fail.push(`${scheme}/waivers: a rookie Go for it row sits below another row`);
              for (const g of GB.filter(g => g.all_in && g.all_in.record)) {
                const sel = `#goforit details.gbrow[data-pid="${g.player_id}"]`;
                const got = await page.evaluate(sel => {
                  const row = document.querySelector(sel);
                  if (!row) return null;
                  const ai = row.querySelector("details.allin");
                  if (!ai) return { none: true };
                  const opened = [];
                  for (let d = row.parentElement && row.parentElement.closest("details"); d; d = d.parentElement && d.parentElement.closest("details"))
                    if (!d.open) { d.open = true; opened.push(d); }
                  row.open = true;
                  const s = ai.querySelector(":scope > summary");
                  s.click();
                  const r = s.getBoundingClientRect(), body = ai.querySelector(".allbody");
                  const out = { open: ai.open, h: r.height, w: r.width, text: body ? body.textContent.replace(/\s+/g, " ") : "",
                                shown: !!body && body.getBoundingClientRect().height > 0 };
                  s.click(); row.open = false;
                  for (const d of opened) d.open = false;
                  return out;
                }, sel);
                if (!got || got.none) { fail.push(`${scheme}/waivers: ${g.name}'s Go for it row has no All in button`); continue; }
                if (!got.open || !got.shown || !got.text.includes(g.all_in.record)) fail.push(`${scheme}/waivers: ${g.name}'s All in doesn't open the record`);
                if (got.h < 44 || got.w < 44) fail.push(`${scheme}/waivers: ${g.name}'s All in button is ${Math.round(got.w)}x${Math.round(got.h)}px`);
                if (/\bbid\s+\$\d+|\$\d+\s+(?:to win|bid)/i.test(got.text)) fail.push(`${scheme}/waivers: ${g.name}'s All in names an amount to bid (${got.text.slice(0, 90)})`);
              }
              const order = await page.evaluate(() => {
                const g = document.querySelector("#goforit"), a = document.querySelector("#adds details.row");
                return !a || !!(g.compareDocumentPosition(a) & Node.DOCUMENT_POSITION_FOLLOWING);
              });
              if (!order) fail.push(`${scheme}/waivers: the Go for it band sits below the Best adds list`);
              for (const g of GB.filter(g => typeof g.bid === "number")) {
                const box = await page.$$eval(`#adds details.row[data-pid="${g.player_id}"] .addbox b`, els => els.map(e => e.textContent.trim()));
                if (box.some(b => b !== "Go for it")) fail.push(`${scheme}/waivers: ${g.name}'s Best adds box says "${box.join(" ")}" beside the band's bid`);
              }
            }
          }
          // Stud down, one heir (owner, 16 Dec 2026: "Name it, show the record"): a row the board marks stud_heir shows
          // its label and record once, on his Go for it row if he has one, else his Best adds row; no other row says
          // "Stud down"; the line keeps the cap (2 sentences, 140 characters).
          {
            const want = {};
            for (const r of (board.waivers.targets || []).concat(board.waivers.go_for_it || []))
              if (r && r.stud_heir && r.stud_heir.label) want[String(r.player_id)] = r.stud_heir;
            const lines = await page.$$eval("#adds .studheir", els => els.map(e => {
              const row = e.closest("[data-pid]");
              return { pid: row ? row.dataset.pid : "", t: e.textContent.replace(/\s+/g, " ").trim() };
            }));
            const rowsSaying = await page.$$eval("#adds [data-pid]", els => els.map(e => ({ pid: e.dataset.pid,
              stud: /Stud down/.test(e.textContent) })));
            const n = {};
            for (const l of lines) {
              n[l.pid] = (n[l.pid] || 0) + 1;
              if (!want[l.pid]) fail.push(`${scheme}/waivers: row ${l.pid} says "${l.t}" with no stud_heir`);
              if (l.t.length > 140 || (l.t.match(/[.!?](\s|$)/g) || []).length > 2) fail.push(`${scheme}/waivers: the Stud down line is over the cap: "${l.t}"`);
            }
            for (const r of rowsSaying) if (r.stud && !want[r.pid]) fail.push(`${scheme}/waivers: row ${r.pid} says "Stud down" with no stud_heir`);
            const onPage = new Set(rowsSaying.map(r => r.pid));   // a stashed target has his own block, not a row here
            for (const [pid, s] of Object.entries(want)) {
              if (!onPage.has(pid)) continue;
              const shown = lines.filter(l => l.pid === pid);
              if (!shown.length) { fail.push(`${scheme}/waivers: ${pid}'s row has stud_heir but no "${s.label}" line`); continue; }
              if (n[pid] > 1) fail.push(`${scheme}/waivers: the Stud down line is shown ${n[pid]} times for ${pid}`);
              if (!shown.every(l => l.t.includes(s.label) && l.t.includes(s.record || ""))) fail.push(`${scheme}/waivers: ${pid}'s Stud down line lacks the label or record ("${shown[0].t}")`);
              const inBand = (board.waivers.go_for_it || []).some(g => g && g.name && String(g.player_id) === pid);
              const where = await page.$$eval(`#adds [data-pid="${pid}"] .studheir`, els => els.map(e => e.closest("#goforit") ? "band" : "adds"));
              if (inBand && where.some(x => x !== "band")) fail.push(`${scheme}/waivers: ${pid} is in the Go for it band but his Stud down line is on his Best adds row`);
            }
          }
          // After kickoff (BACKLOG §6 P1): a free agent whose game has kicked off since the build is no
          // "free now" / "Free" / "Add now" anywhere on his row, a this-week-only move about him (a K/DEF
          // stream) is gone, and a waiver suggestion past its deadline shows its after-kickoff words or nothing.
          {
            const kicked = ko => played({ kickoff_utc: ko });
            const W = board.waivers;
            const goneTg = (W.targets || []).filter(t => t && kicked((t.availability || {}).kickoff_utc)).map(t => String(t.player_id));
            const rowsGone = await page.$$eval("#waivers #adds details.row", (els, ids) => els.filter(e => ids.includes(e.dataset.pid)).map(e => ({
              name: e.querySelector(".n").textContent, sum: e.querySelector(":scope > summary").textContent.replace(/\s+/g, " "),
              box: (e.querySelector(".addbox b") || {}).textContent || "", label: (e.querySelector(".addbox small") || {}).textContent || "" })), goneTg);
            for (const r of rowsGone) {
              if (/free now/.test(r.sum) || r.box === "Free" || /^Add now$/.test(r.label))
                fail.push(`${scheme}/waivers: ${r.name} kicked off since the build but his row still says "${r.box} ${r.label}" (${r.sum.slice(0, 60)})`);
            }
            const sg = await page.$$eval("#waivers details.sg b", els => els.map(e => e.textContent));
            for (const x of ((board.suggestions || {}).waivers || []))
              if (x && x.kickoff_utc && kicked(x.kickoff_utc) && sg.includes(x.text) && !(x.after_kickoff && x.after_kickoff.text === x.text))
                fail.push(`${scheme}/waivers: "${x.text}" still suggested after its kickoff`);
            const wtxt = await page.$eval("#waivers", e => e.textContent.replace(/\s+/g, " "));
            const SLOTK = {};
            for (const l of board.lineup || []) if (["K", "DEF"].includes(l.slot) && PL[String(l.player_id)]) SLOTK[l.slot] = PL[String(l.player_id)].kickoff_utc;
            for (const [key, pos] of [["kicker", "K"], ["defense", "DEF"]]) {
              for (const c of ((W[key] || {}).stream || [])) {
                if (!c || !(kicked((c.availability || {}).kickoff_utc) || kicked(SLOTK[pos]))) continue;
                for (const words of [`Stream ${c.name}`, `Stream ${String(c.name || "").split(" ").pop()}`])
                  if (wtxt.includes(words)) fail.push(`${scheme}/waivers: "${words}" after his (or my ${pos} slot's) kickoff`);
              }
            }
          }
          // Tapping an add shows the drop and the decision.
          const add = await page.$("#adds details.row > summary");
          if (add) {
            await add.click();
            const body = await page.$eval("#adds details.row[open] .rowbody", e => e.textContent);
            if (!/Drop|No drop needed/.test(body)) fail.push(`${scheme}/waivers: an add opens without a drop`);
            if (!(await page.$("#adds details.row[open] .verdict"))) fail.push(`${scheme}/waivers: an add opens without a decision`);
            await add.click();
          }
          // Each add and each drop row carries its schedule strip, so the two compare by eye.
          const W = board.waivers, steps = ((W.plan || {}).steps || []).filter(Boolean);
          const addSum = {}, dropSum = {};
          for (const st of steps) {
            if (st.add && st.add.id != null) addSum[String(st.add.id)] = st.add.sched_sum;
            if (st.drop && st.drop.name) dropSum[st.drop.name] = st.drop.sched_sum;
          }
          for (const c of W.drop_candidates || []) if (c && c.name) dropSum[c.name] = c.sched_sum;
          for (const x of (W.targets || []).filter(Boolean)) {
            addSum[String(x.player_id)] = x.sched_sum;
            if (x.drop && x.drop.name) dropSum[x.drop.name] = x.drop.sched_sum;
          }
          const strips = await page.evaluate(read => {
            const tag = eval(read);
            const strip = e => e ? [...e.querySelectorAll(".sc")].map(c => ({ wk: (c.querySelector("small") || {}).textContent || "", tag: tag(c.querySelector(".st")) })) : null;
            return { adds: [...document.querySelectorAll("#adds details.row")].map(e => ({ pid: e.dataset.pid, name: e.querySelector(".n").textContent, strip: strip(e.querySelector(".rowbody > .sstrip")) })),
              drops: [...document.querySelectorAll("#waivers [data-drop]")].map(e => ({ name: e.dataset.drop, strip: strip(e.querySelector(".sstrip")) })) };
          }, READ_TAG);
          for (const a of strips.adds) checkStrip(`${scheme}/waivers Best adds`, a.name, addSum[a.pid], a.strip);
          for (const d of strips.drops) checkStrip(`${scheme}/waivers drop row`, d.name, dropSum[d.name], d.strip);
        }
      }
      if (view === "about" && board.sched && !(/1st = (toughest|softest)\. Projections after next week don't use them/.test(txt)))
        fail.push(`${scheme}/about: How this works doesn't say what the opponent rank is and that later weeks' projections don't use it`);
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
          const chips = [...s.querySelectorAll(".chip")].map(c => c.textContent.trim()).filter(t => !/^(Final|Live|As of (?:[A-Z][a-z]{2} )?\d\d:\d\d)$/.test(t));
          return { name: e.querySelector(".n").textContent, chips, small: s.querySelectorAll(".pts small:not(.pre)").length,   // .pre: his projection, opened only (checked below)
            closeCall: e.classList.contains("close-call") };
        }).filter(x => x.chips.length || x.small || x.closeCall), playedIds);
        for (const x of bad) fail.push(`${scheme}/week: played ${x.name} still shows ${x.chips.join(", ") || (x.small ? "a small line under his score" : "a close call")}`);
        // One number per row, and the total is the starters' expected points (2 Dec 2026: "Starters 105.6"
        // stood over rows adding to 103.3 once a slot was priced with its auto-sub). Since 3 Dec 2026 (owner:
        // "Show healthy number with asterisk") a player in doubt's row shows his healthy number, so the rule is
        // on the board's numbers: each starter counts what he scored (played), his slot's worth (auto-sub) or
        // exp_pts; a row without an asterisk shows exactly that; a row with one shows healthy_pts, and the
        // total then carries the one mark that says it counts him at his chance.
        const num = v => typeof v === "number" && isFinite(v);
        const doubtful = p => {
          if (!p || played(p) || !num(p.exp_pts)) return false;
          if (p.in_doubt !== undefined) return p.in_doubt === true;   // the board's flag (status.in_doubt)
          const st = p.injury && p.injury.status;                       // no flag: the page's fallback on the board's cut
          return num(p.p_play) ? p.p_play > 0 && (p.p_play < doubtCut(p.pos) || !!st) : /^(Questionable|Doubtful)$/.test(st || "");
        };
        const f1 = v => (+v).toFixed(1);
        const shown = p => (doubtful(p) && num(p.healthy_pts) ? p.healthy_pts : p.exp_pts);
        const median = t => { const m = (t || "").match(/median (-?[\d.]+)/i); return m ? m[1] : null; };
        const rowsOf = kind => page.$$eval(`#compare details.row[data-kind="${kind}"]`, els => els.map(e => {
          const s = e.querySelector(":scope > summary"), big = s.querySelector(".pts .v > b"), small = s.querySelector(".pts small");
          return { id: e.dataset.pid, name: e.querySelector(".n").textContent, n: big ? big.textContent.trim() : "",
            small: small ? small.textContent.trim() : "", chips: [...s.querySelectorAll(".chip")].map(c => c.textContent.trim()),
            ast: s.querySelectorAll(".pts .ast").length, bar: (s.querySelector(".lrange .span") || { getAttribute: () => "" }).getAttribute("aria-label") || "",
            openBar: (e.querySelector(":scope > .rowbody .range .span") || { getAttribute: () => "" }).getAttribute("aria-label") || "",
            openLine: (e.querySelector(":scope > .rowbody .range .meta") || { textContent: "" }).textContent.replace(/\s+/g, " ").trim(),
            body: e.querySelector(":scope > .rowbody").textContent.replace(/\s+/g, " ") };
        }));
        const startRows = await rowsOf("start"), benchRows = await rowsOf("bench");
        const nStart = (board.lineup || []).filter(l => PL[String(l.player_id)]).length;
        if (startRows.length !== nStart) fail.push(`${scheme}/week: ${startRows.length} starter rows, not ${nStart}`);
        const totalTxt = await page.$eval("#compare #grp-start", e => (e.querySelector(".tn") || { textContent: "" }).textContent.trim());
        // What each starter counts, from the board (a played row's score is the page's own, checked elsewhere).
        const counts = r => {
          const p = PL[r.id], sv = p && p.slot_value;
          if (!p || played(p)) return parseFloat(r.n) || 0;
          return +f1(sv && sv.pts != null ? sv.pts : p.exp_pts || 0);
        };
        const rowSum = startRows.reduce((t, r) => t + counts(r), 0);
        const SUM_MARK = "* counts each player in doubt at his chance to play";
        if (totalTxt && !/^\d+\.\d pts(\*.*)?$/.test(totalTxt)) fail.push(`${scheme}/week: the Starters total reads "${totalTxt}"`);
        // The total is board.score.me (scripts/team_score.py), the one team score every view prints; the rows add up
        // to it; a starter who kicked off after the build comes off it (the page's teamScore). No board.score: no total at all.
        const SC = board.score && typeof board.score.me === "number" ? board.score : null;
        if (!SC && totalTxt) fail.push(`${scheme}/week: the Starters band prints "${totalTxt}" with no board.score`);
        // Week timing D2: a starter who has kicked off since the build stops counting what the build counted for him.
        const since = startRows.reduce((t, r) => { const p = PL[r.id], sv = p && p.slot_value;
          return !p || !played(p) || p.locked || p.game_state === "live" || p.game_state === "final" ? t : t + +f1(sv && sv.pts != null ? sv.pts : p.exp_pts || 0); }, 0);
        const want = SC ? Math.max(0, +SC.me - since).toFixed(1) : null;
        if (SC && (parseFloat(totalTxt) || 0).toFixed(1) !== want)
          fail.push(`${scheme}/week: the Starters total says "${totalTxt || "nothing"}" but board.score.me is ${(+SC.me).toFixed(1)}${since ? ` less ${since.toFixed(1)} kicked off since the build` : ""}`);
        // A scored row shows his points to 1 decimal while the total adds them exactly (a final score is Sleeper's):
        // each scored starter may leave the rows 0.05 apart from the total, no more.
        const nScored = startRows.filter(r => PL[r.id] && played(PL[r.id])).length;
        if (SC && Math.abs(rowSum - (parseFloat(totalTxt) || 0)) > 0.051 + 0.05 * nScored)
          fail.push(`${scheme}/week: the starters' expected points add to ${rowSum.toFixed(1)} but the Starters total says "${totalTxt || "nothing"}" (${startRows.map(r => `${r.name} ${counts(r).toFixed(1)}`).join(", ")})`);
        const anyDoubt = startRows.some(r => doubtful(PL[r.id]));
        if (totalTxt && anyDoubt !== totalTxt.endsWith(SUM_MARK))
          fail.push(`${scheme}/week: the Starters total "${totalTxt}" ${anyDoubt ? "lacks the mark that it counts a starter in doubt at his chance" : "carries the in-doubt mark with no starter in doubt"}`);
        // The dashed "starter to beat" mark on a bench row sits on the bar's own scale (owner, 3 Dec 2026: close
        // calls stay chance-weighted, "with the mark moved onto the bar's scale"). The comparison is expected
        // points against the weakest starter he could replace. On a whole-week bar the mark is that starter's
        // expected points; on a player in doubt's bar (his range if he plays) it is the score he'd need for his
        // expected points to match: the starter's ÷ his chance to play. The chip's number stays the
        // expected-points gap, and says "exp" when the row's number is his healthy one.
        {
          const ELIG = { QB: ["QB", "SUPER_FLEX"], RB: ["RB", "FLEX", "WRRB_FLEX", "SUPER_FLEX"], WR: ["WR", "FLEX", "WRRB_FLEX", "REC_FLEX", "SUPER_FLEX"],
            TE: ["TE", "FLEX", "REC_FLEX", "SUPER_FLEX"], K: ["K"], DEF: ["DEF"] };
          const worth = p => (p.slot_value && num(p.slot_value.pts) ? +p.slot_value.pts : p.exp_pts);
          const live = (board.lineup || []).map(l => ({ slot: l.slot, p: PL[String(l.player_id)] })).filter(s => s.p && !played(s.p));
          const bars = await page.$$eval('#compare details.row[data-kind="bench"]', els => els.map(e => {
            const s = e.querySelector(":scope > summary .lrange .span"), left = q => { const n = s && s.querySelector(q); return n ? parseFloat(n.style.left) : null; };
            return { id: e.dataset.pid, name: e.querySelector(".n").textContent, bar: !!s, u: left("u"), b: left("b"), label: s ? s.getAttribute("aria-label") || "" : "",
              chips: [...e.querySelectorAll(":scope > summary .chip")].map(c => c.textContent.trim()) };
          }));
          for (const m of bars) {
            const p = PL[m.id];
            if (!p || played(p) || !num(p.exp_pts) || p.exp_pts <= 0 || p.slot === "IR" || p.on_ir) continue;
            const pool = live.filter(s => (ELIG[p.pos] || []).includes(s.slot) && num(worth(s.p)));
            if (!pool.length) continue;
            const ref = worth(pool.reduce((a, c) => (worth(c.p) < worth(a.p) ? c : a)).p);
            const q = p.range && p.range.plays, onPlays = doubtful(p) && !!q && num(q.p10) && num(q.p50) && num(q.p90) && num(p.p_play) && p.p_play > 0;
            const r = onPlays ? q : p.range;
            if (m.bar && r && num(r.p50) && r.p50 > 0 && m.b > 0) {
              const want = onPlays ? ref / p.p_play : ref, at = Math.min(100, want * m.b / r.p50);
              if (m.u == null || Math.abs(m.u - at) > 0.015 * Math.max(at, 1))
                fail.push(`${scheme}/week: ${m.name}'s starter-to-beat mark sits at ${m.u == null ? "nothing" : f1(m.u * r.p50 / m.b)} on his bar, not ${f1(want)} (${onPlays
                  ? `the starter's ${f1(ref)} expected ÷ his ${Math.round(p.p_play * 100)}% to play: his bar is his range if he plays` : "the starter's expected points"})`);
              if (onPlays && want > r.p90 !== /above his ceiling/.test(m.label)) fail.push(`${scheme}/week: ${m.name}'s bar label "${m.label}" ${want > r.p90 ? "doesn't say the score he needs is above his ceiling" : "says above his ceiling when it isn't"}`);
            }
            // A bench player who is a starter's auto-sub is compared net of the cover he'd take away: not checked here.
            const c = m.chips.map(t => t.match(/^([+-]?\d+\.\d)( exp)? (?:vs|over) /)).find(Boolean);
            if (c && !live.some(s => s.p.slot_value && String(s.p.slot_value.sub_id) === m.id)) {
              if (Math.abs(parseFloat(c[1]) - (p.exp_pts - ref)) > 0.051) fail.push(`${scheme}/week: ${m.name}'s close-call chip says ${c[1]}, not the expected-points gap ${f1(p.exp_pts - ref)} (${f1(p.exp_pts)} against the starter's ${f1(ref)})`);
              const healthyShown = doubtful(p) && f1(shown(p)) !== f1(p.exp_pts);
              if (healthyShown !== !!c[2]) fail.push(`${scheme}/week: ${m.name}'s close-call chip "${c[0].trim()}" ${healthyShown ? "doesn't say it compares expected points (his row shows his healthy number)" : "says exp on a row that already shows expected points"}`);
            }
          }
        }
        // Every row still to play: a player in doubt shows his healthy number with the asterisk, and his bar
        // (closed and opened) is his range if he plays, its median on that number; anyone else shows what he
        // counts, on the whole-week range.
        for (const r of [...startRows.map(r => [r, true]), ...benchRows.map(r => [r, false])]) {
          const [row, starter] = r, p = PL[row.id];
          if (!p || played(p) || !num(p.exp_pts)) continue;
          const d = doubtful(p), sv = starter ? p.slot_value : null, hasSv = sv && sv.pts != null;
          const want = d ? f1(shown(p)) : hasSv ? f1(sv.pts) : f1(p.exp_pts);
          if (row.n !== want) fail.push(`${scheme}/week: ${row.name}'s row shows ${row.n}, not ${d ? `his healthy ${want} (he is in doubt)` : hasSv ? `his slot's ${want}` : `his ${want}`}`);
          // No auto-sub numbers on a row (owner, 5 Dec 2026: "Remove the numbers of the auto sub").
          if (d && hasSv && row.small) fail.push(`${scheme}/week: ${row.name}'s row shows an auto-sub number ("${row.small}")`);
          const rg = p.range, pl = rg && rg.plays;
          const useR = d && pl && num(pl.p10) && num(pl.p50) && num(pl.p90) ? pl : rg;
          if (useR && num(useR.p10) && num(useR.p90) && useR.p90 > 0 && useR.p90 > useR.p10 && num(useR.p50)) {
            for (const [where, label] of [["closed", row.bar], ["opened", row.openBar]])
              if (median(label) !== f1(useR.p50)) fail.push(`${scheme}/week: ${row.name}'s ${where} bar has its median at ${median(label) ?? "nothing"}, not ${f1(useR.p50)}${useR === pl ? " (his range if he plays)" : ""}`);
            if (!row.openLine.includes(`Median ${f1(useR.p50)}`)) fail.push(`${scheme}/week: ${row.name}'s range line reads "${row.openLine}", not Median ${f1(useR.p50)}`);
            if (useR === pl && f1(pl.p50) === f1(shown(p)) && median(row.openBar) !== row.n) fail.push(`${scheme}/week: ${row.name}'s bar median ${median(row.openBar)} isn't his row's ${row.n}`);
          }
        }
        // A starter with an auto-sub still to play: his row leads with what his slot counts (slot_value.pts),
        // his own number small beside it, his sub named on the row; the sub's bench row says who he covers.
        // Opened, the row gives both numbers. Once he has kicked off the row is his score, like anyone's.
        for (const r of startRows) {
          const p = PL[r.id], sv = p && p.slot_value;
          if (!sv || sv.pts == null || played(p)) { if (r.chips.some(c => /^Auto-sub/.test(c))) fail.push(`${scheme}/week: ${r.name}'s row has an auto-sub chip without a slot to count`); continue; }
          const sub = PL[String(sv.sub_id)];
          if (!doubtful(p) && f1(sv.pts) !== f1(p.exp_pts) && r.small !== `${f1(p.exp_pts)} alone`) fail.push(`${scheme}/week: ${r.name}'s row doesn't give his own ${f1(p.exp_pts)} under the slot's ${f1(sv.pts)} ("${r.small}")`);
          if (r.chips.filter(c => /^Auto-sub: /.test(c)).length !== 1) fail.push(`${scheme}/week: ${r.name}'s row doesn't name his auto-sub (${r.chips.join(", ")})`);
          if (/spot is worth/.test(r.body)) fail.push(`${scheme}/week: ${r.name}'s row, opened, gives his spot's worth with his auto-sub (no numbers, 5 Dec 2026)`);
          // His own number is on the row (healthy with the asterisk, or small beside the slot): never again as "alone:".
          if (/alone: [\d.]+/.test(r.body)) fail.push(`${scheme}/week: ${r.name}'s row, opened, repeats his number as "alone:"`);
          const line = (r.body.match(/Slot counts [^.]*\.\d[^.]*\./) || [""])[0];
          if (line.length > 140) fail.push(`${scheme}/week: ${r.name}'s slot line is ${line.length} characters: "${line}"`);
          const br = benchRows.find(x => x.id === String(sv.sub_id));
          if (sub && !played(sub) && !(br && br.chips.some(c => /^Auto-sub for /.test(c)))) fail.push(`${scheme}/week: ${sub.name}'s bench row doesn't say he is ${r.name}'s auto-sub`);
          if (sub && played(sub) && br && br.chips.some(c => /^Auto-sub/.test(c))) fail.push(`${scheme}/week: played ${sub.name} still carries an auto-sub chip`);
        }
        const covered = new Set(startRows.map(r => PL[r.id]).filter(p => p && p.slot_value && !played(p)).map(p => String(p.slot_value.sub_id)));
        for (const r of benchRows) {
          if (r.chips.some(c => /^Auto-sub for /.test(c)) && !covered.has(r.id)) fail.push(`${scheme}/week: ${r.name}'s bench row says he is an auto-sub, but no starter still to play counts him`);
        }
        // Concise rows (owner, 2 Dec 2026: one fact, one place, in the fewest marks). The opponent sits beside the
        // name ("@TEN", "vs TEN", "bye"); no position · matchup · kickoff line and no "Ours" line; the spread and
        // total show once, in one tile ("−5.5" over "O/U 47.5"), never again in a chip; a QB's own row doesn't rate
        // his quarterback; a player in doubt has an asterisk on his number and, opened, one line with his chance.
        const marks = await page.$$eval("#compare details.row", els => els.map(e => {
          const s = e.querySelector(":scope > summary"), b = e.querySelector(":scope > .rowbody"), flat = x => (x ? x.textContent : "").replace(/\s+/g, " ").trim();
          const opp = s.querySelector(".nm > .n + .opp");
          return { id: e.dataset.pid, name: e.querySelector(".n").textContent, opp: opp ? flat(opp) : null, sum: flat(s), body: flat(b),
            sumChips: [...s.querySelectorAll(".chip")].map(flat), ast: s.querySelectorAll(".pts .ast").length, doubt: flat(b.querySelector(".doubt") || b.querySelector(":scope > .prac")), hasDoubt: !!b.querySelector(".doubt"),
            astx: b.querySelector(".astx") ? flat(b.querySelector(".astx")) : null,
            posLine: [...b.querySelectorAll(":scope > .meta")].some(m => /^(QB|RB|WR|TE|K|DEF) · /.test(flat(m))),
            lines: b.querySelectorAll(":scope > .tiles .tile .ln").length, tiles: [...b.querySelectorAll(":scope > .tiles .tile")].map(flat),
            chips: [...b.querySelectorAll(".chip")].map(flat), qbline: b.querySelectorAll(".qbline").length,
            adj: [...b.querySelectorAll(".chips .chip")].map(c => ({ t: flat(c), cls: c.className })),
            outn: [...b.querySelectorAll(".outnames")].map(flat),
            ww: [...b.querySelectorAll(".ww")].map(flat), wwSum: s.querySelectorAll(".ww").length + (/\bsits \d/.test(flat(s)) ? 1 : 0) };
        }));
        // An opened lineup row inverts its badge (no chevron): the slot's background turns its text colour.
        const inv = await page.evaluate(async () => {
          const d = document.querySelector("#compare details.row:not([open])"), sl = d && d.querySelector(":scope > summary > .slot");
          if (!sl) return null;
          const before = getComputedStyle(sl).backgroundColor, ink = getComputedStyle(sl).color;
          d.open = true; await new Promise(r => requestAnimationFrame(r));
          const after = getComputedStyle(sl).backgroundColor; d.open = false;
          return { before, ink, after, name: d.querySelector(".n").textContent };
        });
        if (inv && (inv.after === inv.before || inv.after !== inv.ink)) fail.push(`${scheme}/week: ${inv.name}'s badge doesn't invert when his row opens (${inv.before} → ${inv.after}, text ${inv.ink})`);
        // A played row (owner, 1 Jan 2027: "I want his projection to come up small under what he actually received"):
        // opened, "Proj 8.7" sits small under the score; closed, only the score; no "Projected ... before kickoff" line.
        const projUnder = await page.$$eval("#compare details.row", async els => {
          const seen = t => !!t && getComputedStyle(t).display !== "none" && t.getBoundingClientRect().height > 0;
          const out = [];
          for (const e of els) {
            const was = e.open; e.open = false; await new Promise(r => requestAnimationFrame(r));
            const pre = () => e.querySelector(":scope > summary .pts .pre");
            const closed = seen(pre());
            e.open = true; await new Promise(r => requestAnimationFrame(r));
            const opened = seen(pre()) ? pre().textContent.trim() : "";
            out.push({ id: e.dataset.pid, name: e.querySelector(".n").textContent, closed, opened,
              body: (e.querySelector(":scope > .rowbody") || {}).textContent || "" });
            e.open = was;
          }
          return out;
        });
        for (const r of projUnder) {
          const p = PL[r.id];
          if (!p || !played(p)) continue;
          const want = num(p.actual_pts) && num(p.exp_pts) ? `Proj ${(+p.exp_pts).toFixed(1)}` : "";
          if (r.closed) fail.push(`${scheme}/week: played ${r.name}'s closed row shows his projection beside the score`);
          if (r.opened !== want) fail.push(`${scheme}/week: played ${r.name}'s opened row shows "${r.opened}" under the score, not "${want}"`);
          if (/before kickoff/.test(r.body)) fail.push(`${scheme}/week: played ${r.name}'s opened row still has the "before kickoff" line`);
        }
        for (const r of marks) {
          const p = PL[r.id];
          if (!p) continue;
          const said = (r.sum + " " + r.body).match(IF_PLAYS);
          if (said) fail.push(`${scheme}/week: ${r.name}'s row says "${said[0].toLowerCase()}"`);
          if (/\bOurs\b|\bown model\b/.test(r.body)) fail.push(`${scheme}/week: ${r.name}'s row has an "Ours" line`);
          if (/NFL playoff odds/.test(r.body)) fail.push(`${scheme}/week: ${r.name}'s row says "NFL playoff odds"`);
          if (r.posLine) fail.push(`${scheme}/week: ${r.name}'s row, opened, still has the position · matchup · kickoff line`);
          if (/% to play/.test(r.sum)) fail.push(`${scheme}/week: ${r.name}'s closed row spells out his chance instead of the asterisk`);
          if (p.pos === "QB" && (r.qbline || /quality|\bQB:? [A-Z][\w.'-]+ \d\.\d\d×/.test(r.body))) fail.push(`${scheme}/week: QB ${r.name}'s own row rates his quarterback`);
          // Each adjustment's effect (owner, 6 Dec 2026): "Matchup +8%" in its tone's colour (good green, meh orange,
          // bad red); an old board without a tone shows no percent. Injuries around him names the teammates out,
          // "Teammates out: Parker Washington (WR, Out)", and never after kickoff.
          const TONE = { good: "good", meh: "warn", bad: "bad" };
          for (const a of played(p) ? [] : p.adjustments || []) {   // a played row: checked below
            if (!a || !a.label) continue;
            const shownLabel = a.label === "Injuries around him" ? "Injuries" : a.label;   // owner, 16 Dec 2026
            const c = r.adj.find(x => x.t.startsWith(shownLabel));
            if (a.tone && num(a.pct)) {
              const want = `${shownLabel} ${a.pct > 0 ? "+" : a.pct < 0 ? "−" : ""}${Math.abs(Math.round(a.pct))}%`;
              if (!c || !c.t.startsWith(want)) fail.push(`${scheme}/week: ${r.name}'s ${a.label} chip is "${c ? c.t : "missing"}", not "${want}"`);
              else if (!c.cls.split(" ").includes(TONE[a.tone])) fail.push(`${scheme}/week: ${r.name}'s ${a.label} chip isn't coloured ${a.tone} (${c.cls})`);
            } else if (c && new RegExp(`^${shownLabel} [+−-]?\\d+%`).test(c.t)) fail.push(`${scheme}/week: ${r.name}'s ${a.label} chip shows a percent without a tone`);
            const names = (a.out || []).filter(x => x && x.name);
            if (names.length) {
              const want = "Teammates out: " + names.map(x => `${x.name}${x.pos ? ` (${x.pos})` : ""}`).join(", ") + (a.out_more > 0 ? ` +${a.out_more} more` : "");
              if (!r.outn.includes(want)) fail.push(`${scheme}/week: ${r.name}'s injuries line is ${JSON.stringify(r.outn)}, not "${want}"`);
            }
          }
          if (played(p) && r.outn.length) fail.push(`${scheme}/week: played ${r.name} still names teammates out`);
          // After kickoff the row shows only what he scored (CLAUDE.md): no effect chip either.
          const ADJ_LABELS = ["Game script", "Matchup", "Injuries around him", "Weather", "QB change"];
          const effects = r.adj.filter(c => ADJ_LABELS.some(l => c.t.startsWith(l)));
          if (played(p) && effects.length) fail.push(`${scheme}/week: played ${r.name} still shows effect chips (${effects.map(c => c.t).join("; ")})`);
          if (!(p.adjustments || []).some(a => a && (a.out || []).length) && r.outn.length) fail.push(`${scheme}/week: ${r.name} names teammates out without the field`);
          const again = r.chips.find(c => /\btotal \d|favoured by|underdog by|O\/U|opponent allows|\bwind\b/i.test(c));
          if (again) fail.push(`${scheme}/week: ${r.name}'s chip "${again}" repeats the spread or total from the tiles, or is a sentence`);
          const hasLine = num(p.implied) || num(p.total);
          if (r.lines !== (hasLine ? 1 : 0)) fail.push(`${scheme}/week: ${r.name}'s row shows the game line in ${r.lines} tiles, not ${hasLine ? 1 : 0}`);
          if (r.tiles.some(t => /Spread/i.test(t))) fail.push(`${scheme}/week: ${r.name}'s row still has a "Spread / total" tile`);
          // His team's implied points over the total (owner, 4 Dec 2026): "Team 26.5" / "O/U 47.5"; no spread, no ± or arrows.
          if (hasLine) {
            const team = "Team " + (num(p.implied) ? p.implied.toFixed(1) : "–");
            if (!r.tiles.some(t => t.startsWith(team))) fail.push(`${scheme}/week: ${r.name}'s line tile lacks ${team} (${r.tiles.join(" | ")})`);
          }
          if (r.tiles.some(t => /^[−+]\d|^PK\b|±/.test(t))) fail.push(`${scheme}/week: ${r.name}'s line tile shows the spread (${r.tiles.join(" | ")})`);
          if (r.tiles.some(t => /Team implied/.test(t))) fail.push(`${scheme}/week: ${r.name}'s row has a separate "Team implied" tile`);
          if (r.tiles.some(t => /[▲▼]/.test(t))) fail.push(`${scheme}/week: ${r.name}'s line tile still has an arrow`);
          if (num(p.total) && !r.tiles.some(t => t.includes(`O/U ${p.total}`))) fail.push(`${scheme}/week: ${r.name}'s line tile lacks O/U ${p.total}`);
          if (p.opp || !played(p)) {
            const want = p.opp ? (p.home ? "vs " : "@") + p.opp : r.sumChips.includes("Bye") ? null : "bye";
            if (r.opp !== want) fail.push(`${scheme}/week: ${r.name}'s row shows "${r.opp ?? "nothing"}" beside his name, not "${want ?? "nothing"}"`);
          }
          // With / without a key teammate in doubt (owner, 3 Dec 2026, Rodriguez and Tuten): opened row only, one
          // line a teammate with the board's numbers, nothing on the closed row, none without the field.
          const wwWant = played(p) ? [] : (p.with_without || []).filter(w => num(w.if_sits) && num(w.if_plays))
            .map(w => `If ${w.teammate} sits ${f1(w.if_sits)} · plays ${f1(w.if_plays)} (${w.teammate} ${Math.round(w.chance * 100)}% to play)`);
          if (r.wwSum) fail.push(`${scheme}/week: ${r.name}'s closed row shows a with/without number`);
          if (JSON.stringify(r.ww) !== JSON.stringify(wwWant)) fail.push(`${scheme}/week: ${r.name}'s with/without lines ${JSON.stringify(r.ww)}, not ${JSON.stringify(wwWant)}`);
          if (r.ww.some(t => t.length > 140 || t.includes("*"))) fail.push(`${scheme}/week: ${r.name}'s with/without line is over 140 characters or carries an asterisk`);
          const d = doubtful(p);
          if (d && !r.ast) fail.push(`${scheme}/week: ${r.name} is in doubt but his number has no asterisk`);
          if (!d && r.ast) fail.push(`${scheme}/week: ${r.name}'s number has an asterisk but he isn't in doubt`);
          if (d && num(p.p_play) && !r.doubt.includes(`${Math.round(p.p_play * 100)}% to play`)) fail.push(`${scheme}/week: ${r.name}'s row, opened, lacks his chance line ("${r.doubt}")`);
          if (d && p.injury && p.injury.status && !r.doubt.includes(p.injury.status)) fail.push(`${scheme}/week: ${r.name}'s chance line lacks his listing (${p.injury.status})`);
          // Which day's practice line, or a mid-week line not counted (model.PracticeLines; owner, 5 Dec 2026): the
          // board's note in the opened row, with or without a listing, in place of the raw practice text.
          const pn = !played(p) && p.injury && p.injury.practice_note;
          if (pn && !r.doubt.includes(pn)) fail.push(`${scheme}/week: ${r.name}'s opened row lacks his practice note ("${pn}"; "${r.doubt}")`);
          if (pn && !d && !(p.injury && p.injury.status) && r.hasDoubt) fail.push(`${scheme}/week: ${r.name} is unlisted and not in doubt, but his practice note takes the in-doubt line`);
          if (pn && r.doubt.includes("practice: ")) fail.push(`${scheme}/week: ${r.name}'s opened row shows the raw practice line beside its note`);
          // The asterisk in words in his opened row (owner, 4 Dec 2026: "We need an asterisk explainer in the dropdown
          // for each player"): "* 92% to play; 10.7 is his healthy number", his own chance and his starred number.
          const axWant = r.ast ? `* ${num(p.p_play) ? Math.round(p.p_play * 100) + "% to play" : "In doubt"}; ${f1(shown(p))} is his healthy number` : null;
          if (r.astx !== axWant) fail.push(`${scheme}/week: ${r.name}'s row, opened, explains the asterisk as "${r.astx}", not "${axWant}"`);
        }
        // Last names as whole words: "Smith" (DeVonta, played) mustn't match "Lambert-Smith" on waivers.
        const names = (board.players || []).filter(played).map(p => String(p.name || "").split(" ").filter(w => !/^(Jr\.?|Sr\.?|II|III|IV|V)$/.test(w)).pop()).filter(Boolean);
        // No exception: a player who has played is never anyone's auto-sub (owner, 26 Dec 2026).
        const advEls = await page.$$eval("#week #sugg-week details.sg, #week .item", els => els.map(e => ({ t: e.textContent.replace(/\s+/g, " "),
          head: e.closest("#late-swap") && e.querySelector("b") ? e.querySelector("b").textContent : "" })));
        for (const { t, head } of advEls) for (const n of names) if (new RegExp(`(?<![\\w'-])${n}(?![\\w'-])`).test(t) && !/^Favoured|^Underdog|^Coin flip/.test(t.trim()))
          fail.push(`${scheme}/week: advice names ${n}, who has played: "${t.trim().slice(0, 80)}"`);
      }
      // The review is last week's: its heading must say which week (owner, 28 Nov).
      // During a week under way (board.wrap.live) the Wrap is that week: game by game, then what hit; last week's
      // wrap (wrap.prev) is the fold at the bottom, with the same player review.
      const finWrap = board.wrap && board.wrap.live ? board.wrap.prev : board.wrap;
      // A playoff bye week (no result, no opponent, nothing scored against: index.html wrapBye) has "Bye week" in
      // place of the review; every other finished week keeps its review.
      const wrapBye = !!finWrap && !!finWrap.lineup && !finWrap.lineup.result && !finWrap.lineup.opponent && finWrap.lineup.opponent_points == null
        && !!(board.bracket || (board.league_odds && board.league_odds.bracket)) && finWrap.week >= ((board.league_odds && board.league_odds.playoff_week_start) || 15);
      if (view === "wrap" && finWrap && !wrapBye && !visible.some(x => x.startsWith(`Week ${finWrap.week} player review`))) fail.push(`${scheme}/wrap: no "Week ${finWrap.week} player review"`);
      if (view === "wrap" && wrapBye && !board.wrap.live && !visible.includes("Bye week")) fail.push(`${scheme}/wrap: a bye week's wrap doesn't say "Bye week"`);
      if (view === "wrap" && board.wrap && board.wrap.live) {
        const LV = board.wrap.live;
        if (visible.includes("Game by game") || await page.$("#wrap .wv-tl, #wrap .wv-beat")) fail.push(`${scheme}/wrap: the game-by-game section is back`);
        if (/[▲▼↑↓]/.test(await page.textContent("#wrap"))) fail.push(`${scheme}/wrap: an arrow marks over or under`);
        if (finWrap && !(await page.$("#wrap > details.fold"))) fail.push(`${scheme}/wrap: no "Week ${finWrap.week} wrap" fold for last week`);
        if (await page.$("#wrap #wrap-sofar")) fail.push(`${scheme}/wrap: the old "so far" table shows beside the live week`);
        // Biggest misses: players who have played only, at most five, mine first; over in green words, under in red.
        const ms = await page.$$eval("#wrap #wrap-misses .wv-miss", els => els.map(e => ({ t: e.textContent.replace(/\s+/g, " "), tone: (e.querySelector(".what b") || {}).className || "", mine: /· yours/.test(e.textContent) })));
        if (ms.length > 5) fail.push(`${scheme}/wrap: ${ms.length} biggest misses, at most 5`);
        if (ms.some((m, i) => i && m.mine && !ms[i - 1].mine)) fail.push(`${scheme}/wrap: a miss of mine after the opponent's`);
        for (const m of ms) if (!/scored [−-]?[\d.]+ vs [−-]?[\d.]+ projected/.test(m.t) || !/tone-(good|bad)/.test(m.tone)) fail.push(`${scheme}/wrap: a biggest-miss line without scored-vs-projected and a colour: "${m.t.slice(0, 80)}"`);
        for (const p of (LV.players || []).filter(x => x.started && x.state === "to come")) {
          const last = String(p.name).split(" ").slice(1).join(" ") || p.name;
          if (ms.some(m => m.t.includes(last))) fail.push(`${scheme}/wrap: ${p.name}, still to play, is in the biggest misses`);
        }
        if (/\b[Oo]urs\b/.test(await page.textContent("#wrap"))) fail.push(`${scheme}/wrap: "ours" in Your calls`);
      }
      // "What you need" is left out only when every week left is a week with no game (the season over).
      if (view === "coming" && board.coming && ((board.coming.weeks || []).length || !(board.coming.no_game || []).length)
        && !visible.some(x => x.startsWith("What you need"))) fail.push(`${scheme}/coming: no "What you need"`);
      // Future lineups (owner, 29 Nov): a tab per coming week; each shows that week's lineup.
      const fw = ((board.future || {}).weeks || []).filter(w => w && (w.lineup || []).length);
      if (view === "coming" && fw.length) {
        if (!visible.includes("Future lineups")) fail.push(`${scheme}/coming: no "Future lineups"`);
        const tabs = await page.$$eval("#future [data-fw]", els => els.length);
        if (tabs !== fw.length) fail.push(`${scheme}/coming: ${tabs} future week tabs, not ${fw.length}`);
        const last = fw[fw.length - 1];
        await page.click(`#future [data-fw="${last.week}"]`);
        const rows = await page.$$eval('#fw-body .fw-list .fw-row[data-kind="start"]', els => els.length);
        if (rows !== last.lineup.length) fail.push(`${scheme}/coming: Week ${last.week} shows ${rows} lineup rows, not ${last.lineup.length}`);
        // Every row with an opponent that week shows him and his rank, lineup and bench.
        for (const w of fw) {
          await page.click(`#future [data-fw="${w.week}"]`);
          const got = await page.$$eval("#fw-body .fw-row", (els, read) => els.map(e => eval(read)(e.querySelector(".st:not(.bye)"))), READ_TAG);
          const all = [...(w.lineup || []), ...(w.bench || []), ...(w.ir || [])];
          // Your lineup's view for a later week (owner, 4 Dec 2026: "For future weeks: show the bench. Basically same
          // view as lineup"): Starters, Bench and IR bands in that order, each row a lineup row that opens in place.
          const fwBands = await page.$$eval("#fw-body .fw-list > .grp", els => els.map(e => e.firstElementChild.textContent.trim()));
          const bandsWant = ["Starters", ...((w.bench || []).length ? ["Bench"] : []), ...((w.ir || []).length ? ["IR"] : [])];
          if (JSON.stringify(fwBands) !== JSON.stringify(bandsWant)) fail.push(`${scheme}/coming: Future lineups Week ${w.week} has bands ${JSON.stringify(fwBands)}, not ${JSON.stringify(bandsWant)}`);
          const kinds = await page.$$eval("#fw-body .fw-list .fw-row", els => els.map(e => [e.dataset.kind, e.tagName === "DETAILS" && !!e.querySelector(":scope > summary .slot") && !!e.querySelector(":scope > .rowbody")]));
          const kindsWant = [...(w.lineup || []).map(l => ["start", !!l.id]), ...(w.bench || []).map(() => ["bench", true]), ...(w.ir || []).map(() => ["ir", true])];
          if (JSON.stringify(kinds) !== JSON.stringify(kindsWant)) fail.push(`${scheme}/coming: Future lineups Week ${w.week}'s rows aren't lineup rows in Starters, Bench, IR order (${JSON.stringify(kinds)})`);
          // A starred row, opened, says what its asterisk means: "* 46% to play; 12.0 is his healthy number".
          const axs = await page.$$eval("#fw-body .fw-list .fw-row", els => els.map(e => { const a = e.querySelector(".rowbody .astx"); return a ? a.textContent.replace(/\s+/g, " ").trim() : null; }));
          if (axs.length === all.length) all.forEach((l, i) => {
            const star = !l.out && !!l.doubt, h = typeof l.healthy === "number" ? l.healthy : null;
            const c = typeof l.chance === "number" ? l.chance : h ? l.proj / h : null;
            const want = star ? `* ${c != null ? Math.round(c * 100) + "% to play" : "In doubt"}${h != null ? `; ${h.toFixed(1)} is his healthy number` : ""}` : null;
            if (axs[i] !== want) fail.push(`${scheme}/coming: Future lineups Week ${w.week}: ${l.name || l.slot}'s row explains its asterisk as "${axs[i]}", not "${want}"`);
          });
          if (got.length !== all.length) fail.push(`${scheme}/coming: Week ${w.week} shows ${got.length} rows, not ${all.length}`);
          else all.forEach((l, i) => checkTag(`${scheme}/coming Future lineups Week ${w.week}`, l.name || l.slot || "a row", l.sched, got[i]));
          // A row in doubt shows his number if he plays with the asterisk (l.healthy; an older board: his priced
          // number); the week's total stays on priced numbers and carries the one mark when a starter is in doubt.
          // One entry a row, null for an empty slot ("No eligible player"), so the rows line up with the board's.
          const nums = await page.$$eval("#fw-body .fw-row", els => els.map(r => { const e = r.querySelector(".fw-n > b.num"); return e ? e.textContent.replace(/\s+/g, " ").trim() : null; }));
          const n1f = v => (+v).toFixed(1), isN = v => typeof v === "number" && isFinite(v);
          if (nums.length === all.length) all.forEach((l, i) => {
            const want = !l.id ? null : l.out ? "0" : l.doubt ? `${n1f(isN(l.healthy) ? l.healthy : l.proj)}* in doubt` : n1f(l.proj);
            if (nums[i] !== want) fail.push(`${scheme}/coming: Future lineups Week ${w.week}: ${l.name || l.slot}'s row shows "${nums[i]}", not "${want}"`);
          });
          const fwHead = await page.$eval("#fw-body", e => { const t = e.querySelector("#fw-start .tn"); return t ? t.textContent.replace(/\s+/g, " ").trim() : ""; });
          if (!fwHead) fail.push(`${scheme}/coming: Future lineups Week ${w.week} has no Starters total`);
          const fwDoubt = (w.lineup || []).some(l => l.doubt && !l.out);
          if (fwHead && !fwHead.includes(`${n1f(w.total)} projected`)) fail.push(`${scheme}/coming: Week ${w.week}'s total reads "${fwHead}", not ${n1f(w.total)} projected`);
          if (fwHead && fwDoubt !== /projected\* counts each player in doubt at his chance to play$/.test(fwHead))
            fail.push(`${scheme}/coming: Week ${w.week}'s total "${fwHead}" ${fwDoubt ? "lacks the mark that it counts a starter in doubt at his chance" : "carries the in-doubt mark with no starter in doubt"}`);
        }
        await page.click(`#future [data-fw="${fw[0].week}"]`);
      }
      // Playoff opponents (Weeks 15–17): the same tag per player and week.
      const poRows = ((board.coming || {}).playoffs || []).filter(r => r && (r.starter || r.pos === "QB"));
      if (view === "coming" && poRows.length && ((board.coming || {}).weeks || []).length) {
        const got = await page.$$eval("table.po tr", (trs, read) => trs.slice(1).map(tr => [...tr.querySelectorAll("td.opp")].map(td => eval(read)(td.querySelector(".st")))), READ_TAG);
        if (got.length !== poRows.length) fail.push(`${scheme}/coming: Playoff opponents shows ${got.length} players, not ${poRows.length}`);
        else poRows.forEach((r, i) => [15, 16, 17].forEach((wk, j) => checkTag(`${scheme}/coming Playoff opponents`, `${r.name} Week ${wk}`, (r.opps || []).find(o => o.week === wk), got[i][j])));
      }
      // Each auto-sub names its sub, and the card says how many of the league's auto-subs are used.
      if (view === "week" && autoSubs.length && !NOGAME) {   // no game (bye, out): no lineup, no card
        const card = await page.$("#late-swap");
        const ct = card ? (await card.textContent()).replace(/\s+/g, " ") : "";
        if (!card) fail.push(`${scheme}/week: no Auto-subs card`);
        for (const s of autoSubs) if (!ct.includes(`auto-sub ${s.sub.name}`)) fail.push(`${scheme}/week: the Auto-subs card doesn't head ${s.name}'s item with "auto-sub ${s.sub.name}"`);
        const e = autoSubs[0];
        if (!ct.includes(`${e.auto_subs_used} of ${e.auto_subs_allowed} used`)) fail.push(`${scheme}/week: the Auto-subs card lacks "${e.auto_subs_used} of ${e.auto_subs_allowed} used"`);
        if (/Late swap/.test(visible.join("|"))) fail.push(`${scheme}/week: auto-subs still titled "Late swap"`);      }
      if (view === "week") {
        // QB changes (owner, 1 Dec 2026: "showing a change from and to the same player? Fix it"; 24 Dec 2026: "remove
        // all the explanations. Just list what the projected affect is ... based on players owned"): a row's first line
        // is a change ("TEAM: New for Old", two different men) or a check ("TEAM: expect New"); then, on a change, one
        // "Better for / Worse for" line per owned player in mine[] and one for my DEF facing the team, coloured like his
        // own "QB change" chip when he has one; a check has none. No reasons. Round 3 (24 Dec 2026): every effect line
        // has its sign; a player with no sign (no chip, no row word, or an owned QB without his own chip) is in no line,
        // so a change row may be its head alone.
        const qbRows = await page.$$eval("#qb-changes .item", els => els.map(e => ({
          head: (e.querySelector(".qc-head") || e).textContent.replace(/\s+/g, " ").trim(),
          eff: [...e.querySelectorAll(".qc-eff")].map(x => { const c = x.querySelector(".chip");
            return { t: x.textContent.replace(/\s+/g, " ").trim(), tone: c ? ["good", "bad", "warn"].find(k => c.classList.contains(k)) || "" : "" }; }) })));
        const qbCard = await page.evaluate(() => (document.querySelector("#qb-changes") || {}).textContent || "");   // no auto-wait: most boards have no card (textContent waited 30s per scheme)
        for (const w of [/\bOut\b/, /starts in last/, /depth chart/, /Sleeper lists/, /Your players/, /Your defence/, /\bfaces\b/, /→/, /we expect/])
          if (w.test(qbCard)) fail.push(`${scheme}/week: the QB-changes card explains itself (${w.source})`);
        const man = n => n.toLowerCase().replace(/\b(jr|sr|ii|iii|iv|v)\b\.?/g, "").replace(/[^a-z]/g, "");
        const lastS = n => String(n || "?").split(" ").filter(x => !/^(jr\.?|sr\.?|ii|iii|iv|v)$/i.test(x)).pop() || "?";
        const shownQc = (board.qb_changes || []).filter(c => c && !c.played && !(c.kickoff_utc && Date.parse(c.kickoff_utc) <= Date.now()));
        for (const r of qbRows) {
          const m = r.head.match(/^([^:]+):\s*(.+?)\s+for\s+(.+)$/), k = r.head.match(/^([^:]+):\s*expect\s+(.+)$/);
          if (m && man(m[2]) === man(m[3])) fail.push(`${scheme}/week: QB changes has the same man on both sides: "${r.head}"`);
          if (!m && !k) { fail.push(`${scheme}/week: a QB-changes line is neither "TEAM: New for Old" nor "TEAM: expect New": "${r.head}"`); continue; }
          const c = shownQc.find(x => x.team === (m || k)[1].trim());
          if (!c) continue;
          const chipOf = id => { const p = (board.players || []).find(x => id != null && String(x.id) === String(id));
            return ((p && p.adjustments) || []).find(x => x && x.label === "QB change" && typeof x.pct === "number" && ["good", "bad", "meh"].includes(x.tone)); };
          const signOf = (id, def, pos) => { const a = chipOf(id);
            if (a) return a.pct > 0 ? "Better" : a.pct < 0 ? "Worse" : "";
            if (pos === "QB") return "";
            const up = c.effect === "better" ? !def : c.effect === "worse" ? def : null;
            return up === null ? "" : up ? "Better" : "Worse"; };
          const mineN = (c.mine || []).filter(o => o && o.name), dt = (c.my_def || {}).team || (c.my_def || {}).name;
          const want = k ? 0 : mineN.filter(o => signOf(o.player_id, false, o.pos)).length + (dt && signOf((c.my_def || {}).player_id, true, "DEF") ? 1 : 0);
          if (r.eff.length !== want) fail.push(`${scheme}/week: ${c.team}'s QB row has ${r.eff.length} better/worse lines, not ${want}`);
          for (const e of r.eff) if (!/^(Better for |Worse for )\S/.test(e.t) || e.t.length > 140) fail.push(`${scheme}/week: a QB effect line reads "${e.t}"`);
          if (k) continue;
          for (const o of mineN) {
            const n = lastS(o.name), hits = r.eff.filter(e => e.t.includes(n)), sg = signOf(o.player_id, false, o.pos);
            if (hits.length !== (sg ? 1 : 0)) { fail.push(`${scheme}/week: ${o.name} is in ${hits.length} of ${c.team}'s QB effect lines, not ${sg ? 1 : 0}`); continue; }
            if (!sg) continue;
            if (!hits[0].t.startsWith(`${sg} for`)) fail.push(`${scheme}/week: ${o.name}'s QB effect line "${hits[0].t}" isn't "${sg} for"`);
            const a = chipOf(o.player_id);
            const tone = a ? { good: "good", bad: "bad", meh: "warn" }[a.tone] : null;
            if (tone && hits[0].tone !== tone) fail.push(`${scheme}/week: ${o.name}'s QB effect line is "${hits[0].tone}", his QB change chip "${tone}"`);
            if (a && !hits[0].t.startsWith(a.pct > 0 ? "Better for" : "Worse for")) fail.push(`${scheme}/week: ${o.name}'s QB effect line "${hits[0].t}" disagrees with his chip (${a.pct}%)`);
          }
          const dw = dt && signOf((c.my_def || {}).player_id, true, "DEF") ? 1 : 0;
          if (dt && r.eff.filter(e => e.t.includes(`your DEF (${dt})`)).length !== dw) fail.push(`${scheme}/week: ${c.team}'s QB row has not ${dw} "your DEF (${dt})" line`);
        }
        // Auto-subs / Late swap (same day: "Concise with maybe some data to back it up, not a article"):
        // each item's words are at most two sentences and 140 characters, and never explain Sleeper.
        const says = await page.$$eval("#late-swap .item .say", els => els.map(e => e.textContent.trim()));
        const itemsLS = await page.$$eval("#late-swap .item", els => els.length);
        if (says.length !== itemsLS) fail.push(`${scheme}/week: ${itemsLS} Auto-subs / Late swap items but ${says.length} texts to check`);
        for (const t of says) {
          const n = (t.match(/(?<!\bSt)(?<!\bJr)(?<!\bSr)[.!?](?=\s|$)/g) || []).length;   // a full stop in a name ("St. Brown") ends nothing
          if (t.length > 140 || n > 2) fail.push(`${scheme}/week: an Auto-subs / Late swap item is over the cap (${t.length} characters, ${n} sentences): "${t}"`);
          if (/Sleeper puts|mobile app|locks at his kickoff/i.test(t)) fail.push(`${scheme}/week: an Auto-subs / Late swap item explains how Sleeper works: "${t}"`);
          // An auto-sub carries no numbers but its deadline (owner, 5 Dec 2026: "Just recommend an auto sub").
          if (/^(Auto-sub|Move)\b/.test(t) && /\d/.test(t.replace(/\b\d{1,2}:\d\d\b/g, "").replace(/\b[a-z]+\d\b/g, "")))
            fail.push(`${scheme}/week: an auto-sub item carries numbers: "${t}"`);
        }
      }
      // Next week's lineup has its own tab in Future lineups (owner, 4 Dec 2026: "It has a tab so remove from bottom
      // of lineup"): This week carries no "Week N lineup" teaser.
      if (view === "week" && (visible.some(x => /^Week \d+ lineup$/.test(x)) || await page.$("#week #next-week"))) fail.push(`${scheme}/week: still has the "Week N lineup" teaser`);
      // Owner, 24 Dec 2026 ("Remove future weeks from bottom of this week tab"): This week has no Future weeks block, on a
      // game week and a week with no game alike; Future weeks stays in More (checked above).
      if (view === "week") {
        const fwHeads = await page.$$eval("#week h2", els => els.map(e => e.textContent.replace(/\s+/g, " ").trim()));
        if (fwHeads.some(x => /^Future weeks\b/i.test(x)) || await page.$('#week a[href="#/future-weeks"], #week a[href="#/coming"], #week [data-goto="coming"]'))
          fail.push(`${scheme}/week: This week still has a Future weeks block (owner, 24 Dec 2026)`);
      }
      // Same day ("Screenshot shows the auto sub time so repetitively. State it once only"): each Auto-subs / Late swap
      // item states its deadline once. An auto-sub whose words give a clock time has that one time in the whole item (no
      // "Kicks off" line, no " · sub "); any item has at most one "Kicks off" line, never repeating a time its words give
      // ("Sun 23:05"); an item whose words give no clock time keeps exactly one "Kicks off" line.
      if (view === "week") {
        const lsItems = await page.$$eval("#late-swap .item", els => els.map(e => {
          const say = e.querySelector(".say");
          const head = e.cloneNode(true);
          head.querySelectorAll(".meta, .say").forEach(m => m.remove());
          return { all: e.innerText.replace(/\s+/g, " ").trim(), say: say ? say.textContent.replace(/\s+/g, " ").trim() : "",
                   head: head.textContent.replace(/\s+/g, " ").trim(),
                   kicks: [...e.querySelectorAll(".meta")].map(m => m.textContent.replace(/\s+/g, " ").trim()).filter(t => /Kicks off/.test(t)) };
        }));
        const CLOCK = /\b\d{1,2}:\d\d\b/g;
        for (const it of lsItems) {
          const sayTimes = it.say.match(CLOCK) || [];
          // An auto-sub is headed "<starter> · auto-sub <sub>"; a no-cover item ("Auto-sub a free agent for X by ...") is
          // held to the general rules below (its words may give another player's time, then its own kickoff stays).
          if (it.head.includes(" · auto-sub ") && sayTimes.length) {
            const n = (it.all.match(CLOCK) || []).length;
            if (n !== 1 || /Kicks off/.test(it.all) || it.all.includes(" · sub "))
              fail.push(`${scheme}/week: an auto-sub states its deadline ${n} times, not once (owner, 24 Dec 2026): "${it.all}"`);
          }
          if (it.all.includes(" · sub ")) fail.push(`${scheme}/week: an Auto-subs / Late swap item repeats the sub's kickoff (" · sub "): "${it.all}"`);
          if (it.kicks.length > 1) fail.push(`${scheme}/week: an Auto-subs / Late swap item has ${it.kicks.length} "Kicks off" lines: "${it.all}"`);
          for (const k of it.kicks) {
            const m = k.match(/Kicks off (\w+),?.*?\b(\d{1,2}:\d\d)\b/);
            if (m && it.say.includes(`${m[1]} ${m[2]}`)) fail.push(`${scheme}/week: an Auto-subs / Late swap item states its deadline twice, a "Kicks off" line and "${m[1]} ${m[2]}" in its words (owner, 24 Dec 2026): "${it.all}"`);
          }
          if (!sayTimes.length && it.kicks.length !== 1) fail.push(`${scheme}/week: an Auto-subs / Late swap item whose words give no time has ${it.kicks.length} "Kicks off" lines, not 1: "${it.all}"`);
        }
      }

      // League carries no keepers (they moved to the Keepers view, owner, 4 Dec 2026).
      if (view === "league" && (await page.$("#league .kteams, #league #keep-cands, #league #keep-hero")))
        fail.push(`${scheme}/League: still shows a keepers card`);
      if (view === "draft") {
        const D = board.draft, tag = `${scheme}/Draft board`;
        const DP = Object.fromEntries(D.players.map(p => [String(p.id), p]));
        if ((await page.evaluate(() => location.hash)) !== "#/draft") fail.push(`${tag}: the view isn't in the URL hash`);
        // Hero first: one sentence naming who is likely there at my first open pick.
        if ((await page.$eval("#draft", e => e.firstElementChild && e.firstElementChild.id)) !== "draft-hero") fail.push(`${tag}: the hero doesn't lead the view`);
        const heroTxt = (await page.textContent("#draft-hero h2")).trim();
        const open = (D.my_picks || []).find(k => (k.likely || []).length);
        if (open) {
          const want = `At ${open.label}, likely there: ${open.likely.map(id => (DP[String(id)] || {}).name).filter(Boolean).join(", ")}`;
          if (heroTxt !== want) fail.push(`${tag}: the hero says "${heroTxt}", not "${want}"`);
        }
        if ((heroTxt.match(/[.!?](?:\s|$)/g) || []).filter((_, i) => i).length > 1) fail.push(`${tag}: the hero is more than one sentence`);
        // The source line: the expert list first, then Sleeper's ADP, with dates, and what the order is based on.
        const src = (await page.textContent("#draft-src")).replace(/\s+/g, " ").trim();
        if (!/^(?:Expert rank: [^·]+ · )?Sleeper [^·]*ADP[^·]* · order from the (standings|playoff results|standings and playoff results)( after Week \d+)?\.$/.test(src))
          fail.push(`${tag}: the source line reads "${src}"`);
        if (D.adp && D.adp.updated && !/ADP, \d{1,2} [A-Z][a-z]{2}/.test(src)) fail.push(`${tag}: the source line has no ADP date ("${src}")`);
        if (D.experts && D.experts.scrape_date && !/^Expert rank: .+, \d{1,2} [A-Z][a-z]{2} · Sleeper/.test(src)) fail.push(`${tag}: the source line has no expert-rank date ("${src}")`);
        if (/\d+\.\d|pts|points|projection/i.test(src)) fail.push(`${tag}: the source line carries a number or a projection ("${src}")`);
        const rows = () => page.$$eval("#draft-list details.row", els => els.map(e => ({ pid: e.dataset.pid, big: (e.querySelector(".dnum b") || { textContent: "" }).textContent.trim(),
          small: (e.querySelector(".dnum small") || { textContent: "" }).textContent.replace(/\s+/g, " ").trim(),
          kept: e.classList.contains("kept"), mine: e.classList.contains("minekeep"), txt: e.querySelector("summary").textContent.replace(/\s+/g, " "),
          strike: getComputedStyle(e.querySelector(".n")).textDecorationLine })));
        const bands = () => page.$$eval("#draft-list .grp", els => els.map(e => e.textContent.replace(/\s+/g, " ").trim()));
        let R = await rows();
        // Expert-rank order (ties by ADP), the unranked after the ranked in ADP order; the big number is the
        // expert rank, the ADP small, and nothing else of Sleeper's.
        const hasX = p => D.experts && typeof p.xr === "number";
        const byExp = [...D.players].sort((a, c) => hasX(a) !== hasX(c) ? (hasX(a) ? -1 : 1) : hasX(a) && a.xr !== c.xr ? a.xr - c.xr : a.adp_rank - c.adp_rank);
        const first = byExp.slice(0, 46);
        if (R.length !== first.length) fail.push(`${tag}: ${R.length} rows before "Show all", expected ${first.length}`);
        R.forEach((r, i) => {
          const p = first[i] || {};
          if (r.pid !== String(p.id)) { if (i === 0 || R[i - 1].pid === String((first[i - 1] || {}).id)) fail.push(`${tag}: row ${i + 1} is ${r.pid}, not ${p.id} (expert order)`); return; }
          // Ranked: the expert rank is big and the ADP small. Unranked: no big number, only the small ADP.
          // (no expert list at all: the ADP is the big number, as there is nothing else)
          if (hasX(p) && r.big !== String(p.xr)) fail.push(`${tag}: ${p.name}'s main number is "${r.big}", not his expert rank ${p.xr}`);
          if (!hasX(p) && D.experts && r.big) fail.push(`${tag}: ${p.name} has no expert rank but shows a main number "${r.big}"`);
          if (!D.experts && r.big !== (+p.adp).toFixed(1)) fail.push(`${tag}: ${p.name}'s main number is "${r.big}", not his ADP`);
          if (D.experts && r.small !== `ADP ${(+p.adp).toFixed(1)}`) fail.push(`${tag}: ${p.name}'s small number is "${r.small}", not "ADP ${(+p.adp).toFixed(1)}"`);
          if (!D.experts && r.small) fail.push(`${tag}: ${p.name} shows "${r.small}" with no expert list`);
          if (/[▲▼]/.test(r.txt)) fail.push(`${tag}: ${p.name}'s row carries a drafter-gap arrow`);
          // Kept players are struck through; mine reads "Your keeper · rd N" and isn't.
          if (p.keeper && !p.keeper.me && (!r.kept || !/line-through/.test(r.strike))) fail.push(`${tag}: ${p.name} is a likely keeper but isn't struck through`);
          if (p.keeper && p.keeper.me && (!r.mine || !r.txt.includes(p.keeper.label) || /line-through/.test(r.strike))) fail.push(`${tag}: my keeper ${p.name} doesn't read "${p.keeper.label}"`);
          if (!p.keeper && (r.kept || r.mine || /line-through/.test(r.strike))) fail.push(`${tag}: ${p.name} is marked kept without a keeper entry`);
        });
        // A band at each of my picks that falls among the rows shown, in order (placed by open players gone, in this list's order); a round without a pick says so.
        // (a pick's band sits above the first open player still there, so it shows while one such row is on screen)
        const openIn = first.filter(p => !p.keeper).length;
        const mine = (D.my_picks || []).filter(k => typeof k.after === "number" && k.after <= openIn - 1).sort((x, y) => x.overall - y.overall);
        let B = await bands();
        const pickBands = B.filter(t => t.startsWith("Your pick "));
        const wantBands = mine.map(k => `Your pick ${k.label}${k.keeper ? `keeper: ${(DP[String(k.keeper)] || {}).name}` : ""}`);
        if (pickBands.join("|").replace(/ (?=keeper:)/g, "") !== wantBands.join("|")) fail.push(`${tag}: pick bands ${JSON.stringify(pickBands)}, expected ${JSON.stringify(wantBands)}`);
        const lastRound = mine.length ? mine[mine.length - 1].round : 0;
        for (const r of (D.no_pick_rounds || []).filter(r => r < lastRound))
          if (!B.some(t => new RegExp(`^Round ${r}\\s*no pick$`).test(t))) fail.push(`${tag}: no "Round ${r} no pick" band`);
        for (const t of B.filter(t => /no pick/.test(t))) if (t.split(/\s+/).length > 5) fail.push(`${tag}: a no-pick band runs long: "${t}"`);
        // Tapping a row opens our number in place: one line (this season's scoring rank), no table and no tiles.
        const tapId = String((first.find(p => p.ours && typeof p.ours.rank === "number") || first[0]).id), tapP = DP[tapId];
        await page.click(`#draft-list details.row[data-pid="${tapId}"] > summary`);
        const body = await page.$eval(`#draft-list details.row[data-pid="${tapId}"]`, e => ({ open: e.open, txt: e.querySelector(".rowbody").textContent.replace(/\s+/g, " ").trim(),
          extra: e.querySelectorAll(".rowbody table, .rowbody .tile").length, lines: e.querySelector(".rowbody").children.length }));
        if (!body.open) fail.push(`${tag}: tapping ${tapP.name} doesn't open his row`);
        if (tapP.ours && typeof tapP.ours.rank === "number" && !body.txt.startsWith(`On this season's scoring: #${tapP.ours.rank} overall`)) fail.push(`${tag}: ${tapP.name}'s opened row says "${body.txt}", not "On this season's scoring: #${tapP.ours.rank} overall"`);
        if (body.extra || body.lines > 1) fail.push(`${tag}: ${tapP.name}'s opened row holds more than one line`);
        if (/spots (?:higher|lower)|where drafters take/.test(body.txt)) fail.push(`${tag}: ${tapP.name}'s opened row carries a verdict on the drafters`);
        if (/\d+\.\d/.test(body.txt)) fail.push(`${tag}: ${tapP.name}'s opened row repeats a number ("${body.txt}")`);
        const noNum = first.find(p => p.ours && p.ours.none);
        if (noNum && !(await page.$eval(`#draft-list details.row[data-pid="${noNum.id}"] .rowbody`, e => e.textContent)).includes(noNum.ours.none))
          fail.push(`${tag}: ${noNum.name}'s opened row doesn't say why he has no number`);
        await page.click(`#draft-list details.row[data-pid="${tapId}"] > summary`);
        // Controls: 44px or more, each of them.
        const tinyD = async () => page.$$eval("#draft .dchip, #draft .dtog, #draft #draft-more, #draft details.row > summary", els => els
          .filter(e => e.offsetParent !== null).map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim().slice(0, 24), r.width, r.height]; })
          .filter(([, w, h]) => w < 44 || h < 44));
        for (const [t, w, h] of await tinyD()) fail.push(`${tag}: control "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
        // "Show likely keepers" off: no kept row; on again: back.
        const anyKept = D.players.some(p => p.keeper);
        if (anyKept !== !!(await page.$("#draft-kept"))) fail.push(`${tag}: the keepers switch ${anyKept ? "is missing" : "shows with no keepers"}`);
        if (anyKept) {
          await page.click("#draft-kept");
          R = await rows();
          if (R.some(r => DP[r.pid].keeper)) fail.push(`${tag}: a kept player still shows with "Show likely keepers" off`);
          if ((await page.getAttribute("#draft-kept", "aria-checked")) !== "false") fail.push(`${tag}: the keepers switch doesn't say it is off`);
          await page.click("#draft-kept");
        }
        // A position chip keeps only that position, still in expert order.
        const chips = await page.$$eval("#draft .dchip", els => els.map(e => e.textContent.trim()));
        if (chips[0] !== "All" || chips.length < 2) fail.push(`${tag}: position chips ${JSON.stringify(chips)}`);
        const pos = chips.find(c => c !== "All" && D.players.some(p => p.pos === c));
        if (pos) {
          await page.click(`#draft .dchip[data-dpos="${pos}"]`);
          R = await rows();
          const wantP = byExp.filter(p => p.pos === pos).slice(0, 46).map(p => String(p.id));
          if (R.map(r => r.pid).join() !== wantP.join()) fail.push(`${tag}: the ${pos} chip shows ${R.length} rows, expected the first ${wantP.length} ${pos} in expert order`);
          B = (await bands()).filter(t => t.startsWith("Your pick "));
          const stacked = await page.$$eval("#draft-list .grp + .grp", els => els.length);
          if (stacked) fail.push(`${tag}: ${stacked} pick bands stack with nobody between them under the ${pos} chip`);
          await page.click('#draft .dchip[data-dpos="All"]');
        }
        // "Show all N": every player, and still no sideways scroll or small control.
        if (D.players.length > 46) {
          const moreTxt = (await page.textContent("#draft-more")).trim();
          if (moreTxt !== `Show all ${D.players.length} players`) fail.push(`${tag}: the more control reads "${moreTxt}"`);
          await page.click("#draft-more");
          R = await rows();
          if (R.length !== D.players.length) fail.push(`${tag}: "Show all" shows ${R.length} of ${D.players.length} players`);
          const overflowD = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
          if (overflowD > 1) fail.push(`${tag}: page scrolls sideways by ${overflowD}px with every player shown`);
          for (const [t, w, h] of await tinyD()) fail.push(`${tag}: control "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px (all shown)`);
          if (expect.shots) await page.screenshot({ path: path.join(expect.shots, `draft_all_${scheme}.png`), fullPage: true });
          await page.click('#draft .dchip[data-dpos="All"]');   // back to the first rows
        } else if (await page.$("#draft-more")) fail.push(`${tag}: "Show all" with ${D.players.length} players`);
        // Nothing of Sleeper's projection on the tab: the board block carries none, and the page shows none.
        if (/"pts_|"proj_pts_sleeper|sleeper_pts/.test(JSON.stringify(D))) fail.push(`${tag}: board.draft carries Sleeper's projected points`);
        await page.evaluate(() => window.scrollTo(0, 0));
      }
      if (view === "keepers") {
        if (!(await page.$("#keepers > #keep-hero"))) fail.push(`${scheme}/Keepers: no verdict hero`);
        else if ((await page.$eval("#keepers", e => [...e.children].findIndex(c => c.id === "keep-hero"))) > 1)
          fail.push(`${scheme}/Keepers: the verdict doesn't lead the view`);
        const tinyK = await page.$$eval("#keepers details.row > summary, #keepers details > summary", els => els
          .filter(e => e.offsetParent !== null).map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim().slice(0, 20), r.width, r.height]; })
          .filter(([, w, h]) => w < 44 || h < 44));
        for (const [t, w, h] of tinyK) fail.push(`${scheme}/Keepers: "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
        const g = (board.keepers || {}).gamble || [];
        const gn = await page.$$eval("#keep-gamble details.row", els => els.length);
        if (gn !== g.length) fail.push(`${scheme}/Keepers: the gamble-on list shows ${gn} rows for ${g.length}`);
        // A late-round player of mine on the gamble-on list is shown there only, never also in Your candidates.
        const twice = await page.evaluate(() => { const g = new Set([...document.querySelectorAll("#keep-gamble details.row")].map(e => e.dataset.pid));
          return [...document.querySelectorAll("#keep-cands details.row")].map(e => e.dataset.pid).filter(id => g.has(id)); });
        if (twice.length) fail.push(`${scheme}/Keepers: ${twice.join(", ")} in both Your candidates and Gamble on`);
        // Open (a card) with fewer than 2 possible keepers, folded ("Long shots (N)") at 2+.
        if (g.length) {
          const tag = await page.$eval("#keep-gamble", e => e.tagName);
          const want = board.keepers.gamble_open === false ? "DETAILS" : "SECTION";
          if (tag !== want) fail.push(`${scheme}/Keepers: the gamble-on list is ${tag === "DETAILS" ? "folded" : "open"} with gamble_open ${board.keepers.gamble_open}`);
        }
        // The experts' price (adp.attach; owner, 29 Dec 2026: "compared to the pro's adp"): Python builds each keeper
        // row's line once and the page prints it as the last line of the opened row (meta); the section's note
        // (before February) is said once, with no per-row line; each line is capped and never says "slot".
        const KP = board.keepers || {};
        const kexp = await page.$$eval("#keep-cands details.row, #keep-gamble details.row", els => els.map(e => {
          const b = e.querySelector(".rowbody"), last = b && b.lastElementChild;
          return { pid: e.dataset.pid, gamble: !!e.closest("#keep-gamble"), last: last ? last.textContent.replace(/\s+/g, " ").trim() : "",
            meta: !!(last && last.classList.contains("meta")),
            n: [...(b ? b.querySelectorAll("div") : [])].filter(m => /^Experts\b/.test(m.textContent.trim())).length };
        }));
        for (const r of kexp) {
          const x = ((r.gamble ? KP.gamble : KP.mine) || []).find(y => y && String(y.id) === r.pid);
          const line = x && x.adp && x.adp.line;
          if (line) {
            if (r.last !== line || !r.meta) fail.push(`${scheme}/Keepers: ${x.name}'s opened row ends "${r.last.slice(0, 60)}", not his experts' line "${line}"`);
            if (r.n !== 1) fail.push(`${scheme}/Keepers: ${x.name}'s opened row says the experts' price ${r.n} times`);
            if (line.length > 140 || (line.match(/[.!?](\s|$)/g) || []).length > 2 || /\bslot\b/i.test(line)) fail.push(`${scheme}/Keepers: experts' line over the cap or says "slot": "${line}"`);
          } else if (r.n) fail.push(`${scheme}/Keepers: ${x ? x.name : r.pid} shows an experts' line the board doesn't have`);
        }
        const ktxt = await page.$eval("#keepers", e => e.textContent.replace(/\s+/g, " "));
        if (KP.adp_note) {
          const times = ktxt.split(KP.adp_note).length - 1;
          if (times !== 1) fail.push(`${scheme}/Keepers: "${KP.adp_note}" said ${times} times, not once`);
        }
        // No sideways scroll at 360x640 with every keeper row open (the longest line is "Experts 14 Feb: 11th-round
        // price · costs an 11th you'd need back").
        const vp0 = page.viewportSize();
        await page.setViewportSize({ width: 360, height: 640 });
        await page.evaluate(() => document.querySelectorAll("#keepers details").forEach(d => { d.open = true; }));
        const kover = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
        if (kover > 1) fail.push(`${scheme}/Keepers: ${kover}px sideways scroll at 360x640 with the rows open`);
        await page.evaluate(() => document.querySelectorAll("#keepers details").forEach(d => { d.open = false; }));
        if (vp0) await page.setViewportSize(vp0);
        // What the experts' price is lives behind ⓘ, once, when the board carries it.
        const anyAdp = (KP.mine || []).some(x => x && x.adp) || !!KP.adp_note;
        if (anyAdp) {
          const about = await page.$eval("#about", e => e.textContent.replace(/\s+/g, " "));
          if ((about.split("Experts' price: the round where FantasyPros' consensus ADP has him").length - 1) !== 1)
            fail.push(`${scheme}/Keepers: How this works doesn't name the experts' price source once`);
        }
      }
      // FantasyPros' own numbers are never published (their terms): a keeper row's `adp.adp` (ledger-style, stripped by
      // display.public_board) never shows anywhere on the page, folded text and How this works included.
      if (view === "keepers" || view === "waivers") {
        const fpNums = [];
        const walkAdp = o => { if (Array.isArray(o)) o.forEach(walkAdp); else if (o && typeof o === "object") {
          if (o.adp && typeof o.adp === "object" && "line" in o.adp && typeof o.adp.adp === "number") fpNums.push(String(o.adp.adp));
          Object.values(o).forEach(walkAdp); } };
        walkAdp([board.keepers, board.waivers]);
        const body = await page.evaluate(() => document.body.textContent);
        for (const v of new Set(fpNums)) if (v.includes(".") && body.includes(v)) fail.push(`${scheme}/${view}: FantasyPros' ADP ${v} shows on the page`);
      }
      // The Waivers keeper chip gains " · experts rd N" only when the experts' price is read (state ok, or a dated
      // cached list), never before February.
      if (view === "waivers") {
        for (const t of ((board.waivers || {}).targets || [])) {
          const k = t && t.keeper;
          if (!k || !k.keepable || !(k.value > 0)) continue;
          const chipTxt = await page.$$eval(`#adds details.row[data-pid="${t.player_id}"] > summary .chip`, els => els.map(e => e.textContent).join(" | "));
          const a = k.adp, want = a && typeof a.round === "number" && (a.state === "ok" || a.as_of) ? ` · experts rd ${a.round}` : "";
          if (!chipTxt.includes("Keeps rd")) continue;   // a row not listed in Best adds
          if (want && !chipTxt.includes(want)) fail.push(`${scheme}/Waivers: ${t.name}'s keeper chip lacks "${want.trim()}"`);
          if (!want && /experts rd/.test(chipTxt)) fail.push(`${scheme}/Waivers: ${t.name}'s keeper chip shows an experts' round before it is read`);
        }
      }
      if (view === "trades") {
        const tiny = await page.$$eval("#trades .tctl input, #trades .tctl select", els => els
          .map(e => { const r = e.getBoundingClientRect(); return [e.id, r.width, r.height]; }).filter(([, w, h]) => w > 0 && (w < 44 || h < 44)));
        for (const [t, w, h] of tiny) fail.push(`${scheme}/Trades: control "${t}" is ${Math.round(w)}×${Math.round(h)}px, under 44px`);
        // Get a pick (owner, 29 Nov): any round can be chosen, each shows the teams holding it.
        // Keepers table (owner, 2 Dec): one row a team once the board carries the keeper count.
        const kl = ((board.keepers || {}).league || []);
        if ((board.keepers || {}).mine && kl.length && kl.every(t => typeof t.count === "number")) {
          const kn = await page.$$eval("#keepers table.kteams tr.kt", els => els.length);
          if (kn !== kl.length) fail.push(`${scheme}/League: the keepers table has ${kn} rows for ${kl.length} teams`);
        }
        const ph = (board.trades || {}).pick_hunt;
        const phRounds = Object.values((ph && ph.rounds) || {}).filter(r => r && (r.teams || []).length);
        if (phRounds.length) {
          if (!(await page.$("#pick-hunt #ph-round"))) fail.push(`${scheme}/Trades: no "Get a pick" round selector`);
          else {
            for (const r of [phRounds[0], phRounds[phRounds.length - 1]]) {
              await page.selectOption("#ph-round", String(r.round));
              const n = await page.$$eval("#ph-body details.row", els => els.length);
              if (n !== r.teams.length) fail.push(`${scheme}/Trades: Get a pick round ${r.round} shows ${n} teams, not ${r.teams.length}`);
              // Each holder says whether it needs the pick for its own keeper or can spare it (owner, 2 Dec).
              if (r.teams.every(t => t.mark)) {
                const marks = await page.$$eval("#ph-body details.row > summary", els => els.map(e => [...e.querySelectorAll(".ph-mark")].map(m => m.textContent)));
                const bad = marks.filter(m => m.length !== 1 || !/^(Spare$|Needs it for \S)/.test(m[0])).length;
                if (bad) fail.push(`${scheme}/Trades: Get a pick round ${r.round}: ${bad} holder row(s) without "needs it for <player>" or "spare"`);
              }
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
          // No "tap a row for why" (its keeper weight, owner 5 Dec 2026): the row has no why to open.
          if (await page.$("#tc-body tr.whyrow")) fail.push(`${scheme}/Trades: a chart row still opens a why`);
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
      const sgTexts = viewSugg(view, (board.suggestions || {})[key] || (key === "coming" ? (board.suggestions || {}).byes : null))
        .slice(0, 3).map(x => x.text);
      const sg = sgTexts.length;
      const cardSel = `#${view} > #sugg-${view}`;
      const card = await page.$$eval(cardSel, els => els.map(e => ({ n: e.querySelectorAll("details.sg").length,
        texts: [...e.querySelectorAll("details.sg > summary b")].map(b => b.textContent),
        shown: [...e.querySelectorAll("details.sg")].filter(d => d.offsetParent !== null).length,
        more: [...e.querySelectorAll(".sg-more")].filter(b => b.offsetParent !== null).map(b => { const r = b.getBoundingClientRect(); return [b.textContent.trim(), r.width, r.height]; }) })));
      // The view's decision, which starts on the first screen (three quarters of the window's height).
      const lead = { week: "#compare", waivers: "#adds", trades: (await page.$("#trade-search")) ? "#trade-search" : "#trade-chart" }[view];
      const leadTop = async () => (lead && await page.$(lead)) ? page.$eval(lead, e => e.getBoundingClientRect().top + window.scrollY) : null;
      const vh = await page.evaluate(() => window.innerHeight);
      if (["week", "waivers", "trades", "wrap", "league", "keepers", "coming"].includes(view)) {
        if (sg && !card.length) fail.push(`${scheme}/${view}: Suggestions card missing`);
        if (!sg && card.length) fail.push(`${scheme}/${view}: Suggestions card shown with no suggestions`);
      }
      for (const c of card) {
        const n = Math.min(sg, 3);
        if (c.n !== n) fail.push(`${scheme}/${view}: Suggestions shows ${c.n} items, expected ${n}`);
        else if (c.texts.join("\n") !== sgTexts.join("\n")) fail.push(`${scheme}/${view}: Suggestions shows ${JSON.stringify(c.texts)}, expected ${JSON.stringify(sgTexts)}`);
        // All of them show, with no "more" control, unless the view's decision would then start below the
        // first screen; only then the first shows and "N more" (44px or more) opens the rest. Not folded
        // where it should be: the first-screen check below fails. A view with no such rule never folds.
        const more = c.more.length > 0;
        if (more && (n <= 1 || c.more.length > 1 || c.more[0][0] !== `${n - 1} more`)) fail.push(`${scheme}/${view}: Suggestions' "more" control reads ${JSON.stringify(c.more.map(x => x[0]))} over ${n} suggestions`);
        if (c.shown !== (more ? Math.min(n, 1) : n)) fail.push(`${scheme}/${view}: ${c.shown} of ${n} suggestions show ${more ? 'before "more" is tapped, expected 1' : 'with no "more" control'}`);
        if (more && (await leadTop()) === null) fail.push(`${scheme}/${view}: Suggestions folded on a view with no first-screen rule`);
        if (more) {
          if (c.more[0][1] < 44 || c.more[0][2] < 44) fail.push(`${scheme}/${view}: the "${c.more[0][0]}" control is ${Math.round(c.more[0][1])}×${Math.round(c.more[0][2])}px, under 44px`);
          await page.click(`${cardSel} .sg-more`);
        }
        const open = await page.$eval(cardSel, e => ({ shown: [...e.querySelectorAll("details.sg")].filter(d => d.offsetParent !== null).length,
          small: [...e.querySelectorAll("details.sg > summary")].filter(s => s.offsetParent !== null && s.getBoundingClientRect().height < 44).length }));
        if (more && open.shown !== n) fail.push(`${scheme}/${view}: "more" opens ${open.shown} of ${n} suggestions`);
        if (open.small) fail.push(`${scheme}/${view}: ${open.small} suggestion rows under 44px`);
        if (more) {
          const t = await leadTop();
          if (t !== null && t <= vh * 0.75) fail.push(`${scheme}/${view}: Suggestions folded though ${lead} starts ${Math.round(t)}px down with all ${n} showing, on the first screen (${vh}px)`);
          await page.click(`${cardSel} .sg-more`);      // folded again: the first-screen check below reads the page as it loads
        }
      }
      // QB changes: the rows start where the card's header does (they sat 16px to its left).
      if (view === "week" && await page.$("#qb-changes .item")) {
        const [hx, rx] = await page.$eval("#qb-changes", e => [e.querySelector(".ch h2"), e.querySelector(".item")].map(x => Math.round(x.getBoundingClientRect().left)));
        if (Math.abs(hx - rx) > 1) fail.push(`${scheme}/week: QB-changes rows start ${rx}px from the left, the card's header at ${hx}px`);
      }
      // New play caller (board.caller_changes): a team outside the board folds; each line is two different men and
      // never says "slot"; the opened card says our numbers don't change.
      if (view === "week" && await page.$("#caller-changes")) {
        const loose = await page.$$eval("#caller-changes .cc-rows > .cc-item", els => els.map(e => e.textContent.replace(/\s+/g, " ")));
        for (const t of loose) if (!/Your players:|Free agents:/.test(t)) fail.push(`${scheme}/week: New play caller lists a team that doesn't touch the board outside its fold: "${t.slice(0, 60)}"`);
        const lines = await page.$$eval("#caller-changes .cc-item > summary", els => els.map(e => e.textContent.replace(/\s+/g, " ").trim()));
        for (const t of lines) {
          const m = t.match(/→\s*(.+?)\s*·/), o = t.match(/new [a-z ]+, (.+?)\s*→/);
          if (!m || !o || o[1].toLowerCase() === m[1].toLowerCase()) fail.push(`${scheme}/week: a New play caller line isn't "old → new": "${t}"`);
        }
        const all = await page.$eval("#caller-changes", e => e.textContent);
        if (/\bslots?\b/i.test(all)) fail.push(`${scheme}/week: New play caller says "slot"`);
        if (!/our numbers don't change/.test(all)) fail.push(`${scheme}/week: New play caller doesn't say our numbers don't change`);
      }
      if (view === "week") {
        const bars = await page.$$eval("#week .span", els => els.map(e => {
          const i = e.querySelector("i"), b = e.querySelector("b");
          if (!i) return null;
          const cs = getComputedStyle(i), mk = [cs.maskImage, cs.webkitMaskImage].find(x => x && x !== "none") || "";
          return { label: e.getAttribute("aria-label") || "", left: parseFloat(i.style.left), width: parseFloat(i.style.width), tick: b ? parseFloat(b.style.left) : null, mask: mk };
        }).filter(Boolean));
        for (const msg of rangeBarFaults(bars)) fail.push(`${scheme}/week: ${msg}`);
        if (bars.some(b => b.tick !== null) && !/Darker = more likely: the bar runs from a 1-in-10 bad week to a 1-in-10 big week/.test(await page.textContent("body")))
          fail.push(`${scheme}/week: How this works doesn't say what the bar's shading means`);
      }
      // The decision starts on the first screen.
      await page.evaluate(() => window.scrollTo(0, 0));
      const top = await leadTop();
      if (top !== null) {
        if (top > vh * 0.75) fail.push(`${scheme}/${view}: ${lead} starts ${Math.round(top)}px down, below the first screen (${vh}px)`);
      }
      let overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (overflow > 1) fail.push(`${scheme}/${view}: page scrolls sideways by ${overflow}px`);
      if (expect.shots) await page.screenshot({ path: path.join(expect.shots, `${view}_${scheme}.png`), fullPage: false });
      await page.evaluate(() => document.querySelectorAll("main > .view:not([hidden]) details").forEach(d => { d.open = true; }));
      await page.evaluate(() => document.querySelectorAll("main > .view:not([hidden]) .sg-rest").forEach(r => { r.hidden = false; }));
      overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      if (overflow > 1) fail.push(`${scheme}/${view}: page scrolls sideways by ${overflow}px with every section open`);
      // One fact once, in marks (owner, 2 Dec): no zero items in the stakes, no number said twice in an opened add.
      const said = await page.evaluate(() => ({ all: document.querySelector("main > .view:not([hidden])").textContent,
        adds: [...document.querySelectorAll("#adds details.row .rowbody")].map(e => e.textContent) }));
      for (const [re, what] of [[/[+-]0\.0%/, "a zero item in a stakes line"], [/\(\+0\.0% to win/, "the old stakes sentence"],
        [/alone: [\d.]+/, "an \"alone:\" number"], [/Likely winning bid/, "the market said twice"], [/Worth \$\d+ to you/, "the old bid sentence"],
        // (The wrap is cached on live boards until its next rebuild, so its old words aren't checked here.)
        ...(view === "wrap" ? [] : [[/if he play(s|ed)/i, "\"if he plays\""]])])
        if (re.test(said.all)) fail.push(`${scheme}/${view}: ${what}: "${(said.all.match(re) || [""])[0]}"`);
      for (const t of said.adds) if ((t.match(/[Ww]orth \$\d+/g) || []).length > 1) fail.push(`${scheme}/${view}: an opened add says its worth twice`);
      await page.evaluate(() => document.querySelectorAll("main > .view:not([hidden]) details").forEach(d => { d.open = false; }));
      await page.evaluate(() => document.querySelectorAll("main > .view:not([hidden]) .sg-rest").forEach(r => { r.hidden = true; }));
    }
    for (const [sel, min] of Object.entries(expect.count || {})) {
      const got = await page.$$eval(sel, els => els.length);
      if (got < min) fail.push(`${scheme}: ${got} × "${sel}", expected at least ${min}`);
    }
    for (const [sel, n] of Object.entries(expect.exact || {})) {
      const got = await page.$$eval(sel, els => els.length);
      if (got !== n) fail.push(`${scheme}: ${got} × "${sel}", expected exactly ${n}`);
    }
    for (const [sel, subs] of Object.entries(expect.text || {})) {
      const txt = await page.$$eval(sel, els => els.map(e => e.textContent.replace(/\s+/g, " ")).join(" | "));
      for (const s of subs) if (!txt.includes(s)) fail.push(`${scheme}: "${sel}" lacks "${s}"`);
    }
    for (const [sel, subs] of Object.entries(expect.notext || {})) {
      const txt = await page.$$eval(sel, els => els.map(e => e.textContent.replace(/\s+/g, " ")).join(" | "));
      for (const s of subs) if (txt.includes(s)) fail.push(`${scheme}: "${sel}" shows "${s}"`);
    }
    // attr: { selector: { attribute: a substring every match's attribute must hold } }
    for (const [sel, attrs] of Object.entries(expect.attr || {})) {
      for (const [name, s] of Object.entries(attrs)) {
        const got = await page.$$eval(sel, (els, n) => els.map(e => e.getAttribute(n) || ""), name);
        if (!got.length || got.some(v => !v.includes(s))) fail.push(`${scheme}: "${sel}" ${name} lacks "${s}" (${got.join(" | ") || "no match"})`);
      }
    }
    // ---- One team score, every view (owner, 28 Dec 2026: "Same data displaying differently depending on location
    // is inexcusable") ----
    // teamScore: {me, them, markMe, markThem, where?} the texts every view must print (board.score through one helper),
    // or {none: true}: a board without board.score prints no team total anywhere. Each view's total is a .tscore
    // (data-side me/them) and each side's to-play mark a .tmark; all copies must read the same.
    if (expect.teamScore) {
      const T = expect.teamScore;
      const where = T.where || [["week", "#matchup"], ["week", "#compare #grp-start"], ["wrap", "#wrap .wv-lede"]];
      for (const [view, sel] of where) {
        await go(view);
        if (!(await page.$(sel))) { fail.push(`${scheme}/${view}: no "${sel}" to read the team score in`); continue; }
        const got = await page.$$eval(`${sel} .tscore, ${sel} .tmark`, els => els.map(e => [e.classList.contains("tscore") ? "n" : "m", e.dataset.side, e.textContent.replace(/\s+/g, " ").trim()]));
        const of = (k, side) => got.filter(g => g[0] === k && g[1] === side).map(g => g[2]);
        if (T.none) {
          if (got.length) fail.push(`${scheme}/${view}: "${sel}" prints a team total with no board.score (${got.map(g => g[2]).join(", ")})`);
          const txt = await page.$eval(sel, e => e.matches("#matchup") ? (e.querySelector("h2.score") || { textContent: "" }).textContent : "");
          if (/\d+\.\d/.test(txt)) fail.push(`${scheme}/${view}: the hero prints "${txt.trim()}" with no board.score`);
          continue;
        }
        const sides = sel.includes("grp-start") ? [["me", T.me, T.markMe]] : [["me", T.me, T.markMe], ["them", T.them, T.markThem]];
        for (const [side, num, mark] of sides) {
          const ns = of("n", side), ms = of("m", side);
          if (num == null) { if (ns.length) fail.push(`${scheme}/${view}: "${sel}" prints a ${side} total (${ns.join(", ")}) where there is none`); }
          else if (!ns.length || ns.some(x => x !== num)) fail.push(`${scheme}/${view}: "${sel}" ${side} total reads ${ns.length ? ns.join(" / ") : "nothing"}, board.score says ${num}`);
          if (mark) { if (!ms.length || ms.some(x => x !== mark)) fail.push(`${scheme}/${view}: "${sel}" ${side} mark reads "${ms.join(" / ") || "nothing"}", expected "${mark}"`); }
          else if (ms.length) fail.push(`${scheme}/${view}: "${sel}" carries a ${side} to-play mark "${ms.join(" / ")}" with nobody left`);
        }
      }
    }
    // ---- One source per number, every view (owner, 28 Dec 2026: "Check the entire site. Not allowed") ----
    // same: [{q, value, not?, where: [[view, selector] | ["js", expression]]}]: every view of one quantity prints
    // `value` (the one field's text) and none prints a `not` value (what a second source would say). A "js" entry
    // is a page expression returning text (Start/Sit's half, drawn with the page's own ssHalf).
    // Rest of season per week, one basis (audit row 7; "The page shows if-plays per week"): my K/DEF's "Yours ... ROS"
    // and "Playoffs" and every Best adds "Drop" line read the lineup row's number (players[].ros.value_if_plays ??
    // value); a spare K/DEF's weekly gain never prints as a value with "/wk".
    {
      const W = board.waivers || {}, ifp = (r, k) => r && (r[k + "_if_plays"] ?? r[k]);
      const wv = (W.kicker || W.defense || (W.targets || []).length || (W.drop_candidates || []).length) ? await (async () => { await go("waivers"); return true; })() : false;
      for (const k of wv && !W.final_week ? ["kicker", "defense"] : []) {   // the final week shows this week only
        const m = (W[k] || {}).mine, P = m && PL[String(m.id)], r = P && P.ros;
        if (!r || ifp(r, "value") == null) continue;
        const txt = await page.$$eval("#waivers .meta", els => els.map(e => e.textContent.replace(/\s+/g, " ")).filter(t => t.startsWith("Yours:")).join(" | "));
        const want = `ROS ${one(ifp(r, "value"))}` + (ifp(r, "playoff_avg") != null ? ` · Playoffs ${one(ifp(r, "playoff_avg"))}` : "");
        if (txt && !txt.includes(want)) fail.push(`${scheme}/waivers: ${k} "${txt.slice(0, 120)}" lacks "${want}" (the lineup row's rest of season)`);
      }
      const byName = Object.fromEntries((board.players || []).map(p => [String(p.name), p]));
      const drops = wv ? await page.$$eval("#adds li[data-drop]", els => els.map(e => [e.getAttribute("data-drop"), e.textContent.replace(/\s+/g, " ")])) : [];
      const spare = new Set((W.drop_candidates || []).filter(d => d && d.spare).map(d => String(d.name)));
      for (const [nm, txt] of drops) {
        const m = txt.match(/(\d+\.\d)\/wk/), r = (byName[nm] || {}).ros;
        if (spare.has(nm)) { if (m) fail.push(`${scheme}/waivers: spare ${nm}'s drop line prints a gain as a value "${m[0]}"`); continue; }
        if (m && r && ifp(r, "value") != null && m[1] !== one(ifp(r, "value"))) fail.push(`${scheme}/waivers: drop ${nm} reads ${m[0]}, his row's rest of season is ${one(ifp(r, "value"))}/wk`);
      }
      if (wv) {
        const items = await page.$$eval("#waivers .item[data-drop]", els => els.map(e => [e.getAttribute("data-drop"), e.textContent.replace(/\s+/g, " ")]));
        for (const [nm, txt] of items) if (spare.has(nm) && /\d+\.\d\/wk(?! from)/.test(txt)) fail.push(`${scheme}/waivers: spare ${nm} reads its gain as a value: "${txt.slice(0, 100)}"`);
      }
    }
    // ---- Every waiver needs a reason (owner, 1 Jan 2027: "Every waiver needs a reason. If no reason, it's a "gamble".
    // Also, no more weeks after this one."; waivers.add_reason) ----
    // Each Best adds row, Your moves step, block row and stash row opens with its add_reason.text; a gamble
    // (waivers.gamble) is never a Best adds row and is listed under Players to gamble on, labelled "Gamble"; in the
    // season's last week (waivers.final_week) the Waivers view and its suggestions never say a later week.
    {
      const W = board.waivers || {};
      const R = {};
      for (const r of [].concat(W.targets || [], W.blocks || [])) if (r && r.add_reason && r.add_reason.text) R[String(r.player_id)] = r.add_reason.text;
      for (const s of [].concat((W.plan && W.plan.steps) || [])) if (s && s.add && s.add_reason && s.add_reason.text) { R[String(s.add.id)] ??= s.add_reason.text; R["p" + s.add.id] = s.add_reason.text; }
      for (const q of W.stash_next || []) if (q && q.add_reason && q.add_reason.text) R["s" + q.id] = q.add_reason.text;
      const G = (W.gamble || []).filter(g => g && g.name);
      if (Object.keys(R).length || G.length || W.final_week) {
        await go("waivers");
        const leads = await page.$$eval("#adds details.row[data-pid] > summary .who > .meta, #plan li.plan-step[data-pid] .rsnline, #blocks .blockrow[data-pid] .meta, #stashnext details.gbrow[data-stash] .gbwhy",
          els => els.map(e => { const h = e.closest("[data-pid],[data-stash]"); return [h.matches("li.plan-step") ? "p" + h.dataset.pid : h.dataset.pid ? h.dataset.pid : "s" + h.dataset.stash, e.textContent.replace(/\s+/g, " ").trim()]; }));
        // A this-week reason gives way to "Kicked off" once his game has started (the page's leadReason).
        for (const [id, txt] of leads) if (R[id] && !txt.startsWith(R[id]) && !txt.startsWith("Kicked off")) fail.push(`${scheme}/waivers: a waiver row doesn't lead with its reason "${R[id]}": "${txt.slice(0, 100)}"`);
        const addIds = new Set(await page.$$eval("#adds details.row[data-pid]", els => els.map(e => e.dataset.pid)));
        const spikeTxt = await page.$$eval("#spikes .gamble", els => els.map(e => e.textContent.replace(/\s+/g, " ")));
        for (const g of G) {
          if (addIds.has(String(g.player_id))) fail.push(`${scheme}/waivers: gamble ${g.name} is a Best adds row`);
          if (!spikeTxt.some(t => t.includes(g.name) && t.includes("Gamble"))) fail.push(`${scheme}/waivers: gamble ${g.name} isn't under Players to gamble on, labelled "Gamble"`);
        }
        if (W.final_week) {
          const LATER = /\/wk|a week|rest of season|playoff|W1[89]|Week 1[89]/i;
          await page.evaluate(() => document.querySelectorAll("main > .view:not([hidden]) details").forEach(d => { d.open = true; }));
          const all = await page.evaluate(() => document.querySelector("main > .view:not([hidden])").textContent.replace(/\s+/g, " "));
          const m = all.match(LATER);
          if (m) fail.push(`${scheme}/waivers: the final week says a later week: "…${all.slice(Math.max(0, m.index - 50), m.index + 40)}…"`);
          const sg = ((board.suggestions || {}).waivers || []).flatMap(s => [s.text, s.why, s.after_kickoff && s.after_kickoff.text, s.after_kickoff && s.after_kickoff.why]).filter(Boolean);
          for (const t of sg) if (LATER.test(t)) fail.push(`${scheme}/waivers: a final-week waiver suggestion says a later week: "${t}"`);
          await page.evaluate(() => document.querySelectorAll("main > .view:not([hidden]) details").forEach(d => { d.open = false; }));
        }
      }
    }
    for (const Q of expect.same || []) {
      for (const [view, sel] of Q.where) {
        let txt = "";
        if (view === "js") txt = await page.evaluate(sel).catch(e => `JS error: ${e.message}`);
        else { await go(view); txt = await page.$$eval(sel, els => els.map(e => e.textContent.replace(/\s+/g, " ").trim()).join(" | ")).catch(() => ""); }
        if (!txt) { fail.push(`${scheme}: ${Q.q}: nothing at "${sel}" (${view})`); continue; }
        if (!txt.includes(Q.value)) fail.push(`${scheme}: ${Q.q}: ${view} "${sel}" reads "${txt.slice(0, 160)}", the one field says "${Q.value}"`);
        for (const x of Q.not || []) if (txt.includes(x)) fail.push(`${scheme}: ${Q.q}: ${view} "${sel}" prints "${x}", a number shown in two views that differs`);
      }
    }
    await startSitFlow(page, scheme, hasTrades);
    await ctx.close();
    if (expect.multi) await multiFlow(scheme, expect.multi);
  }
  if (expect.firstScreen) await firstScreen(expect.firstScreen);
} finally {
  await browser.close();
  srv.close();
}
if (expect.qbRows && qbRowsSeen.size < expect.qbRows) fail.push(`waivers: ${qbRowsSeen.size} QB Best adds rows checked for the "Target share L4" tile, expected ${expect.qbRows}`);
if (fail.length) {
  console.error(`smoke [${label}] FAILED:\n  ` + fail.join("\n  "));
  process.exit(1);
}
console.log(`smoke [${label}] ok`);
