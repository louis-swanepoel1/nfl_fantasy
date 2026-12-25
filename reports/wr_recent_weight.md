# WR recent weight: does more weight on recent games predict a WR's targets better?

Owner, 25 Dec 2026: "I believe recent targets matter." He left the WR input `xtgt_l4` off and chose "test more recent
weight" in the WR target share itself, and said an old season (2022) must not sink an idea. Registry:
`reports/registry/wr_recent_weight.jsonl` (one primary, registered and committed before any score). Method:
`reports/derivation_protocol.md`. Driver: `scripts/dev/wrrecent/search.py`. Nothing live changed.

## In short (final, 25 Dec 2026)

1. **More recent weight does not help.** Verdict: **not adopted; no form passes stage 1.** Nothing was wired and
   nothing live changed. The served WR number (the Blend) was never rebuilt, because the registered gate failed first,
   so the points below are from the Base model refitted every week.
2. **Close calls and miss size do not move.** The best form found (F*): close-pair pick-right +0.01 points of a per
   cent (SE 0.04; today 54.18% on 33,069 close pairs), miss size (MAE) 0.002% worse (z -0.6; today 4.7149 on 11,227 WR
   rows). All 29 forms sit within 0.03% of today's MAE.
3. **Share error:** the forms picked season by season beat today's target share by +0.024% (z +0.4); the gate needed
   z 2. Today's 25% on the last 4 games is the data's own optimum; 40% is -0.09% (z -1.1), 50% -0.31% (z -2.2).
4. **The form:** F* = 40% of a 6-game window + 60% season (today: 25% of a 4-game window + 75% season). Its small edge
   comes from keeping last season's games longer in games 3 to 5, not from recency. As pure decay, a WR's target share
   has a half-life of about 6 games (RB usage: about 2).
5. **Recent targets already count**, and the test says they count at about the right weight. The one lead left is the
   games 3 to 5 reading, which needs its own registered test.

**Season by season, 2026 as one of six** (z; + = better than today):

| | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Season-by-season picks, share error | (no earlier season) | -1.7 | -0.1 | -2.1 | +2.4 | +2.1 |
| F* in the Base model, miss size | +1.2 | -0.7 | -0.4 | +1.0 | -1.1 | -1.7 |
| 40% on the last 4, share error | +0.8 | -1.9 | -1.8 | +1.7 | -0.8 | -0.9 |

No old season sinks it: no season is below z -2 for more weight on the last 4 (2022 and 2023 are its two weakest,
about equally), and without 2022 the answer is the same (30% +0.02%, z +0.6; 40% -0.03%, z -0.4). On the share error the picks are clearly worse in 2024 and clearly better in
2025 and 2026, which nets to level. Seeds: not run (seeds belong to the Blend's trees; the Base refit has none), so
"worse on more than one seed" cannot be read here.

**Named WRs:** the Week 16 replay was not run (no Blend arm exists). On the latest week the stored rows hold, 2026
Week 12, in expected targets for the top 36 WRs under F*: mean move 0.08 targets; 1 moves 0.3+ and none 0.5+. Largest:
Lamb +0.42, Rice +0.21, Washington -0.21, D. Smith -0.19, Collins -0.16.

**Switching on:** there is nothing to switch on. No switch exists in the tree, `FIELDS_VERSION` stays 20, no
`tests/test_wr_recent.py` was written, no WR rebuild is needed and no season guard applies. Had a form passed, it would
have needed: `FIELDS_VERSION` 20 to 21, the WR store and walk-forward rebuilt and pushed to `blend-train` on the
owner's OK, and a test refusing the switch at version 20.

**Not run, with the reason (stage-1 gate FAIL, no Blend arms):** seeds 2 and 3 and the seed-noise row; the triggered
recency on/off check (the double-count question is moot with no form on; the 0.10 lean is unchanged); clean seasons;
the Base member alone; the Week 16 replay. Everything that was run, losers included, is in the tables below.

## Stage 1 (Base level): result

**Gate: FAIL. No form passes stage 1, so no Blend rebuild and nothing to wire.** The registered rule picks the form on
earlier seasons and scores it on the next; those picks beat today's share by +0.024% of the share error on 2022-26
(z +0.4). The gate needs z 2 or more (z 1 to 2 would have been a watch).

In plain words:

- **More weight on the last 4 games does not predict the next game's target share better.** Today a WR's share from
  his 3rd game is 25% last-4 window, 75% season. At 30% it is level (-0.00%, z -0.1); every heavier weight is worse:
  40% -0.09% (z -1.1), 50% -0.31% (z -2.2), 60% -0.66% (z -3.5), the window alone -3.28% (z -8.5). The data's own
  optimum is 25% (bootstrap 10% to 35%; plateau 25% to 35%).
- **It is not 2022's doing.** At 40% last-4 the seasons read 2021 +0.16%, 2022 -0.38%, 2023 -0.34%, 2024 +0.36%,
  2025 -0.15%, 2026 -0.19%: two seasons like more recency (2021, 2024), four do not, none clearly (all |z| under 2).
  Without 2022: 30% +0.02% (z +0.6), 40% -0.03% (z -0.4), 50% -0.22% (z -1.5). Still level, then worse.
- **A WR's target share has a long memory.** Pure decay over this season's games is best at a half-life of 6 games
  (bootstrap 4 to 20, plateau 6 to 20) and even there trails today's by 0.17% (z -3.8). RB usage's half-life of about
  2 games is clearly wrong for WR targets: -1.15% (z -5.1), worse in five seasons of six.
- **The one form that edges ahead is not about recency.** F*, the form 2021-25 pick, is 40% of a 6-game window
  (weights 6 to 1) + 60% season: +0.14% (z +2.6) pooled in hindsight, but only +0.04% (z +0.6) when picked
  walk-forward inside its family. All of its gain sits in games 3 to 5, on rows where the 6-game window still reaches
  into **last season's** games: +0.67% (z +7.4, 2,211 rows, all six seasons ahead). Where the window holds this season
  only it is level (+0.02%, 515 rows), and from game 6 it is worse (-0.15%, z -2.0). So it wins by keeping last
  season's games a little longer early in the year: more history, not more recency.
- **Points do not move either way.** F* refitted into the Base model: MAE -0.002% (z -0.6), close-pair
  pick-right +0.01 points of a per cent (SE 0.04) on 33,069 close pairs. All 29 cells were refitted: every one is within 0.03% of today's MAE
  (no |z| over 1.6) and within about 1 SE on pick-right. The heaviest-recency cells lean the right way for the owner's
  belief on points (window alone +0.021%, z +1.6; half-life 1 game +0.023%, z +1.5; the Base-nested pick, half-life 1
  every season, +0.01%, z +0.9), but that is two hundredths of a per cent: the weekly refit re-weights `vol` against
  the model's other recent-form inputs, so the share's own weight barely reaches the number. On the latest week the rows hold (2026 Week 12), F* moves 1 of the
  top 36 WRs by 0.3+ expected targets (largest +0.42).

**Follow-up worth its own registration (not tested as a primary here):** at games 3 to 5, keep last season's games in
the share for longer (today they drop out of the 4-game window after his 4th game and the season share never holds
them). On those rows the 6-game window alone beats F* (+0.52%, z +2.2) and today's (+1.19%, z +4.2); it is a
hindsight reading of a band, so it needs its own nested test.

### The gate, as registered

| Test | Needed | Got |
|---|---|---|
| F* is not today's | yes | (c) last-6 weight 0.4 |
| Nested picks, share error 2022-26 | gain > 0, z >= 2 (z 1 to 2: watch) | +0.024%, z +0.38 |
| F* Base refit, pooled | z >= -1 | -0.61 |
| F* Base refit, a week's top 36 WR | z >= -1 | -0.50 |
| F* Base refit, role-change rows | z >= -1 | -0.63 |
| **Call** | | **FAIL** (the share test; the three Base tests pass) |

Nested picks over all 29, by season: 2022 (a) 0.35, 2023 (c) 0.4, 2024 (c) 0.25, 2025 (c) 0.4, 2026 (c) 0.4. Their
score by season: 2022 -0.23% (z -1.7), 2023 -0.01% (-0.1), 2024 -0.30% (-2.1), 2025 +0.32% (+2.4), 2026 +0.33% (+2.1).
No family's best sat on a grid edge (a 0.25, b 6, c 0.4), so no extension was registered.

### Parity (step 1)

- The tools were written when the share was 75/25 from game 1: `rec_common.served` is up to
  0.116 of share off today's. The driver has its own control (`control_share`, model's table).
