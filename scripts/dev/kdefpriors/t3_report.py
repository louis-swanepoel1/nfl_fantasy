"""K/DEF priors, task 3: finishes reports/research_kdef_priors.md (the top table for every constant, the joint
primary, what the owner decides, the Team state section, every variant). Reads reports/research_kdef_priors.json and
the registry; idempotent (its blocks sit between markers). Research only.

    python scripts/dev/kdefpriors/t3_report.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

MD = ROOT / "reports" / "research_kdef_priors.md"
REG = ROOT / "reports" / "registry" / "kdef_priors_20261228.jsonl"
R = json.loads((ROOT / "reports" / "research_kdef_priors.json").read_text())
TOP0, TOP1 = "<!-- t3-top -->", "<!-- /t3-top -->"
END0 = "<!-- t3-end -->"


def pc(x, d=3):
    return "n/a" if x is None else f"{x * 100:+.{d}f}%"


def z(x):
    return "n/a" if x is None else f"{x:+.2f}"


def pp(x):
    return "n/a" if x is None else f"{x * 100:+.3f} pp"


def table_rows(text, heading):
    """The first table under a section heading: its body rows."""
    part = text.split(heading, 1)[1]
    rows, on = [], False
    for ln in part.splitlines():
        if ln.startswith("|---"):
            on = True
            continue
        if on:
            if not ln.startswith("|"):
                break
            rows.append(ln)
    return rows


TS = R["team_state"]["constants"]
SG = R["team_state"]["sigma"]
J = R["joint"]
OBJ = {"HFA": "next-game margin MAE", "LAMBDA": "next-game margin MAE", "PRIOR_KEEP": "next-game margin MAE",
       "MARGIN_CAP": "next-game margin MAE", "SIGMA": "win-probability log loss", "TAU_EARLY": "playoff-odds Brier, weeks 1-9"}
ORDER = ("HFA", "SIGMA", "LAMBDA", "PRIOR_KEEP", "MARGIN_CAP", "TAU_EARLY")


def ts_row(c):
    x = TS[c]
    p = x["primary"]["pooled"]
    sv = SG["served_def_nested"]
    if c == "SIGMA":
        return (f"| `team_state.SIGMA` | 13 | 10 | {pc(p['pct'])} (z {z(p['z'])}) on {OBJ[c]}; served DEF number 2021-26 "
                f"{pc(sv['pooled']['pct'])} (z {z(sv['pooled']['z'])}), but only {sv['flipped_def_rows_scored']} DEF rows flip (thin) "
                f"| {pp(sv['pick_right']['diff'])} (z {z(sv['pick_right']['z'])}) on the served DEF number "
                "| DERIVED-OFF by the registered rule; **not recommended for switch-on**: the playoff odds it feeds get worse "
                f"({pc(SG['playoff_odds_brier']['pooled']['pct'], 2)}, z {z(SG['playoff_odds_brier']['pooled']['z'])}; Week 13 on z "
                f"{z(SG['playoff_odds_brier']['bands']['weeks 13+']['z'])}) |")
    pick = x["nested_pick_2027"]
    return (f"| `team_state.{c}` | {x['today']:g} | {x['today']:g} stands (walk picked {pick}) | {pc(p['pct'])} (z {z(p['z'])}) on "
            f"{OBJ[c]} | does not apply (no ranked number) | MEASURED-STANDS: {x['why']} |")


def season_table(x):
    out = ["| Season | Rows | Today's miss | Change | z |", "|---|---|---|---|---|"]
    for y, d in x["seasons"].items():
        out.append(f"| {y}{' (pooled only)' if int(y) < 2021 else ''} | {d['n']} | {d['mae_a']:.3f} | {pc(d['pct'])} | {z(d['z'])} |")
    p, s = x["pooled"], x["pooled_2021_26"]
    out.append(f"| **Pooled, seasons equal** | {p['n']} | {p['mae_a']:.3f} | **{pc(p['pct'])}** | **{z(p['z'])}** |")
    out.append(f"| 2021-26 alone | {s['n']} | {s['mae_a']:.3f} | {pc(s['pct'])} | {z(s['z'])} |")
    return "\n".join(out)


def joint_block():
    k, d, dg = J["K"], J["DEF"], J["diagnostics"]
    nq = R["def"]["served"]["NQ_VET_STARTS"]["primary"]
    sv = SG["served_def_nested"]
    a = []
    a.append("## The joint primary (`kdef_priors` / `joint_nested_served`)\n")
    a.append("The switch as it would ship against today's constants, on the served K and DEF numbers, scored exactly as registered "
             "before any score. The derived arm holds every constant that reaches a served K or DEF number and passed its own "
             "primary, each at the value earlier seasons picked for that season: K `K_DECAY` and `K_TEAM_GAMES`; DEF "
             "`NQ_VET_STARTS` and `team_state.SIGMA` (through `elim_late`). The control scores exactly 0. A ridge refit has no "
             "seed, so each arm is one run, not three.\n")
    a.append("| Position | Miss size change (pooled, 2013-26) | 2021-26 alone | Pick-right on close pairs | Rows that move 0.05+ | Verdict |")
    a.append("|---|---|---|---|---|---|")
    for n, x in (("K", k), ("DEF", d)):
        a.append(f"| {n} | **{pc(x['pooled']['pct'])}** (z {z(x['pooled']['z'])}) | {pc(x['pooled_2021_26']['pct'])} (z {z(x['pooled_2021_26']['z'])}) "
                 f"| **{pp(x['pick_right']['diff'])}** (z {z(x['pick_right']['z'])}) | {x['targeted']['n']} rows, z {z(x['targeted']['z'])} "
                 f"| {'passes' if x['passes'] else 'fails'} the sound path; no season below z -2, no guard |")
    a.append("")
    a.append(f"- **K: nothing gained, nothing lost.** The kicker's average miss is {k['pooled']['mae_a']:.3f} points either way. It passes "
             "only as 'not harmful'; expected realised gain 0.")
    a.append(f"- **DEF: a small plus that rests on two thin legs.** `NQ_VET_STARTS` alone is {pc(nq['pooled']['pct'])} (z {z(nq['pooled']['z'])}); "
             f"adding `SIGMA` lifts the arm to {pc(d['pooled']['pct'])} because {sv['flipped_def_rows_scored']} DEF rows change their "
             f"'eliminated, Week 13+' flag and those rows miss by {sv['on_flipped_rows']['gain']:.2f} points less (z {z(sv['on_flipped_rows']['z'])}, "
             f"n {sv['on_flipped_rows']['n']}). Expected realised gain {pc(d['expected_realised'])} of the DEF miss "
             f"(`protocol.verdict`, factor {d['realised_factor']}).")
    a.append("- **2026 is one season among the others** and is not the worst for either position.\n")
    a.append("### K, season by season\n")
    a.append(season_table(k))
    a.append("\n### DEF, season by season\n")
    a.append(season_table(d))
    a.append("\n### Registered diagnostics (never adoptable)\n")
    a.append("| Diagnostic | K: miss size / pick-right | DEF: miss size / pick-right |")
    a.append("|---|---|---|")

    def cell(x):
        return "does not apply" if not x else f"{pc(x['pooled']['pct'])} (z {z(x['pooled']['z'])}) / {pp(x['pick_right'].get('diff'))} (z {z(x['pick_right'].get('z'))})"
    names = {"six_season_only": "2021-26 only (picks re-made on those seasons)", "predict_only": "Fitted on today's rows, predicted rows re-made",
             "def_ridge_100": "DEF ridge 100 (the calib PR's value), today against derived",
             "fixed_grid": "The 2027 values held for every season (in sample; what the switch would have served)"}
    for n, lab in names.items():
        a.append(f"| {lab} | {cell(dg[n].get('K'))} | {cell(dg[n].get('DEF'))} |")
    c1 = dg["pick_right_close1"]
    a.append(f"| Pick-right on pairs within 1.0 point | {pp(c1['K']['diff'])} (z {z(c1['K']['z'])}) | {pp(c1['DEF']['diff'])} (z {z(c1['DEF']['z'])}) |")
    a.append("\nCells (the nested arm inside each cell; a cell with under 300 moved rows is thin and borrows the pooled reading):\n")
    a.append("| Position | Cell | Rows | Rows that move | Change | z | |")
    a.append("|---|---|---|---|---|---|---|")
    for p_ in ("K", "DEF"):
        for n, x in dg["cells"][p_].items():
            a.append(f"| {p_} | {n} | {x['rows']} | {x['moved_rows']} | {pc(x['pooled']['pct'])} | {z(x['pooled']['z'])} | {'thin' if x['thin'] else ''} |")
    sw = J["switch_end_to_end"]
    a.append("\n### The switch, end to end\n")
    a.append(f"- **On (patched in the harness only):** the code's own `om_k_ppa` on every K row equals the arm's; `def_nq_late`'s tier on "
             f"all {sw['new_starter_rows_checked']} new-starter rows equals the arm's; `team_state()`'s 'eliminated' on {sw['team_weeks_checked']} "
             "team-weeks equals the SIGMA 10 arm's. The switch holds one value per constant (2027's), so this is the 'held for every "
             "season' row above, not the season-by-season walk.")
    a.append("- **Off:** every reader hands back today's very object (`tests/test_derived_kdef.py`, numpy hidden); the re-made kicker "
             "field equals the stored one on every row; `team_state()` returns the playoff odds of the build's own cached states "
             f"({', '.join(sw['off_playoff_odds_equal_the_builds_cached_state'])}); today's 'eliminated' equals the stored `elim_late` "
             f"on all {J['elim_control_check']['rows']} DEF rows of Week 13 on, 2020-26. No board was built: no saved snapshot was "
             "used, the row-level identity stands in for it.\n")
    return "\n".join(a)


def owner_block():
    d = J["DEF"]
    po = SG["playoff_odds_brier"]
    return "\n".join([
        "## What the owner decides\n",
        "One switch, `scripts/derived_kdef.py` `ON`, today `False`. Nothing here turned it on.\n",
        "- **What it would turn on:** K `K_DECAY` 0.45, `K_TEAM_GAMES` 6; DEF `NQ_VET_STARTS` 1; `team_state.SIGMA` 10; "
        "`kdef.RECENT_WEEKS` 0; and the card-only values (`def_absences.CLIP`, `K_SHRINK`, five `def_components` settings).",
        f"- **Expected realised gain:** K 0; DEF {pc(d['expected_realised'])} of the DEF miss (about "
        f"{d['expected_realised'] * d['pooled']['mae_a']:.4f} points a defense-week). Too small to change a stream or a bid on its own.",
        "- **Season guard:** none proposed. No season, 2026 included, is below z -2 for K or DEF.",
        "- **Recommended before any switch-on: take two entries out of `DERIVED`.**",
        f"  - `team_state.SIGMA`: it passed its registered test (this week's win probabilities) but the playoff odds it feeds are worse at 10 "
        f"({pc(po['pooled']['pct'], 2)}, z {z(po['pooled']['z'])}; Week 13 on {pc(po['bands']['weeks 13+']['pct'], 2)}, z {z(po['bands']['weeks 13+']['z'])}), "
        "and Week 13 on is where the 'eliminated' flag is read. Its DEF gain is 9 rows.",
        "  - `kdef.RECENT_WEEKS`: task 1's finding, 10 team-weeks, all 2017-18.",
        f"  - Without `SIGMA` the DEF part is `NQ_VET_STARTS` alone: {pc(R['def']['served']['NQ_VET_STARTS']['primary']['pooled']['pct'])} "
        f"(z {z(R['def']['served']['NQ_VET_STARTS']['primary']['pooled']['z'])}), "
        f"{pc(R['def']['served']['NQ_VET_STARTS']['def_ridge_100']['pooled']['pct'])} with the DEF ridge at 100.",
        "- **What a switch-on needs:** an `own_model.FIELDS_VERSION` bump and a `data/training` repack (`om_k_ppa`, `def_nq_late`, "
        "`def_nq_r1` move; `elim_late` and `playoff_prob` too if `SIGMA` stays in). No blend-train rebuild: K and DEF are not Blend "
        "positions and no Blend store reads these fields. Neither was done.",
        "- **Follow-up jobs proposed:** derive `SIGMA` together with `TAU` on the playoff odds themselves (the simulation's spread is "
        "their sum); `BLEND` and `TAU` were never put through a nested walk (see Team state); log Sleeper's kicker rows in the ledger "
        "(task 1); finish the `def_absences` leftovers (task 2).\n"])


def ts_block():
    a = ["## Team state\n",
         "Task 3: the six settings of `scripts/team_state.py`. No served K number reads them. The served DEF number reads one thing, "
         "`elim_late` (Week 13+ and the team 'eliminated'), which only `SIGMA` can move among the values that passed. So each is scored "
         "on the quantity it decides, with ratings from `team_state.fit_ratings` and odds from `team_state.simulate` (no new evaluator).\n",
         "| Constant | Today | Derived (2027 pick) | Miss size change | Pick-right change | Verdict |", "|---|---|---|---|---|---|"]
    a += [ts_row(c) for c in ORDER]
    n = TS["HFA"]["notes"]
    a.append(f"\n**Rows.** {TS['HFA']['rows']} played games 2013-26, each predicted from ratings fitted on the games before its week; 2021-26 on "
             "today's chain (ratings start in 2020, as the build's), each a season in the season check; 2013-2020 pooled only, on a chain "
             "from 2012. SE clustered by game week. `TAU_EARLY`: "
             f"{TS['TAU_EARLY']['rows']} team-weeks, weeks 1-9, 2013-2025 ({TS['TAU_EARLY']['notes']['team_seasons']} team-seasons, the cluster); "
             "2026 has no playoff field yet, so `protocol.verdict` also says 'no 2026 rows'. Three seeds of 1,000 simulations, averaged.\n")
    a.append(f"**Reference, not an input.** The rating's spread misses the final margin by {TS['HFA']['primary']['pooled']['mae_a']:.2f} points; "
             f"the closing line by {n['closing_line_mae']:.2f}; home field alone by {n['home_field_only_mae']:.2f}.\n")
    a.append("### Three readings\n")
    a.append("| Constant | Nested pick for 2027 | Pooled optimum (95% interval) | Plateau centre | Share of resamples at today's | 2021-26 only: pick, change |")
    a.append("|---|---|---|---|---|---|")
    for c in ORDER:
        x = TS[c]
        r, s = x["readings"], x["six_season_only"]
        a.append(f"| `{c}` | {x['nested_pick_2027']} | {r['optimum']:g} ({r['interval95'][0]:g} to {r['interval95'][1]:g}) | {r['plateau_centre']:g} | "
                 f"{r['share_at_today'] * 100:.0f}% | {s.get('pick_2027')}, {pc(s['pooled']['pct'])} (z {z(s['pooled']['z'])}) |")
    a.append("\n### Curves (each value held for every season; pooled loss, seasons equal)\n")
    for c in ORDER:
        cur = sorted(TS[c]["readings"]["pooled_mae"].items(), key=lambda kv: float(kv[0]))
        a.append(f"- `{c}` ({OBJ[c]}): " + ", ".join(f"{k}: {v:.4f}" for k, v in cur))
    a.append("\n### Season by season (nested pick against today's; z)\n")
    ys = sorted({y for c in ORDER for y in TS[c]["primary"]["seasons"]})
    a.append("| Constant | " + " | ".join(ys) + " |")
    a.append("|---|" + "---|" * len(ys))
    for c in ORDER:
        s = TS[c]["primary"]["seasons"]
        a.append(f"| `{c}` | " + " | ".join(z(s[y]["z"]) if y in s else "none" for y in ys) + " |")
    a.append("\nPicks by season: " + "; ".join(f"`{c}` " + ", ".join(f"{y} {v}" for y, v in TS[c]["picks_by_season"].items() if int(y) >= 2021) for c in ORDER) + ".\n")
    a.append("### Cells\n")
    a.append("| Constant | Cell | Rows | Cell optimum | Differs from pooled by 2 SE? |")
    a.append("|---|---|---|---|---|")
    for c in ORDER:
        for n_, t in TS[c]["cells"].items():
            if t.get("n"):
                a.append(f"| `{c}` | {n_} | {t['n']} | {t.get('optimum')} | {'yes' if t.get('own_value') else 'no'}{' (thin)' if t.get('thin') else ''} |")
    own = [f"`{c}` {n_} ({t.get('optimum')})" for c in ORDER for n_, t in TS[c]["cells"].items() if t.get("own_value")]
    a.append(f"\n**{len(own)} cells clear the interaction test** (300+ rows, optimum more than 2 SE from the pooled one): " + "; ".join(own)
             + ". None is wired. `HFA` and `LAMBDA` fail their own primary, so nothing of theirs is proposed; what the cells say is that "
             "the prior should weigh more early in a season and less late (`LAMBDA` 2.1 in weeks 1-6, 0.19 from Week 13) and that early "
             "games are wider (`SIGMA` 12 in weeks 1-6). A setting that changes through the season is a new form, not a new value: it "
             "is registered nowhere here and belongs to the proposed `SIGMA` and `TAU` job.\n")
    cal, po, fl, sv = TS["SIGMA"]["notes"]["calibration"], SG["playoff_odds_brier"], SG["elim_late_flips"], SG["served_def_nested"]
    a.append("### `SIGMA`: three readings that disagree\n")
    a.append(f"- **Its registered test (passes).** The simulation draws this week's game as normal(posted spread, sqrt(SIGMA^2 + 2 tau^2)). On "
             f"win or lose, a tighter spread fits: log loss {pc(TS['SIGMA']['primary']['pooled']['pct'])} (z {z(TS['SIGMA']['primary']['pooled']['z'])}) at the nested pick, "
             f"optimum 10 (9 to 11), every 2021-26 season but 2021 better.")
    a.append(f"- **The calibration of margins.** Final margins sit {cal['sd_margin_minus_line']:.1f} points (sd) around the closing line and "
             f"{cal['sd_margin_minus_rating_spread']:.1f} around the rating's spread. Today the simulation uses {cal['sim_sd_today_late']:.1f} late and "
             f"{cal['sim_sd_today_week1']:.1f} in Week 1, so it is too wide; matching the line's spread needs SIGMA {cal['sigma_that_matches_line_sd_late']:.1f}, "
             "not 10. Margins have fatter tails than a normal curve, which is why the win-or-lose reading asks for less.")
    a.append(f"- **The playoff odds it feeds (registered diagnostic, worse).** SIGMA 10 against 13, every week, 2013-2025, {po['pooled']['n']} team-weeks: "
             f"Brier {pc(po['pooled']['pct'], 2)} (z {z(po['pooled']['z'])}); weeks 1-6 {z(po['bands']['weeks 1-6']['z'])}, weeks 7-12 "
             f"{z(po['bands']['weeks 7-12']['z'])}, Week 13 on {z(po['bands']['weeks 13+']['z'])}. Neither value ever called a playoff team eliminated "
             f"({po['eliminated_call']['13']['team_weeks_under_0.5pct']} and {po['eliminated_call']['10']['team_weeks_under_0.5pct']} calls, 0 wrong).")
    a.append(f"- **The served reach (step 3).** Of {fl['today']['eliminated_team_weeks_today']} eliminated team-weeks (Week 13 on, 2020-26), "
             f"{fl['SIGMA 10']['flipped_2021_26']} flip at SIGMA 10 and {fl['SIGMA 10.25']['flipped_2021_26']} at 10.25 in 2021-26. Scored through the DEF walk at the "
             f"nested value: {sv['flipped_def_rows_scored']} flipped DEF rows, served DEF {pc(sv['pooled']['pct'])} (z {z(sv['pooled']['z'])}) on 2021-26, "
             f"pick-right {pp(sv['pick_right']['diff'])} (z {z(sv['pick_right']['z'])}). Thin (under 300 rows): it cannot adopt on the served number.")
    a.append("- **Reading.** One long-run quantity is a little better and the one the build reads late is a little worse. `SIGMA` and `TAU` "
             "share the job of spreading a game, so they should be derived together on the playoff odds. Until then: wired off, and "
             "recommended out of any switch-on.\n")
    t = TS["TAU_EARLY"]["notes"]
    a.append("### `TAU_EARLY`\n")
    a.append(f"Brier of the playoff odds in weeks 1-9: {TS['TAU_EARLY']['readings']['pooled_mae']['4']:.4f} at today's 4, "
             f"{TS['TAU_EARLY']['readings']['pooled_mae']['3']:.4f} at the optimum 3 (naive {t['naive_brier']:.3f}). The interval is 0 to 6, the three seeds "
             f"pick {', '.join(t['best_by_seed'])}, and the nested walk is {pc(TS['TAU_EARLY']['primary']['pooled']['pct'])} (z "
             f"{z(TS['TAU_EARLY']['primary']['pooled']['z'])}): the curve is flat between 2.5 and 5 and the walk chases noise. It moves no served "
             "number (from Week 10 it is not read at all).\n")
    a.append("### Provenance and readers\n")
    a.append("- This clone's history is one squashed commit, so `git log -S` dates nothing; provenance is from `reports/team_state.md` and `team_state_eval.py`.")
    a.append("- `HFA`, `LAMBDA`, `PRIOR_KEEP` (and `BLEND`): fitted once by `team_state_eval.tune()` on 2021-23 future-game RMSE over 448 combinations, in sample, never nested. `MARGIN_CAP` 21 and `SIGMA` 13: not in that grid, chosen. `TAU` 3.5 and `TAU_EARLY` 4: 'chosen on 2021-2023 Brier' in the report; no grid code survives.")
    a.append("- **For the chief of staff (not in the status row, not derived here):** `BLEND` 0.7 (fitted once on three seasons, in sample) and `TAU` 3.5 (no surviving fit). Both want a nested walk; `TAU` with `SIGMA`.")
    a.append("- Readers verified: `matrix.py` (rows' `playoff_prob` and `elim_late`), `own_model.ELIM_LATE_POS = (\"DEF\",)` (the only served reader), `model.py` (display). `HFA`, `LAMBDA`, `PRIOR_KEEP`, `MARGIN_CAP` and `TAU_EARLY` stand, so they move no served number.")
    a.append("- Grids: two refine passes were run before any score (a second pass was registered as round 3); `SIGMA`'s first optimum sat on the lower edge 10 and was extended to 9.\n")
    a.append("### The switch (task 3's entry) and reproduce\n")
    a.append("- `DERIVED[\"team_state.SIGMA\"] = 10.0`; reader: one line in `team_state.team_state()` (the `sigma=` handed to `simulate`); cached team states key on it while on (`_cache_key`). `tests/test_derived_kdef.py`: 26 tests, numpy hidden; 3 of 3 new mutations caught.")
    a.append("- `export OPENBLAS_NUM_THREADS=1`; `ts_priors.py register | sims | refine | sims | score | sigma-register | sigma-flips | sigma-odds`; `joint.py register | sigma | joint | switch`; `t3_report.py`. About 15 minutes on 3 processes.\n")
    return "\n".join(a)


def main():
    text = MD.read_text()
    if TOP0 in text:
        text = text.split(TOP0)[0] + text.split(TOP1, 1)[1].lstrip("\n")
    text = text.split(END0)[0].rstrip() + "\n"
    head, rest = text.split("## K priors", 1)
    rest = "## K priors" + rest
    rows = table_rows(rest, "## K priors") + table_rows(rest, "## DEF priors and absences") + [ts_row(c) for c in ORDER]
    rows.append("| `team_state.BLEND` 0.7, `TAU` 3.5 | as written | none | none | none | NOT IN SCOPE: fitted once in sample (`BLEND`) or with no surviving fit (`TAU`); listed for the chief of staff |")
    top = [TOP0, "## Every constant of the job\n",
           "A plus sign means the derived value misses by less. 'Derived' is the value the nested walk picks for 2027 (each season scored at the value earlier seasons chose). DERIVED-OFF = it passed its registered test and sits behind the one switch, off.\n",
           "| Constant | Today | Derived (2027 pick) | Miss size change | Pick-right change | Verdict |", "|---|---|---|---|---|---|", *rows, "",
           joint_block(), owner_block(), TOP1, ""]
    table = P.registry_table(REG)
    end = [END0, ts_block(), "## Every variant\n",
           f"`protocol.registry_table` of `{REG.relative_to(ROOT)}`: every registered variant and its result.\n", table, ""]
    MD.write_text(head.rstrip() + "\n\n" + "\n".join(top) + "\n" + rest.rstrip() + "\n\n" + "\n".join(end))
    print("rows in the top table", len(rows), "| report bytes", MD.stat().st_size, "| registry table lines", len(table.splitlines()))


if __name__ == "__main__":
    main()
