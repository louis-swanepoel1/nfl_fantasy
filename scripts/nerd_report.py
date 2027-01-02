"""The Nerd report: our own weekly model stats, for us only (owner, 16 Dec 2026).

    "Let's give that percentage a name. We should track it and improve it ... But is should not show on the ui.
     Just for us. Include it in the weekly report. I want it as an artifact."

Three stats, named by the owner (Nudges, Coin rate, Nerd score); their definitions are in DEFINITIONS (printed in
the report's footer) so they can change later without hunting through the code:

  * Nerd score: how much closer our number lands than a naive last-4-games average, pooled over every position.
  * Coin rate: the share of players who scored above our median (50% is right), by position and group.
  * Nudges: the tweaks applied after the Blend's members (line lean, QB-change and return leans, triggered recency,
    the high-line lift, the level shift), this week against last week.

None of them compares with Sleeper ("each one except vs sleeper"); the existing vs-Sleeper scorecard appears as one
separate labelled line. Nothing here is read by the page or the board: the report is written only where --out says
(reports/nerd/ by convention), never under data/, and a test checks the page and the public board never carry the names.

    python scripts/nerd_report.py --out reports/nerd/nerd_2026_w14.html --json   # --git-ref: ledger.ledger_ref()
    (fetch the private ledger first: git fetch https://github.com/louis-swanepoel1/nfl_fantasy_ledger ledger:refs/remotes/ledger/ledger)
    (and the private training branch, full history: git fetch https://github.com/louis-swanepoel1/nfl_fantasy_ledger
     +blend-train:refs/private/blend-train)

Standard library only. Reads the private ledger (git show <ref>:<season>/week_WW.json, scripts/grade_ledger.py) and
the Blend exports (git show refs/private/blend-train:models/blend_<pos>/export.json; the public blend-train branch
was deleted on 2 Jan 2027, so the ref is the private repo's, as board.yml fetches it); stat lines from Sleeper.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import grade_ledger as GL  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
POSITIONS = GL.POSITIONS
BLEND_POS = ("RB", "WR", "TE")
# Starters by our number, per position (12 teams: QB, 2 RB + flex, 3 WR + flex, TE, K, DEF).
STARTERS = {"QB": 12, "RB": 24, "WR": 36, "TE": 12, "K": 12, "DEF": 12}
HI_IMPLIED = 25.0
NAIVE_GAMES = 4          # the naive baseline: his average over his last 4 played games
NAIVE_LOOKBACK = 8       # ... found within the 8 weeks before
EXPORT_REF = "refs/private/blend-train"     # the private repo's training branch (board.yml's ref name)

DEFINITIONS = {
    "Nerd score": (
        "100 x (1 - MAE ours / MAE naive) on the same graded rows, pooled over QB, RB, WR, TE, K and DEF: ours is "
        "the median we published if he plays (healthy_pts, else the published number), naive is his average over his "
        f"last {NAIVE_GAMES} played games (league scoring, within {NAIVE_LOOKBACK} weeks before). Rows: players who "
        "played and have at least one earlier game. Higher is better; 0 means no better than the naive average."),
    "Coin rate": (
        "The share of graded players who played and scored above the median we published if he plays (a tie counts "
        "half). 50% is right; z = (rate - 0.5) / sqrt(0.25 / n). Groups: starters (top "
        + ", ".join(f"{n} {p}" for p, n in STARTERS.items()) + " by our number that week), teams implied for "
        f"{HI_IMPLIED:g}+ points, rows where triggered recency fired."),
    "Nudges": (
        "What we apply after the Blend's members, per position, this week and last: the line lean (rows leaned, their "
        "mean weight; RB and WR read the derived Base share, 0.30 plus up to 0.10 by the line), the lean raised for a QB change (weight 0.5) or a returner, triggered recency (weight, WR's QB-change weight, rows "
        "fired, mean factor, from the ledger's trig), the high-line lift g as served (capped; the export's fit beside it), and the level shift "
        "(export's this-week shift; WR's by-level table). A field the ledger or export lacks reads 'not live yet'."),
}


# ---------------------------------------------------------------------------
# Pure pieces
# ---------------------------------------------------------------------------
def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != math.inf else None


def implied_of(e: dict):
    """The team implied total the ledger entry's factor table recorded (None when it holds none)."""
    for f in ((e.get("matrix") or {}).get("factors") or []):
        if f.get("factor") == "implied":
            return _num(f.get("value"))
    return None


