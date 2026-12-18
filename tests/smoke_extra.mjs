// Smoke extras (16 Dec 2026): Sleeper photos, Team usage, the week strip and TL;DR, dry lines.
// extraFlow({ browser, devices, port, board, X, fail }); X = {"usage": true, "photos": true, "strip": true, "quips": true}.
export async function extraFlow({ browser, devices, port, board, X, fail }) {
  for (const [scheme, size] of [["light", { width: 390, height: 844 }], ["dark", { width: 360, height: 640 }]]) {
    const ctx = await browser.newContext({ ...devices["iPhone 13"], viewport: size, colorScheme: scheme, timezoneId: "Africa/Johannesburg" });
    await ctx.addInitScript(() => { window.__QUIPS_ALL = true; });
    const page = await ctx.newPage();
    const tag = `${scheme} ${size.width}px`;
    const hosts = new Set();
    page.on("pageerror", e => fail.push(`${tag}: JS error: ${e.message}`));
    page.on("console", m => { if (m.type() === "error" && !/sleepercdn\.com/.test(m.location().url || "")) fail.push(`${tag}: console error: ${m.text()}`); });
    page.on("request", r => { if (r.resourceType() === "image") hosts.add(new URL(r.url()).host); });
    // The CDN isn't reachable offline: every image fails, which is exactly the fallback's case.
    await page.route(/sleepercdn\.com/, r => r.abort());
    await page.goto(`http://127.0.0.1:${port}/`);
    await page.waitForFunction(() => !document.getElementById("subtitle").textContent.startsWith("Loading"));
    const noScroll = async what => { if (await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1)) fail.push(`${tag}: sideways scroll ${what}`); };
    if (X.photos) {
      await page.waitForTimeout(300);
      const n = await page.$$eval("#week .phw", els => els.length);
      const imgs = await page.$$eval("#week .phw img", els => els.length);
      const ini = await page.$$eval("#week .phw", els => els.filter(e => !e.querySelector("img") && e.textContent.trim()).length);
      if (!n) fail.push(`${tag}: no photos on the lineup rows`);
      if (imgs) fail.push(`${tag}: ${imgs} images still shown after the load failed (no initials fallback)`);
      if (n && ini !== n) fail.push(`${tag}: ${n - ini} of ${n} photo spots have no initials fallback`);
      const attrs = await page.evaluate(() => { const d = document.createElement("div"); d.innerHTML = photo("4046", "QB", "KC", "Pat Mahomes", 32); const i = d.querySelector("img"); return i ? [i.loading, i.decoding, i.alt, i.referrerPolicy, i.src] : null; });
      if (!attrs || attrs[0] !== "lazy" || attrs[1] !== "async" || attrs[2] !== "" || attrs[3] !== "no-referrer" || !attrs[4].startsWith("https://sleepercdn.com/content/nfl/players/thumb/4046.jpg")) fail.push(`${tag}: photo attributes wrong: ${JSON.stringify(attrs)}`);
      const logo = await page.evaluate(() => photo("KC", "DEF", "KC", "Kansas City", 32).match(/src="([^"]+)"/)[1]);
      if (logo !== "https://sleepercdn.com/images/team_logos/nfl/kc.png") fail.push(`${tag}: DEF logo url ${logo}`);
      for (const h of hosts) if (h !== "sleepercdn.com") fail.push(`${tag}: image request to another host ${h}`);
      await noScroll("with photos on This week");
      await page.click('nav [data-view="startsit"]');
      if (await page.$("#startsit .ss-pick[data-pick]")) {
        // Fill a half with the first lineup player and look at the header photo.
        const id = await page.evaluate(() => (SS.rows[0] || {}).id);
        if (id != null) { await page.evaluate(i => { SS.a = SS.by[i]; ssDraw(); }, id); await page.waitForTimeout(100);
          if (!(await page.$("#startsit .ss-head .phw.s40"))) fail.push(`${tag}: Start/Sit header has no photo spot`);
          await noScroll("with a Start/Sit header photo"); }
      }
    }
    if (X.strip) {
      await page.click('nav [data-view="waivers"]');
      const strips = await page.$$eval("#adds .wkstrip", els => els.map(e => [e.getBoundingClientRect().height, e.querySelectorAll("i").length]));
      if (!strips.length) fail.push(`${tag}: no week strip on Best adds rows`);
      for (const [h, n] of strips) { if (h > 12) fail.push(`${tag}: week strip is ${h}px tall`); if (n < 1 || n > 17) fail.push(`${tag}: week strip has ${n} blocks`); }
      const first = await page.$("#adds details.row.rank > summary");
      if (first) { await first.click(); const t = await page.$eval("#adds details.row.rank[open] .tldr", e => e.textContent).catch(() => null);
        if (!t) fail.push(`${tag}: opened Best adds row has no TL;DR`); else if (t.length > 140) fail.push(`${tag}: TL;DR over 140 characters`); }
      await noScroll("on Waivers");
    }
    if (X.usage) {
      await page.evaluate(() => { location.hash = "#/usage"; });
      await page.waitForSelector("#ug-team");
      if (!(await page.textContent("#ug")).includes("Pick a team")) fail.push(`${tag}: Team usage doesn't say "Pick a team"`);
      await page.selectOption("#ug-team", X.usage.team);
      for (const pos of ["RB", "WR", "TE"]) {
        await page.click(`[data-ugpos="${pos}"]`);
        const rows = await page.$$eval("#ug table.usage tr[data-pid]", els => els.length);
        if (pos === X.usage.pos && rows !== X.usage.rows) fail.push(`${tag}: ${pos} table has ${rows} rows, expected ${X.usage.rows}`);
        for (const sel of ["#ug-team", "[data-ugpos]", "[data-ugwin]"]) for (const h of await page.$$eval(sel, els => els.map(e => e.getBoundingClientRect().height))) if (h < 43.5) fail.push(`${tag}: usage control ${sel} is ${h}px`);
      }
      await page.click(`[data-ugpos="${X.usage.pos}"]`);
      const txt = await page.textContent("#ug");
      for (const w of X.usage.text || []) if (!txt.includes(w)) fail.push(`${tag}: Team usage lacks "${w}"`);
      if (await page.$$eval("#ug td.top", e => e.length) < 1) fail.push(`${tag}: no tinted best value in Team usage`);
      await page.click('[data-ugwin="s"]');
      if (!(await page.textContent("#ug")).includes("Tgt share")) fail.push(`${tag}: Season toggle doesn't show season columns`);
      // Last game (owner, 18 Dec 2026): the control is there, names the game, and changes the numbers.
      const tgCells = async () => (await page.$$eval("#ug table.usage tr[data-pid]", els => els.map(e => e.textContent))).join("|");
      await page.click('[data-ugwin="l4"]');
      const l4 = await tgCells();
      await page.click('[data-ugwin="l1"]');
      const l1 = await tgCells(), head = await page.textContent("#ug .ch");
      if (l1 === l4) fail.push(`${tag}: Last game shows the same values as Last 4`);
      if (!/Week \d+ vs \w+/.test(head)) fail.push(`${tag}: Last game header doesn't name the game: ${head}`);
      if (!(await page.$$eval("#ug tr[data-pid]", els => els.some(e => e.textContent.includes("–"))))) fail.push(`${tag}: a player who missed the last game should read "–"`);
      if ((await page.$$eval('[data-ugwin][aria-pressed="true"]', e => e.length)) !== 1) fail.push(`${tag}: usage window control needs exactly one pressed`);
      await page.click('[data-ugwin="l4"]');
      await noScroll("on Team usage");
    }
    if (X.quips) {
      await page.evaluate(() => { location.hash = "#/waivers"; });
      const lines = [];
      for (const v of ["week", "waivers", "startsit", "wrap", "league", "coming", "usage"]) {
        await page.evaluate(h => { location.hash = "#/" + h; }, v);
        if (v === "usage") { await page.waitForSelector("#ug-team"); await page.selectOption("#ug-team", (X.usage || {}).team || ""); }
        lines.push(...await page.$$eval(`#${v} .quip`, els => els.map(e => e.textContent)));
      }
      if (!lines.length) fail.push(`${tag}: no dry lines with every card forced on`);
      for (const l of lines) if (l.length > 140) fail.push(`${tag}: dry line over 140 characters: ${l}`);
      if (new Set(lines).size !== lines.length) fail.push(`${tag}: a dry line shows twice: ${lines.join(" | ")}`);
      // Deterministic: the same board gives the same lines on a second load.
      const again = await page.evaluate(b => { QUIP_USED.clear(); const out = []; for (const c of Object.keys(QUIPS)) out.push(quipFor(c, quipFacts(c, b), b, new Set())); return out; }, board);
      const twice = await page.evaluate(b => { const out = []; for (const c of Object.keys(QUIPS)) out.push(quipFor(c, quipFacts(c, b), b, new Set())); return out; }, board);
      if (JSON.stringify(again) !== JSON.stringify(twice)) fail.push(`${tag}: dry lines change between two reads of the same board`);
      const pool = await page.evaluate(() => Object.values(QUIPS).reduce((n, a) => n + a.length, 0));
      if (pool < 30) fail.push(`${tag}: only ${pool} dry-line templates`);
      const adds = await page.evaluate(() => QUIPS.adds.length);
      if (adds < 10) fail.push(`${tag}: only ${adds} Waivers templates`);
      // Not forced: the page speaks on fewer cards than it could.
      // Over 48 build hours, so the check never depends on the hour the test runs in.
      const share = await page.evaluate(b => {
        window.__QUIPS_ALL = false; let spoke = 0, n = 0;
        const t0 = Date.parse(b.generated_at || "2026-12-16T00:00:00Z");
        for (let h = 0; h < 48; h++) {
          const bb = Object.assign({}, b, { generated_at: new Date(t0 + h * 3600e3).toISOString() });
          for (const c of Object.keys(QUIPS)) { n++; if (quipFor(c, quipFacts(c, bb), bb, new Set())) spoke++; }
        }
        return spoke / n;
      }, board);
      if (share > 0.5) fail.push(`${tag}: dry lines aren't sporadic (${Math.round(share * 100)}% of cards speak)`);
    }
    await ctx.close();
  }
}
