# K and DEF priors derived (job 3 of "every number derived")

Research only. Nothing a build serves changed: `scripts/derived_kdef.py` is `ON = False`. Registry: `reports/registry/kdef_priors_20261228.jsonl`. Every number: `reports/research_kdef_priors.json`.

## K priors

Task 1: the kicker priors of `own_model.py` and `kdef.RECENT_WEEKS`. Miss size is the served K number's MAE against points scored (14 seasons, 6,250 graded kicker-weeks, average miss 3.665 points); a plus sign means the derived value misses by less. Pick-right is the share of close pairs (within 3.0 points) where the higher-ranked kicker scored more; today's is 55.63%.

| Constant | Today | Derived (2027 pick) | Miss size change | Pick-right change | Verdict |
|---|---|---|---|---|---|
| `own_model.K_SEASONS` | 3 | 3 stands (walk picked 2) | -0.006% (z -0.32) | -0.046 pp (z -1.10) | MEASURED-STANDS: the primary fails: close-pair pick-right clearly worse |
| `own_model.K_DECAY` | 0.7 | 0.45 | -0.018% (z -0.44) | -0.019 pp (z -0.22) | DERIVED-OFF: the nested walk passes and picks a value other than today's |
| `own_model.K_SKILL_K` | 20.0 | 20.0 stands (walk picked 7.071) | -0.036% (z -1.15) | +0.020 pp (z +0.34) | MEASURED-STANDS: the primary fails: pooled worse beyond noise (z -1.15); worse on the rows it targets (z -1.1362364924197421, n 2275) |
| `own_model.K_LONG_PRIOR` | 2@0.15 | 2@0.15 stands (walk picked 8@0.15) | -0.003% (z -0.93) | -0.026 pp (z -1.39) | MEASURED-STANDS: the primary fails: close-pair pick-right clearly worse |
| `own_model.K_TEAM_GAMES` | 16 | 6 | +0.016% (z +1.34) | -0.007 pp (z -0.19) | DERIVED-OFF: the nested walk passes and picks a value other than today's |
| `own_model.K_TEAM_PRIOR` | 8.0 | 8.0 stands (walk picked 1000000.0) | -0.012% (z -1.79) | -0.022 pp (z -0.76) | MEASURED-STANDS: the primary fails: pooled worse beyond noise (z -1.79) |
| `own_model.K_BUCKET_D` | shift+0 | shift+0 stands (walk picked pit) | -0.008% (z -1.02) | -0.052 pp (z -1.94) | MEASURED-STANDS: the primary fails: pooled worse beyond noise (z -1.02); worse on the rows it targets (z -1.0398688826006, n 285); close-pair pick-right clearly worse |
| `own_model.K_PTS` | 3 / 4 / 5 / -1 | not a prior | none | none | LEAGUE-SETTING: the live league's `scoring_settings` replace every entry (`own_model.k_fields`); no grid |
| `kdef.RECENT_WEEKS` | 3 | 0 | miss rate of the kicker call 7.42% to 7.30% (z +2.26) | does not apply (no ranked number) | DERIVED-OFF, thin: the whole gain is 10 team-weeks in 2017-18; no 2021-26 team-week tells the windows apart |

In the labels, `2@0.15` is 2 attempts at a 15% share, `@lg` reads the share from the league's earlier seasons, `shift+0` is today's bucket distances, and `pit` reads each bucket's mean try distance from earlier seasons.