def served_median(row: dict, e: dict):
    """The median we published if he plays: healthy_pts, else the published number."""
    h = _num(e.get("healthy_pts"))
    return h if h is not None else _num(row.get("projection"))


def naive_avg(pid: str, week: int, pts_by_week: dict[int, dict[str, float | None]]):
    """His average over his last NAIVE_GAMES played games before `week` (None without one).
    pts_by_week: {week: {player id: points, None when he didn't play}}."""
    got = []
    for w in range(week - 1, max(0, week - 1 - NAIVE_LOOKBACK), -1):
        p = (pts_by_week.get(w) or {}).get(pid)
        if p is not None:
            got.append(p)
            if len(got) == NAIVE_GAMES:
                break
    return sum(got) / len(got) if got else None


def week_rows(season: int, week: int, rec: dict, stats: dict, scoring: dict, now: datetime,
              pts_by_week: dict) -> tuple[list[dict], list[dict]]:
    """(graded rows, pending rows) over every player the ledger holds this week, each with the report's fields:
    med (our median if he plays), naive, implied, trig, starter."""
    entries = GL.wide_entries(rec)
    rows, pending = GL.wide_rows(season, week, rec, stats, scoring, now)
    allr = rows + pending
    by_pos: dict[str, list] = {}
    for r in allr:
        by_pos.setdefault(r["pos"], []).append(r)
    starters = set()
    for p, rs in by_pos.items():
        rs = sorted(rs, key=lambda r: (-(r.get("projection") or 0.0), str(r["id"])))
        starters |= {r["id"] for r in rs[:STARTERS.get(p, 0)]}
    for r in allr:
        e = entries[r["id"]][1]
        r["med"] = served_median(r, e)
        r["implied"] = implied_of(e)
        r["trig"] = _num(e.get("trig"))
        r["starter"] = r["id"] in starters
        r["naive"] = naive_avg(r["id"], week, pts_by_week)
    return rows, pending


def coin(rows: list[dict]) -> dict:
    """Coin rate on rows that played: share above our median, ties half, z against 50%."""
    rs = [r for r in rows if r.get("played") and r.get("med") is not None]
    n = len(rs)
    if not n:
        return {"n": 0}
    k = sum(1.0 if r["actual"] > r["med"] else 0.5 if r["actual"] == r["med"] else 0.0 for r in rs)
    rate = k / n
    return {"n": n, "rate": round(rate, 3), "z": round((rate - 0.5) / math.sqrt(0.25 / n), 2)}


def coin_groups(rows: list[dict]) -> dict:
    out = {p: coin([r for r in rows if r["pos"] == p]) for p in POSITIONS}
    out["All"] = coin(rows)
    out["Starters"] = coin([r for r in rows if r.get("starter")])
    out[f"Implied {HI_IMPLIED:g}+"] = coin([r for r in rows if (r.get("implied") or 0) >= HI_IMPLIED])
    out["Triggered"] = coin([r for r in rows if r.get("trig") is not None])
    return out


def nerd(rows: list[dict]) -> dict:
    """Nerd score on rows that played and have a naive average: 100 x (1 - MAE ours / MAE naive)."""
    rs = [r for r in rows if r.get("played") and r.get("med") is not None and r.get("naive") is not None]
    if not rs:
        return {"n": 0}
    mo = sum(abs(r["actual"] - r["med"]) for r in rs) / len(rs)
    mn = sum(abs(r["actual"] - r["naive"]) for r in rs) / len(rs)
    return {"n": len(rs), "mae_ours": round(mo, 2), "mae_naive": round(mn, 2),
            "score": round(100.0 * (1.0 - mo / mn), 1) if mn else None}


def nerd_by_pos(rows):
    out = {p: nerd([r for r in rows if r["pos"] == p]) for p in POSITIONS}
    out["All"] = nerd(rows)
    return out


def vs_sleeper(rows: list[dict]) -> dict:
    """The existing benchmark, kept apart: MAE of the published number and Sleeper's on the same rows."""
    rs = [r for r in rows if r.get("sleeper") is not None]
    if not rs:
        return {"n": 0}
    mo = sum(abs(r["actual"] - r["projection"]) for r in rs) / len(rs)
    ms = sum(abs(r["actual"] - r["sleeper"]) for r in rs) / len(rs)
    return {"n": len(rs), "mae_ours": round(mo, 2), "mae_sleeper": round(ms, 2)}


