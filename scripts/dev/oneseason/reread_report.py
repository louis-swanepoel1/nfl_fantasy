#!/usr/bin/env python3
"""reread_report.py: writes the re-read into reports/one_season_blocks.md from reports/one_season_blocks_reread.json
(the 'z now' column of the lead table, and the two sections between the markers). Standard library; run after
`reread.py merge`. Re-running replaces the sections, never doubles them."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MD = ROOT / "reports" / "one_season_blocks.md"
J = json.loads((ROOT / "reports" / "one_season_blocks_reread.json").read_text())["items"]
A, B = "<!-- reread:start -->", "<!-- reread:end -->"
ROWS = {"Teammate-in-doubt mix, RB, WR and TE together": "mate_in_doubt_mix_all", "Teammate-in-doubt mix at RB": "mate_in_doubt_mix_rb",
        "A QB hurt in the game": "qb_hurt_family_this_week", "QB on our own model": "qb_own_model_switch",
        "RB share split by games": "rb_share_split", "WR input: last-4": "wr_recent_targets_xtgt_l4",
        "WR triggered recency in its 16 Dec": "wr_triggered_recency_flat010", "Weeks after next: RB and WR lean": "later_r1_flat_rbwr",
        "RB later weeks from our own model": "later_weeks_rb_1dec", "The forward replay's nine": "replay_nine_latest_season",
        "Share denominator counts": "share_denominator_part_n4", "Conditional shares": "te_conditional_shares",
        "TE share-denominator window 2": "te_share_window_part_n2", "Pooled trigger weight derived": "trigger_recent_w_derived",
        "Triggered recency at TE": "triggered_recency_te", "Switching WR's level-shift": "wr_level_shift_table_off",
        "Weekly expert rank": "wr_weekly_rank_member", "Traded or released opposing linemen": "def_gone_linemen",
        "TE on our own model": "te_own_model_switch_nov", "WR player effect": None}
WORD = {"NOISE": "noise", "REAL": "real", "STILL BLOCKED": "still blocked", "NOT CHEAP": "not cheap"}


def z(v):
    return "n/s" if v is None else (v if isinstance(v, str) else f"{v:+.2f}")


def pc(v, d=3):
    return f"{100 * v:+.{d}f}%"


def znow(i):
    if i is None:
        return "not re-read (not settled: 2026's z was never saved)"
    x = J[i]
    how = "recorded, not walked again" if x.get("reread") is False else ("3 seeds" if "z_by_seed" in x else "re-read")
    return f"{z(x['z_now'])} ({how}): **{WORD[x['label']]}**"


def seasons(x):
    zs = x.get("z_by_season_now") or {}
    return " / ".join(z(zs.get(str(s))) for s in range(2021, 2027)) if zs else "only the blocking season saved"


def sections():
    rb, xt, qh, qs = J["rb_share_split"], J["wr_recent_targets_xtgt_l4"], J["qb_hurt_family_this_week"], J["qb_own_model_switch"]
    ma, mr, te = J["mate_in_doubt_mix_all"], J["mate_in_doubt_mix_rb"], J["te_share_window_part_n2"]
    n = {k: sum(1 for v in J.values() if v["label"] == k) for k in WORD}
    L = [A, "", "## 4. Re-read of each blocking season (25 Dec 2026)", "",
         "Diagnostic `blocking_season_reread`. Each blocking season read again on today's model and data; labels were fixed "
         "before any number. Gain + = misses by less (miss size, MAE vs actual fantasy points; the QB hurt chance is a Brier "
         "gain). Every scorer's control scored exactly 0. Numbers: `reports/one_season_blocks_reread.json`; driver and "
         "commands: `scripts/dev/oneseason/reread.py`.", "",
         f"**Result: {n['NOISE']} noise, {n['REAL']} real, {n['STILL BLOCKED']} still blocked, {n['NOT CHEAP']} not cheap** "
         f"({len(J)} one-season-only items; 7 were walked or read on today's store, 12 are labelled from the recorded number: "
         "11 because that number is already above -2, so today's rule no longer blocks on it, and one form that is no longer served).", "",
         "| What | Pooled now (miss size) | Seasons z now, 2021 to 2026 | Blocking season: z then -> now | Rows in it | Pick-right, close pairs | Label |",
         "|---|---|---|---|---|---|---|"]
    p = rb["pooled_now"]
    cp = rb["pick_right"]["close_pairs_by_seed"]
    L.append(f"| RB share split by games (3 tree seeds, read from the 25 Dec run) | {' / '.join(pc(v) for v in p['pct_by_seed'])} "
             f"(z {' / '.join(z(v) for v in p['z_by_seed'])}) | {seasons(rb)} (seed median) | 2025: -2.10 -> "
             f"{' / '.join(z(v) for v in rb['z_by_seed']['2025'])}, median {z(rb['z_now'])} | {rb['rows_in_season']} | "
             f"{' ; '.join(f'{100 * a:.2f}% -> {100 * b:.2f}%' for a, b in cp)} | **noise** |")
    p = xt["pooled_now"]
    pw = [x["pairwise"] for x in xt["pick_right"]]
    L.append(f"| WR input `xtgt_l4` (3 tree seeds of today's WR store) | {' / '.join(pc(v) for v in p['pct_by_seed'])} "
             f"(z {' / '.join(z(v) for v in p['z_by_seed'])}) | {seasons(xt)} (seed median) | 2022: -2.43 -> "
             f"{' / '.join(z(v) for v in xt['z_by_seed']['2022'])} | {xt['rows_in_season']} | "
             f"{' ; '.join(f'''{100 * w['a']['close_hit']:.2f}% -> {100 * w['b']['close_hit']:.2f}%''' for w in pw)} | **real** |")
    p = qh["pooled_now"]
    L.append(f"| QB hurt-family chance this week (Brier) | Brier {p['brier'][0]} -> {p['brier'][1]}, gain {p['brier_gain']} "
             f"(z {z(p['z'])}, {p['n']} cases) | {seasons(qh)} | 2025: -2.57 -> {z(qh['z_now'])} | **{qh['rows_in_season']}** (thin) | "
             "no points rows | **still blocked** |")
    p = qs["pooled_now"]
    c = qs["pick_right"]["close_pairs"]
    L.append(f"| QB on our own model against the live design | {pc(p['pct'])} (z {z(p['z'])}), MAE {p['mae_a']} -> {p['mae_b']} | "
             f"{seasons(qs)} | 2023: -2.04 -> {z(qs['z_now'])} | {qs['rows_in_season']} | {100 * c[0]:.2f}% -> {100 * c[1]:.2f}% | **real** |")
    for x, nm in ((ma, "RB, WR and TE together"), (mr, "RB")):
        p, k = x["pooled_now"]["pooled"], x["pooled_now"]["pick_right"]
        L.append(f"| Teammate-in-doubt mix, {nm} (served number, the 25 Dec re-walk) | {pc(p['pct_exact'])} (z {z(p['z_exact'])}) | "
                 f"{seasons(x)} | 2022: {z(x['z_then'])} -> {z(x['z_now'])} | {x['rows_in_season']} | "
                 f"{100 * k['a_hit']:.2f}% -> {100 * k['b_hit']:.2f}% | **noise** |")
    p, c = te["pooled_now"], te["pick_right"]["close_pairs"]
    L.append(f"| TE share window 2 games against 4 (Base model re-walked) | {pc(p['pct'])} (z {z(p['z'])}) | {seasons(te)} | "
             f"2026: -1.10 -> {z(te['z_now'])} | {te['rows_in_season']} | {100 * c[0]:.2f}% -> {100 * c[1]:.2f}% | **noise** |")
    for k, x in J.items():
        if x.get("reread") is False:
            p = x.get("pooled_now") or {}
            pp = p.get("pct")
            L.append(f"| {x['what']} (recorded) | {pc(pp) if isinstance(pp, float) else 'n/s'} (z {z(p.get('z'))}) | {seasons(x)} | "
                     f"{x['blocking_season'] or 'latest seen'}: {z(x['z_then'])} -> {z(x['z_now'])} | n/s | n/s | **{WORD[x['label']]}** |")
    b22 = xt["boot90_blocking_season_by_seed"][0]
    b23 = qs["boot"]["seasons"]["2023"]["boot90"]
    b25 = qh["boot"]["seasons"]["2025"]["boot90"]
    L += ["", "**What the re-read says, item by item:**", "",
          f"- **RB share split: noise.** 2025 read -2.10 once (split alone, one seed, the 23 Dec build). On the build it shipped on, "
          f"three tree seeds read {' / '.join(z(v) for v in rb['z_by_seed']['2025'])}. The same arm refitted on another seed moves 2025 by "
          f"z {z(rb['seed_noise_same_arm_s1_s2']['z_by_season']['2025'])} with no change at all, so one seed cannot carry a -2. It is on, "
          "with the season guard remembering 2025.",
          f"- **WR recent-targets input `xtgt_l4`: real, and no longer only the season.** 2022 reads {' / '.join(z(v) for v in xt['z_by_seed']['2022'])} "
          f"on three seeds of today's WR store ({xt['rows_in_season']} rows; bootstrap 90% interval of the 2022 gain {b22[0]:+.4f} to {b22[1]:+.4f} points, "
          f"wholly below 0). Pooled it now reads z {' / '.join(z(v) for v in p_z(xt))}, under the sound path's -1 on every seed, and it wins or ties "
          f"{xt['won_or_tied_by_seed'][0]} of 6. The input has no trees, so the seeds barely move it. The move is tiny: a top-36 WR's number moves "
          f"{xt['per_seed'][0]['top36_mean_abs_move']:.3f} points on average, {xt['per_seed'][0]['top36_p95_abs_move']:.3f} at the 95th percentile. "
          "**Leave it off**: this is the one case where the season was not a fluke.",
          f"- **QB hurt-family chance this week: still blocked, and thin.** Nothing moved (deterministic): 2025 z -2.57 on **{qh['rows_in_season']} cases** "
          f"(one of the 17 played, 6%, where the family said 42%; interval {b25[0]:+.3f} to {b25[1]:+.3f}). The other five seasons hold "
          f"{', '.join(str(v) for k, v in qh['rows_by_season'].items() if k != '2025')} cases and all but 2026 read above 0; pooled the Brier gain is "
          f"{qh['pooled_now']['brier_gain']} (z {z(qh['pooled_now']['z'])}, 90 cases, interval {qh['pooled_now']['boot90'][0]:+.3f} to "
          f"{qh['pooled_now']['boot90'][1]:+.3f}). Under 300 rows a season it can never be called real or noise by a season's z: "
          "this is the clearest candidate for the owner's 'adopt and remember the season' wording, and the hardest to watch (section 5).",
          f"- **QB on our own model: real, and today it also misses the season count.** 2023 reads {z(qs['z_now'])} again ({qs['rows_in_season']} rows, "
          f"interval {b23[0]:+.3f} to {b23[1]:+.3f} points, below 0). On today's rows the pooled gain is {pc(qs['pooled_now']['pct'], 2)} (z {z(qs['pooled_now']['z'])}), "
          f"2026 now reads {z(qs['z_by_season_now']['2026'])} (was -0.79), and it wins or ties {qs['switch_verdict_today']['wins_or_ties']} of 6 (needs 4). "
          f"Close pairs go {100 * qs['pick_right']['close_pairs'][0]:.2f}% -> {100 * qs['pick_right']['close_pairs'][1]:.2f}%. It is on by the owner's standing "
          "rule (30 Nov, repeated 24 Dec), not by the score.",
          f"- **Teammate-in-doubt mix: noise on the served number, by a hair for the three positions together.** 2022 reads {z(ma['z_now'])} together and "
          f"{z(mr['z_now'])} at RB (then -2.32 and -2.08 on the 7 Dec Base number). On the Base number alone 2022 still reads "
          f"{z(ma['base_number_now']['z_by_season']['2022'])} together. Pooled it is level, and close pairs tick up. It stays on; a guard entry is optional (section 5).",
          f"- **TE share window 2 against 4: noise.** All six seasons now saved: {seasons(te)}; pooled {pc(te['pooled_now']['pct'])} (z {z(te['pooled_now']['z'])}), "
          f"{te['won_or_tied']} of 6 won or tied, no season below -2. It passes today's sound path on the season check (its teammate-out rows read z +1.0 on 23 Dec). "
          f"A level result: a TE's number moves {te['mean_abs_move']:.3f} points on average. Off because the owner dropped TE's R4 values on 23 Dec.",
          "- **WR triggered recency, flat 0.10 form: still blocked, and moot.** Not walked again: that form is not served. The served form's worst season is -1.72.",
          "- **The eleven labelled noise from the recorded number:** each blocking season already reads above -2, so today's rule does not block on it. "
          "Eight are on or in effect, TE's conditional shares were not traced in the code, and two are off for another reason: the WR rank member "
          "(the owner's ranks rule) and the derived trigger weight (level, nothing to gain). These are recorded reads, not new walks.",
          "- **Not labelled:** the WR player effect `pe30_lt8` (2026's z was never saved; a shadow challenger; not a one-season-only item).",
          "", "**Limits.** WR seeds 2 and 3 were refitted for this read (about 24 CPU-minutes each, scratch only). The mix and RB split numbers are read from "
          "the 25 Dec runs, not walked a second time. `te_conditional_shares`, `later_weeks_rb_1dec`, `def_gone_linemen` and `triggered_recency_te` have only "
          "their blocking season saved. Nothing here needed a rebuild over 2 CPU-hours.", ""]
    L += GUARD.splitlines()
    L += ["", B]
    return "\n".join(L)


def p_z(x):
    return x["pooled_now"]["z_by_seed"]


GUARD = """## 5. What adopting with a guard needs, item by item

