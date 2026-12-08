// Week-timing audit (reports/week_timing_audit.md): render index.html with a board at a frozen clock and
// print every view's text, folded sections opened, as JSON {view: text}.
//   node scripts/dev/timing_audit/render_views.mjs <index.html> <board.json> <clock ISO|build> <out.json>
// "build" freezes the page clock at the board's generated_at.
import { createRequire } from "module";
import http from "http";
import fs from "fs";

const require = createRequire(import.meta.url);
const { chromium, devices } = require("playwright");
const [indexPath, boardPath, clock = "build", outPath] = process.argv.slice(2);
const html = fs.readFileSync(indexPath);
const boardText = fs.readFileSync(boardPath);
const board = JSON.parse(boardText);
const now = clock === "build" ? board.generated_at : clock;
const srv = http.createServer((req, res) => {
  const rel = decodeURIComponent(req.url.split("?")[0]);
  if (rel === "/" || rel === "/index.html") { res.writeHead(200, { "Content-Type": "text/html" }); res.end(html); return; }
  if (rel === "/data/board.json") { res.writeHead(200, { "Content-Type": "application/json" }); res.end(boardText); return; }
  res.writeHead(404); res.end();
});
await new Promise(r => srv.listen(0, r));
const browser = await chromium.launch();
const ctx = await browser.newContext({ ...devices["iPhone 13"] });
const page = await ctx.newPage();
const errors = [];
page.on("pageerror", e => errors.push(String(e)));
await page.clock.setFixedTime(new Date(now));
await page.goto(`http://127.0.0.1:${srv.address().port}/#/week`);
await page.waitForTimeout(1500);
const views = await page.evaluate(() => VIEWS);
const out = { clock: now, built: board.generated_at, errors, views: {} };
for (const v of views) {
  if (v === "teams") continue;
  out.views[v] = await page.evaluate(v => {
    const el = document.getElementById(v);
    if (!el) return "";
    el.querySelectorAll("details").forEach(d => d.open = true);
    // block elements to lines
    const parts = [];
    const walk = n => {
      if (n.nodeType === 3) { const t = n.textContent.replace(/\s+/g, " "); if (t.trim()) parts.push(t); return; }
      if (n.nodeType !== 1 || ["SCRIPT", "STYLE"].includes(n.tagName)) return;
      const block = /^(DIV|P|LI|TR|SECTION|DETAILS|SUMMARY|H\d|TABLE|UL|OL|ARTICLE|BR)$/.test(n.tagName);
      if (block) parts.push("\n");
      for (const c of n.childNodes) walk(c);
      if (block) parts.push("\n");
    };
    walk(el);
    return parts.join("").split("\n").map(s => s.trim()).filter(Boolean).join("\n");
  }, v);
}
out.suggestions = await page.evaluate(() => [...document.querySelectorAll(".sugg, [class*=sugg]")].map(e => e.textContent.replace(/\s+/g, " ").trim()).slice(0, 40));
fs.writeFileSync(outPath, JSON.stringify(out, null, 1));
await browser.close(); srv.close();
console.log(`${outPath}: ${Object.keys(out.views).length} views, ${errors.length} JS errors, clock ${now}`);