def served_line_weight(e: dict, pos: str) -> float:
    """The line lean a ledger entry was served on: this week's row reads the R1 Base share (blend_model.DERIVED_R1,
    r1_lean_weight) where the switch names the position; an entry whose recorded lean is exactly today's old line
    weight and not the R1 one was published before the switch (an earlier week), so it reads the old weight."""
    import blend_model as BM
    imp = implied_of(e)
    old = BM.lean_weight(imp, pos)
    new = BM.r1_lean_weight(imp, pos)
    if new is None:
        return old
    w = _num(e.get("lean"))
    if w is not None and abs(w - old) < 1e-3 and abs(w - new) > 1e-3:
        return old
    return new


def nudges_week(rec: dict, export: dict[str, dict | None], trig_w: dict | None) -> dict:
    """Per Blend position: what was applied after the members this week (ledger entries, published before kickoff)
    and the export's fitted pieces. export: {pos: export json or None}; trig_w: TRIGGER_RECENT_W or None."""
    import blend_model as BM
    out = {}
    entries = GL.wide_entries(rec)
    for pos in BLEND_POS:
        es = [e for _, e in entries.values() if e.get("pos") == pos and e.get("recipe") is not None]
        line, qb, ret, trig, hi, served = [], 0, 0, [], [], []
        has_trig = any("trig" in e for e in es)
        has_hi = any("hi_line" in e for e in es)
        for e in es:
            w = _num(e.get("lean")) or 0.0
            if e.get("lean") is not None:
                served.append(w)
            lw = served_line_weight(e, pos)
            if lw > 0:
                line.append(lw)
            if w > lw + 1e-3:
                if abs(w - BM.QB_LEAN_W) < 1e-3 and pos in BM.QB_LEAN_POS:
                    qb += 1
                else:
                    ret += 1
            t = _num(e.get("trig"))
            if t is not None:
                trig.append(t)
            g = _num(e.get("hi_line"))
            if g:
                hi.append(g)
        ex = export.get(pos) or {}
        tw = (ex.get("recipes") or {}).get("this_week") or {}
        ranked, unranked = tw.get("ranked") or {}, tw.get("unranked") or {}
        hl = ex.get("hi_line")
        out[pos] = {
            "rows": len(es),
            "line_lean": {"n": len(line), "mean_w": round(sum(line) / len(line), 3) if line else None,
                          "mean_served": round(sum(served) / len(served), 3) if served else None},
            "qb_lean": qb, "ret_lean": ret if pos in BM.RET_LEAN_POS else None,
            "trig": ({"w": (trig_w or {}).get(pos), "w_qb": (BM.r1("trigger_w", pos) or {}).get("qb"), "n": len(trig),
                      "mean_factor": round(sum(trig) / len(trig), 3) if trig else None}
                     if (has_trig or trig_w) else None),
            "hi_line": ({"g": _num((hl or {}).get("g")) if isinstance(hl, dict) else None,
                         "g_served": (BM.hi_line_lift(ex, pos, BM.HI_LINE_IMPLIED)
                                      if isinstance(hl, dict) and _num(hl.get("g")) is not None else None),
                         "rows": len(hi)}
                        if (hl is not None or has_hi) else None),
            "shift": _num(ranked.get("shift")), "shift_unranked": _num(unranked.get("shift")),
            "shift_table": ranked.get("shift_table") if pos in BM.LEVEL_SHIFT_POS else None,
            "export_week": ex.get("week"),
        }
    return out