Diagnostic `guard_entry_and_switch_needs`. Nothing below is built; `data/season_guard.json` is not created or edited here. The guard
(`scripts/season_guard.py` on `claude/season-guard-integrate`) compares |off - actual| with |on - actual| each graded week and tells
the owner when a season is below z -2 from the 6th graded week. Today it can read one switch kind, `share_split_pos`. Minutes and
file counts below are estimates, except RB's.

| Item | Needs a guard entry? | New switch kind | Where the 'off' number comes from | Extra Actions minutes a month | Can the guard watch it? |
|---|---|---|---|---|---|
| RB share split | has one (PR 140) | none (`share_split_pos`) | a second RB model, 23 files, 4.1 MB on blend-train | 77 to 102 (measured) | yes, about 1,100 to 1,400 RB rows a season |
| WR input `xtgt_l4` | no: it is real and fails pooled; stays off | `blend_input` | WR's median-regression member fitted without the column, 1 file about 1 MB | about 2 to 5 | yes, if ever adopted (about 2,300 rows a season) |
| QB hurt chance this week | yes, if the owner adopts it | `hurt_served_week_pos` | nothing to train: off is chance 0, on is the published chance in the ledger | 0 | **not as built**: about 15 cases a season, about 5 by the 6th graded week |
| QB on our own model | yes (on by override, 2023 is real) | `own_switch_pos` | the matrix design's QB number, a benchmark each build computes; the ledger row must keep it | 0 | yes, about 31 QB rows a week, 190 by week 6 |
| Teammate-in-doubt mix | optional (2022 reads -1.97, above -2) | `mate_mix_pos` | the row's number less the ledger's `mate_doubt` line | 0 | yes, but only about 500 rows a season move (145 at RB) |
| TE share window 2 | no: no season below -2 | `r4_value` | a second TE model (TE's matrix is 44% of RB's size), about 10 files | about 35 to 45 | yes |
| Later weeks, median basis | no: 2026 reads -1.64 | `later_weeks_flat` | the later-week number without the lean, kept in the ledger | 0 | only if the ledger freezes later-week numbers |

