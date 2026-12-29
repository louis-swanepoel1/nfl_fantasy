// The week-timing check of the page smoke test (week timing audit J8/J9, reports/week_timing_audit.md).
// The page is read at a given moment (Date.now injected before any page script runs) and every view is held to
// one rule per defect class, worked out here from the board's own data and the clock, never from the page's code:
//   D2  a player whose game has started shows no start/sit, injury, "this week" or close-call wording, no "Live" once
//       his game is over by the clock, and never a projection as his score (his score, or a dash). "Final" only on a
//       score the build saw final (game_state "final"); a game over by the clock that the build saw live, locked or
//       to come shows "As of <build time>" (stale final, owner 25 Dec 2026), on This week and in Wrap's "so far";
//       every such "Final" is counted in the failures as "stale Final" (the project's measure V);
//   D3  a matchup that is over by the clock has no forecast wording ("Favoured", "Underdog", a win chance, "projected")
//       in the hero or its suggestion;
//   D4  a suggestion with no expiry (expires_utc null) is never hidden, and one whose expiry has passed (with no
//       words for after) is never shown, whatever players it names; the wrap strip of a week under way shows no
//       line about the finished earlier week;
//   D1/D6  a K/DEF row never names the opponent or the QB of a game that has been played, and "Yours" never says
//       "Wk <this week's number>" after his game;
//   D5/D7  a drop candidate or a gamble whose game has been played has no "this wk" / "This week" number;
//   D8  a hold ends with the game it waits for.
//   R3  (final follow-up, 25 Dec 2026) a game whose team is in board.clock.unconfirmed is on until kickoff +
//       game_length_h + confirm_wait_h, then the clock rules: before that nothing calls it over (no "As of" or
//       "Final" on his row or in Wrap's "so far", Start/Sit still on this week's game: "Game on", never "at the
//       last update"); each such statement is counted in the failures as "over too early" (the project's F3).
// Called from smoke.mjs with expect.timing = { moments: [{name, now, shots?: [views]}], shots: dir }.
import path from "path";

const GAME_H = 4;
const ms = iso => Date.parse(iso);
const re = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