def what_moved(cur: dict, prev: dict | None) -> list[str]:
    """Three lines: Nerd score's move, the coin rate furthest from 50%, the biggest Nudge change."""
    lines = []
    ns = (cur.get("nerd") or {}).get("All") or {}
    ps = (((prev or {}).get("nerd") or {}).get("All") or {}) if (prev or {}).get("graded") else {}
    if not cur.get("graded") or ns.get("score") is None:
        lines.append(f"Nerd score: not graded yet ({cur.get('n_graded', 0)} rows final, {cur.get('n_pending', 0)} to come).")
    elif ps.get("score") is not None:
        d = ns["score"] - ps["score"]
        lines.append(f"Nerd score {ns['score']:+.1f} ({d:+.1f} on last week): our MAE {ns['mae_ours']} vs naive "
                     f"{ns['mae_naive']} on {ns['n']} rows.")
    else:
        lines.append(f"Nerd score {ns['score']:+.1f}: our MAE {ns['mae_ours']} vs naive {ns['mae_naive']} on {ns['n']} rows.")
    cg = [(k, v) for k, v in (cur.get("coin") or {}).items() if v.get("n", 0) >= 8] if cur.get("graded") else []
    if cg:
        k, v = max(cg, key=lambda kv: (abs(kv[1]["z"]), kv[0]))
        side = "above" if v["rate"] > 0.5 else "below"
        lines.append(f"Coin rate furthest from 50%: {k} {v['rate']:.0%} (z {v['z']:+.1f}, n {v['n']}): "
                     f"{'we are low there' if side == 'above' else 'we are high there'}.")
    else:
        lines.append("Coin rate: too few graded rows for a group to stand out.")
    best = None
    for pos, n in (cur.get("nudges") or {}).items():
        p = ((prev or {}).get("nudges") or {}).get(pos) or {}
        for key, label in (("shift", "level shift"),):
            a, b = n.get(key), p.get(key)
            if a is not None and b is not None and (best is None or abs(a - b) > best[0]):
                best = (abs(a - b), f"Nudges: {pos} {label} {b:+.3f} to {a:+.3f}.")
        a, b = (n.get("line_lean") or {}).get("n"), (p.get("line_lean") or {}).get("n")
        if a is not None and b is not None and n.get("rows") and p.get("rows"):
            d = abs(a / n["rows"] - b / p["rows"])
            if best is None or d > best[0]:
                best = (d, f"Nudges: {pos} line lean on {a} of {n['rows']} rows (last week {b} of {p['rows']}).")
    lines.append(best[1] if best else "Nudges: no change to compare with last week.")
    return lines


def week_block(season, week, rec, stats, scoring, now, pts_by_week, export, trig_w) -> dict:
    rows, pending = week_rows(season, week, rec, stats, scoring, now, pts_by_week)
    graded = bool(rows) and not any(p.get("why") == "game not final" for p in pending)
    return {"week": week, "graded": graded, "n_graded": len(rows), "n_pending": len(pending),
            "nerd": nerd_by_pos(rows) if rows else {}, "coin": coin_groups(rows) if rows else {},
            "vs_sleeper": vs_sleeper(rows), "nudges": nudges_week(rec, export, trig_w), "_rows": rows}


