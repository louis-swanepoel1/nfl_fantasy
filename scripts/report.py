"""Turn reports/backtest_<season>.json into a readable week-by-week report.

    python scripts/report.py            # writes reports/backtest_<season>.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HELP = {
    "did not play": "Injury report and practice status (now priced in as chance of playing); late news (rule 7: check before lock)",
    "touchdowns": "Mostly luck week to week; red-zone and goal-line share were tested and added little beyond Sleeper's projection",
    "role change (target share)": "Depth-chart moves and teammates returning or leaving (vacated targets): not yet modelled",
    "efficiency / yards": "Yards after contact, broken tackles, drops (PFR) and weather were tested; the rest is game-to-game variance",
    "no box score": "Played but got no touches: a role collapse the box score can't show in advance",
}


def bid_all() -> str:
    path = ROOT / "reports" / "bid_eval.json"
    if not path.exists():
        return ""
    import statistics
    pairs = json.loads(path.read_text()).get("role", [])
    if not pairs:
        return ""
    mae = statistics.mean(abs(x["likely"] - x["won"]) for x in pairs)
    big = [x for x in pairs if x["won"] >= 20]
    out = f"; ${mae:.2f} across all {len(pairs)} winning claims this season"
    if big:
        out += (f", but ${statistics.mean(abs(x['likely'] - x['won']) for x in big):.2f} on the {len(big)} bidding wars "
                "of $20+ (injury replacements the model can't see coming)")
    return out


def table(rows: list[list], head: list[str]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def render(res: dict, baseline: dict | None, design: dict | None) -> str:
    s = res["summary"]
    lines = [f"# Backtest {res['season']}: what the board would have said, and what happened",
             "",
             "Each week was rebuilt with only what was known before kickoff: earlier games, that week's "
             "injury report, the betting lines, and the rosters and FAAB as they stood. Actual points are "
             "Sleeper's own stat lines scored with this league's settings (exact to the decimal).", ""]

    lu = s["lineup"]
    lines += ["## Lineup decisions (my team)", "",
              table([["Board's suggested lineup", lu["ours"]], ["What you started", lu["started"]],
                     ["Lineup from Sleeper's projections", lu["sleeper_proj_lineup"]], ["Best possible (hindsight)", lu["best"]]],
                    ["Lineup", f"Points, {lu['weeks']} weeks"])]
    if baseline:
        b = baseline["summary"]["lineup"]
        lines += ["", f"Before the decision matrix the board's lineups scored **{b['ours']}** over the same weeks."]
    def weeks(n):
        return f"{n} week" + ("" if n == 1 else "s")
    tied = lu["weeks"] - lu["weeks_ours_beat_started"] - lu["weeks_started_beat_ours"]
    lines += ["", f"The board beat your lineup in {weeks(lu['weeks_ours_beat_started'])}, trailed it in "
              f"{weeks(lu['weeks_started_beat_ours'])} and matched it in {weeks(tied)}.", ""]

    lines += ["## Projection accuracy (players who played)", "",
              "Mean absolute error in points (lower is better) and rank correlation (higher is better).", ""]
    acc = s["accuracy"]
    lines.append(table([[pos, a["n"], a["ours_mae"], a.get("old_model_mae", "-"), a["sleeper_mae"],
                         a["ours_rank"], a["sleeper_rank"]] for pos, a in acc.items()],
                       ["Pos", "Players", "Board (matrix)", "Old model", "Sleeper", "Board rank r", "Sleeper rank r"]))
    if design:
        lines += ["", "### How the matrix was chosen", "",
                  f"Designs were compared on {design['selection_season']} only, then checked untouched on "
                  f"{design['confirm_season']} Weeks 2-10:", ""]
        rows = []
        for pos, d in design["choice"].items():
            c = design["confirm"]
            rows.append([pos, d, c["chosen"][pos]["mae"], c["sleeper"][pos]["mae"], c["old"][pos]["mae"]])
        lines.append(table(rows, ["Pos", "Design", "Matrix MAE", "Sleeper MAE", "Old model MAE"]))
    lines += ["", "## Why projections missed", ""]
    lines.append(table([[k, v["players"], v["abs_error"], HELP.get(k, "")] for k, v in s["miss_reasons"].items()],
                       ["Reason", "Players", "Total points missed", "What could have helped"]))
    w = s["waivers"]
    wb = s.get("waiver_benchmark", {})
    lines += ["", "## Waivers", "",
              f"- Top-5 targets averaged **{wb.get('our_targets_avg_next3')}** points a week over the next three weeks; "
              f"Sleeper's five highest-projected free agents averaged **{wb.get('sleeper_top5_fa_avg_next3')}**.",
              f"- Targets outscored their paired drop {w['beat_drop']} of {w['targets']} times "
              "(the drop was often an injured player, so this flatters us).",
              f"- Likely-winning-bid error against the real winning bid: ${w['bid_mae_vs_actual_winner']} on the "
              f"{w['bids_compared']} claims for players we targeted" + bid_all() + ".",
              f"- Kicker/defense streams beat the one on my roster {s['kdef_streams']['beat_mine']} of "
              f"{s['kdef_streams']['n']} times.", ""]

    lines += ["## Week by week", ""]
    for wk in res["weeks"]:
        d = wk["decision"]
        lines += [f"### Week {wk['week']}", "",
                  f"Lineup: board **{d['ours']}**, you started {d['started']}, best possible {d['best']}."]
        if d["changes"] or d["benched"]:
            ins = ", ".join(f"{c['in']} ({c['in_pts']})" for c in d["changes"])
            outs = ", ".join(f"{c['out']} ({c['out_pts']})" for c in d["benched"])
            lines.append(f"The board would have started {ins or '-'} instead of {outs or '-'}.")
        for sw in d.get("swapped", []):
            lines.append(f"Late swap used: {sw['out']} was inactive, {sw['in']} came in ({sw['in_pts']}).")
        if wk["waivers"]:
            lines.append("Waiver targets: " + "; ".join(
                f"{t['name']} (bid ${t['bid']}, likely ${t['likely']}"
                + (f", won for ${t['actual_winning_bid']}" if t['actual_winning_bid'] is not None else "")
                + f", next 3 weeks {t['target_avg']}/wk)" for t in wk["waivers"][:3]) + ".")
        for k, v in wk["kdef"].items():
            lines.append(f"{k.title()} stream: {v['stream']} {v['stream_actual']} vs yours ({v['mine']}) {v['mine_actual']}.")
        misses = sorted([r for r in wk["projections"] if r["played"]], key=lambda r: -abs(r["actual"] - r["proj"]))[:5]
        if misses:
            lines.append("Biggest misses: " + "; ".join(
                f"{r['name']} {r['proj']} → {r['actual']} ({r.get('why', '-')})" for r in misses) + ".")
        lines.append("")
    return "\n".join(lines)


def main():
    season = sys.argv[1] if len(sys.argv) > 1 else None
    path = ROOT / "reports" / (f"backtest_{season}.json" if season else "backtest_2026.json")
    res = json.loads(path.read_text())
    base = ROOT / "reports" / f"backtest_{res['season']}_baseline.json"
    design = ROOT / "reports" / "design_selection.json"
    md = render(res, json.loads(base.read_text()) if base.exists() else None,
                json.loads(design.read_text()) if design.exists() else None)
    out = path.with_suffix(".md")
    out.write_text(md)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