**What this says.** The kicker curves are flat. No value of any kicker constant moves the served number by more than about 0.03% of the miss, and the nested walk (each season scored at the value earlier seasons chose) gains nothing measurable on any of them. Two pass the registered bar (not clearly worse, a value other than today's) and are wired behind the switch, off:

- `K_TEAM_GAMES` 16 to 6 is the only one with a hint of signal: nested +0.016% (z +1.34), 2021-26 alone +0.033%, and today's 16 is outside the pooled optimum's 95% interval (1 to 12).
- `K_DECAY` 0.7 to 0.45 passes only because the bar is "not clearly worse": nested -0.018% (z -0.44). Its 95% interval is 0.3 to 0.9 and holds today's value.
- Both together, as the switch would hold them: nested -0.003% (z -0.07), pick-right -0.025 pp (z -0.28); the 2027 values held for every season +0.036% (z +1.19, in sample). This is a registered diagnostic (`kdef_priors.own_model.K_JOINT`); the job's primary is scored by the last task (`k_priors.joint_arm` hands it the K arm).
- `kdef.RECENT_WEEKS` passes on the facts replay, but the evidence is too thin to switch on (see its section).

The five that stand were measured, not assumed: each has its curve, three readings and cells below. On a flat curve the walk chases noise, which is why they fail the bar on their own nested pick.

### Provenance

- All seven `K_*` priors arrived with `om_k_ppa` (the kicker inputs, `reports/research_k_2026_12.md`) and were chosen by hand. None of `research_k_2026_12.md`, `new_kicker_fix.md`, `new_kicker_review.md`, `kdef_odds_build.md`, `stage5_kdef_bars.md` or `stage11_base_priors.md` names one; Stage 11 walked K rows but varied no `K_*` constant. `git log -S` on this shallow clone cannot date the first commit.
- `K_PTS` is the league's kicker scoring default: `own_model.k_fields` overlays the live `scoring_settings` on it, and this league sets all four keys. A league setting, no grid.
- `K_BUCKET_D` (32, 44.5, 53) against the measured mean try per bucket over the three seasons before: 2015 (29.8, 44.4, 52.9), 2021 (30.2, 44.5, 53.4), 2027 (30.6, 44.5, 54.3). The under-40 bucket is 1.4 to 2.2 yards shorter than today's 32. Reading the means from the data (`pit`) is the pooled optimum, but its nested pick fails the bar.
- `K_LONG_PRIOR`'s share 0.15 against the league's 50+ share of tries over the three seasons before: 0.149 (2015), 0.161 (2021), 0.202 (2024), 0.248 (2027). Reading it from the league (`@lg`) changes nothing measurable.
- `kdef.RECENT_WEEKS` 3: `reports/new_kicker_fix.md` (owner, 15 Dec 2026), chosen by hand.

### Harness and acceptance

`scripts/dev/kdefpriors/kd_walk.py` (shared with tasks 2 and 3) wraps `own_model_eval.walk_window` on the wide window; it writes no new walk. An arm re-makes `om_k_ppa`, the only field a `K_*` constant moves, with own_model's own code, and is fitted and predicted on it.

- The control against itself is exactly 0 in every season. K and DEF 2021-26 equal the six-season harness (`.cache/longhist/default_new.npz`) to the bit, and all 14 seasons equal the saved wide control; re-checked after the wiring, on rows re-made by the edited `own_model.py`.
- The field re-made at today's constants equals the stored one on every K row (largest difference 0.0).
- Kick history: wide rows read kicks from 2012, so 2013 has one earlier season and 2014 two; today's rows read from 2020, so 2021 has one and 2022 two. `K_SEASONS` above 3 can differ from 3 only in 2016-2020 and 2024-26.
- A ridge refit has no seed: one run, not three.
- Targeted rows (served number moves 0.05+) are pooled row by row, clustered by team-game.

### Grids and three readings

Round 1 was registered before any score; round 2 (half steps round the optimum, one step past an edge) was registered when added, one round only. `1e+06` is the bound of a shrinkage grid (no evidence of his own).

| Constant | Grid | Nested pick for 2027 | Pooled optimum (95% interval) | Plateau centre | Bootstrap share at today's |
|---|---|---|---|---|---|
| K_BUCKET_D | shift-3, shift-2, shift-1, shift-0.5, shift+0, pit, shift+0.5, shift+1, shift+2, shift+3 | pit | pit (shift-3 to shift+3) | shift-2 | 0% |
| K_DECAY | 0.3, 0.4, 0.45, 0.5, 0.55, 0.6, 0.7, 0.8, 0.9, 1 | 0.45 | 0.45 (0.3 to 0.9) | 0.55 | 11% |
| K_LONG_PRIOR | 0.5@0.15, 0.5@lg, 1@0.15, 1@lg, 2@0.15, 2@lg, 4@0.15, 4@lg, 5.657@0.15, 8@0.15, 8@lg, 11.31@0.15, 16@0.15, 16@lg, 32@0.15, 32@lg | 8@0.15 | 8@0.15 (0.5@0.15 to 32@lg) | 4@lg | 3% |
| K_SEASONS | 1, 2, 3, 4, 5, 6, 8 | 2 | 2 (1 to 8) | 4 | 18% |
| K_SKILL_K | 2.5, 3.536, 5, 7.071, 10, 20, 40, 80, 160, 1e+06 | 7.071 | 7.071 (2.5 to 1000000.0) | 7.071 | 12% |
| K_TEAM_GAMES | 1, 4, 6, 8, 12, 16, 20, 24, 34 | 6 | 6 (1 to 12) | 6 | 0% |
| K_TEAM_PRIOR | 1, 2, 4, 8, 16, 32, 64, 256, 1e+06 | 1000000.0 | 1000000.0 (1.0 to 1000000.0) | 256.0 | 1% |

Each value held for every season, against today's (pooled miss change, z):

- **K_BUCKET_D**: pit +0.010% (+1.48); shift+0 +0.000% (+0.00); shift+0.5 -0.001% (-0.34); shift+1 -0.002% (-0.38); shift+2 -0.004% (-0.41); shift+3 -0.006% (-0.45); shift-0.5 +0.001% (+0.26); shift-1 +0.001% (+0.19); shift-2 +0.001% (+0.12); shift-3 +0.000% (+0.01)
- **K_DECAY**: 0.3 +0.007% (+0.16); 0.4 +0.013% (+0.39); 0.45 +0.014% (+0.51); 0.5 +0.013% (+0.62); 0.55 +0.012% (+0.76); 0.6 +0.009% (+0.89); 0.7 +0.000% (+0.00); 0.8 -0.012% (-1.37); 0.9 -0.026% (-1.54); 1 -0.040% (-1.67)
- **K_LONG_PRIOR**: 0.5@0.15 -0.001% (-0.57); 0.5@lg -0.001% (-0.54); 11.31@0.15 +0.000% (+0.14); 16@0.15 +0.000% (+0.02); 16@lg -0.000% (-0.11); 1@0.15 -0.000% (-0.54); 1@lg -0.001% (-0.53); 2@0.15 +0.000% (+0.00); 2@lg -0.000% (-0.28); 32@0.15 -0.001% (-0.24); 32@lg -0.002% (-0.35); 4@0.15 +0.000% (+0.38); 4@lg +0.000% (+0.16); 5.657@0.15 +0.001% (+0.31); 8@0.15 +0.001% (+0.24); 8@lg +0.000% (+0.08)
- **K_SEASONS**: 1 -0.046% (-1.26); 2 +0.009% (+0.47); 3 +0.000% (+0.00); 4 -0.005% (-0.52); 5 -0.008% (-0.63); 6 -0.009% (-0.69); 8 -0.009% (-0.68)
- **K_SKILL_K**: 10 +0.015% (+0.76); 160 -0.104% (-1.62); 1e+06 -0.107% (-1.44); 2.5 +0.003% (+0.07); 20 +0.000% (+0.00); 3.536 +0.011% (+0.26); 40 -0.023% (-0.95); 5 +0.016% (+0.45); 7.071 +0.018% (+0.63); 80 -0.062% (-1.31)
- **K_TEAM_GAMES**: 1 +0.023% (+1.22); 12 +0.019% (+2.99); 16 +0.000% (+0.00); 20 -0.006% (-1.21); 24 -0.001% (-0.13); 34 +0.002% (+0.23); 4 +0.021% (+1.32); 6 +0.028% (+2.02); 8 +0.020% (+1.94)
- **K_TEAM_PRIOR**: 1 -0.005% (-0.84); 16 +0.004% (+1.24); 1e+06 +0.018% (+1.20); 2 -0.004% (-0.99); 256 +0.016% (+1.23); 32 +0.008% (+1.26); 4 -0.003% (-1.15); 64 +0.012% (+1.26); 8 +0.000% (+0.00)

### Per season (nested pick against today's; 2026 is one season among them)

| Constant | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K_BUCKET_D value | shift+0 | pit | pit | pit | pit | shift-3 | shift-3 | pit | pit | pit | pit | pit | pit | pit |
| K_BUCKET_D z | +0.00 | -1.23 | -0.70 | +0.44 | -1.33 | -0.35 | -1.33 | -0.41 | +1.77 | -0.65 | -1.45 | -0.09 | -0.33 | +0.24 |
| K_DECAY value | 0.7 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 | 0.3 |
| K_DECAY z | +0.00 | -0.33 | -0.39 | +0.47 | -0.50 | +0.27 | +0.90 | -0.54 | +1.61 | -1.65 | -0.97 | +0.82 | -0.24 | -0.64 |
| K_LONG_PRIOR value | 2@0.15 | 0.5@0.15 | 32@lg | 0.5@lg | 0.5@lg | 32@lg | 32@lg | 0.5@lg | 32@lg | 32@lg | 32@lg | 32@lg | 16@lg | 11.31@0.15 |
| K_LONG_PRIOR z | +0.00 | -0.06 | -0.20 | +1.15 | -1.56 | -1.42 | -0.70 | -0.43 | +0.98 | -0.95 | +1.03 | -0.72 | -0.90 | -0.82 |
| K_SEASONS value | 3 | 3 | 3 | 3 | 2 | 1 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| K_SEASONS z | +0.00 | +0.00 | +0.00 | +0.00 | +0.55 | -0.48 | -1.78 | -1.13 | +0.00 | +0.00 | -0.17 | +0.51 | -0.05 | +0.13 |
| K_SKILL_K value | 20 | 2.5 | 2.5 | 2.5 | 3.536 | 5 | 5 | 5 | 5 | 2.5 | 5 | 5 | 7.071 | 7.071 |
| K_SKILL_K z | +0.00 | -0.39 | -1.11 | -0.92 | -0.26 | -1.22 | +1.28 | +0.93 | +0.03 | -1.20 | +0.38 | -0.04 | -1.02 | +1.11 |
| K_TEAM_GAMES value | 16 | 6 | 16 | 16 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 4 | 4 | 4 |
| K_TEAM_GAMES z | +0.00 | -1.13 | +0.00 | +0.00 | +1.85 | +1.08 | +0.84 | +0.08 | +1.10 | +1.66 | +1.38 | -0.36 | +0.93 | +0.49 |
| K_TEAM_PRIOR value | 8 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1e+06 | 1 |
| K_TEAM_PRIOR z | +0.00 | -0.74 | -0.28 | -0.82 | -0.41 | -0.05 | -0.20 | -0.46 | -0.21 | +0.06 | +0.40 | -1.06 | -0.57 | -2.64 |

2013-2020 are pooled only (they add precision, never block). No season is below z -2 on either wired constant. `K_TEAM_PRIOR`'s nested walk has 2026 at z -2.64, one reason it stands.

### Wide and six-season figures, and the diagnostics

| Constant | Wide 2013-26 (z) | 2021-26 of the same walk (z) | Six-season-only walk: pick, change (z) | Targeted rows: n, z | Pick-right within 1.0 (z) | Predict-only: pick, change (z) |
|---|---|---|---|---|---|---|
| K_BUCKET_D | -0.008% (-1.02) | +0.003% (+0.22) | pit, -0.023% (-1.36) | 285, -1.04 | -0.073 pts (-1.64) | shift+3, +0.190% (+1.79) |
| K_DECAY | -0.018% (-0.44) | -0.036% (-0.45) | 0.6, -0.072% (-1.47) | 3090, -0.33 | +0.052 pts (+0.41) | 0.4, +0.002% (+0.05) |
| K_LONG_PRIOR | -0.003% (-0.93) | -0.002% (-0.34) | 8@0.15, -0.007% (-1.27) | 22, +0.13 | -0.024 pts (-0.75) | 16@0.15, +0.000% (+0.01) |
| K_SEASONS | -0.006% (-0.32) | +0.008% (+0.24) | 2, +0.003% (+0.10) | 1030, -0.36 | -0.039 pts (-0.62) | 2, +0.008% (+0.47) |
| K_SKILL_K | -0.036% (-1.15) | -0.026% (-0.47) | 20, -0.102% (-1.89) | 2275, -1.14 | +0.008 pts (+0.08) | 20, -0.076% (-1.67) |
| K_TEAM_GAMES | +0.016% (+1.34) | +0.033% (+1.20) | 1, +0.029% (+0.98) | 486, +0.79 | -0.076 pts (-1.41) | 1, +0.009% (+0.68) |
| K_TEAM_PRIOR | -0.012% (-1.79) | -0.024% (-1.56) | 1e+06, +0.040% (+1.49) | 214, -0.45 | -0.013 pts (-0.27) | 1e+06, +0.003% (+0.43) |

The `def_ridge_100` diagnostic is a DEF diagnostic; it does not apply to kickers.

### Cells

Rows: weeks 1-6 1976, weeks 7-12 2211, weeks 13+ 2063, kickers under 20 career tries 673, 20+ 5577. No cell is under 300 rows. Each cell's optimum:

| Constant | Weeks 1-6 | Weeks 7-12 | Weeks 13+ | Under 20 tries | 20+ tries | Own value anywhere? |
|---|---|---|---|---|---|---|
| K_BUCKET_D | pit | shift-3 | shift-3 | shift-3 | pit | no |
| K_DECAY | 0.3 | 0.55 | 0.3 | 1.0 | 0.45 | no |
| K_LONG_PRIOR | 32@0.15 | 0.5@lg | 0.5@0.15 | 2@0.15 | 0.5@lg | no |
| K_SEASONS | 5 | 2 | 1 | 8 | 2 | no |
| K_SKILL_K | 2.5 | 80.0 | 10.0 | 20.0 | 7.071 | no |
| K_TEAM_GAMES | 6 | 1 | 4 | 4 | 6 | no |
| K_TEAM_PRIOR | 1000000.0 | 1000000.0 | 1000000.0 | 1.0 | 1000000.0 | yes: under 20 career tries |

One cell clears the interaction test: `K_TEAM_PRIOR` for kickers under 20 career tries (optimum 1.0 against the pooled 1e+06, 8 grid steps apart, SE 4.0 steps). `K_TEAM_PRIOR`'s primary fails, so the cell is recorded and nothing is wired. Every other cell borrows the pooled value.

### kdef.RECENT_WEEKS

It decides who a team's kicker is on the live Sleeper roster. Past Sleeper rosters are not stored, so the decision was replayed on facts (`scripts/dev/kdefpriors/recent_weeks.py`): candidates are the kickers ACT on the team's nflverse weekly roster; the rule is `kdef.team_kickers` without the depth-chart flag; the truth is the one kicker with a stat line for the team that week. 7193 team-weeks, 2013-26. Objective, named before scoring: the miss rate of the call.

| Window (weeks) | Miss rate | Named with another | Man who kicked not named | Against 3 (z) |
|---|---|---|---|---|
| 0 | 7.24% | 0.00% | 7.08% | +2.66 |
| 1 | 7.27% | 0.03% | 7.08% | +2.47 |
| 2 | 7.35% | 0.13% | 7.06% | +1.91 |
| 3 (today) | 7.42% | 0.19% | 7.06% | +0.00 |
| 4 | 7.48% | 0.25% | 7.06% | -1.64 |
| 5 | 7.51% | 0.31% | 7.03% | -1.75 |
| 6 | 7.52% | 0.32% | 7.03% | -1.62 |
| 7 | 7.55% | 0.35% | 7.03% | -1.68 |
| 8 | 7.55% | 0.35% | 7.03% | -1.68 |
| 17 | 7.55% | 0.35% | 7.03% | -1.68 |

- Nested pick for 2027: 0 (nobody counts as recent; the rule falls to the only candidate, else the latest to kick for the team). Pooled optimum 0, 95% interval 0 to 1, plateau 0 and 1. 0 is the lower bound, added when the first read landed on the edge (1).
- Primary: miss rate 7.42% to 7.30% (z +2.26); `protocol.verdict` adopts.
- **Why it is thin.** Only 0.8% of team-weeks have two candidates. The arms differ on 10 team-weeks, all in 2017 and 2018; every 2021-26 season is exactly 0, and the six-season-only walk picks today's 3. Weekly rosters before 2016 are poor (the man who kicked is not on the ACT roster in about a quarter of 2013-15 team-weeks; those rows are identical across windows).
- **What the replay cannot see:** Sleeper's Active flag and depth chart at build time, and injury status. Live, a returning starter and his fill-in both Active is the case the window exists for. At 0, `waivers.py` would also stop listing a recent kicker who is ruled out.
- **Logging that would settle it:** store Sleeper's kicker rows (team, status, injury status, depth-chart order) per build in the ledger; one season gives every decisive case.
- Outcome by the registered rule: DERIVED-OFF, wired off. Recommendation: leave this entry off (drop it from `DERIVED`) when the kicker values are put to the owner, until that logging exists.

### The switch

`scripts/derived_kdef.py`: `ON = False`, `DERIVED = {own_model.K_DECAY: 0.45, own_model.K_TEAM_GAMES: 6, kdef.RECENT_WEEKS: 0}`, `get(name, today)` returns the very object while off. Readers: `own_model.KickIndex.team_mix` and `.skill`, `kdef.team_kickers` and `recent_for`, `waivers.py`'s kicker pool. `tests/test_derived_kdef.py` (13 tests, in `OFFLINE_TESTS`) passes with numpy hidden; 8 of 8 mutations caught (each reader removed, switch left on, off not returning today's, cache key dropped). Offline row caches key on `derived_kdef.state()` (empty while off, so today's cache keys are unchanged).

Switching on would need: the owner's word; an `own_model.FIELDS_VERSION` bump and a `data/training` repack (`om_k_ppa` on K rows moves). No `blend-train` rebuild: no Blend store reads `om_k_ppa`. Neither was done.

### Reproduce

```
export OPENBLAS_NUM_THREADS=1
python scripts/dev/kdefpriors/kd_walk.py K DEF            # control, acceptance
python scripts/dev/kdefpriors/k_priors.py register   # then: run, refine, score, joint
python scripts/dev/kdefpriors/recent_weeks.py score
python scripts/dev/gate.py --no-numpy
```

## DEF priors and absences

Task 2: the defense priors. One constant reaches a served number (`own_model.NQ_VET_STARTS`, through `def_nq_late`, a served DEF input); it is scored as the job's primary on the served DEF number (14 seasons 2013-26, 6,495 graded DEF rows, average miss 5.159 points; 2021-26 in the season check, 2013-20 pooled only). Every other constant here feeds no served K or DEF number, so by the registered rule it is scored on its own module's outcome, named in its registry spec before scoring: a plus sign means the module's own prediction misses by less. Pick-right on close pairs applies only to the served number. Nothing is switched on: `scripts/derived_kdef.py` is `ON = False`.

| Constant | Today | Derived (2027 pick) | Miss size change | Pick-right change | Verdict |
|---|---|---|---|---|---|
| `own_model.NQ_VET_STARTS` | 16 | 1 | +0.039% (z +0.91) on the served DEF number | +0.036 pp (z +1.02) | DERIVED-OFF: the nested walk passes and picks a value other than today's |
| `def_absences.CLIP` | 0.25 | (0.925, 1.075), half-width 0.075 | +0.050% (z +0.91) on its own outcome | does not apply (no ranked number) | DERIVED-OFF: the nested walk passes and picks a value other than today's |
| `def_absences.DEF_GAMES` | 8 | 8 stands (walk picked 11) | -0.030% (z -0.31) on its own outcome | does not apply (no ranked number) | MEASURED-STANDS: the primary fails: worse on the rows it targets (z -2.177914662927654, n 1562) |
| `def_absences.K_SHRINK.att` | 340.0 | 680 | +0.037% (z +0.61) on its own outcome | does not apply (no ranked number) | DERIVED-OFF: the nested walk passes and picks a value other than today's |
| `def_absences.K_SHRINK.db` | 400.0 | 400.0 stands | -0.007% (z -0.35) on its own outcome | does not apply (no ranked number) | MEASURED-STANDS: the nested pick for 2027 is today's value |
| `def_absences.P_OFF_DEFAULT` | 0.85 | 0.85 stands for now (walk picked 0.4, the lowest value tried) | -0.000% (z -0.65) on its own outcome | does not apply (no ranked number) | NOT-DONE (edge): the walk picks the grid's lower edge twice running (0.5, then the extension 0.4), and an edge is never the answer (derivation protocol 3); the whole curve from 0.4 to 1.0 spans 0.002% of the miss, so the prior barely matters. Not wired; extend the grid to 0 to finish |
| `def_components.K` | 1.0 | today's table x 5.657 | +0.051% (z +0.80) on its own outcome | does not apply (no ranked number) | DERIVED-OFF: the nested walk passes and picks a value other than today's |
| `def_components.OL_MIN_GAMES` | 2 | 2 stands | -0.001% (z -0.13) on its own outcome | does not apply (no ranked number) | MEASURED-STANDS: the nested pick for 2027 is today's value |
| `def_components.OL_MIN_PCT` | 0.5 | 0.9 | +0.006% (z +0.95) on its own outcome | does not apply (no ranked number) | DERIVED-OFF: the nested walk passes and picks a value other than today's |
| `def_components.OL_WINDOW` | 4 | 10 | +0.014% (z +0.77) on its own outcome | does not apply (no ranked number) | DERIVED-OFF: the nested walk passes and picks a value other than today's |
| `def_components.PA_BANDWIDTH` | 2.5 | 2.5 stands (walk picked 2.092) | -0.035% (z -2.60) on its own outcome | does not apply (no ranked number) | MEASURED-STANDS: the primary fails: pooled worse beyond noise (z -2.6); worse on the rows it targets (z -2.699616259621411, n 1388); 2023 clearly worse (z -2.1139997157731454, below -2); 2025 clearly worse (z -2.333890545589243, below -2) |
| `def_components.P_OFF_DEFAULT` | 0.8 | 0.8 stands (walk picked 1) | +0.001% (z +0.80) on its own outcome | does not apply (no ranked number) | MEASURED-STANDS: the primary fails: worse on the rows it targets (z None, n 4) |
| `def_components.QB_SEASON_W` | 0.5 | 0.5 stands (walk picked 0.1875) | -0.083% (z -1.67) on its own outcome | does not apply (no ranked number) | MEASURED-STANDS: the primary fails: pooled worse beyond noise (z -1.67); worse on the rows it targets (z -1.7249840607149778, n 1877) |
| `def_components.RIDGE` | 2.0 | 22.63 | +0.028% (z +0.42) on its own outcome | does not apply (no ranked number) | DERIVED-OFF: the nested walk passes and picks a value other than today's |
| `def_components.TEAM_GAMES` | 8 | 20 | -0.010% (z -0.30) on its own outcome | does not apply (no ranked number) | DERIVED-OFF: the nested walk passes and picks a value other than today's |
| `def_components.TEAM_SEASON_W` | 0.5 | 0.5 stands (walk picked 0.4375) | -0.043% (z -1.49) on its own outcome | does not apply (no ranked number) | MEASURED-STANDS: the primary fails: pooled worse beyond noise (z -1.49); worse on the rows it targets (z -1.1392909717621205, n 853) |
| `def_rates.SEASON_WEIGHT` | 0.5 | 0.5 stands (walk picked 0.4375) | -0.002% (z -0.36) on its own outcome | does not apply (no ranked number) | MEASURED-STANDS: flat round today's value (-0.002%), and protocol.verdict refuses without 2026 rows; the module constant `SEASON_WEIGHT` itself is read by no code (the weight in use is `DefRates.window`'s default `prev_w`) |
| `def_rates.SHRINK_K` | 3.0 | 3.0 stands (data reads 32) | +1.237% (z +12.13) on its own outcome | does not apply (no ranked number) | MEASURED-STANDS (no 2026 rows): protocol.verdict refuses without 2026 rows (the 2026 def_rates aggregate is not cached); the curve itself is clear: 32 games of league evidence miss 1.2% less than 3 in the nested walk (z +12.1), optimum 32 with 16 and 64 either side. No build reads it, so nothing is wired |
| `def_absences.SEASON_WEIGHT` (1.0, 0.5), `MIN_BACK_GAMES` 2, `KEY_RUSH` / `KEY_COV` | as written | none | none | none | NOT-DONE: noted in the brief, not gridded in this task's budget |
| `def_components.OL_STARTERS` 5, the 16 entries of `K` one by one | as written | none | none | none | NOT-DONE: `OL_STARTERS` is the size of a line (a fact, not a prior); the table was derived as one common factor, not entry by entry |