def season_block(blocks: list[dict]) -> dict:
    rows = [r for b in blocks for r in b["_rows"]]
    return {"nerd": nerd_by_pos(rows), "coin": coin_groups(rows), "vs_sleeper": vs_sleeper(rows), "n": len(rows)}


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------
CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1b;--mute:#6b6a65;--line:#e4e2dc;--card:#fff;--good:#1f7a4d;--bad:#b3412e;--acc:#2f5d8a}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--fg:#ecebe6;--mute:#a19f97;--line:#2e2d2a;--card:#1f1e1c;
--good:#5cc28c;--bad:#e3826f;--acc:#7fb0e0}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,-apple-system,
"Segoe UI",sans-serif}main{max-width:760px;margin:0 auto;padding:16px}h1{font-size:20px;margin:0 0 4px}
h2{font-size:18px;margin:24px 0 8px}.sub{color:var(--mute);font-size:13px}.hero{background:var(--card);
border:1px solid var(--line);border-radius:12px;padding:16px;margin:12px 0}.big{font-size:40px;font-weight:700;
line-height:1.1}.moved{margin:8px 0 0;padding-left:18px}.moved li{margin:4px 0}.wrap{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}th,td{padding:6px 4px;
border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}th:first-child,td:first-child{text-align:left}
th{color:var(--mute);font-weight:600}.good{color:var(--good)}.bad{color:var(--bad)}.na{color:var(--mute)}
.spark{display:flex;gap:16px;flex-wrap:wrap;margin-top:12px}.spark figure{margin:0}.spark figcaption{font-size:12px;
color:var(--mute)}footer{margin-top:32px;font-size:12px;color:var(--mute)}footer dt{font-weight:600;color:var(--fg)}
footer dd{margin:0 0 8px}.nudge td,.nudge th{white-space:normal}
"""


def _e(s) -> str:
    return html.escape(str(s))


def _spark(vals: list, label: str, centre=None) -> str:
    """A small inline SVG line of a per-week series (None points skipped)."""
    pts = [(i, v) for i, v in enumerate(vals) if v is not None]
    if len(pts) < 1:
        return ""
    w, h, pad = 150, 40, 4
    lo = min([v for _, v in pts] + ([centre] if centre is not None else []))
    hi = max([v for _, v in pts] + ([centre] if centre is not None else []))
    span = (hi - lo) or 1.0
    n = max(len(vals) - 1, 1)
    xy = lambda i, v: (pad + (w - 2 * pad) * i / n, h - pad - (h - 2 * pad) * (v - lo) / span)  # noqa: E731
    path = " ".join(f"{'M' if k == 0 else 'L'}{x:.1f},{y:.1f}" for k, (x, y) in enumerate(xy(i, v) for i, v in pts))
    ref = ""
    if centre is not None:
        _, cy = xy(0, centre)
        ref = f'<line x1="{pad}" x2="{w - pad}" y1="{cy:.1f}" y2="{cy:.1f}" stroke="var(--line)" stroke-dasharray="3 3"/>'
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="var(--acc)"/>' for x, y in (xy(i, v) for i, v in pts))
    return (f'<figure><svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{_e(label)}">{ref}'
            f'<path d="{path}" fill="none" stroke="var(--acc)" stroke-width="2"/>{dots}</svg>'
            f'<figcaption>{_e(label)}</figcaption></figure>')


def _z_cls(z):
    return "na" if z is None else "bad" if abs(z) >= 2 else "good" if abs(z) < 1 else ""


def _coin_table(cur: dict, sea: dict) -> str:
    rows = []
    for k in list(POSITIONS) + ["All", "Starters", f"Implied {HI_IMPLIED:g}+", "Triggered"]:
        a, b = cur.get(k) or {}, sea.get(k) or {}
        cell = lambda s: (f'<td>{s["rate"]:.0%}</td><td class="{_z_cls(s["z"])}">{s["z"]:+.1f}</td><td>{s["n"]}</td>'  # noqa: E731
                          if s.get("n") else '<td class="na">-</td><td class="na">-</td><td class="na">0</td>')
        rows.append(f"<tr><td>{_e(k)}</td>{cell(a)}{cell(b)}</tr>")
    return ('<div class="wrap"><table><thead><tr><th></th><th>Week</th><th>z</th><th>n</th><th>Season</th><th>z</th>'
            '<th>n</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")


def _nerd_table(cur: dict, sea: dict) -> str:
    rows = []
    for k in list(POSITIONS) + ["All"]:
        a, b = cur.get(k) or {}, sea.get(k) or {}
        cell = lambda s: (f'<td class="{"good" if s["score"] > 0 else "bad"}">{s["score"]:+.1f}</td>'  # noqa: E731
                          f'<td>{s["mae_ours"]}/{s["mae_naive"]}</td>' if s.get("score") is not None
                          else '<td class="na">-</td><td class="na">-</td>')
        rows.append(f"<tr><td>{_e(k)}</td>{cell(a)}{cell(b)}</tr>")
    return ('<div class="wrap"><table><thead><tr><th></th><th>Week</th><th>MAE us/naive</th><th>Season</th>'
            '<th>MAE us/naive</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")


def _nudge_cells(n: dict | None) -> dict[str, str]:
    """One position's Nudges for one week, as short cell texts by row."""
    if not n:
        return {}
    ll, t, hl = n.get("line_lean") or {}, n.get("trig"), n.get("hi_line")
    return {
        "Line lean": f"{ll.get('n', 0)}/{n.get('rows', 0)}" + (f" @{ll['mean_w']:.2f}" if ll.get("mean_w") else ""),
        "QB lean": str(n.get("qb_lean", 0)),
        "Return lean": "-" if n.get("ret_lean") is None else str(n["ret_lean"]),
        "Triggered": "not live yet" if t is None else (f"w{t['w']} " if t.get("w") is not None else "")
        + (f"(QB w{t['w_qb']}) " if t.get("w_qb") is not None else "")
        + f"{t['n']}" + (f" x{t['mean_factor']:.3f}" if t.get("mean_factor") else ""),
        "High-line g": "not live yet" if hl is None else
        (f"{hl['g_served']:+.3f}" if hl.get("g_served") is not None else
         f"{hl['g']:+.3f}" if hl.get("g") is not None else "-") + f" ({hl.get('rows', 0)})"
        + (f" fit {hl['g']:+.3f}" if hl.get("g_served") is not None and hl.get("g") is not None
           and abs(hl["g_served"] - hl["g"]) > 1e-9 else ""),
        "Shift": "no export" if n.get("shift") is None else f"{n['shift']:+.3f}",
    }