- `dump_roles.py` builds its context without rule 3's `out_now` (matrix.week_rows sets it before any role), so 903
  of 19,627 WR rows read other noise weights than the served row. The driver's own dump (`search.py dump`) sets the
  same `out_now`; `dump_roles.py` is unchanged.
- Control share against the dumped served share: max 5.0e-06 on all 19,627 WR rows (TE 5.3e-06,
  RB 5.0e-06). The formula against the model itself (WR table patched to 0.50 from game 3, 1,435 WR rows of
  9 sample weeks): share 4.7e-06, points 0.00006, no row over 0.01.
- **Not reproduced:** the stored rows' `vol` differs from the dump's volume number by more than 0.01 points on
  359 WR rows (1.8%; median 0.04 points, max 1.18; seasons 2020 and 2022-24 only; cause not found). Base
  refits add an exact change in share to the stored `vol`, so on those rows the change is computed from a slightly
  different role. The control refit equals Base as served to 9.5e-07 points.
- Rows: the stored rows end at 2026 Week 12, so 2026 is 12 weeks here.

### Share error, every cell

Gain in next-game target-share MAE against today's (+ = better), seasons equal; z in brackets, paired, clustered by
team-game. Rows: WR player-weeks 2021-26, healthy in the next game.

## WR target share, next game: 7129 rows with 3+ healthy season games (2297 more under 3: identical under every form); control recomputed vs cell a 0.25: 0.00e+00; share MAE today 0.06235
| Form | 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| (a) last-4 weight 0.1 | -0.13% (-1.6) | -0.43% (-2.1) | +0.18% (+0.9) | +0.06% (+0.3) | -0.65% (-3.2) | -0.06% (-0.3) | +0.08% (+0.4) |
| (a) last-4 weight 0.25 = today | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) |
| (a) last-4 weight 0.3 | -0.00% (-0.1) | +0.09% (+1.4) | -0.11% (-1.5) | -0.09% (-1.4) | +0.14% (+2.1) | -0.02% (-0.4) | -0.04% (-0.5) |
| (a) last-4 weight 0.35 | -0.03% (-0.5) | +0.16% (+1.2) | -0.23% (-1.7) | -0.20% (-1.6) | +0.26% (+1.9) | -0.07% (-0.5) | -0.10% (-0.7) |
| (a) last-4 weight 0.4 | -0.09% (-1.1) | +0.16% (+0.8) | -0.38% (-1.9) | -0.34% (-1.8) | +0.36% (+1.7) | -0.15% (-0.8) | -0.19% (-0.9) |
| (a) last-4 weight 0.45 | -0.18% (-1.6) | +0.11% (+0.4) | -0.55% (-2.1) | -0.52% (-2.1) | +0.43% (+1.6) | -0.27% (-1.1) | -0.29% (-1.0) |
| (a) last-4 weight 0.5 | -0.31% (-2.2) | +0.04% (+0.1) | -0.73% (-2.2) | -0.74% (-2.4) | +0.46% (+1.4) | -0.43% (-1.4) | -0.44% (-1.2) |
| (a) last-4 weight 0.55 | -0.47% (-2.9) | -0.08% (-0.2) | -0.95% (-2.4) | -1.01% (-2.7) | +0.46% (+1.1) | -0.61% (-1.6) | -0.61% (-1.4) |
| (a) last-4 weight 0.6 | -0.66% (-3.5) | -0.22% (-0.5) | -1.22% (-2.7) | -1.30% (-3.0) | +0.43% (+0.9) | -0.81% (-1.8) | -0.82% (-1.6) |
| (a) last-4 weight 0.7 | -1.13% (-4.7) | -0.60% (-1.0) | -1.85% (-3.2) | -1.99% (-3.6) | +0.27% (+0.5) | -1.28% (-2.3) | -1.31% (-2.0) |
| (a) last-4 weight 0.85 | -2.07% (-6.6) | -1.50% (-1.9) | -3.00% (-3.9) | -3.24% (-4.5) | -0.26% (-0.3) | -2.18% (-3.0) | -2.24% (-2.7) |
| (a) last-4 weight 1 | -3.28% (-8.5) | -2.75% (-2.9) | -4.33% (-4.6) | -4.77% (-5.4) | -1.18% (-1.3) | -3.34% (-3.7) | -3.34% (-3.2) |
| (b) half-life, games 1 | -4.67% (-10.0) | -4.45% (-4.1) | -5.71% (-5.0) | -6.34% (-6.0) | -2.04% (-1.8) | -4.33% (-4.2) | -5.17% (-3.8) |
| (b) half-life, games 1.5 | -2.18% (-6.9) | -1.91% (-2.5) | -3.14% (-4.2) | -3.18% (-4.4) | -0.33% (-0.4) | -1.97% (-2.8) | -2.56% (-2.9) |
| (b) half-life, games 2 | -1.15% (-5.1) | -0.98% (-1.8) | -1.92% (-3.6) | -1.76% (-3.4) | +0.07% (+0.1) | -0.97% (-1.9) | -1.36% (-2.2) |
| (b) half-life, games 3 | -0.45% (-3.7) | -0.40% (-1.4) | -0.89% (-3.0) | -0.66% (-2.3) | +0.06% (+0.2) | -0.28% (-0.9) | -0.50% (-1.5) |
| (b) half-life, games 4 | -0.25% (-3.6) | -0.24% (-1.4) | -0.50% (-2.9) | -0.30% (-1.7) | -0.10% (-0.6) | -0.11% (-0.6) | -0.26% (-1.5) |
| (b) half-life, games 6 | -0.17% (-3.8) | -0.30% (-2.7) | -0.18% (-1.5) | -0.07% (-0.6) | -0.35% (-3.0) | -0.05% (-0.4) | -0.09% (-1.0) |
| (b) half-life, games 8 | -0.18% (-3.0) | -0.40% (-2.8) | -0.06% (-0.4) | -0.01% (-0.1) | -0.53% (-3.5) | -0.05% (-0.3) | -0.04% (-0.3) |
| (b) half-life, games 12 | -0.21% (-2.5) | -0.53% (-2.6) | +0.04% (+0.2) | +0.02% (+0.1) | -0.74% (-3.6) | -0.07% (-0.4) | +0.02% (+0.1) |
| (b) half-life, games 20 | -0.25% (-2.4) | -0.65% (-2.5) | +0.10% (+0.4) | -0.00% (-0.0) | -0.91% (-3.5) | -0.11% (-0.4) | +0.07% (+0.2) |
| (c) last-6 weight 0.1 | -0.15% (-1.4) | -0.53% (-2.1) | +0.21% (+0.8) | +0.04% (+0.2) | -0.80% (-3.2) | +0.00% (+0.0) | +0.19% (+0.7) |
| (c) last-6 weight 0.25 | +0.05% (+0.9) | -0.15% (-1.1) | +0.17% (+1.1) | +0.09% (+0.7) | -0.30% (-2.1) | +0.22% (+1.6) | +0.28% (+1.5) |
| (c) last-6 weight 0.4 | +0.14% (+2.6) | +0.10% (+0.8) | +0.01% (+0.1) | -0.01% (-0.1) | +0.10% (+0.7) | +0.32% (+2.4) | +0.33% (+2.1) |
| (c) last-6 weight 0.5 | +0.13% (+1.6) | +0.15% (+0.8) | -0.16% (-0.9) | -0.17% (-0.9) | +0.25% (+1.3) | +0.35% (+1.8) | +0.34% (+1.6) |
| (c) last-6 weight 0.6 | +0.07% (+0.6) | +0.11% (+0.4) | -0.36% (-1.4) | -0.39% (-1.5) | +0.34% (+1.2) | +0.34% (+1.2) | +0.34% (+1.2) |
| (c) last-6 weight 0.75 | -0.14% (-0.9) | -0.05% (-0.1) | -0.78% (-2.1) | -0.80% (-2.1) | +0.38% (+0.9) | +0.18% (+0.5) | +0.19% (+0.5) |
| (c) last-6 weight 0.85 | -0.37% (-1.9) | -0.26% (-0.5) | -1.14% (-2.5) | -1.16% (-2.5) | +0.32% (+0.6) | -0.02% (-0.0) | +0.03% (+0.1) |
| (c) last-6 weight 1 | -0.82% (-3.3) | -0.68% (-1.1) | -1.81% (-3.1) | -1.82% (-3.1) | +0.08% (+0.1) | -0.45% (-0.7) | -0.27% (-0.4) |
- (a) last-4 weight: nested picks [0.35, 0.25, 0.25, 0.3, 0.3] -> 2022-26 -0.06% (-1.8); pooled optimum 0.25 +0.00% (+0.0), bootstrap 5-95% 0.1 to 0.35; plateau 0.25 to 0.35, centre 0.3
- (b) half-life, games: nested picks [4, 8, 8, 6, 6] -> 2022-26 -0.24% (-3.8); pooled optimum 6 -0.17% (-3.8), bootstrap 5-95% 4 to 20; plateau 6 to 20, centre 10
- (c) last-6 weight: nested picks [0.5, 0.4, 0.25, 0.4, 0.4] -> 2022-26 +0.04% (+0.6); pooled optimum 0.4 +0.14% (+2.6), bootstrap 5-95% 0.25 to 0.6; plateau 0.4 to 0.6, centre 0.5
- nested over all 29: picks 2022 (a) 0.35, 2023 (c) 0.4, 2024 (c) 0.25, 2025 (c) 0.4, 2026 (c) 0.4; 2022-26 +0.024% (+0.4); by season -0.23% (-1.7) | -0.01% (-0.1) | -0.30% (-2.1) | +0.32% (+2.4) | +0.33% (+2.1); F* = (c) last-6 weight 0.4
| Cell | games 3-5 | games 6-9 | games 10+ | top 36 | role change (any) | return | qb | mate | team | jump |
| F* c|0.4 | +0.56% (+7.4) | -0.07% (-0.9) | +0.42% (+0.9) | +0.16% (+1.8) | +0.11% (+1.5) | +0.11% (+0.9) | +0.26% (+1.0) | -0.04% (-0.5) | +0.33% (+1.2) | +0.01% (+0.1) |
| best a a|0.25 | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) |
| best b b|6 | -0.17% (-4.9) | -0.04% (-0.6) | -0.24% (-1.7) | -0.16% (-2.0) | -0.21% (-3.3) | -0.17% (-1.9) | -0.21% (-1.1) | -0.31% (-3.9) | -0.15% (-1.1) | -0.36% (-1.7) |
| best c c|0.4 | +0.56% (+7.4) | -0.07% (-0.9) | +0.42% (+0.9) | +0.16% (+1.8) | +0.11% (+1.5) | +0.11% (+0.9) | +0.26% (+1.0) | -0.04% (-0.5) | +0.33% (+1.2) | +0.01% (+0.1) |
- games 3-5 (2726 rows): own optimum a 0.25 [0.1, 0.4]; b 20 [6, 20]; c 1 [0.6, 1]
- games 6-9 (2634 rows): own optimum a 0.3 [0.1, 0.45]; b 4 [3, 12]; c 0.4 [0.1, 0.6]
- games 10+ (1769 rows): own optimum a 0.5 [0.1, 0.55]; b 3 [3, 20]; c 0.6 [0.1, 0.6]