export async function timingFlow({ browser, devices, port, board, T, fail }) {
  const clock = board.clock || { kickoffs: {} };
  const lenMs = (clock.game_length_h || GAME_H) * 3600000;
  const kos = clock.kickoffs || {};
  // R3: a team the build saw unconfirmed is held for confirm_wait_h more, at this week's kickoff only; an older board
  // without the fields has no hold.
  const unconf = new Set((clock.unconfirmed || []).map(String));
  const waitMs = (+clock.confirm_wait_h > 0 ? +clock.confirm_wait_h : 0) * 3600000;
  const holdOf = (ko, team) => team != null && unconf.has(String(team)) && kos[team] && ms(kos[team]) === ko ? waitMs : 0;
  const stateAt = (ko, t, team) => ko === undefined || ko === null || !isFinite(ko) ? null : t < ko ? "to come" : t < ko + lenMs + holdOf(ko, team) ? "live" : "final";
  const koOfRow = r => r && r.kickoff_utc ? ms(r.kickoff_utc) : r && r.team && kos[r.team] ? ms(kos[r.team]) : NaN;
  const stateOf = (r, t) => stateAt(koOfRow(r), t, r && r.team);
  // Past the 4 h clock but held (R3): the statements that would call it over are "over too early".
  const heldNow = (r, t) => { const ko = koOfRow(r); return isFinite(ko) && t >= ko + lenMs && stateOf(r, t) === "live"; };
  const PL = Object.fromEntries((board.players || []).map(p => [String(p.id), p]));
  const lastKo = Math.max(...Object.values(kos).map(ms));
  const n1 = v => (+v).toFixed(1);
  // The build time as the page's chip writes it, in the viewer's zone: "HH:MM", with the weekday when the build was
  // on another local day than now.
  const hm = (iso, tz) => Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: tz, weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", hour12: false })
    .formatToParts(new Date(iso)).map(x => [x.type, x.value]));
  const asOfWant = t => { const b = hm(board.generated_at, "Africa/Johannesburg"), n = hm(new Date(t).toISOString(), "Africa/Johannesburg");
    return `As of ${b.day === n.day && b.month === n.month ? "" : b.weekday + " "}${b.hour}:${b.minute}`; };
  // The label a played score must carry: the build's "final", else the clock's "live", else "asof".
  const labelOf = (p, t) => p.game_state === "final" ? "final" : stateOf(p, t) === "final" ? "asof" : "live";

  for (const mo of T.moments) {
    const t = ms(mo.now);
    const tag = `timing/${mo.name}`;
    const ctx = await browser.newContext({ ...devices["iPhone 13"], viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, colorScheme: "dark", timezoneId: "Africa/Johannesburg" });
    await ctx.addInitScript(fixed => {
      const R = Date;
      class FD extends R { constructor(...a) { if (a.length === 0) super(fixed); else super(...a); } static now() { return fixed; } }
      window.Date = FD;
    }, t);
    const page = await ctx.newPage();
    page.on("pageerror", e => fail.push(`${tag}: JS error: ${e.message}`));
    page.on("console", m => { if (m.type() === "error" && !/sleepercdn\.com/.test(m.location().url || "")) fail.push(`${tag}: console error: ${m.text()}`); });
    await page.goto(`http://127.0.0.1:${port}/`);
    await page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"));
    const go = async v => {
      if (await page.isVisible(`nav [data-view="${v}"]`)) await page.click(`nav [data-view="${v}"]`);
      else { await page.click("#morebtn"); await page.click(`#sheet [data-go="${v}"]`); }
      await page.waitForFunction(id => !document.getElementById(id).hidden, v);
    };
    const shots = (mo.shots || []);
    const weekOver = isFinite(lastKo) && t >= lastKo + lenMs;

    // ---- This week ----
    await go("week");
    if (shots.includes("week") && T.shots) await page.screenshot({ path: path.join(T.shots, `${mo.name}_week.png`) });
    await page.evaluate(() => document.querySelectorAll("#week details").forEach(d => { d.open = true; }));
    await page.evaluate(() => document.querySelectorAll("#week .sg-rest").forEach(r => { r.hidden = false; }));
    const rows = await page.$$eval("#compare details.row", els => els.map(e => ({ pid: e.dataset.pid, kind: e.dataset.kind,
      sum: e.querySelector("summary").textContent.replace(/\s+/g, " "), chips: [...e.querySelectorAll("summary .chip")].map(c => c.textContent.trim()), pts: (e.querySelector(".pts") || {}).textContent || "", body: (e.querySelector(".rowbody") || {}).textContent || "" })));
    const ADVICE = /^(?:Start:|Sit:|Close call|Auto-sub|Q$|D$|Out$|IR$|Listed|Doubtful|Questionable|[+-]\d|Check|Late swap|Bye)|in doubt/;
    for (const r of rows) {
      const p = PL[String(r.pid)];
      if (!p) continue;
      const st = stateOf(p, t);
      const played = st === "live" || st === "final" || p.locked || p.game_state === "live" || p.game_state === "final";
      if (!played) continue;
      const who = `${p.name} (${st || p.game_state})`;
      for (const c of r.chips) if (ADVICE.test(c) && c !== "Live" && c !== "Final") fail.push(`${tag}: ${who}: advice or injury chip "${c}" on a played row`);
      if (/in doubt|\* \d+% to play|Close call|starter to beat/.test(r.sum) || /in doubt|\d+% to play/.test(r.body)) fail.push(`${tag}: ${who}: injury or advice wording on a played row: "${r.sum.slice(0, 80)}"`);
      const live = r.chips.includes("Live"), fin = r.chips.includes("Final"), asof = r.chips.filter(c => /^As of /.test(c));
      if (/\b(?:this week|this wk)\b/i.test(r.body)) fail.push(`${tag}: ${who}: "this week" in a played row's detail`);
      if (st === "final" && live) fail.push(`${tag}: ${who}: "Live" after his game is over`);
      const want = labelOf(p, t);
      if (heldNow(p, t) && (fin || asof.length)) fail.push(`${tag}: ${who}: over too early: "${fin ? "Final" : asof[0]}" on a game the build saw unconfirmed, before kickoff + ${(lenMs + waitMs) / 3600000} h`);
      if (want === "final" && (!fin || asof.length)) fail.push(`${tag}: ${who}: the build saw his game final but the row shows ${asof[0] || "no Final chip"}`);
      if (want !== "final" && fin) fail.push(`${tag}: ${who}: stale Final: "Final" on a score the build saw ${p.game_state || (p.locked ? "locked" : "to come")}`);
      if (want === "asof" && (asof.length !== 1 || asof[0] !== asOfWant(t))) fail.push(`${tag}: ${who}: his game is over but the build saw it ${p.game_state || "locked"}: chip "${asof[0] || ""}", want "${asOfWant(t)}"`);
      if (want === "live" && st === "live" && !live) fail.push(`${tag}: ${who}: his game is on but the row has no Live chip`);
      const shown = r.pts.replace(/\s+/g, "");
      if (p.actual_pts !== undefined && p.actual_pts !== null) {
        if (!shown.includes(n1(p.actual_pts))) fail.push(`${tag}: ${who}: shows "${shown}", his score is ${n1(p.actual_pts)}`);
      } else if (shown !== "–") fail.push(`${tag}: ${who}: no score yet but the number is "${shown}" (a dash, never the projection ${n1(p.exp_pts)})`);
      if (p.qb_matchup || p.def_card ? /Defenders out|Line starters out/.test(r.body) : false) fail.push(`${tag}: ${who}: pre-game context in a played row's detail`);
    }
    // The matchup hero.
    const heroTxt = await page.$eval("#matchup", e => e.textContent.replace(/\s+/g, " ")).catch(() => "");
    if (board.matchup && !heroTxt) fail.push(`${tag}: the matchup hero is missing`);
    const FORECAST = /Favoured|Underdog|\d+% to win|projected|to top the median/;
    if (weekOver && FORECAST.test(heroTxt)) fail.push(`${tag}: forecast wording on a finished matchup: "${heroTxt.slice(0, 90)}"`);
    if (weekOver && /\bWinning chance\b|\d+%/.test(heroTxt) && !/Won|Lost|over/i.test(heroTxt)) fail.push(`${tag}: a finished matchup's hero has no result`);
    if (mo.hero) for (const s of mo.hero) if (!heroTxt.includes(s)) fail.push(`${tag}: the matchup hero lacks "${s}": "${heroTxt.slice(0, 120)}"`);
    if (mo.noHero) for (const s of mo.noHero) if (heroTxt.includes(s)) fail.push(`${tag}: the matchup hero shows "${s}"`);

    // ---- Suggestions, every view ----
    const sugViews = { week: "week", waivers: "waivers", wrap: "wrap", coming: "coming" };
    for (const [view, key] of Object.entries(sugViews)) {
      await go(view);
      const items = ((board.suggestions || {})[key] || (key === "coming" ? (board.suggestions || {}).byes : null) || []).filter(x => x && x.text);
      const wrapLive = !!(board.wrap && board.wrap.live);
      const showing = await page.$eval(`#${view}`, e => { const s = e.querySelector(".sugg"); return s ? s.textContent.replace(/\s+/g, " ") : ""; });
      const alive = items.filter(x => !(view === "wrap" && wrapLive && ["wrap_bench", "wrap_lesson"].includes(x.kind)))
        .map(x => {
          const ex = "expires_utc" in x ? x.expires_utc : x.kickoff_utc;
          if (ex === null || ex === undefined || ms(ex) > t || ms(ex) <= ms(board.generated_at)) return { ...x, _live: true };
          return x.after_kickoff && x.after_kickoff.text ? { ...x, ...x.after_kickoff, _live: true } : { ...x, _live: false };
        });
      const first3 = alive.filter(x => x._live).slice(0, 3);
      for (const x of first3) if (x.expires_utc == null && !showing.includes(x.text.slice(0, 40))) fail.push(`${tag}/${view}: a suggestion that never expires is hidden: "${x.text}"`);
      for (const x of alive.filter(x => !x._live)) if (showing.includes(x.text.slice(0, 40))) fail.push(`${tag}/${view}: an expired suggestion still shows: "${x.text}"`);
      if (view === "wrap" && wrapLive) for (const x of items.filter(x => ["wrap_bench", "wrap_lesson"].includes(x.kind))) if (showing.includes(x.text.slice(0, 40))) fail.push(`${tag}/wrap: last week's line over a week under way: "${x.text}"`);
      if (view === "week" && weekOver && FORECAST.test(showing)) fail.push(`${tag}/week: forecast wording in a suggestion on a finished matchup: "${showing.slice(0, 100)}"`);
      if (shots.includes(view) && T.shots) await page.screenshot({ path: path.join(T.shots, `${mo.name}_${view}.png`) });
    }

    // ---- Wrap "Week N so far" (no live wrap): the same label rule; "done" counts only starters the build saw final ----
    await go("wrap");
    const sofar = await page.$$eval("#wrap-sofar tr", els => els.slice(1).map(e => ({ txt: e.textContent.replace(/\s+/g, " "),
      chips: [...e.querySelectorAll(".chip")].map(c => c.textContent.trim()) }))).catch(() => []);
    if (sofar.length) {
      for (const r of sofar) {
        const p = (board.players || []).find(x => x.locked && r.txt.includes(x.name));
        if (!p) continue;
        const want = labelOf(p, t), who = `wrap so far: ${p.name}`;
        if (heldNow(p, t) && (r.chips.includes("Final") || r.chips.some(c => /^As of /.test(c)))) fail.push(`${tag}: ${who}: over too early: a game the build saw unconfirmed is called over before kickoff + ${(lenMs + waitMs) / 3600000} h`);
        if (r.chips.includes("Final") && want !== "final") fail.push(`${tag}: ${who}: stale Final: "Final" on a score the build saw ${p.game_state || "locked"}`);
        if (want === "live" && !r.chips.includes("Live")) fail.push(`${tag}: ${who}: his game is on but no Live chip`);
        if (want !== "live" && r.chips.includes("Live")) fail.push(`${tag}: ${who}: "Live" after his game is over`);
        if (want === "asof" && !r.chips.includes(asOfWant(t))) fail.push(`${tag}: ${who}: stale Final: over by the clock, the build saw it ${p.game_state || "locked"}, but no "${asOfWant(t)}" chip`);
        if (want === "final" && r.chips.some(c => /^As of /.test(c))) fail.push(`${tag}: ${who}: the build saw his game final but the row says "As of"`);
      }
      const startedIds = new Set((board.lineup || []).map(l => String(l.player_id)));
      const nDone = (board.players || []).filter(p => p.locked && p.actual_pts !== null && p.actual_pts !== undefined && startedIds.has(String(p.id)) && p.game_state === "final").length;
      const meta = await page.$eval("#wrap-sofar .ch .meta", e => e.textContent);
      if (!meta.startsWith(`${nDone} starter`)) fail.push(`${tag}: wrap so far: stale Final: "${meta}" counts starters done that the build didn't see final (want ${nDone})`);
    }

    // ---- Start/Sit: a locked row is about this week's game until that game is over (the build saw it final, or by the clock; R3: an unconfirmed
    // game held to kickoff + 7 h), then about his next game; never "Final" or "As of" on a game still on ----
    const SSb = board.start_sit;
    const ssRows = SSb && SSb.week === board.week && SSb.ps ? (SSb.rows || []).filter(r => r && r.lk && r.t && r.n && (SSb.g || {})[r.t]) : [];
    if (ssRows.length) {
      await go("startsit");
      for (const r of ssRows) {
        await page.click('#startsit [data-pick="a"]');
        await page.fill("#ssp-q", r.n);
        await page.click(`#ssp .ssp-r[data-id="${String(r.id)}"]`);
        const txt = await page.$eval('#startsit .ss-half[data-side="a"]', e => e.textContent.replace(/\s+/g, " "));
        const g = SSb.g[r.t], st = r.gs === "final" ? "final" : stateAt(ms(g.ko), t, r.t), who = `start/sit: ${r.n} (${st})`;
        const moved = /at the last update/.test(txt) || txt.includes(`Week ${SSb.wn} `);
        if (st === "final" && !moved) fail.push(`${tag}: ${who}: his game is over by the clock but Start/Sit keeps it as the matchup: "${txt.slice(0, 90)}"`);
        if (st !== "final") {
          if (moved) fail.push(`${tag}: ${who}: over too early: Start/Sit moved to his next game while his game is on: "${txt.slice(0, 90)}"`);
          if (/\bFinal\b|As of /.test(txt)) fail.push(`${tag}: ${who}: over too early: "${(txt.match(/Final|As of \S+/) || [""])[0]}" on a game still on`);
          if (!txt.includes("Game on")) fail.push(`${tag}: ${who}: his game is on but Start/Sit doesn't say "Game on": "${txt.slice(0, 90)}"`);
        }
      }
    }

    // ---- Waivers ----
    await go("waivers");
    await page.evaluate(() => document.querySelectorAll("#waivers details").forEach(d => { d.open = true; }));
    if (shots.includes("waivers-open") && T.shots) await page.screenshot({ path: path.join(T.shots, `${mo.name}_waivers_open.png`), fullPage: true });
    const wv = await page.$eval("#waivers", e => e.textContent.replace(/\s+/g, " "));
    const W = board.waivers || {};
    for (const kd of ["kicker", "defense"]) {
      const k = W[kd] || {};
      for (const c of k.pivot || []) {
        const sameWeek = c.opp_week === undefined || c.opp_week === board.week;
        const played = sameWeek && (stateOf({ team: c.team, kickoff_utc: (c.availability || {}).kickoff_utc }, t) || "to come") !== "to come";
        // Each row with its table's heading (the week every row counts from can sit there once, review L5).
        const rowTxt = await page.$$eval("#waivers .mini tr", (els, name) => els.filter(e => e.textContent.includes(name)).map(e => {
          const h = e.closest("table").previousElementSibling;
          return [e.textContent.replace(/\s+/g, " "), h && h.tagName === "H3" ? h.textContent : ""];
        }), c.name);
        const piv = k.pivot || [];
        const shared = piv.length && piv.every(x => x.opp_week !== undefined && x.opp_week > board.week && x.opp_week === piv[0].opp_week);
        for (const [r, head] of rowTxt) {
          if (shared && c.opp && r.includes(`Wk ${c.opp_week}`)) fail.push(`${tag}/waivers: ${c.name}'s row repeats "Wk ${c.opp_week}" that every row shares: "${r.slice(0, 90)}"`);
          if (played && c.opp && new RegExp(`vs ${re(c.opp)}\\b`).test(r)) fail.push(`${tag}/waivers: ${c.name}'s row names ${c.opp}, a game already played: "${r.slice(0, 90)}"`);
          if (played && c.def_card && c.def_card.opp_qb && c.def_card.opp_qb.name && r.includes(c.def_card.opp_qb.name)) fail.push(`${tag}/waivers: ${c.name}'s row names ${c.def_card.opp_qb.name}, the QB of a game already played`);
          if (!sameWeek && !c.opp && !r.includes(`bye Wk ${c.opp_week}`)) fail.push(`${tag}/waivers: ${c.name}'s Week ${c.opp_week} bye doesn't say its week: "${r.slice(0, 90)}"`);
          if (!played && !sameWeek && c.opp && !r.includes(`Wk ${c.opp_week}`) && !head.includes(`from Wk ${c.opp_week}`)) fail.push(`${tag}/waivers: ${c.name}'s row is for Week ${c.opp_week} but doesn't say so: "${r.slice(0, 90)}"`);
        }
      }
      const m = k.mine;
      if (m) {
        const koMine = m.game_utc ? ms(m.game_utc) : NaN;
        const played = m.this_week_played === true || (stateAt(koMine, t) || "to come") !== "to come";
        if (played && new RegExp(`Yours: ${re(m.name)}[^|]*· Wk \\d+\\.\\d`).test(wv)) fail.push(`${tag}/waivers: "Yours: ${m.name}" shows this week's number after his game`);
      }
    }
    for (const d of W.drop_candidates || []) {
      const p = PL[String(d.player_id)];
      const played = d.this_week_played === true || (p && ["live", "final"].includes(stateOf(p, t)));
      const txt = await page.$$eval("#waivers [data-drop]", (els, name) => els.filter(e => e.dataset.drop === name).map(e => e.textContent.replace(/\s+/g, " ")), d.name);
      for (const r of txt) if (played && /this wk/.test(r)) fail.push(`${tag}/waivers: drop candidate ${d.name} shows "this wk" after his game: "${r.slice(0, 100)}"`);
      // One week label on a drop row (review L5): "costs 0.1 a week from Week 14", not "· Wk 14 8.6" after it as well (byes aside).
      for (const r of txt) if ((r.replace(/bye W[\d, W]+/g, "").match(/\bW(?:k |eek )?\d+\b/g) || []).length > 1) fail.push(`${tag}/waivers: drop candidate ${d.name} shows two week labels: "${r.slice(0, 100)}"`);
    }
    for (const s of W.spikes || []) {
      const played = s.this_week_played === true || (["live", "final"].includes(stateOf({ team: s.team, kickoff_utc: s.kickoff_utc }, t)));
      const txt = await page.$$eval("#spikes details.row", (els, id) => els.filter(e => e.dataset.pid === String(id)).map(e => e.textContent.replace(/\s+/g, " ")), s.player_id);
      for (const r of txt) if (played && /This week/.test(r)) fail.push(`${tag}/waivers: gamble ${s.name} has a "This week" tile after his game`);
    }
    for (const h of W.held || []) {
      const over = h.ends_utc && ms(h.ends_utc) <= t;
      const shown = wv.includes(h.why);
      if (over && shown) fail.push(`${tag}/waivers: "${h.why.slice(0, 50)}" still shows after the game it waits for`);
      if (!over && !shown) fail.push(`${tag}/waivers: a hold that hasn't ended is missing: "${h.why.slice(0, 50)}"`);
    }

    // ---- Coming weeks: the current week's row is gone or said to be partial once its starters have played ----
    await go("coming");
    if (mo.coming) {
      const ct = await page.$eval("#coming", e => e.textContent.replace(/\s+/g, " "));
      for (const s of mo.coming) if (!ct.includes(s)) fail.push(`${tag}/coming: lacks "${s}"`);
    }
    await ctx.close();
  }
}