def _nudge_table(cur: dict, prev: dict | None) -> str:
    """Rows: each Nudge; columns: RB, WR, TE, this week over last week (small). WR's level table below."""
    kinds = ("Line lean", "QB lean", "Return lean", "Triggered", "High-line g", "Shift")
    now = {p: _nudge_cells(cur.get(p)) for p in BLEND_POS}
    was = {p: _nudge_cells((prev or {}).get(p)) for p in BLEND_POS}

    def cell(p, k):
        a, b = now[p].get(k, "-"), was[p].get(k, "-")
        cls = ' class="na"' if a == "not live yet" else ""
        return f'<td{cls}>{_e(a)}<br><span class="sub">{_e(b)}</span></td>'
    rows = "".join(f"<tr><td>{_e(k)}</td>" + "".join(cell(p, k) for p in BLEND_POS) + "</tr>" for k in kinds)
    table = ('<div class="wrap"><table class="nudge"><thead><tr><th>This week<br><span class="sub">last week</span></th>'
             + "".join(f"<th>{p}</th>" for p in BLEND_POS) + "</tr></thead><tbody>" + rows + "</tbody></table></div>")
    lv = []
    for lab, src in (("this week", cur), ("last week", prev or {})):
        t = (src.get("WR") or {}).get("shift_table")
        if t:
            lv.append(f"{lab}: " + ", ".join(f"{lvl:.0f}+ {sh:+.2f}" for lvl, sh in t))
    note = ('<p class="sub">WR level shift by projected points, ' + "; ".join(lv) + ".</p>") if lv else ""
    return table + '<p class="sub">Line lean: rows leaned / rows @ mean weight. Triggered: weight, rows fired, mean ' \
        "factor. High-line: g (rows lifted).</p>" + note


def render_html(res: dict) -> str:
    cur, prev, sea = res["current"], res.get("previous"), res["season_to_date"]
    ns = (cur.get("nerd") or {}).get("All") or {}
    head = (f'{ns["score"]:+.1f}' if cur["graded"] and ns.get("score") is not None else "not graded yet")
    weeks = res["series"]
    sparks = (_spark([w["nerd"] for w in weeks], "Nerd score by week")
              + _spark([None if w["coin"] is None else 100 * w["coin"] for w in weeks], "Coin rate % by week (50 dashed)", 50.0))
    sl = cur.get("vs_sleeper") or {}
    slp = (f"vs Sleeper (benchmark, not a Nerd stat): our MAE {sl['mae_ours']} vs Sleeper {sl['mae_sleeper']} on "
           f"{sl['n']} rows this week." if sl.get("n") else "vs Sleeper (benchmark): no paired rows this week.")
    graded_note = "" if cur["graded"] else (f'<p class="sub">Week {cur["week"]} is not graded yet ({cur["n_pending"]} '
                                            "rows pending): the week columns below are partial (games final so far); the season columns "
                                            "hold graded weeks only.</p>")
    body = [
        f'<h1>Nerd report, {res["season"]} Week {cur["week"]}</h1>',
        f'<div class="sub">Built {_e(res["built_at"])} UTC from {_e(res["ledger_source"])}. Internal: not on the site.</div>',
        '<section class="hero"><div class="sub">Nerd score (pooled, this week)</div>'
        f'<div class="big">{_e(head)}</div><ol class="moved">'
        + "".join(f"<li>{_e(x)}</li>" for x in res["what_moved"]) + "</ol>"
        f'<div class="spark">{sparks}</div></section>', graded_note,
        "<h2>Nerd score</h2>", _nerd_table(cur.get("nerd") or {}, sea.get("nerd") or {}),
        "<h2>Coin rate</h2>", _coin_table(cur.get("coin") or {}, sea.get("coin") or {}),
        "<h2>Nudges</h2>", _nudge_table(cur.get("nudges") or {}, (prev or {}).get("nudges")),
        f'<p class="sub">{_e(slp)}</p>',
        "<footer><dl>" + "".join(f"<dt>{_e(k)}</dt><dd>{_e(v)}</dd>" for k, v in DEFINITIONS.items()) + "</dl></footer>",
    ]
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            'content="width=device-width,initial-scale=1"><title>Nerd report</title>'
            f"<style>{CSS}</style></head><body><main>" + "".join(body) + "</main></body></html>")


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------
def build(season: int, weeks: dict[int, dict], week: int, stats_by_week: dict[int, dict], scoring: dict,
          now: datetime, exports: dict[int, dict], trig_w: dict | None, ledger_source: str = "") -> dict:
    """The report for `week`: weeks {week: ledger record}; stats_by_week {week: {pid: stat line}} for every week
    up to `week`; exports {week: {pos: export}}."""
    pts_by_week = {w: {pid: (GL._score(st, scoring) if GL._played(st, "DEF" if not pid.isdigit() else "X") else None)
                       for pid, st in sts.items()} for w, sts in stats_by_week.items()}
    blocks = []
    for w in sorted(k for k in weeks if k <= week):
        blocks.append(week_block(season, w, weeks[w], stats_by_week.get(w) or {}, scoring, now, pts_by_week,
                                 exports.get(w) or {}, trig_w))
    cur = blocks[-1]
    prev = blocks[-2] if len(blocks) > 1 else None
    graded = [b for b in blocks if b["graded"]]
    series = [{"week": b["week"], "nerd": ((b["nerd"].get("All") or {}).get("score")) if b["graded"] else None,
               "coin": ((b["coin"].get("All") or {}).get("rate")) if b["graded"] else None} for b in blocks]
    strip = lambda b: b and {k: v for k, v in b.items() if k != "_rows"}  # noqa: E731
    return {"season": season, "week": week, "built_at": now.strftime("%Y-%m-%d %H:%M"), "ledger_source": ledger_source,
            "current": strip(cur), "previous": strip(prev), "season_to_date": season_block(graded),
            "series": series, "what_moved": what_moved(cur, prev), "definitions": DEFINITIONS}