**Review note (project manager, 25 Dec 2026; unregistered re-reads, choosing nothing).** The share search was re-run
from the saved roles and reproduces every gate number (nested picks, +0.024%, z +0.38, F*). One table cell misleads:
the **games 10+** column weights seasons equally and 2026 (stored rows end at Week 12) has 3 rows there, so one sixth
of that cell is 3 player-weeks. On 2021-25 alone F* at games 10+ is -0.28% (z -1.9), worse in all five seasons, not
+0.42%; and the "own optimum a 0.5" for games 10+ is the same artefact: on 2021-25 the last-4 optimum late in the
season is 0.25 to 0.30 (0.30 +0.01%, 0.40 -0.16%, 0.50 -0.62% z -1.7). The same 3-row caution applies to the TE
games 10+ cell. Two more readings of more last-4 weight, both against the owner's belief:

| Last-4 weight | From game 6, all six seasons (4,403 rows) | A week's top 36 WR (2,608 rows) |
|---|---|---|
| 0.30 | +0.01% (z +0.1) | -0.08% (z -1.6) |
| 0.40 | -0.09% (z -0.7) | -0.34% (z -2.4) |
| 0.50 | -0.37% (z -1.7) | -0.76% (z -3.3) |
| 0.60 | -0.85% (z -2.8) | -1.33% (z -4.2) |