**What this says.**

- **`NQ_VET_STARTS` 16 to 1 is the one change that touches a served number.** Today a new starter with under 16 career starts and a late or no draft pick counts as a 'career backup'; the data says the lift for the defense is there only when he has never started a game. Nested: +0.039% (z +0.91), pick-right +0.036 pp (z +1.02); with the calib PR's DEF ridge of 100 it is +0.085% (z +2.02) and the 95% interval is 1 to 2. It is small and rests on few rows (47 scored rows face a 'late' starter today, 28 change at 1), and the plateau centre is 0 (the input off is inside the noise of 1), so it passes on the sound path, not on size.
- **The rest feed display cards or nothing a build runs.** Seven pass the registered bar with a value other than today's and are wired off; none moves its module's miss by more than about 0.05%. Three of those pass only as 'not clearly worse' or on a small plus (`def_components.TEAM_GAMES` -0.010%, `RIDGE` +0.028%, `OL_MIN_PCT` +0.006%).
- **The clearest reading is in a module no build reads:** def_rates' shrink of 3 games is far too light (32 is 1.2% better, z +12). It matters only to `research_matchup.py`.
- **Correction to the brief:** a def_rates change would not move a Blend feature-store fact. `fs_facts_game.py` reads only `def_rates.GF` and `def_rates.aggregate` (raw per-game counts); no window, weight or shrink reaches the store. No `FIELDS_VERSION` bump and no blend-train rebuild would follow from def_rates.