def _git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True, cwd=ROOT).stdout


def exports_for(season: int, week: int, ref: str = EXPORT_REF) -> dict[str, dict | None]:
    """{pos: the newest export on `ref` fitted for this season and week} (None when none is found)."""
    out = {}
    for pos in BLEND_POS:
        path = f"models/blend_{pos}/export.json"
        found = None
        try:
            for sha in _git("log", "--format=%H", "-n", "40", ref, "--", path).split():
                ex = json.loads(_git("show", f"{sha}:{path}"))
                if ex.get("season") == season and ex.get("week") == week:
                    found = ex
                    break
        except (subprocess.CalledProcessError, ValueError):
            found = None
        out[pos] = found
    return out


def last_graded_week(weeks: dict[int, dict], now: datetime) -> int:
    """The latest week whose every ledger game is final."""
    done = [w for w, rec in weeks.items()
            if all(GL.ts(e.get("kickoff_utc")) and GL.GC.game_over(GL.ts(e["kickoff_utc"]), now)
                   for _, e in GL.wide_entries(rec).values())]
    return max(done) if done else max(weeks)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--week", type=int, default=None, help="default: the last graded week")
    ap.add_argument("--git-ref", default=None, help="the ledger's git ref (default: ledger.ledger_ref())")
    ap.add_argument("--export-ref", default=EXPORT_REF)
    ap.add_argument("--out", required=True, help="the HTML file to write (reports/nerd/ by convention)")
    ap.add_argument("--json", action="store_true", help="also write the numbers beside it (.json)")
    a = ap.parse_args(argv)
    if not a.git_ref:
        import ledger as LG
        a.git_ref = LG.ledger_ref()
    import blend_model as BM
    from actuals import week_stats
    from sources import Fetcher
    now = datetime.now(timezone.utc)
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    scoring = f.sleeper(f"/league/{cfg['league_id']}")["scoring_settings"]
    weeks = GL.load_weeks(a.season, git_ref=a.git_ref)
    week = a.week or last_graded_week(weeks, now)
    first = max(1, min(weeks) - NAIVE_LOOKBACK)
    stats = {w: week_stats(f, a.season, w, final=w < week) for w in range(first, week + 1)}
    exports = {w: exports_for(a.season, w, a.export_ref) for w in weeks if w <= week}
    res = build(a.season, weeks, week, stats, scoring, now, exports, getattr(BM, "TRIGGER_RECENT_W", None),
                f"git {a.git_ref}")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_html(res))
    if a.json:
        out.with_suffix(".json").write_text(json.dumps(res, indent=1, default=str))
    print(f"wrote {out}")
    for line in res["what_moved"]:
        print(" ", line)


if __name__ == "__main__":
    main()