From game 6 the seasons split at 0.40: 2021 +0.25%, 2022 -0.47%, 2023 -0.56% (z -2.0), 2024 +0.57% (z +1.9),
2025 -0.22%, 2026 -0.12%. F* from game 6: -0.15% (z -2.0), five seasons of six behind.
- segment rows: {'top': 2608, 'return': 1158, 'qb': 380, 'mate': 2145, 'team': 395, 'jump': 760, 'any': 3615}

Role-change kinds: `qb` and `team` are the trigger's own tests on the row (no `q_swap` on a Base row); `return` (2+ week slots missed inside his last 4 games), `mate` (`om_mate_out` > 0) and `jump` (window share 1.25x his season share) are share-level proxies; `caller` is not computable at this level. Band optimums: (c) at games 3-5 sits at weight 1.0, which is the family's bound (see the follow-up above); the bands are diagnostics and choose nothing.

### TE, report only

## TE target share, next game: 4676 rows with 3+ healthy season games (1220 more under 3: identical under every form); control recomputed vs cell a 0.25: 0.00e+00; share MAE today 0.04622
| Form | 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| (a) last-4 weight 0.1 | -0.21% (-2.0) | -0.08% (-0.3) | +0.13% (+0.5) | -0.41% (-1.4) | -0.14% (-0.6) | -0.28% (-1.2) | -0.50% (-1.6) |
| (a) last-4 weight 0.25 = today | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) |
| (a) last-4 weight 0.3 | +0.02% (+0.5) | -0.07% (-0.9) | -0.08% (-1.1) | +0.09% (+0.9) | +0.02% (+0.2) | +0.04% (+0.5) | +0.12% (+1.2) |
| (a) last-4 weight 0.35 | +0.01% (+0.2) | -0.16% (-1.0) | -0.19% (-1.2) | +0.14% (+0.7) | +0.03% (+0.2) | +0.05% (+0.3) | +0.23% (+1.1) |
| (a) last-4 weight 0.4 | -0.01% (-0.1) | -0.28% (-1.2) | -0.33% (-1.4) | +0.15% (+0.5) | +0.03% (+0.1) | +0.05% (+0.2) | +0.32% (+1.0) |
| (a) last-4 weight 0.45 | -0.07% (-0.5) | -0.42% (-1.3) | -0.50% (-1.6) | +0.11% (+0.3) | +0.04% (+0.1) | +0.03% (+0.1) | +0.36% (+0.9) |
| (a) last-4 weight 0.5 | -0.16% (-0.9) | -0.61% (-1.5) | -0.70% (-1.8) | +0.03% (+0.1) | +0.01% (+0.0) | -0.04% (-0.1) | +0.35% (+0.7) |
| (a) last-4 weight 0.55 | -0.30% (-1.4) | -0.85% (-1.8) | -0.95% (-2.0) | -0.07% (-0.1) | -0.04% (-0.1) | -0.16% (-0.4) | +0.30% (+0.5) |
| (a) last-4 weight 0.6 | -0.48% (-2.0) | -1.13% (-2.1) | -1.25% (-2.3) | -0.21% (-0.3) | -0.13% (-0.2) | -0.33% (-0.6) | +0.20% (+0.3) |
| (a) last-4 weight 0.7 | -0.94% (-3.0) | -1.74% (-2.5) | -1.87% (-2.7) | -0.60% (-0.7) | -0.49% (-0.7) | -0.82% (-1.2) | -0.10% (-0.1) |
| (a) last-4 weight 0.85 | -1.94% (-4.8) | -2.85% (-3.1) | -3.10% (-3.4) | -1.72% (-1.6) | -1.35% (-1.4) | -1.81% (-2.1) | -0.76% (-0.6) |
| (a) last-4 weight 1 | -3.23% (-6.5) | -4.18% (-3.7) | -4.55% (-4.1) | -3.21% (-2.4) | -2.52% (-2.2) | -3.06% (-2.9) | -1.80% (-1.2) |
| (b) half-life, games 1 | -4.40% (-7.6) | -5.08% (-3.9) | -6.86% (-5.1) | -4.09% (-2.8) | -3.05% (-2.2) | -4.69% (-3.7) | -2.49% (-1.5) |
| (b) half-life, games 1.5 | -1.82% (-4.5) | -2.52% (-2.8) | -3.39% (-3.8) | -1.53% (-1.5) | -0.93% (-1.0) | -2.00% (-2.3) | -0.45% (-0.4) |
| (b) half-life, games 2 | -0.78% (-2.7) | -1.35% (-2.1) | -1.72% (-2.6) | -0.58% (-0.8) | -0.31% (-0.4) | -0.79% (-1.2) | +0.09% (+0.1) |
| (b) half-life, games 3 | -0.20% (-1.2) | -0.36% (-1.0) | -0.51% (-1.3) | -0.15% (-0.3) | -0.22% (-0.6) | -0.19% (-0.5) | +0.27% (+0.6) |
| (b) half-life, games 4 | -0.11% (-1.1) | -0.10% (-0.4) | -0.16% (-0.7) | -0.11% (-0.4) | -0.24% (-1.0) | -0.10% (-0.4) | +0.08% (+0.3) |
| (b) half-life, games 6 | -0.11% (-1.7) | +0.07% (+0.5) | +0.03% (+0.2) | -0.21% (-1.2) | -0.25% (-1.6) | -0.10% (-0.6) | -0.17% (-1.4) |
| (b) half-life, games 8 | -0.15% (-2.0) | +0.07% (+0.4) | +0.08% (+0.5) | -0.33% (-1.6) | -0.25% (-1.3) | -0.16% (-0.9) | -0.32% (-1.8) |
| (b) half-life, games 12 | -0.23% (-2.2) | -0.01% (-0.0) | +0.11% (+0.5) | -0.47% (-1.6) | -0.27% (-1.0) | -0.27% (-1.2) | -0.51% (-1.8) |
| (b) half-life, games 20 | -0.32% (-2.4) | -0.09% (-0.3) | +0.10% (+0.4) | -0.59% (-1.6) | -0.30% (-1.0) | -0.40% (-1.4) | -0.67% (-1.8) |
| (c) last-6 weight 0.1 | -0.27% (-2.0) | -0.10% (-0.3) | +0.20% (+0.7) | -0.55% (-1.5) | -0.23% (-0.7) | -0.36% (-1.2) | -0.60% (-1.5) |
| (c) last-6 weight 0.25 | -0.03% (-0.5) | +0.05% (+0.3) | +0.33% (+2.0) | -0.25% (-1.4) | -0.09% (-0.5) | -0.10% (-0.6) | -0.17% (-0.7) |
| (c) last-6 weight 0.4 | +0.06% (+0.8) | +0.02% (+0.1) | +0.36% (+2.2) | -0.10% (-0.6) | -0.05% (-0.3) | -0.00% (-0.0) | +0.13% (+0.6) |
| (c) last-6 weight 0.5 | +0.06% (+0.6) | -0.10% (-0.4) | +0.30% (+1.3) | -0.09% (-0.3) | -0.05% (-0.2) | +0.01% (+0.1) | +0.29% (+1.0) |
| (c) last-6 weight 0.6 | +0.02% (+0.1) | -0.28% (-0.8) | +0.22% (+0.7) | -0.21% (-0.5) | -0.06% (-0.2) | -0.01% (-0.0) | +0.44% (+1.1) |
| (c) last-6 weight 0.75 | -0.16% (-0.8) | -0.72% (-1.5) | +0.03% (+0.1) | -0.48% (-0.8) | -0.14% (-0.3) | -0.14% (-0.3) | +0.45% (+0.8) |
| (c) last-6 weight 0.85 | -0.36% (-1.4) | -1.07% (-1.8) | -0.23% (-0.4) | -0.75% (-1.0) | -0.23% (-0.4) | -0.29% (-0.5) | +0.42% (+0.6) |
| (c) last-6 weight 1 | -0.80% (-2.4) | -1.71% (-2.3) | -0.88% (-1.2) | -1.34% (-1.4) | -0.47% (-0.6) | -0.72% (-1.0) | +0.30% (+0.3) |
- (a) last-4 weight: nested picks [0.25, 0.1, 0.25, 0.25, 0.25] -> 2022-26 -0.08% (-1.4); pooled optimum 0.3 +0.02% (+0.5), bootstrap 5-95% 0.25 to 0.4; plateau 0.25 to 0.45, centre 0.35
- (b) half-life, games: nested picks [6, 8, 6, 6, 6] -> 2022-26 -0.16% (-2.3); pooled optimum 6 -0.11% (-1.7), bootstrap 5-95% 3 to 8; plateau 3 to 6, centre 4
- (c) last-6 weight: nested picks [0.25, 0.25, 0.4, 0.4, 0.4] -> 2022-26 +0.03% (+0.4); pooled optimum 0.5 +0.06% (+0.6), bootstrap 5-95% 0.25 to 0.6; plateau 0.25 to 0.6, centre 0.45
- nested over all 29: picks 2022 (b) 6, 2023 (c) 0.25, 2024 (c) 0.4, 2025 (c) 0.4, 2026 (c) 0.4; 2022-26 -0.028% (-0.4); by season +0.03% (+0.2) | -0.25% (-1.4) | -0.05% (-0.3) | -0.00% (-0.0) | +0.13% (+0.6); F* = (c) last-6 weight 0.4
| Cell | games 3-5 | games 6-9 | games 10+ | top 36 | role change (any) | return | qb | mate | team | jump |
| F* c|0.4 | +0.40% (+3.7) | -0.14% (-1.5) | -0.25% (-0.3) | +0.13% (+0.8) | +0.04% (+0.4) | +0.16% (+0.9) | -0.28% (-0.8) | -0.02% (-0.1) | +0.34% (+0.9) | +0.12% (+0.7) |
| best a a|0.3 | +0.05% (+1.4) | +0.08% (+1.3) | +0.00% (+0.0) | -0.07% (-0.8) | +0.05% (+1.0) | -0.07% (-0.6) | +0.07% (+0.5) | +0.15% (+2.3) | +0.15% (+1.6) | +0.15% (+1.1) |
| best b b|6 | -0.08% (-1.8) | -0.17% (-2.0) | -0.28% (-0.4) | -0.27% (-1.8) | -0.13% (-1.5) | +0.16% (+1.1) | -0.23% (-0.7) | -0.22% (-1.9) | +0.02% (+0.1) | -0.14% (-0.8) |
| best c c|0.5 | +0.55% (+4.2) | -0.08% (-0.6) | -0.38% (-0.3) | +0.04% (+0.2) | +0.09% (+0.6) | +0.13% (+0.6) | -0.30% (-0.6) | +0.15% (+0.9) | +0.58% (+1.2) | +0.30% (+0.9) |
- games 3-5 (1686 rows): own optimum a 0.45 [0.25, 0.7]; b 4 [3, 20]; c 1 [0.85, 1]
- games 6-9 (1754 rows): own optimum a 0.45 [0.25, 0.5]; b 3 [2, 8]; c 0.6 [0.25, 0.75]
- games 10+ (1236 rows): own optimum a 0.3 [0.1, 0.7]; b 6 [2, 20]; c 0.25 [0.1, 1]
- segment rows: {'top': 885, 'return': 673, 'qb': 248, 'mate': 1426, 'team': 283, 'jump': 988, 'any': 2637}