**Entries as they would read** (text only; `rule.z` is `protocol.SEASON_BLOCK_Z`):

```json
{"id": "qb_hurt_this_week", "label": "QB hurt-game chance", "pos": "QB", "adopted": "<date>", "owner": ["<his words>"],
 "remembers": {"season": 2025, "pair": "0->family", "z": -2.57},
 "rule": {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"},
 "switch": {"kind": "hurt_served_week_pos", "remove": ["QB"]}, "seasons": {}}
{"id": "qb_own_model", "label": "QB own model", "pos": "QB", "adopted": "2026-11-30", "owner": ["Everything should use our own model. Always."],
 "remembers": {"season": 2023, "pair": "live->own", "z": -2.04},
 "rule": {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"},
 "switch": {"kind": "own_switch_pos", "remove": ["QB"]}, "seasons": {}}
{"id": "mate_in_doubt_mix", "label": "Teammate-in-doubt mix", "pos": "RB,WR,TE", "adopted": "2026-12-07", "owner": ["<his words>"],
 "remembers": {"season": 2022, "pair": "off->mix", "z": -1.97},
 "rule": {"kind": "monitor", "min_weeks": 6, "z": "protocol.SEASON_BLOCK_Z", "rows": "all"},
 "switch": {"kind": "mate_mix_pos", "remove": ["RB", "WR", "TE"]}, "seasons": {}}
```

