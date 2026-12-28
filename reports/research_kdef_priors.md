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