### Base points

own_model refitted every week with the WR `vol` column under each form, rolling origin 2021-26, WR rows. Pick-right: a week's top 36 WR by today's number; close = numbers within 3 points; change in points of a per cent, SE by bootstrap over weeks.

## Base points (own_model refitted every week, WR): 11227 graded rows; MAE today 4.7149; 29 cells refitted
| Cell | close pairs, pick-right | all pairs | Base MAE 2021-26 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | top 36 | role change | moved 0.05+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| (a) last-4 weight 0.25 = today | +0.00 pts (SE 0.00) | +0.00 (SE 0.00) | +0.000% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.00% (+0.0) | +0.000% (+0.0) | +0.000% (+0.0) | n/a |
| (c) last-6 weight 0.4 = F* | +0.01 pts (SE 0.04) | -0.01 (SE 0.02) | -0.002% (-0.6) | +0.01% (+1.2) | -0.00% (-0.7) | -0.00% (-0.4) | +0.01% (+1.0) | -0.01% (-1.1) | -0.01% (-1.7) | -0.002% (-0.5) | -0.003% (-0.6) | +0.003% (+0.7) |
| (b) half-life, games 6 | +0.04 pts (SE 0.04) | +0.01 (SE 0.02) | +0.000% (+0.0) | +0.01% (+2.3) | +0.00% (+0.5) | -0.00% (-0.5) | +0.01% (+0.9) | -0.01% (-1.1) | -0.01% (-1.1) | -0.001% (-0.3) | +0.003% (+0.7) | +0.006% (+1.0) |
| (a) last-4 weight 0.3 | -0.02 pts (SE 0.02) | -0.01 (SE 0.01) | +0.001% (+0.6) | +0.00% (+0.4) | +0.00% (+0.1) | +0.00% (+0.9) | -0.00% (-0.3) | -0.00% (-1.4) | +0.00% (+1.4) | +0.002% (+1.2) | +0.001% (+0.4) | +0.002% (+1.0) |
| (c) last-6 weight 0.5 | -0.00 pts (SE 0.05) | -0.02 (SE 0.02) | -0.001% (-0.4) | +0.01% (+1.1) | -0.00% (-0.5) | -0.00% (-0.1) | +0.01% (+0.9) | -0.01% (-1.3) | -0.01% (-1.2) | -0.000% (-0.1) | -0.002% (-0.4) | +0.005% (+0.9) |
| (a) last-4 weight 0.5 | -0.02 pts (SE 0.05) | -0.02 (SE 0.03) | +0.004% (+0.9) | +0.01% (+0.7) | +0.00% (+0.3) | +0.01% (+0.8) | -0.00% (-0.3) | -0.01% (-1.2) | +0.01% (+1.5) | +0.010% (+1.3) | +0.005% (+0.7) | +0.006% (+1.0) |
| (b) half-life, games 2 | +0.02 pts (SE 0.07) | +0.02 (SE 0.03) | +0.009% (+1.0) | +0.04% (+1.6) | +0.03% (+0.9) | +0.01% (+0.3) | +0.00% (+0.1) | -0.03% (-1.9) | +0.00% (+0.1) | +0.015% (+0.9) | +0.016% (+1.2) | +0.011% (+1.0) |
| (b) half-life, games 4 | +0.03 pts (SE 0.05) | +0.01 (SE 0.03) | +0.002% (+0.4) | +0.02% (+1.9) | +0.01% (+0.8) | -0.00% (-0.0) | +0.01% (+0.7) | -0.02% (-1.6) | -0.01% (-0.7) | +0.003% (+0.4) | +0.006% (+0.9) | +0.010% (+1.6) |
| (a) last-4 weight 0.4 | -0.02 pts (SE 0.03) | -0.02 (SE 0.02) | +0.002% (+0.7) | +0.00% (+0.5) | +0.00% (+0.1) | +0.00% (+0.9) | -0.00% (-0.3) | -0.00% (-1.3) | +0.01% (+1.5) | +0.006% (+1.2) | +0.002% (+0.5) | +0.004% (+1.0) |
| (b) half-life, games 8 | +0.03 pts (SE 0.04) | +0.01 (SE 0.02) | -0.001% (-0.3) | +0.01% (+1.3) | +0.00% (+0.1) | -0.00% (-1.1) | +0.01% (+1.0) | -0.00% (-0.7) | -0.01% (-1.3) | -0.004% (-0.8) | +0.002% (+0.4) | +0.002% (+0.4) |
| (a) last-4 weight 0.1 | -0.01 pts (SE 0.03) | +0.00 (SE 0.02) | -0.002% (-0.7) | -0.00% (-0.5) | -0.00% (-0.2) | -0.00% (-1.0) | +0.00% (+0.3) | +0.01% (+1.5) | -0.01% (-1.4) | -0.006% (-1.3) | -0.002% (-0.4) | -0.004% (-1.1) |
| (a) last-4 weight 0.7 | +0.05 pts (SE 0.06) | +0.01 (SE 0.03) | +0.011% (+1.3) | +0.02% (+0.9) | +0.02% (+0.6) | +0.01% (+0.8) | -0.00% (-0.3) | -0.01% (-0.9) | +0.02% (+1.5) | +0.019% (+1.4) | +0.014% (+1.2) | +0.010% (+1.0) |
| (c) last-6 weight 0.25 | -0.00 pts (SE 0.03) | -0.00 (SE 0.02) | -0.002% (-1.0) | +0.00% (+0.4) | -0.00% (-0.7) | -0.00% (-1.5) | +0.01% (+1.2) | -0.00% (-0.4) | -0.01% (-2.0) | -0.005% (-1.5) | -0.003% (-0.8) | -0.002% (-0.7) |
| (b) half-life, games 3 | +0.05 pts (SE 0.05) | +0.01 (SE 0.03) | +0.004% (+0.6) | +0.03% (+1.7) | +0.02% (+0.9) | +0.00% (+0.2) | +0.01% (+0.5) | -0.02% (-1.9) | -0.00% (-0.4) | +0.008% (+0.7) | +0.009% (+1.0) | +0.011% (+1.4) |
| (a) last-4 weight 1 | +0.01 pts (SE 0.08) | -0.01 (SE 0.04) | +0.021% (+1.6) | +0.04% (+0.8) | +0.05% (+1.0) | +0.01% (+0.7) | -0.00% (-0.2) | -0.01% (-0.4) | +0.03% (+1.4) | +0.034% (+1.5) | +0.029% (+1.5) | +0.017% (+1.1) |
| (b) half-life, games 1 | -0.00 pts (SE 0.09) | -0.01 (SE 0.04) | +0.023% (+1.5) | +0.07% (+1.5) | +0.06% (+1.0) | +0.01% (+0.2) | -0.00% (-0.1) | -0.01% (-0.5) | +0.02% (+0.6) | +0.026% (+0.9) | +0.036% (+1.6) | +0.022% (+1.2) |
| (c) last-6 weight 1 | -0.03 pts (SE 0.07) | +0.01 (SE 0.04) | +0.004% (+0.4) | +0.04% (+1.2) | +0.02% (+0.5) | +0.01% (+0.3) | +0.01% (+0.3) | -0.04% (-1.6) | -0.01% (-0.4) | +0.014% (+0.8) | +0.004% (+0.3) | +0.007% (+0.6) |
| (b) half-life, games 20 | -0.03 pts (SE 0.04) | -0.01 (SE 0.02) | -0.002% (-0.7) | -0.00% (-0.1) | -0.00% (-0.1) | -0.01% (-1.8) | +0.00% (+0.9) | +0.00% (+0.6) | -0.01% (-1.6) | -0.007% (-1.4) | -0.001% (-0.2) | -0.003% (-0.8) |
| (a) last-4 weight 0.35 | -0.01 pts (SE 0.03) | -0.02 (SE 0.02) | +0.001% (+0.6) | +0.00% (+0.4) | +0.00% (+0.1) | +0.00% (+0.9) | -0.00% (-0.3) | -0.00% (-1.3) | +0.00% (+1.4) | +0.004% (+1.2) | +0.001% (+0.4) | +0.002% (+0.8) |
| (a) last-4 weight 0.45 | -0.01 pts (SE 0.04) | -0.02 (SE 0.02) | +0.003% (+0.8) | +0.01% (+0.6) | +0.00% (+0.2) | +0.01% (+0.9) | -0.00% (-0.3) | -0.01% (-1.2) | +0.01% (+1.5) | +0.008% (+1.2) | +0.003% (+0.6) | +0.005% (+1.0) |
| (a) last-4 weight 0.55 | -0.00 pts (SE 0.05) | -0.00 (SE 0.03) | +0.006% (+1.0) | +0.01% (+0.7) | +0.01% (+0.4) | +0.01% (+0.8) | -0.00% (-0.3) | -0.01% (-1.1) | +0.01% (+1.5) | +0.013% (+1.3) | +0.007% (+0.9) | +0.007% (+1.0) |
| (a) last-4 weight 0.6 | -0.01 pts (SE 0.06) | -0.01 (SE 0.03) | +0.007% (+1.1) | +0.02% (+0.8) | +0.01% (+0.5) | +0.01% (+0.8) | -0.00% (-0.3) | -0.01% (-1.0) | +0.02% (+1.5) | +0.015% (+1.3) | +0.009% (+1.0) | +0.008% (+1.0) |
| (a) last-4 weight 0.85 | +0.04 pts (SE 0.07) | +0.00 (SE 0.03) | +0.016% (+1.5) | +0.03% (+0.9) | +0.03% (+0.9) | +0.01% (+0.7) | -0.00% (-0.3) | -0.01% (-0.6) | +0.03% (+1.5) | +0.027% (+1.4) | +0.021% (+1.4) | +0.013% (+1.0) |
| (b) half-life, games 1.5 | +0.06 pts (SE 0.08) | +0.04 (SE 0.04) | +0.014% (+1.2) | +0.05% (+1.5) | +0.04% (+0.9) | +0.01% (+0.4) | -0.00% (-0.1) | -0.03% (-1.6) | +0.01% (+0.4) | +0.020% (+0.9) | +0.023% (+1.3) | +0.016% (+1.1) |
| (b) half-life, games 12 | -0.01 pts (SE 0.04) | -0.01 (SE 0.02) | -0.001% (-0.6) | +0.00% (+0.4) | -0.00% (-0.1) | -0.01% (-2.1) | +0.01% (+1.0) | -0.00% (-0.1) | -0.01% (-1.5) | -0.006% (-1.2) | +0.000% (+0.1) | -0.002% (-0.6) |
| (c) last-6 weight 0.1 | -0.02 pts (SE 0.04) | -0.00 (SE 0.02) | -0.002% (-0.8) | -0.00% (-0.3) | -0.00% (-0.3) | -0.01% (-1.3) | +0.00% (+0.8) | +0.00% (+1.0) | -0.01% (-1.7) | -0.008% (-1.5) | -0.002% (-0.5) | -0.004% (-1.0) |
| (c) last-6 weight 0.6 | +0.00 pts (SE 0.06) | -0.01 (SE 0.03) | -0.001% (-0.2) | +0.01% (+1.0) | -0.00% (-0.2) | +0.00% (+0.0) | +0.01% (+0.7) | -0.02% (-1.4) | -0.01% (-0.9) | +0.002% (+0.2) | -0.002% (-0.3) | +0.005% (+0.7) |
| (c) last-6 weight 0.75 | -0.00 pts (SE 0.07) | -0.00 (SE 0.03) | +0.001% (+0.1) | +0.02% (+1.1) | +0.00% (+0.1) | +0.00% (+0.2) | +0.01% (+0.5) | -0.03% (-1.5) | -0.01% (-0.6) | +0.006% (+0.5) | -0.000% (-0.0) | +0.001% (+0.1) |
| (c) last-6 weight 0.85 | -0.03 pts (SE 0.07) | -0.01 (SE 0.03) | +0.002% (+0.2) | +0.03% (+1.2) | +0.01% (+0.2) | +0.00% (+0.2) | +0.01% (+0.4) | -0.03% (-1.6) | -0.01% (-0.5) | +0.009% (+0.6) | +0.001% (+0.1) | +0.006% (+0.6) |
control refit vs Base as served: max diff 9.523592297000505e-07
pick-right today: close 54.18% of 33069 pairs; all 59.02% of 57330
Base-nested pick (never selects): 2022 b|1, 2023 b|1, 2024 b|1, 2025 b|1, 2026 b|1; 2022-26 +0.01% (+0.9)
GATE: {"fstar": ["c", 0.4], "fstar_is_today": false, "nested_gain_pct": 0.00024004675682481893, "nested_z": 0.38308713853043524, "base_pooled_z": -0.6104528540405385, "base_top36_z": -0.5010002157661184, "base_role_change_z": -0.6317479022403485, "call": "FAIL"}