**What each needs to switch on or be watched:**

- **QB hurt chance this week (off today).**
  - *Switch:* `data/returns_params.json` `hurt_served.week.pos.QB.served`, written only by `returns_fit.py hurt-served`. `returns_fit.week_verdict` blocks QB on 2025, so the rule needs the guard exception (a season remembered instead of blocking) or an owner override beside the table. No Blend input changes, no `FIELDS_VERSION` bump, no blend-train rebuild.
  - *Guard:* needs a Brier form of the rule (d = (0 - played)² - (chance - played)², clustered by team-game) and `APPLIED["hurt_served_week_pos"]` reading the served table. With 7 to 22 cases a season the 6-week rule will hold about 5 cases and cannot fire with any meaning. Honest options: count cases across seasons (fire once 30 new cases read below -2), or tell the owner the running tally ("1 of 17 played, said 42%") without a z.
  - *Tests:* the served table with QB on; a hurt-pending QB priced at the family's chance and his receivers on the fill-in mix; the Brier guard on synthetic cases; breaking the exception must fail.
  - *This week's boards:* not measured (no board built with it). It moves a card only when a QB who played his last game is listed Out or Doubtful before the report rules: about 15 cases a season.
- **QB on our own model (on).**
  - *Switch:* `data/own_switch.json` `positions.QB`, already true by `owner_overrides.QB`. Nothing to switch on.
  - *Guard:* `APPLIED["own_switch_pos"]`; the weekly job needs the matrix design's QB number for each graded row. The build computes it as a benchmark; the ledger row must keep it (one field), so no training minutes.
  - *Tests:* the switch kind's applied check; a guard path from ledger rows; an entry naming a position that is already off reads "switched off".
  - *Size:* a QB's number differs from the live design's by 1.46 points on average, 4.95 at the 95th percentile, so an 'off' word would move every QB card.