### Reader map

| Module | Who reads it | A served number? |
|---|---|---|
| `own_model.NQ_VET_STARTS` | `own_model.qb_tier`, `def_fields`: the stored DEF row fields `def_nq_late` (in `OM.FEATURES['DEF']`) and `def_nq_r1` (stored, no input) | Yes: the served DEF number |
| `def_absences` | `model.py` (about line 2190: the QB-vs-defense card, `qb_matchup`); `def_components` (`d_rush` as a count-model input, the gone list); `qb_proj.def_adjust` exists but `qb_proj.ABS_EXP = 0.0` (off); `FACTORS` `opp_rush_out` / `opp_cov_out` are read only by `qb_defense_eval.py` and `research_matchup.py` (research), by no `OM.FEATURES` position and no matrix design | No |
| `def_absences.K_SHRINK` | only `_window_rate`, which only `fit_effects` calls (the windowed estimate; the estimate in use is `fit_effects_fe`, which reads none of the five constants) | No, and no build |
| `def_components` | `model.py` (about 2207) and `waivers.py` (about 4083): `board_cards`, the DEF cards; `kdef.py` names it as a hook that was not adopted (`reports/def_components.md`) | No: display only |
| `def_rates` | `fs_facts_game.py` reads `GF` and `aggregate` only (raw counts for the Blend store's `def_game` fact); `research_matchup.py` reads the windowed, shrunk rates | No; the constants reach no build |

### Provenance

`git log -S` cannot date any of these: this clone's history starts at one squashed commit (887e2c65, 8 Dec 2026) that already holds every constant at today's value. From the reports: `NQ_VET_STARTS` 16 came with the new-starter tiers (28 Nov 2026, `reports/def_newqb.json`, `reports/research_2026_11_28.md`), where 'veteran = 16+ starts' was stated, not gridded. `def_absences`' window, shrink, clip and prior came with the QB-vs-defense job (`reports/qb_defense.json`): `DEF_GAMES` and `SEASON_WEIGHT` were copied from `qb_proj`'s opponent window; no grid is recorded for any. `def_components` (`reports/def_components.md`, `def_components.json`): its only recorded trial is 'a stronger ridge (-0.21%)' on the DEF total against the board, tried after the main run; windows, weights, the pseudo-count table and the bandwidth were chosen at the start. `def_rates`: `research_matchup.py` passes its own `n` and `k` in places; the defaults (8 games, 0.5, 3.0) have no recorded derivation. `reports/kdef_qb.md` and `reports/research_def_gone.md` test the inputs, not these values. So every constant in this task was 'chosen at the start and continued with'.

### The served DEF number: own_model.NQ_VET_STARTS

`def_nq_late` is re-made for every DEF row under each value (`def_priors.py`: the rows keep `def_nq`, `def_nq_r1` and the starter's career starts; the pick is read from the same draft table for the opponent's expected starter). At today's 16 the re-made column equals the stored one on all 7,686 DEF rows (asserted). 117 rows have a new starter; for 9 the starter's QB row is not in the pack, none of them with 16+ starts, so no value is guessed. Only the starts cut is in scope: the 'pick 101+ or undrafted' part of 'late' and the 'first start in the opponent's last 6 games' part were not gridded. The grid runs from 0 (everyone a veteran: the input off, the lower bound) to 'none-vet' (nobody a veteran, the upper bound); round 2 added nothing because the optimum, 1, already has 0 and 2 either side (integers). A ridge refit has no seed: one run, not three. Disclosed in the registry: one harness timing probe walked the field zeroed and printed its pooled score before the registration; the grid and rule were fixed without reading any other value.

| Value | Miss size change, 2013-26 | 2021-26 alone | Pick-right change | Rows whose def_nq_late flips (z on them) | With DEF ridge 100 |
|---|---|---|---|---|---|
| 0 | +0.043% (z +1.03) | +0.043% (z +0.63) | +0.015 pp (z +0.35) | 50 (+1.13) | +0.023% |
| 1 | +0.073% (z +1.54) | +0.065% (z +0.76) | +0.060 pp (z +1.33) | 28 (+1.77) | +0.101% |
| 2 | +0.036% (z +0.97) | +0.046% (z +0.63) | -0.035 pp (z -0.93) | 21 (+1.09) | +0.089% |
| 4 | -0.021% (z -0.70) | -0.019% (z -0.38) | +0.012 pp (z +0.46) | 14 (+0.48) | +0.038% |
| 8 | -0.019% (z -0.81) | -0.027% (z -0.92) | +0.008 pp (z +0.38) | 8 (-0.10) | -0.003% |
| 12 | -0.010% (z -0.95) | -0.025% (z -0.95) | +0.020 pp (z +1.47) | 3 (none) | +0.003% |
| 16 (today) | +0.000% (z +0.00) | +0.000% (z +0.00) | +0.000 pp (z +0.00) | 0 (none) | +0.000% |
| 20 | +0.002% (z +0.12) | +0.004% (z +0.65) | -0.025 pp (z -0.94) | 2 (none) | +0.007% |
| 24 | +0.003% (z +0.13) | +0.004% (z +0.65) | -0.031 pp (z -1.17) | 3 (none) | +0.012% |
| 32 | -0.013% (z -0.47) | +0.030% (z +0.95) | -0.042 pp (z -1.25) | 5 (+0.77) | +0.013% |
| 48 | -0.017% (z -0.63) | +0.020% (z +0.85) | -0.055 pp (z -1.55) | 6 (+0.50) | +0.005% |
| none-vet | -0.022% (z -0.78) | +0.009% (z +0.36) | -0.057 pp (z -1.61) | 7 (+0.39) | +0.002% |

- **Three readings.** Nested pick for 2027: 1. Pooled optimum: 1 (95% interval 0 to 16; today's 16 is the optimum in 1.3% of the bootstrap draws). Plateau centre: 0 (the values within 1 SE of the best: [0, 1]).
- **Picks by season:** 2013: 16, 2014: 0, 2015: 0, 2016: 1, 2017: 1, 2018: 1, 2019: 1, 2020: 1, 2021: 1, 2022: 1, 2023: 1, 2024: 1, 2025: 1, 2026: 1.
- **Primary (nested against today's):** +0.039% (z +0.91) over 6495 DEF rows, 2021-26 alone +0.065% (z +0.76); targeted rows (served number moves 0.05+) 1199, z +0.92; pick-right on close pairs +0.036 pp (z +1.02); verdict adopt on the sound path, no season below z -2.
- **Per season (z):** 2013 +0.00, 2014 +0.48, 2015 +0.57, 2016 +1.43, 2017 +0.61, 2018 +0.37, 2019 +0.60, 2020 -0.98, 2021 +0.00, 2022 +0.96, 2023 +0.87, 2024 -0.73, 2025 +0.07, 2026 +0.66.
- **six_season_only:** pick 1, +0.030% (z +0.47), pick-right z +2.23, adopt.
- **predict_only:** pick 1, +0.011% (z +0.39), adopt.
- **pick_right_close1:** -0.006 pp (z -0.07).
- **def_ridge_100** (the calib PR's DEF ridge, both arms): pick 1, +0.085% (z +2.02), pick-right z -0.05, adopt; optimum 1 (95% interval 1 to 2).
- **Cells:** facing a new late starter: 47 rows, optimum 1 (0 to 1), thin; the rest: 6448 rows, optimum 32 (0 to 48); weeks 1-6: 2112 rows, optimum 16 (0 to 24); weeks 13+: 2022 rows, optimum 1 (0 to 32); weeks 7-12: 2361 rows, optimum 1 (0 to 2). No cell keeps its own value.

### def_absences: grids, readings, seasons, cells

Outcome (registered): the module's own prediction of seven outcomes per defense game (sacks, pressures, scrambles per dropback; yards, TDs, INTs per attempt; points allowed), expectation x absence multiplier, each absolute error scaled by its MAE under today's constants; 2,982 defense games 2021-26 (2020 only trains: the cached inputs start there, so there is no pooled-only season); targeted rows = the 1,562 games where today's state names a key player out or gone. `K_SHRINK.db` stands (the walk's 2027 pick is today's 400). `K_SHRINK.att` 340 to 680: +0.037% (z +0.61). `CLIP` half-width 0.25 to 0.075: +0.050% (z +0.91); the absence multipliers are worth a little (no adjustment, 0, is +0.026% against today's wide clip; a narrow clip is best). `DEF_GAMES` stands: the walk's pick is worse on the targeted rows (z -2.18). `P_OFF_DEFAULT`: see the table (edge).

| Constant | Grid, each value held for every season (change in the miss, + = better) | Nested pick 2027 | Pooled optimum (95% interval) | Plateau centre | Picks by season | Targeted rows (n, z) |
|---|---|---|---|---|---|---|
| `def_absences.CLIP` | 0: +0.026%, 0.05: +0.125%, 0.075: +0.142%, 0.1: +0.127%, 0.125: +0.098%, 0.15: +0.068%, 0.25: +0.000%, 0.35: -0.015%, 0.5: -0.015%, 1: -0.015% | 0.075 | 0.075 (0.05 to 0.1) | 0.05 | 2021: 0.25, 2022: 0, 2023: 0.075, 2024: 0.075, 2025: 0.075, 2026: 0.075 | 1562, +1.01 |
| `def_absences.DEF_GAMES` | 4: -0.556%, 6: -0.175%, 8: +0.000%, 9: +0.141%, 10: +0.162%, 11: +0.166%, 12: +0.131%, 16: +0.062%, 24: +0.024% | 11 | 11 (9 to 24) | 10 | 2021: 8, 2022: 11, 2023: 11, 2024: 11, 2025: 24, 2026: 9 | 1562, -2.18 |
| `def_absences.K_SHRINK.att` | 42.5: -2.005%, 85: -1.253%, 170: -0.491%, 340: +0.000%, 480.8: +0.096%, 680: +0.108%, 961.7: +0.071%, 1360: +0.010%, 2720: -0.134% | 680 | 680 (480.8 to 961.7) | 480.8 | 2021: 340, 2022: 961.7, 2023: 961.7, 2024: 961.7, 2025: 680, 2026: 680 | 1562, +0.93 |
| `def_absences.K_SHRINK.db` | 50: -1.448%, 100: -0.742%, 200: -0.146%, 282.8: -0.012%, 400: +0.000%, 565.7: -0.102%, 800: -0.271%, 1600: -0.675%, 3200: -1.012% | 400 | 400 (282.8 to 400) | 282.8 | 2021: 400, 2022: 282.8, 2023: 282.8, 2024: 400, 2025: 400, 2026: 400 | 1562, +1.10 |
| `def_absences.P_OFF_DEFAULT` | 0.4: +0.001%, 0.5: +0.001%, 0.55: +0.001%, 0.6: +0.001%, 0.7: +0.001%, 0.8: +0.000%, 0.85: +0.000%, 0.9: -0.000%, 0.95: -0.000%, 1: -0.000% | 0.4 | 0.4 (0.4 to 0.8) | 0.4 | 2021: 0.85, 2022: 0.4, 2023: 0.4, 2024: 0.4, 2025: 0.4, 2026: 0.4 | 1562, -0.55 |

| Constant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled |
|---|---|---|---|---|---|---|---|
| `def_absences.CLIP` | +0.000% (z +0.00) | -0.292% (z -1.14) | +0.005% (z +0.07) | +0.230% (z +1.70) | +0.298% (z +2.18) | +0.051% (z +0.91) | +0.050% (z +0.91) |
| `def_absences.DEF_GAMES` | +0.000% (z +0.00) | +0.242% (z +1.14) | +0.012% (z +0.06) | +0.048% (z +0.22) | -0.765% (z -1.86) | +0.296% (z +2.51) | -0.030% (z -0.31) |
| `def_absences.K_SHRINK.att` | +0.000% (z +0.00) | +0.302% (z +1.91) | +0.044% (z +0.26) | -0.003% (z -0.01) | -0.033% (z -0.25) | -0.083% (z -0.57) | +0.037% (z +0.61) |
| `def_absences.K_SHRINK.db` | +0.000% (z +0.00) | +0.045% (z +0.51) | -0.085% (z -1.01) | +0.000% (z +0.00) | +0.000% (z +0.00) | +0.000% (z +0.00) | -0.007% (z -0.35) |
| `def_absences.P_OFF_DEFAULT` | +0.000% (z +0.00) | -0.002% (z -1.34) | -0.001% (z -1.39) | +0.000% (z +0.50) | +0.001% (z +1.74) | +0.000% (z +0.46) | -0.000% (z -0.65) |

| Constant | Cell | Rows | Cell optimum (95% interval) | Thin | Own value |
|---|---|---|---|---|---|
| `def_absences.CLIP` | a key player out | 1562 | 0.075 (0.0 to 0.1) | no | no: borrows the pooled value |
| `def_absences.CLIP` | no key player out | 1420 | 0.075 (0.0 to 0.15) | no | no: borrows the pooled value |
| `def_absences.CLIP` | weeks 1-6 | 926 | 0.075 (0.0 to 0.1) | no | no: borrows the pooled value |
| `def_absences.CLIP` | weeks 13+ | 1022 | 0.1 (0.05 to 0.5) | no | no: borrows the pooled value |
| `def_absences.CLIP` | weeks 7-12 | 1034 | 0.0 (0.0 to 0.25) | no | no: borrows the pooled value |
| `def_absences.DEF_GAMES` | a key player out | 1562 | 9 (8 to 24) | no | no: borrows the pooled value |
| `def_absences.DEF_GAMES` | no key player out | 1420 | 11 (10 to 24) | no | no: borrows the pooled value |
| `def_absences.DEF_GAMES` | weeks 1-6 | 926 | 11 (6 to 24) | no | no: borrows the pooled value |
| `def_absences.DEF_GAMES` | weeks 13+ | 1022 | 24 (10 to 24) | no | no: borrows the pooled value |
| `def_absences.DEF_GAMES` | weeks 7-12 | 1034 | 9 (6 to 11) | no | no: borrows the pooled value |
| `def_absences.K_SHRINK.att` | a key player out | 1562 | 680.0 (480.8 to 961.7) | no | no: borrows the pooled value |
| `def_absences.K_SHRINK.att` | no key player out | 1420 | 680.0 (480.8 to 1360.0) | no | no: borrows the pooled value |
| `def_absences.K_SHRINK.att` | weeks 1-6 | 926 | 680.0 (480.8 to 961.7) | no | no: borrows the pooled value |
| `def_absences.K_SHRINK.att` | weeks 13+ | 1022 | 680.0 (480.8 to 1360.0) | no | no: borrows the pooled value |
| `def_absences.K_SHRINK.att` | weeks 7-12 | 1034 | 680.0 (340.0 to 1360.0) | no | no: borrows the pooled value |
| `def_absences.K_SHRINK.db` | a key player out | 1562 | 282.8 (200.0 to 400.0) | no | no: borrows the pooled value |
| `def_absences.K_SHRINK.db` | no key player out | 1420 | 400.0 (282.8 to 565.7) | no | no: borrows the pooled value |
| `def_absences.K_SHRINK.db` | weeks 1-6 | 926 | 282.8 (200.0 to 400.0) | no | no: borrows the pooled value |
| `def_absences.K_SHRINK.db` | weeks 13+ | 1022 | 400.0 (282.8 to 565.7) | no | no: borrows the pooled value |
| `def_absences.K_SHRINK.db` | weeks 7-12 | 1034 | 400.0 (282.8 to 565.7) | no | no: borrows the pooled value |
| `def_absences.P_OFF_DEFAULT` | a key player out | 1562 | 0.4 (0.4 to 1.0) | no | no: borrows the pooled value |
| `def_absences.P_OFF_DEFAULT` | no key player out | 1420 | 0.4 (0.4 to 0.95) | no | no: borrows the pooled value |
| `def_absences.P_OFF_DEFAULT` | weeks 1-6 | 926 | 0.4 (0.4 to 0.95) | no | no: borrows the pooled value |
| `def_absences.P_OFF_DEFAULT` | weeks 13+ | 1022 | 0.4 (0.4 to 1.0) | no | no: borrows the pooled value |
| `def_absences.P_OFF_DEFAULT` | weeks 7-12 | 1034 | 0.4 (0.4 to 1.0) | no | no: borrows the pooled value |

### def_components: grids, readings, seasons, cells

Outcome (registered): def_components' own walk-forward (`def_components_eval.walk_forward`'s loop, weekly refit on all earlier team-games), the mean of four scaled absolute errors: its DEF points, sacks, interceptions, fumble recoveries; 2,982 team-games 2021-26; targeted rows = its DEF number moves 0.05+ points. Feature-time constants re-make every feature; `RIDGE` and `PA_BANDWIDTH` re-fit on today's features. Both arms use the evaluation's numpy Poisson fit; after the wiring the control and one arm were re-walked and equal the saved ones to the bit. Wired off: `TEAM_GAMES` 20 (-0.010% (z -0.30)), `OL_WINDOW` 10 (+0.014% (z +0.77)), `OL_MIN_PCT` 0.9 (+0.006% (z +0.95)), the pseudo-count table x 5.657 (+0.051% (z +0.80)), `RIDGE` 22.63 (+0.028% (z +0.42)). Stand: `TEAM_SEASON_W` (z -1.49, 2024 z -2.29), `QB_SEASON_W` (z -1.67, 2025 z -3.09), `OL_MIN_GAMES` (pick is today's), `P_OFF_DEFAULT` (only 4 rows move 0.05 points: no targeted test; flat), `PA_BANDWIDTH` (z -2.60). `OL_MIN_GAMES` has four grid points, the whole range of an integer from 1 to the window of 4.

| Constant | Grid, each value held for every season (change in the miss, + = better) | Nested pick 2027 | Pooled optimum (95% interval) | Plateau centre | Picks by season | Targeted rows (n, z) |
|---|---|---|---|---|---|---|
| `def_components.K` | 0.125: -0.045%, 0.25: -0.037%, 0.5: -0.025%, 1: +0.000%, 2: +0.042%, 4: +0.092%, 5.657: +0.103%, 8: +0.095%, 16: +0.018% | 5.657 | 5.657 (0.25 to 16) | 5.657 | 2021: 1, 2022: 16, 2023: 8, 2024: 8, 2025: 5.657, 2026: 5.657 | 1985, +0.95 |
| `def_components.OL_MIN_GAMES` | 1: -0.005%, 2: +0.000%, 3: -0.032%, 4: -0.060% | 2 | 2 (1 to 4) | 1 | 2021: 2, 2022: 1, 2023: 1, 2024: 1, 2025: 1, 2026: 2 | 78, -0.37 |
| `def_components.OL_MIN_PCT` | 0.2: +0.004%, 0.3: +0.005%, 0.4: +0.004%, 0.5: +0.000%, 0.6: -0.001%, 0.7: -0.002%, 0.8: +0.005%, 0.85: +0.006%, 0.9: +0.011%, 1: -0.010% | 0.9 | 0.9 (0.2 to 0.9) | 0.5 | 2021: 0.5, 2022: 0.2, 2023: 0.4, 2024: 0.2, 2025: 0.2, 2026: 0.9 | 36, +1.25 |
| `def_components.OL_WINDOW` | 1: -0.043%, 2: -0.047%, 3: -0.018%, 4: +0.000%, 5: +0.006%, 6: +0.006%, 8: +0.020%, 9: +0.018%, 10: +0.021%, 12: +0.018% | 10 | 10 (4 to 12) | 9 | 2021: 4, 2022: 10, 2023: 10, 2024: 10, 2025: 10, 2026: 10 | 562, +0.32 |
| `def_components.PA_BANDWIDTH` | 0.75: -0.066%, 1.25: -0.021%, 1.479: -0.009%, 1.75: +0.000%, 2.092: +0.001%, 2.5: +0.000%, 3.5: -0.015%, 5: -0.065%, 7: -0.139%, 10: -0.224% | 2.092 | 2.092 (1.479 to 3.5) | 2.092 | 2021: 2.5, 2022: 1.25, 2023: 1.479, 2024: 3.5, 2025: 3.5, 2026: 2.5 | 1388, -2.70 |
| `def_components.P_OFF_DEFAULT` | 0.4: -0.006%, 0.5: -0.005%, 0.6: -0.003%, 0.7: -0.002%, 0.8: +0.000%, 0.9: +0.001%, 0.95: +0.002%, 0.975: +0.003%, 1: +0.003% | 1 | 1 (0.4 to 1) | 1 | 2021: 0.8, 2022: 1, 2023: 1, 2024: 1, 2025: 1, 2026: 1 | 4, none |
| `def_components.QB_SEASON_W` | 0: +0.023%, 0.0625: +0.044%, 0.125: +0.054%, 0.1875: +0.054%, 0.25: +0.046%, 0.375: +0.022%, 0.5: +0.000%, 0.625: -0.020%, 0.75: -0.037%, 1: -0.063% | 0.1875 | 0.1875 (0 to 0.625) | 0.125 | 2021: 0.5, 2022: 0, 2023: 0, 2024: 1, 2025: 1, 2026: 0.125 | 1877, -1.72 |
| `def_components.RIDGE` | 0.25: -0.063%, 0.5: -0.050%, 1: -0.030%, 2: +0.000%, 4: +0.040%, 8: +0.083%, 16: +0.115%, 22.63: +0.120%, 32: +0.117%, 64: +0.089% | 22.63 | 22.63 (8 to 64) | 22.63 | 2021: 2, 2022: 64, 2023: 64, 2024: 64, 2025: 22.63, 2026: 22.63 | 1966, +0.25 |
| `def_components.TEAM_GAMES` | 4: -0.109%, 6: -0.082%, 8: +0.000%, 10: +0.039%, 12: +0.044%, 16: +0.020%, 20: +0.067%, 24: +0.046%, 32: +0.046% | 20 | 20 (8 to 32) | 12 | 2021: 8, 2022: 32, 2023: 8, 2024: 8, 2025: 8, 2026: 10 | 734, -0.37 |
| `def_components.TEAM_SEASON_W` | 0: -0.007%, 0.125: -0.010%, 0.25: -0.005%, 0.3125: -0.001%, 0.375: +0.000%, 0.4375: +0.000%, 0.5: +0.000%, 0.625: -0.003%, 0.75: -0.010%, 1: -0.027% | 0.4375 | 0.4375 (0 to 1) | 0.375 | 2021: 0.5, 2022: 0.5, 2023: 0.625, 2024: 1, 2025: 0.3125, 2026: 0 | 853, -1.14 |

| Constant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled |
|---|---|---|---|---|---|---|---|
| `def_components.K` | +0.000% (z +0.00) | +0.251% (z +1.08) | +0.127% (z +0.85) | -0.129% (z -0.73) | -0.025% (z -0.15) | +0.081% (z +0.70) | +0.051% (z +0.80) |
| `def_components.OL_MIN_GAMES` | +0.000% (z +0.00) | +0.018% (z +0.95) | -0.017% (z -0.48) | +0.004% (z +0.65) | -0.010% (z -0.51) | +0.000% (z +0.00) | -0.001% (z -0.13) |
| `def_components.OL_MIN_PCT` | +0.000% (z +0.00) | +0.010% (z +1.31) | +0.024% (z +1.13) | -0.001% (z -0.22) | -0.004% (z -0.53) | +0.003% (z +0.13) | +0.006% (z +0.95) |
| `def_components.OL_WINDOW` | +0.000% (z +0.00) | +0.001% (z +0.03) | -0.028% (z -0.64) | +0.038% (z +1.19) | +0.029% (z +1.02) | +0.045% (z +0.60) | +0.014% (z +0.77) |
| `def_components.PA_BANDWIDTH` | +0.000% (z +0.00) | -0.022% (z -0.56) | -0.117% (z -2.11) | +0.001% (z +0.02) | -0.067% (z -2.33) | +0.000% (z +0.00) | -0.035% (z -2.60) |
| `def_components.P_OFF_DEFAULT` | +0.000% (z +0.00) | +0.001% (z +0.18) | -0.000% (z -0.15) | +0.003% (z +0.74) | +0.002% (z +2.21) | +0.001% (z +0.95) | +0.001% (z +0.80) |
| `def_components.QB_SEASON_W` | +0.000% (z +0.00) | -0.011% (z -0.06) | -0.086% (z -0.58) | -0.050% (z -0.58) | -0.323% (z -3.09) | -0.032% (z -0.25) | -0.083% (z -1.67) |
| `def_components.RIDGE` | +0.000% (z +0.00) | +0.198% (z +0.90) | +0.170% (z +0.91) | -0.334% (z -1.51) | +0.003% (z +0.02) | +0.126% (z +1.54) | +0.028% (z +0.42) |
| `def_components.TEAM_GAMES` | +0.000% (z +0.00) | -0.227% (z -1.29) | +0.000% (z +0.00) | +0.000% (z +0.00) | +0.000% (z +0.00) | +0.169% (z +1.51) | -0.010% (z -0.30) |
| `def_components.TEAM_SEASON_W` | +0.000% (z +0.00) | +0.000% (z +0.00) | +0.021% (z +0.81) | -0.176% (z -2.29) | +0.022% (z +0.41) | -0.133% (z -0.89) | -0.043% (z -1.49) |

| Constant | Cell | Rows | Cell optimum (95% interval) | Thin | Own value |
|---|---|---|---|---|---|
| `def_components.K` | weeks 1-6 | 926 | 8.0 (0.125 to 16.0) | no | no: borrows the pooled value |
| `def_components.K` | weeks 13+ | 1022 | 5.657 (0.125 to 16.0) | no | no: borrows the pooled value |
| `def_components.K` | weeks 7-12 | 1034 | 1.0 (0.25 to 8.0) | no | no: borrows the pooled value |
| `def_components.OL_MIN_GAMES` | weeks 1-6 | 926 | 2 (1 to 2) | no | no: borrows the pooled value |
| `def_components.OL_MIN_GAMES` | weeks 13+ | 1022 | 4 (1 to 4) | no | yes |
| `def_components.OL_MIN_GAMES` | weeks 7-12 | 1034 | 2 (1 to 4) | no | no: borrows the pooled value |
| `def_components.OL_MIN_PCT` | weeks 1-6 | 926 | 0.3 (0.2 to 0.9) | no | no: borrows the pooled value |
| `def_components.OL_MIN_PCT` | weeks 13+ | 1022 | 0.9 (0.2 to 1.0) | no | no: borrows the pooled value |
| `def_components.OL_MIN_PCT` | weeks 7-12 | 1034 | 0.9 (0.4 to 1.0) | no | no: borrows the pooled value |
| `def_components.OL_WINDOW` | weeks 1-6 | 926 | 12 (4 to 12) | no | no: borrows the pooled value |
| `def_components.OL_WINDOW` | weeks 13+ | 1022 | 1 (1 to 9) | no | yes |
| `def_components.OL_WINDOW` | weeks 7-12 | 1034 | 8 (1 to 12) | no | no: borrows the pooled value |
| `def_components.PA_BANDWIDTH` | weeks 1-6 | 926 | 1.75 (0.75 to 3.5) | no | no: borrows the pooled value |
| `def_components.PA_BANDWIDTH` | weeks 13+ | 1022 | 2.092 (0.75 to 5.0) | no | no: borrows the pooled value |
| `def_components.PA_BANDWIDTH` | weeks 7-12 | 1034 | 3.5 (2.092 to 7.0) | no | no: borrows the pooled value |
| `def_components.P_OFF_DEFAULT` | weeks 1-6 | 926 | 1.0 (0.4 to 1.0) | no | no: borrows the pooled value |
| `def_components.P_OFF_DEFAULT` | weeks 13+ | 1022 | 1.0 (0.4 to 1.0) | no | no: borrows the pooled value |
| `def_components.P_OFF_DEFAULT` | weeks 7-12 | 1034 | 1.0 (0.4 to 1.0) | no | no: borrows the pooled value |
| `def_components.QB_SEASON_W` | weeks 1-6 | 926 | 0.125 (0.0 to 0.375) | no | no: borrows the pooled value |
| `def_components.QB_SEASON_W` | weeks 13+ | 1022 | 1.0 (0.0 to 1.0) | no | no: borrows the pooled value |
| `def_components.QB_SEASON_W` | weeks 7-12 | 1034 | 0.1875 (0.0 to 1.0) | no | no: borrows the pooled value |
| `def_components.RIDGE` | weeks 1-6 | 926 | 64.0 (16.0 to 64.0) | no | no: borrows the pooled value |
| `def_components.RIDGE` | weeks 13+ | 1022 | 22.63 (0.25 to 64.0) | no | no: borrows the pooled value |
| `def_components.RIDGE` | weeks 7-12 | 1034 | 4.0 (0.25 to 22.63) | no | no: borrows the pooled value |
| `def_components.TEAM_GAMES` | weeks 1-6 | 926 | 12 (4 to 24) | no | no: borrows the pooled value |
| `def_components.TEAM_GAMES` | weeks 13+ | 1022 | 32 (4 to 32) | no | no: borrows the pooled value |
| `def_components.TEAM_GAMES` | weeks 7-12 | 1034 | 20 (6 to 20) | no | no: borrows the pooled value |
| `def_components.TEAM_SEASON_W` | weeks 1-6 | 926 | 0.5 (0.0 to 1.0) | no | no: borrows the pooled value |
| `def_components.TEAM_SEASON_W` | weeks 13+ | 1022 | 1.0 (0.0 to 1.0) | no | no: borrows the pooled value |
| `def_components.TEAM_SEASON_W` | weeks 7-12 | 1034 | 0.0 (0.0 to 1.0) | no | no: borrows the pooled value |

### def_rates: grids, readings, seasons, cells

Outcome (registered): the MAE of next-game allowed rates, each of the 37 `def_rates.RATES` predicted by the shrunk window rate before the game, scaled by its MAE under today's values; 2,558 defense games 2021-25 (aggregates are cached for 2020-25; 2026 is missing, which is why protocol.verdict answers 'no 2026 rows'). `SHRINK_K` needed a third grid round (the optimum sat on the extended edge, 32; 64, 128, 256 and the bound 1000 were registered and scored, and the curve turns: 16 +1.46%, 32 +1.53%, 64 +1.48%).

| Constant | Grid, each value held for every season (change in the miss, + = better) | Nested pick 2027 | Pooled optimum (95% interval) | Plateau centre | Picks by season | Targeted rows (n, z) |
|---|---|---|---|---|---|---|
| `def_rates.SEASON_WEIGHT` | 0: -0.293%, 0.125: -0.115%, 0.25: -0.029%, 0.3125: -0.008%, 0.375: +0.002%, 0.4375: +0.004%, 0.5: +0.000%, 0.625: -0.019%, 0.75: -0.050%, 1: -0.133% | 0.4375 | 0.4375 (0.3125 to 0.5) | 0.4375 | 2021: 0.5, 2022: 0.375, 2023: 0.4375, 2024: 0.4375, 2025: 0.4375 | 1062, -0.38 |
| `def_rates.SHRINK_K` | 0.5: -1.778%, 1: -1.266%, 2: -0.514%, 3: +0.000%, 4: +0.362%, 6: +0.827%, 8: +1.093%, 12: +1.354%, 13.86: +1.415%, 16: +1.461%, 32: +1.533%, 64: +1.476%, 128: +1.402%, 256: +1.350%, 1000: +1.304% | 32 | 32 (32 to 32) | 32 | 2021: 3, 2022: 16, 2023: 32, 2024: 32, 2025: 32 | 2558, +11.97 |

| Constant | 2021 | 2022 | 2023 | 2024 | 2025 | Pooled |
|---|---|---|---|---|---|---|
| `def_rates.SEASON_WEIGHT` | +0.000% (z +0.00) | -0.027% (z -1.23) | -0.003% (z -0.32) | +0.011% (z +0.92) | +0.007% (z +0.62) | -0.002% (z -0.36) |
| `def_rates.SHRINK_K` | +0.000% (z +0.00) | +1.494% (z +7.64) | +1.387% (z +5.21) | +1.589% (z +5.69) | +1.713% (z +6.36) | +1.237% (z +12.13) |

| Constant | Cell | Rows | Cell optimum (95% interval) | Thin | Own value |
|---|---|---|---|---|---|
| `def_rates.SEASON_WEIGHT` | weeks 1-6 | 772 | 0.4375 (0.3125 to 0.5) | no | no: borrows the pooled value |
| `def_rates.SEASON_WEIGHT` | weeks 13+ | 924 | 0.5 (0.0 to 0.0) | no | yes |
| `def_rates.SEASON_WEIGHT` | weeks 7-12 | 862 | 0.5 (0.125 to 0.75) | no | no: borrows the pooled value |
| `def_rates.SHRINK_K` | weeks 1-6 | 772 | 32.0 (16.0 to 32.0) | no | no: borrows the pooled value |
| `def_rates.SHRINK_K` | weeks 13+ | 924 | 32.0 (16.0 to 64.0) | no | no: borrows the pooled value |
| `def_rates.SHRINK_K` | weeks 7-12 | 862 | 32.0 (16.0 to 64.0) | no | no: borrows the pooled value |

### The switch (task 2's entries)

`scripts/derived_kdef.py` stays `ON = False`. Task 2 appended to `DERIVED`: `own_model.NQ_VET_STARTS` 1; `def_absences.CLIP` (0.925, 1.075); `def_absences.K_SHRINK` {db 400, att 680}; `def_components.TEAM_GAMES` 20, `OL_WINDOW` 10, `OL_MIN_PCT` 0.9, `RIDGE` 22.63, `K` (today's table x 5.657). Readers, one line at each point of use: `own_model.qb_tier`; `def_absences._window_rate`, `multipliers`; `def_components.History.team_window`, `ol_starters` (two), `_k` (every pseudo-count), `DefComponents.__init__` (the ridge passed to `poisson_fit`). Off, `get()` hands back today's very object. `tests/test_derived_kdef.py` (now 24 tests, numpy hidden, in `OFFLINE_TESTS`): off equals no switch at all on the DEF row fields, the absence multipliers and window rate, and def_components' projection (total, counts, features) for a synthetic league; on moves each as the constant itself would; 12 of 12 reader mutations caught. **Switching on would need:** the owner's word; for `NQ_VET_STARTS` a `FIELDS_VERSION` bump and a `data/training` repack (`def_nq_late` and `def_nq_r1` change), no blend-train rebuild (DEF is not a Blend position), and a re-score on top of the calib PR's DEF ridge 100 (the `def_ridge_100` diagnostic already agrees: pick 1); the card words 'a career backup' re-read. The def_absences and def_components entries change display cards only: no stored field. Offline row caches already key on `derived_kdef.state()`.

### Not done, limits

- Not done: `def_absences.P_OFF_DEFAULT` (edge, see table); `def_absences.SEASON_WEIGHT`, `MIN_BACK_GAMES`, `KEY_RUSH`/`KEY_COV`; the def_components pseudo-count table entry by entry (one common factor only); def_rates' window length `n` = 8 (not in the brief's list); the `predict_only` diagnostic for def_components (its walk re-fits weekly).
- One refine round per constant, as registered (`SHRINK_K` had a third, registered before scoring); an optimum that landed on a round-2 point was not refined again.
- The module outcomes are scored 2021-26 only (def_rates 2021-25): the cached PFR, snap and play-by-play aggregates start in 2020. PFR advanced stats exist from 2018, so two pooled-only seasons could be added by caching 2018-19 aggregates.
- Logging that would help: cache `defrates_pbp_2026.json` (def_rates has no 2026 rows); nothing else here is 'not derivable'.
- The joint primary (`kdef_priors` / `joint_nested_served`) is not scored here: task 3 scores it. The DEF half of the 'derived' arm is `NQ_VET_STARTS` alone (`def_priors.nq_col`, picks by season in the json); the def_absences, def_components and def_rates constants are not part of the joint served arm (registered).
- No owner decision overrode the brief. One protocol rule overrode a mechanical pass: `def_absences.P_OFF_DEFAULT` passes the registered bar at 0.4 but sits on the grid edge, so it is not wired (derivation protocol 3: 'A grid edge is never the answer').

### Reproduce (task 2)

```
export OPENBLAS_NUM_THREADS=1
python scripts/dev/kdefpriors/def_priors.py register | refine | score     # NQ_VET_STARTS on the served DEF number
python scripts/dev/kdefpriors/da_priors.py register | refine | score      # def_absences
python scripts/dev/kdefpriors/dc_priors.py register | run | refine | run | score   # def_components (3 processes, about 12 minutes)
python scripts/dev/kdefpriors/dr_priors.py register | refine | score      # def_rates
python scripts/dev/kdefpriors/def_report.py                               # this section
PYTHONPATH=<numpy-hidden dir> python -m unittest tests.test_derived_kdef
```
Shared scorer for the module outcomes: `scripts/dev/kdefpriors/mod_score.py`; round-2 grids: `def_refine.json`, `mod_refine.json`; notes for this section: `def_notes.json`.