### Named WRs

Names only illustrate. The rows' latest 2026 week is Week 12 (not 16).

## 2026 Week 12: top 36 WR by Base, expected targets (share x projected team targets)
| WR | team | season games | today | F* c|0.4 | best a a|0.25 | best b b|6 | best c c|0.4 |
|---|---|---|---|---|---|---|---|
| Jaxon Smith-Njigba | SEA | 10 | 11.9 | +0.00 | +0.00 | -0.15 | +0.00 |
| Ja'Marr Chase | CIN | 9 | 9.8 | +0.13 | +0.00 | +0.12 | +0.13 |
| CeeDee Lamb | DAL | 11 | 11.4 | +0.42 | +0.00 | +0.22 | +0.42 |
| Amon-Ra St. Brown | DET | 10 | 10.0 | +0.07 | +0.00 | +0.12 | +0.07 |
| Justin Jefferson | MIN | 8 | 10.0 | -0.02 | +0.00 | -0.05 | -0.02 |
| Malik Nabers | NYG | 10 | 8.5 | +0.13 | +0.00 | +0.12 | +0.13 |
| Nico Collins | HOU | 8 | 7.8 | -0.16 | +0.00 | -0.13 | -0.16 |
| George Pickens | DAL | 8 | 9.0 | -0.01 | +0.00 | -0.09 | -0.01 |
| Drake London | ATL | 10 | 8.5 | +0.02 | +0.00 | +0.14 | +0.02 |
| Zay Flowers | BAL | 8 | 9.5 | -0.04 | +0.00 | +0.01 | -0.04 |
| Chris Olave | NO | 10 | 9.6 | -0.07 | +0.00 | -0.08 | -0.07 |
| Luther Burden III | CHI | 10 | 7.3 | -0.04 | +0.00 | -0.03 | -0.04 |
| Garrett Wilson | NYJ | 10 | 8.6 | -0.09 | +0.00 | -0.07 | -0.09 |
| Chimere Dike | TEN | 4 | 3.4 | -0.02 | +0.00 | +0.02 | -0.02 |
| Jakobi Meyers | JAX | 10 | 5.8 | +0.11 | +0.00 | +0.07 | +0.11 |
| DeVonta Smith | PHI | 5 | 13.3 | -0.19 | +0.00 | -0.05 | -0.19 |
| Christian Watson | GB | 10 | 7.4 | +0.01 | +0.00 | -0.07 | +0.01 |
| Tetairoa McMillan | CAR | 10 | 8.3 | -0.10 | +0.00 | -0.02 | -0.10 |
| Rashee Rice | KC | 7 | 6.6 | +0.21 | +0.00 | +0.16 | +0.21 |
| KC Concepcion | CLE | 9 | 6.7 | -0.02 | +0.00 | +0.06 | -0.02 |
| DJ Moore | BUF | 6 | 7.8 | +0.05 | +0.00 | +0.07 | +0.05 |
| Carnell Tate | TEN | 8 | 8.3 | +0.09 | +0.00 | +0.13 | +0.09 |
| Matthew Golden | GB | 10 | 9.6 | +0.14 | +0.00 | +0.01 | +0.14 |
| Jameson Williams | DET | 10 | 5.9 | +0.13 | +0.00 | +0.11 | +0.13 |
| Deebo Samuel Sr. | SF | 6 | 4.3 | -0.02 | +0.00 | -0.01 | -0.02 |
| Stefon Diggs | WAS | 9 | 6.9 | -0.05 | +0.00 | -0.04 | -0.05 |
| Dohnte Meyers | CIN | 8 | 2.6 | -0.07 | +0.00 | -0.04 | -0.07 |
| Myles Price | MIN | 4 | 3.7 | -0.01 | +0.00 | +0.01 | -0.01 |
| Ladd McConkey | LAC | 5 | 6.6 | -0.10 | +0.00 | +0.01 | -0.10 |
| Malik Washington | MIA | 10 | 5.8 | -0.21 | +0.00 | -0.07 | -0.21 |
| KaVontae Turpin | DAL | 1 | 3.2 | +0.00 | +0.00 | +0.00 | +0.00 |
| Rome Odunze | CHI | 9 | 6.2 | -0.04 | +0.00 | -0.02 | -0.04 |
| Mike Evans | SF | 5 | 8.0 | -0.11 | +0.00 | -0.03 | -0.11 |
| Emeka Egbuka | TB | 8 | 6.6 | +0.09 | +0.00 | +0.04 | +0.09 |
| Zavion Thomas | CHI | 2 | 3.1 | +0.00 | +0.00 | +0.00 | +0.00 |
| Jaylen Waddle | DEN | 9 | 6.3 | +0.04 | +0.00 | +0.05 | +0.04 |
- F* c|0.4: 1 of 36 move 0.3+ targets; largest CeeDee Lamb +0.42, Rashee Rice +0.21, Malik Washington -0.21
- best a a|0.25: 0 of 36 move 0.3+ targets; largest Zay Flowers +0.00, Zavion Thomas +0.00, Tetairoa McMillan +0.00
- best b b|6: 0 of 36 move 0.3+ targets; largest CeeDee Lamb +0.22, Rashee Rice +0.16, Jaxon Smith-Njigba -0.15
- best c c|0.4: 1 of 36 move 0.3+ targets; largest CeeDee Lamb +0.42, Rashee Rice +0.21, Malik Washington -0.21