- **Teammate-in-doubt mix (on).**
  - *Switch:* `with_without.MIX` and `MIX_POS`. Nothing to switch on; no Blend input changes.
  - *Guard:* `APPLIED["mate_mix_pos"]`; 'off' is the row's number less the `mate_doubt` factor line the ledger already keeps (`with_without.MIX_FACTOR`), so no second model. Only rows with a key teammate in doubt move: about 500 a season, so a season's z is slow to form.
  - *This week's boards:* measured on 25 Dec by the mix re-walk: no start or sit changes on the 12 boards.
- **WR input `xtgt_l4` (off; recommendation: leave off).** If it were ever adopted: a new Blend input for WR's median-regression member at the light penalty (0.01), computed by `blend_live` from fields the row already has (`p_target_share_l4`, `om_xtgt_cq`, `om_tsh_c`); `FIELDS_VERSION` 20 -> 21 and a WR rebuild on blend-train, both on the owner's OK only; tests for store-against-live parity of the field, the numpy-hidden run and the drift guard's column list. Board effect not measured; from the scoring rows a starter's number moves 0.012 points on average, 0.045 at the 95th percentile.
- **TE share window 2 (off; passes today's season check).** `own_model.R4_VALUES["PART_N"]["TE"] = 2`; it moves four Base inputs (`om_tsh`, `om_xtgt_q`, `om_xpts_q`, `om_xpts_imp_q`), so `FIELDS_VERSION` moves and TE's store and walk-forward file are rebuilt on blend-train, on the owner's OK only. Scored on the Base number only here; the served TE number was not scored. It is level (a TE moves 0.019 points on average, 0.061 at the 95th percentile), so there is little to gain.
- **RB share split (on).** Nothing more: the guard PR carries its entry; the 23 starting files go to blend-train after that PR merges (owner, 25 Dec).
- **Later weeks, RB and WR, median basis (not wired).** Passes today's rule (2026 z -1.64 and -1.00); `later_weeks.R1_FLAT_BASES` would gain `"median"`. It waits only for the owner's word; no Blend input changes.

**What the guard itself would need for more than one kind:** an `APPLIED` entry per kind above, a Brier form of `evaluate` for chances, and a rows floor beside `min_weeks` (the RB rule assumes about 75 rows a week; QB hurt has under one). The weekly job writes one pair file per entry; only the two model changes (RB split, and TE window if adopted) cost training minutes.
"""


def main():
    s = MD.read_text()
    out = []
    for line in s.splitlines():
        if line.startswith("| ") and "pending re-read" in line:
            hit = [v for k, v in ROWS.items() if line[2:].startswith(k)]
            assert len(hit) == 1, line[:80]
            line = line.replace("pending re-read", znow(hit[0]))
        out.append(line)
    s = "\n".join(out) + "\n"
    assert "pending re-read |" not in s
    if A in s:
        s = s[:s.index(A)].rstrip("\n") + "\n\n" + s[s.index(B) + len(B):].lstrip("\n")
    s = s.rstrip("\n") + "\n\n" + sections() + "\n"
    MD.write_text(s)
    print("z now filled; sections written:", s.count("\n"), "lines")


if __name__ == "__main__":
    main()
