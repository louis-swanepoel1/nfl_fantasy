# Champions and challengers

## 1 Dec 2026: the loop now grades our own model (code review INF-1, MX-8)

**What changed.** The weekly champion/challenger loop (`scripts/challengers.py`) used to grade the
decision matrix (the model built on Sleeper's projection), and it mixed published and recomputed
numbers inside one statistic. It now grades the model the page publishes.

- **Champion:** our own model (`scripts/own_model.py`), every position.
- **Challengers:** our own model with exactly one change:
  - an input group removed (expert ranks, injury news, backfield, breakouts, QB inputs, matchup, kicker tries, new-QB opponent);
  - an input group added (the matrix's challenger groups: form, trend, QB quality, coverage, contender, late cold, eliminated late, rookie late, QB availability);
  - one setting (ridge x0.5 or x2, no median offsets, plain team shares).
- **A no-change control** is scored too. It must come out exactly 0, or nothing at that position is promoted.
- Champion, control and challengers are refitted every week on the **same rows** with the **same fit**. The weekly fit gives the live model's numbers to within 0.000000000004 points on Week 12 of 2026.
- **Kept apart, never in the comparison:**
  - the matrix (a benchmark column);
  - what the site actually published (a scorecard from the prediction ledger).

**The rule is CLAUDE.md's adoption rule, exactly.**
- 2021–25 come from the offline evidence run (`python scripts/challengers.py evidence`, 10 minutes, `reports/challenger_evidence.json`).
- 2026 comes from the weekly loop, every graded week so far.
- 2-SE path, or the sound path when the owner has written a reason (none written yet).
- Evidence is tied to the current own_model: once `own_model.py`, `own_switch.json` or its inputs change, the old evidence stops counting until it is re-run.
- Nothing changes the model by itself. A promotion is logged, and `--apply` records it with the exact edit to make.

**`select_design.py` (MX-8):**
- The design in use is now compared through the adoption rule, even a "+group" design.
- The promotion history is carried forward.
- It no longer writes matrix challenger evidence.

### Today's run: 2026, Weeks 2–12 (cached data, network off, 80 seconds)

**Our model's error by position**, with the matrix as a benchmark on the same rows:

| Pos | Rows | Our error | Matrix error | Ours better by |
|---|---|---|---|---|
| QB | 341 | 7.94 | 7.86 | −0.9% (z −1.0) |
| RB | 768 | 5.02 | 5.10 | +1.6% (z 1.3) |
| WR | 1,338 | 4.86 | 4.88 | +0.4% (z 0.5) |
| TE | 613 | 3.93 | 3.93 | +0.0% |
| K | 289 | 3.78 | 3.78 | −0.0% |
| DEF | 323 | 4.62 | 4.63 | +0.3% (z 1.3) |

The control scored exactly 0 at every position, this season and over 2021–26.

**Challengers worth a look** (+ = less error than our model):

| Pos | Change | 2026 | 2021–26 pooled | Verdict |
|---|---|---|---|---|
| TE | remove breakouts (`om_b_snap_step`) | +0.70% (z 2.2) | +0.17% (z 1.3) | no: pooled under 2 SE |
| TE | add form | +0.34% (z 1.5) | +0.00% | no |
| QB | no median offsets | +0.25% (z 0.4) | +0.40% (z 2.0) | no: under 0.5% of the error |
| DEF | add eliminated-late | +0.21% (z 0.4) | +0.20% (z 1.2) | no |
| WR | ridge x2 | +0.03% (z 1.6) | +0.00% | no |

**What the evidence confirms** (a removal that costs accuracy shows the input earns its place):

| Pos | Removed | 2021–26 pooled |
|---|---|---|
| WR | weekly expert rank | −0.75% (z −5.1) |
| TE | weekly expert rank | −1.00% (z −3.8) |
| RB | backfield share | −0.48% (z −3.3) |
| K | kicker tries | −0.44% (z −2.5) |
| WR | injury news | −0.12% (z −2.3) |
| RB/WR/TE | median offsets | −2.7% to −3.4% (z −6.8 to −11.9) |

**Promotions the rule would make today: none.**
- Adding the QB-quality points at RB (2021–26 −0.06%, z −0.7) is "not harmful" on the sound path. At TE (−0.12%, z −1.1) it fails the sound path, which needs every z ≥ −1.
- RB's would qualify only if the owner writes a reason that it models something real. It is a near-duplicate of QB inputs RB already uses, so no reason was written.
- The evidence file stores only the comparisons; the verdict is worked out from the registry when it's read, so no stale verdict can be left in it.

**Mutation check:** each rule was broken on purpose, 13 times in all, and every break failed a test:
- the published number replacing the champion;
- the control unchecked;
- the record key missing the model file, the switch or the inputs;
- the fit's ridge off by 5%;
- training on the predicted week;
- the 2026 weeks ignored;
- the sound path open without a reason;
- stale evidence accepted;
- the matrix used as champion;
- `select_design` skipping a "+group" design;
- `select_design` dropping the promotion history;
- a challenger changing two things.