### Every variant run (stage 1)

Recorded in the registry under `wr_recent_weight`: `share_family_a_l4` (12 cells), `share_family_b_decay` (9),
`share_family_c_l6` (8), `share_nested_all`, `share_games_bands`, `share_top36_and_role_change`, `share_te_diag`,
`base_points_cells` (every cell refitted), `base_points_nested`, `stage1_gate`, and the primary `served_nested_pick`
with the result "no form passes stage 1". Unregistered looks, reported above and choosing nothing: the cells without
2022; games 3-5 split by whether the 6-game window holds last season's games. Stage 2 was not run.

## Stage 2 (served Blend): not run

Stage 1's gate failed, so by the registered rule nothing was wired and no Blend arm was rebuilt: `model.py` is
unchanged, there is no `WR_RECENT_FORM` switch, `FIELDS_VERSION` stays 20, and nothing live changed. The primary
`served_nested_pick` is recorded as "no form passes stage 1". The seven stage-2 diagnostics (`served_seed2`,
`served_seed3`, `served_noise_s1_s2`, `served_trigger_off`, `served_clean_seasons`, `served_base_member`,
`week16_named`) are recorded in the registry as not run. The one lead left is the games 3-5 "keep last season's
games longer" reading above. It needs its own registration and nested test before any Blend work.
