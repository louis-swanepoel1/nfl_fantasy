# Foundation rebuild: the champion check (Phase 4, 5–6 Dec 2026)

**Question.** Do the bake-off's winners hold up when rebuilt from raw facts, judged by CLAUDE.md's adoption paths, looked at view by view, and run the way a live build would run them? The owner decides adoption; this report only recommends.

**Candidates.** RB: E3 (context stack) and E6 (champion + L2 + M1, plain average). WR: E4 (L2 + M1, plain average) and E3. TE: E6 and E1 (registered plain average). Each also with the walk-forward median shift (`+s`): each week, add the median miss (actual − number) of every earlier graded row, floored at 0. QB: keep the champion (section 7).

**Short answer (updated after the review; section 9).**
- **WR: E4+s everywhere** (this week, next week, later weeks). Passes 2-SE by a wide margin, gains on starters, holds midweek, and gains a week and more ahead in every season.
- **RB: not E6+s for this week** (level to worse on starters, −1.6% to −2.6% in 2026). This week: E3+s if the owner accepts its cost, else keep the champion. **Later weeks and rest of season: E6+s** (+1.8%, z 8.5, every season, starters +1.7%).
- **TE: E6+s everywhere, on the sound-and-not-harmful path.** Rolling origin it gains a week ahead (+0.66%) and later (+1.08%); this week the gain is in TEs under 6, and a Wednesday build without statuses loses it.
- The median shift is a TE fix (+0.31%, z 8.0); at RB and WR it is a calibration nicety (+0.1%, not 2-SE). Keep the expanding window.
- Evidence for the update: review corrections below and sections 8a–8d (starters, trailing shift, midweek replay, rolling-origin later weeks).

## Review corrections (independent review, 6 Dec 2026)

The review recomputed every headline number and confirmed it. It found these gaps; the tables below are fixed in place and nothing earlier is deleted.

1. **RB starters.** E6+s on each week's top 12 RBs (champion ∪ candidate, graded): pooled −0.17% (z −0.3), 2026 −2.56% (z −1.5). Top 24: −0.29% (z −0.7), 2026 −1.58% (z −1.3). Lead backs: −0.34% (z −0.9). E3+s on the top 12: +0.56% (2026 +0.07%); top 24: +0.17% (2026 −0.29%). So E6+s's gain is in backups and low numbers; on the RBs a lineup actually turns on it is level to slightly worse, and clearly worse in 2026. This weakens "E6+s now" (section 9 is updated).
2. **TE.** E6+s on each week's top 12 TEs: −0.25% (z −0.5), negative in 4 of 6 seasons. The gain sits in TEs the champion projects under 6 (+1.42%, z 5.2). QB-change subset in 2026: −2.85% (z −1.1). Next week (section 6): −1.6% (z −1.08), already under the sound path's −1 bar on that (small, three-origin) sample. WR E4+s is fine on starters (top 12 +0.54%, top 24 +0.77%).
3. **The shift alone.** At RB and WR the shift on the candidate does **not** pass the 2-SE path: E4 +0.08% (z 1.7), E6 +0.10% (z 1.8), positive in 4 of 6 seasons, 2026 slightly negative (−0.02% to −0.04%). Unshifted RB and WR were already about 50% under the number in 2026 (RB E6 49.6%, WR E4 49.7%). At TE the shift is clear (+0.31%, z 8.0). TE's fallback "a median shift on the champion" is worth **+0.009%** (z 2.6, positive in 2 of 6 seasons): nothing.
4. **Mean recipe.** The tested recipe is the **unshifted** candidate + the champion's mean−median gap for the row. RB E6 on it is z 1.85 (not ≥ 2). On the shifted candidate RB E6+s + gap falls to +0.71% (z 1.6), WR E4+s + gap +2.22% (z 5.4), TE E6+s + gap +0.80% (z 2.0). Pinned: `mean_pts` = max(unshifted candidate + (champion mean − champion median), 0).
5. **Disclosures.**
   - In the live replay the champion's rows (the legacy columns every candidate also reads) come from `fs_live.cache_universe()`, which `now` does not bound. Champion and candidates run the same code on both sides, so "identical" there checks the plumbing, not point-in-time independence.
   - `data/qb_upgrade_params.json` (the QB-upgrade layer) is fitted on 2020–26 through 2026 Week 11: in-sample for the champion, and for the third of E6 that is the champion.
   - "Seasons won or tied" counts z ≥ −1 as a tie. TE E1's 6/6 is 4 wins and 2 ties; the per-season signs are in the new section B table.
   - "TE +2.5% worse next week" (section 6) is unshifted E6; E6+s is −1.6% (z −1.08).
   - **Found in this follow-up:** the next-week rows of section 6 (`fs_live.next_week_rows` from build week w) carry the champion's legacy columns for week w + 1 built from the full cache, so they already include week w's game (e.g. `om_ppg`, `om_g`, `om_shr` equal the week w + 1 Sunday rows exactly). The store columns are point-in-time; the legacy ones are not. Section 6's numbers are therefore optimistic for both sides; the rolling-origin test (section E) rebuilds them without the leak.

## 1. Decision table

Gain = fall in absolute error against the champion (no ranks), pooled over 2021–26 with seasons weighted equally. z = gain over its SE, **clustered by team-game** (CLAUDE.md; phase 3 clustered by game). Seasons = seasons won or tied, where a tie is any season with z ≥ −1 (so 6/6 can include losing seasons within 1 SE). The no-change control scored exactly 0 (gain 0.0, z 0.0) at every position. Live gap = MAE of the live-built number minus the offline number on the same 2026 Week 8–11 rows. Export = gzipped data files beyond the champion; build = added work per live build.

### RB (7,630 rows; champion MAE 4.608)

| Candidate | Gain | z | Seasons | 2026 | 2-SE path | Sound path | Against matrix | Live gap (W8–11) | Export | Build-time |
|---|---|---|---|---|---|---|---|---|---|---|
| E3 | +1.36% | 5.6 | 6/6 | +1.90% (z 2.5) | pass | pass | −0.70% (z −1.5) | not replayed | 9 members (L2/L3/L5, M1, H1/H5, A3/A4, H3), 6 weight vectors a week, per-player state (A4, H1) | weekly fit of 9 models; state carried between builds |
| E3+s | **+1.46%** | 6.0 | 6/6 | +1.89% (z 2.6) | pass | pass | −0.67% (z −1.5) | not replayed | as E3 + one constant | as E3 |
| E6 | +1.15% | 4.5 | 6/6 | +1.20% (z 1.5) | pass | pass | −0.94% (z −2.1) | −0.06% (live slightly better) | L2 77 KB + M1 132 KB | features ~15 s + facts ~60 s; scoring 0.1 s |
| E6+s | +1.25% | 4.9 | 6/6 | +1.17% (z 1.5) | pass | pass | −0.94% (z −2.0) | −0.06% | as E6 + one constant | as E6 |

Direct: E3 over E6 +0.21% (z 2.1); E3+s over E6+s +0.21% (z 2.0); the shift on E3 +0.10% (z 2.4), on E6 +0.10% (z 1.8). Against Sleeper: E3+s +0.48% (z 0.8), E6+s +0.27% (z 0.5).

**Starters (review correction 1).** Gain on the champion on each week's top 12 / top 24 RBs (champion ∪ candidate) and lead backs; 2026 in brackets:

| Candidate | Top 12 a week | Top 24 a week | Lead backs |
|---|---|---|---|
| E3 | +0.58% (z 1.3) [+0.15%] | +0.21% (z 0.6) [−0.34%] | +0.06% (z 0.2) [−0.07%] |
| E3+s | +0.56% (z 1.2) [+0.07%] | +0.17% (z 0.5) [−0.29%] | +0.05% (z 0.2) [+0.12%] |
| E6 | −0.03% (z −0.1) [−2.40%] | −0.15% (z −0.4) [−1.61%] | −0.22% (z −0.6) [−0.97%] |
| E6+s | −0.17% (z −0.3) [−2.56%, z −1.5] | −0.29% (z −0.7) [−1.58%, z −1.3] | −0.34% (z −0.9) [−0.86%] |

### WR (12,918 rows; champion MAE 4.617)

| Candidate | Gain | z | Seasons | 2026 | 2-SE path | Sound path | Against matrix | Live gap (W8–11) | Export | Build-time |
|---|---|---|---|---|---|---|---|---|---|---|
| E4 | +2.29% | 9.3 | 6/6 | +2.55% (z 3.6) | pass | pass | +1.95% (z 6.2) | +0.02% | L2 74 KB + M1 134 KB; no champion | features ~15 s + facts ~60 s; scoring 0.1 s |
| E4+s | +2.37% | 9.5 | 6/6 | +2.51% (z 3.6) | pass | pass | +1.98% (z 6.2) | +0.01% | + one constant | as E4 |
| E3 | +2.38% | 11.1 | 6/6 | +2.51% (z 3.9) | pass | pass | +2.04% (z 6.6) | not replayed | 8 members (L2/L5, M1/M2, H1, A3/A4, H3) + champion, weights, per-player state | weekly fit of 8 models; state |
| E3+s | **+2.50%** | 11.4 | 6/6 | +2.48% (z 3.9) | pass | pass | +2.10% (z 6.8) | not replayed | + one constant | as E3 |

Direct, team-game clusters: E3 over E4 +0.09% (z 1.04); E3+s over E4+s +0.13% (z 1.44); **E4+s against E3 −0.01% (z −0.09)**; the shift on E4 +0.08% (z 1.7), on E3 +0.12% (z 2.5). Against Sleeper: E4+s +4.59% (z 10.4).

### TE (7,701 rows; champion MAE 3.030)

| Candidate | Gain | z | Seasons | 2026 | 2-SE path | Sound path | Against matrix | Live gap (W8–11) | Export | Build-time |
|---|---|---|---|---|---|---|---|---|---|---|
| E6 | +0.63% | 2.8 | 6/6 | +1.05% (z 1.8) | pass | pass | +1.52% (z 3.2) | +0.01% | L2 73 KB + M1 25 KB | as RB E6 |
| E6+s | **+0.93%** | 4.1 | 6/6 | +1.36% (z 2.3) | pass | pass | +1.59% (z 3.3) | +0.01% | + one constant | as E6 |
| E1 | +0.70% | 2.6 | 6/6 | +1.18% (z 1.8) | pass | pass | +1.55% (z 3.3) | not replayed | champion + L3, A3 (per-player state), H1/H5, M1 | weekly fit of 5 models; state |
| E1+s | +1.04% | 3.9 | 6/6 | +1.59% (z 2.4) | pass | pass | +1.66% (z 3.5) | not replayed | + one constant | as E1 |

Direct: the shift on E6 +0.31% (z 8.0), on E1 +0.34% (z 8.8); E6+s against E1+s −0.11% (z −0.9). **Caveat:** "pass" here is on paper. TE's honest selection (each season picks what was best before it) gave only +0.14% (z 0.5); E6 is a second-wave pick. The shift was named as the Phase 4 fix before it was tested, and it fixes a measured bias (56% of results under the number), so E6+s is a sound-and-not-harmful case, not a clean 2-SE win. **Review correction 2:** on each week's top 12 TEs E6+s is −0.25% (z −0.5, negative in 4 of 6 seasons); the gain is in TEs projected under 6 (+1.42%); QB-change rows in 2026 −2.85% (z −1.1); next week −1.6% (z −1.08). The shift on the champion alone is +0.009%.

**How the paths were read.** 2-SE: pooled z > 2, gain ≥ 0.5% of the error, won or tied in 4+ seasons, 2026 gain ≥ 0. Sound: pooled, 2026 and targeted-rows z all ≥ −1; the targeted rows are the lineup-decision rows (section 3). Every candidate passes both. The 0.5% bar is met everywhere (TE E6 at 0.63% is the closest).

## 2. Rebuilt end to end (step 1)

| Check | Result |
|---|---|
| Fresh store build of 2026 (every group, `features_store.py build 2026 --root .cache/champcheck/fstore`; 147 s, peak 2.9 GB) against `.cache/fstore` | all 15 parts: same registry hash, same keys, **0 cells differ** |
| Bake-off matrices rebuilt from the store (`data.py` build into a second root) | RB, WR, TE: **every array identical** (inputs, legacy columns, labels, ids, champion and benchmark numbers) |
| Blends rebuilt from member units with the frozen member lists (E1, E3 by LAD stack, E4, E6) | **max difference 0.0** at RB, WR, TE |
| Members exported per week and re-scored with numpy (2026 W8–11, 12 position-weeks) | L2 ≤ 7e-13; trees **0** (LightGBM single-thread, fixed seed: exact); champion (from store legacy columns) ≤ 1.6e-12 against the stored champion |
| Members refitted from the rebuilt matrices into `.cache/champcheck/refit` (tune + final, every season), blends rebuilt on them | **≤ 1.2e-12**, same grid points (section 2.1) |

Tolerance: 1e-9 for the linear parts; the trees are exact, so no tree tolerance was needed.

### 2.1 Member refits
<!-- refit -->
Every member refitted from the rebuilt matrices, tuning grid included, every season 2021–26; then the blends rebuilt on the refitted members with the frozen member lists. Largest difference from the stored numbers on graded rows (no row over 1e-9; every season chose the same grid point):

| | RB | WR | TE |
|---|---|---|---|
| L2 | 8e-13 | 1.2e-12 | 1.0e-12 |
| L3 / L5 | 0 / 0 | – / 0 | 0 / – |
| M1 / M2 | 0 / – | 0 / 0 | 0 / – |
| H1 / H5 | 0 / 0 | 0 / – | 0 / 0 |
| A3 / A4 / H3 (on L2) | 9e-13 / 8e-13 / 9e-13 | 1.1e-12 / 1.2e-12 / 1.1e-12 | 1.0e-12 / – / 1.0e-12 |
| E1 / E3 | 2e-13 / 2e-13 | 3e-13 / 8e-13 | 2e-13 / 2e-13 |
| E4 / E6 | 4e-13 / 3e-13 | 6e-13 / 4e-13 | 5e-13 / 3e-13 |

**Every candidate reproduces from raw facts to 1e-12.** L1 (the ridge whose tuning H1 reads) was refitted too. The champion's numbers are the controls' (matched to 1e-11 in phase 3); the store-based champion used in the live replay matched the stored champion to 1.6e-12.
<!-- /refit -->

## 3. Views (step 3)

Gain on the champion, % (z, team-game clusters). Event subsets as `own_views.events`; bands by the champion's number; lineup-decision rows = each week's top 36 RB / 48 WR / 18 TE by the champion or any candidate.

### RB

| View (rows) | E3 | E3+s | E6 | E6+s |
|---|---|---|---|---|
| QB change (786) | +3.36 (3.3) | +3.64 (3.6) | +3.00 (3.0) | +3.41 (3.5) |
| Teammate out (2,216) | +1.64 (3.8) | +1.56 (3.6) | +1.06 (2.2) | +0.95 (1.9) |
| Returners (928) | +2.05 (2.0) | +2.95 (2.9) | +1.93 (1.8) | +3.18 (3.0) |
| New team (403) | +1.42 (1.3) | +2.06 (1.9) | +1.23 (1.1) | +2.07 (1.8) |
| Weeks 2–4 (1,380) | +0.25 (0.4) | +0.26 (0.5) | +0.30 (0.5) | +0.31 (0.5) |
| Rookies (1,055) | +0.69 (0.9) | +0.85 (1.1) | +0.67 (0.9) | +0.84 (1.0) |
| Champion number < 6 (3,807) | +3.17 (6.4) | +3.53 (7.4) | +2.96 (6.9) | +3.45 (8.3) |
| 6–10 (1,526) | +0.87 (2.0) | +0.82 (1.9) | +1.07 (2.3) | +1.04 (2.2) |
| 10–15 (1,613) | +0.15 (0.4) | +0.10 (0.3) | −0.23 (−0.5) | −0.39 (−0.8) |
| 15+ (684) | +0.34 (0.6) | +0.40 (0.6) | −0.08 (−0.1) | −0.10 (−0.1) |
| Lead backs (2,701) | +0.06 (0.2) | +0.05 (0.2) | −0.22 (−0.6) | −0.34 (−0.9) |
| Backups (4,929) | +2.64 (6.9) | +2.85 (7.6) | +2.51 (7.3) | +2.83 (8.4) |
| **Lineup-decision rows (3,623)** | +0.57 (2.1) | +0.54 (2.0) | +0.35 (1.1) | +0.25 (0.8) |

Rank correlation within a week: champion 0.679, every candidate 0.690.

### WR

| View (rows) | E4 | E4+s | E3 | E3+s |
|---|---|---|---|---|
| QB change (1,219) | +2.85 (2.8) | +3.17 (3.1) | +2.62 (2.9) | +3.02 (3.3) |
| Teammate out (3,786) | +3.13 (6.7) | +3.21 (6.7) | +3.17 (7.6) | +3.25 (7.6) |
| Returners (1,716) | +1.29 (1.4) | +2.30 (2.5) | +1.37 (1.6) | +2.33 (2.8) |
| New team (740) | +1.41 (1.0) | +1.85 (1.3) | +1.17 (0.9) | +1.42 (1.1) |
| Weeks 2–4 (2,420) | +2.54 (4.7) | +2.59 (4.9) | +2.41 (5.0) | +2.50 (5.3) |
| Rookies (1,776) | +1.30 (1.9) | +1.19 (1.6) | +1.60 (2.6) | +1.55 (2.4) |
| Champion number < 6 (7,051) | +4.38 (10.4) | +4.66 (11.1) | +4.24 (11.0) | +4.50 (11.6) |
| 6–10 (2,875) | +1.76 (3.5) | +1.79 (3.6) | +2.06 (4.8) | +2.15 (4.9) |
| 10–15 (2,281) | −0.15 (−0.3) | −0.25 (−0.5) | +0.06 (0.2) | +0.02 (0.0) |
| 15+ (711) | +1.33 (1.6) | +1.18 (1.3) | +1.54 (2.5) | +1.50 (2.4) |
| **Lineup-decision rows (5,014)** | +0.92 (2.7) | +0.84 (2.4) | +1.24 (4.2) | +1.20 (4.1) |

Rank correlation within a week: champion 0.608, every candidate 0.634.

### TE

| View (rows) | E6 | E6+s | E1 | E1+s |
|---|---|---|---|---|
| QB change (633) | −0.92 (−0.8) | −0.17 (−0.2) | −0.81 (−0.6) | −0.07 (−0.1) |
| Teammate out (2,315) | +0.33 (0.9) | +0.56 (1.4) | +0.47 (1.0) | +0.70 (1.5) |
| Returners (1,757) | +0.58 (0.9) | +2.06 (3.3) | +0.85 (1.2) | +2.34 (3.2) |
| New team (478) | +1.84 (1.5) | +3.13 (2.5) | +1.72 (1.2) | +3.06 (2.1) |
| Weeks 2–4 (1,329) | +0.72 (1.4) | +0.96 (1.8) | +0.73 (1.1) | +1.04 (1.7) |
| Rookies (867) | +0.09 (0.1) | +0.14 (0.2) | +0.36 (0.5) | +0.48 (0.6) |
| Champion number < 6 (5,785) | +0.86 (3.2) | +1.42 (5.2) | +0.96 (3.1) | +1.53 (4.9) |
| 6–10 (1,394) | +0.28 (0.6) | +0.31 (0.7) | +0.31 (0.6) | +0.37 (0.7) |
| 10–15 (475) | +0.42 (0.6) | +0.28 (0.4) | +0.62 (0.6) | +0.58 (0.6) |
| 15+ (47) | +1.26 (0.3) | +1.06 (0.2) | +2.00 (0.4) | +2.18 (0.4) |
| **Lineup-decision rows (1,887)** | +0.56 (1.4) | +0.50 (1.3) | +0.56 (1.2) | +0.57 (1.2) |

Rank correlation within a week: champion 0.635, E6 0.639, E6+s 0.641, E1+s 0.644.

### Player-season view (top and bottom 10% of season-long residuals)

| | Over-performers: late absolute miss, champion → candidate | Under-performers | Games to halve the miss |
|---|---|---|---|
| RB E3 (52 player-seasons each side) | 5.85 → 5.23 | 2.00 → 1.59 | 5 → 5 |
| RB E6 | 5.92 → 5.54 | 1.99 → 1.54 | 5 → 5 |
| WR E4 (88) | 6.38 → 6.12 | 1.90 → 1.57 | 5 → 5 |
| WR E3 | 6.41 → 5.92 | 1.86 → 1.59 | 5 → 5 |
| TE E6 (55) | 4.28 → 3.98 | 1.39 → 1.15 | 5 → 5 |
| TE E1 | 4.35 → 3.76 | 1.46 → 1.27 | 5 → 5 |

Every candidate misses the big seasons a little less late in the season; none catches up faster (the median game to halve the miss stays 5).

**What the views say.** The gains sit where the champion is weakest: backups and low numbers, QB changes, teammates out, returners. Among RB starters (lead backs, numbers 10+) E6 is level to slightly worse; E3 is level. On the lineup-decision rows the gains shrink to +0.3% to +1.2%; only WR clears 2 SE there with E4 (z 2.4–2.7) and E3 (z 4.1–4.2), and RB E3 (z 2.0–2.1). TE's QB-change subset is the one negative (−0.9%, z −0.8; −0.2% with the shift).

## 4. Median and mean (step 4)

### Calibration: share of results under the number (2021–26)

| | All | Number < 6 | 6–10 | 10–15 | 15+ | 2026 |
|---|---|---|---|---|---|---|
| RB champion | 48.7% | 47.7% | 49.3% | 49.3% | 51.8% | 46.6% |
| RB E3 → E3+s | 52.4% → 49.2% | 54.7% → 49.1% | 50.7% → 49.5% | 49.2% → 48.7% | 51.0% → 49.8% | 50.4% → 48.9% |
| RB E6 → E6+s | 52.0% → 48.3% | 54.4% → 48.1% | 51.2% → 49.9% | 48.6% → 47.8% | 48.9% → 47.0% | 49.6% → 48.0% |
| WR champion | 49.7% | 49.5% | 49.9% | 49.2% | 51.1% | 47.3% |
| WR E4 → E4+s | 51.8% → 48.8% | 53.6% → 49.0% | 50.0% → 48.3% | 49.8% → 49.4% | 48.6% → 47.3% | 49.7% → 48.4% |
| WR E3 → E3+s | 52.2% → 48.8% | 53.7% → 48.4% | 50.9% → 49.2% | 49.7% → 49.2% | 51.6% → 49.5% | 50.1% → 47.7% |
| TE champion | 49.1% | 49.0% | 50.2% | 48.0% | 51.1% | 50.2% |
| TE E6 → E6+s | 56.4% → 49.8% | 58.8% → 50.2% | 49.5% → 49.5% | 47.5% → 46.3% | 50.0% → 48.1% | 57.2% → 49.6% |
| TE E1 → E1+s | 56.8% → 50.0% | 58.9% → 50.0% | 50.1% → 49.8% | 51.4% → 50.1% | 59.3% → 58.2% | 58.2% → 51.7% |

Bands are by each number's own value. The shift brings every candidate back to 48–50%. One constant cannot fix the top band at TE E1 (58%; a few dozen rows), which is another reason to prefer E6.

### What the mean (`mean_pts`) should be

The page's sums (team totals, win %, ranges, league odds) use the mean. The champion's mean is its ridge (squared-error) fit, QB layer kept; it was rebuilt here walk-forward from the store (`champcheck.champ_mean`). Each option below is scored against it: squared-error gain (+ = better than the champion's mean), z (team-game clusters), mean error (bias; actual is the reference).

| Option | RB (E3 / E6) | WR (E4 / E3) | TE (E6 / E1) |
|---|---|---|---|
| Champion's mean (reference) | 0, bias −0.09 | 0, bias −0.01 | 0, bias +0.04 |
| The candidate's median as the mean | −1.1% (z −1.8) / −1.8% (z −2.6); bias −1.3 | −1.1% (z −2.1) / −0.7% (z −1.5); bias −1.3 | −3.2% (z −4.3) / −2.4% (z −3.4); bias −0.9 |
| **Candidate (unshifted) + the champion's mean−median gap** (per row) | **+1.1% (z 2.8, 6/6) / +0.8% (z 1.85, 5/6)**; bias +0.04 / −0.02 | **+2.3% (z 5.7, 5/6) / +2.5% (z 7.2, 6/6)**; bias +0.06 / +0.10 | **+0.8% (z 2.0, 4/6) / +0.4% (z 0.8, 4/6)**; bias +0.04 / +0.11 |
| Candidate × the champion's mean/median ratio | +0.2% (z 0.4) / +0.1% (z 0.1) | +0.4% (z 0.8) / +1.1% (z 2.5) | −0.1% (z −0.2) / −0.9% (z −1.4) |
| Candidate + walk-forward mean shift (one constant a week) | +2.4% (z 5.4, 6/6) / +2.1% (z 4.1, 6/6) | +2.7% (z 6.5, 6/6) / +2.9% (z 7.9, 6/6) | +0.6% (z 1.2, 5/6) / +0.8% (z 1.4, 5/6) |

**Review correction 4.** The row above uses the **unshifted** candidate. On the shifted candidate: RB E6+s + gap +0.71% (z 1.6), RB E3+s + gap +1.04% (z 2.75), WR E4+s + gap +2.22% (z 5.4), TE E6+s + gap +0.80% (z 2.0); the shift makes the mean biased low (−0.06 to −0.24 points). RB E6's z is 1.85, under 2.

**Proposal (report only).** Mean = max(**unshifted** candidate + the champion's own mean−median gap for that row, 0). The median shift applies to the median only. It beats the champion's mean at every position (z 2.0–7.2 for the recommended candidates), keeps each player's upside skew (a high-ceiling player's mean sits above his median, as today), and costs nothing: the champion already computes both numbers. The constant mean shift scores higher at RB and WR, but it gives every player the same skew; the ranges need a per-player one. A mean-loss twin of the blend (ridge + squared-error trees) was not built: the two cheap options already beat the champion's mean.

## 5. Live replay (step 5)

**How.** 2026 Weeks 8–11. For each week the feature rows were built through `fs_live.live_rows` from the cached facts truncated at the week (`Facts.truncated`), with `now` = the first Sunday kickoff − 60 minutes (the Sunday-morning team-news build; Week 9 and 10 at 13:30 UTC, before the London game). `now` bounds the report's finality and the depth-chart snapshots. No Sleeper statuses (Sleeper keeps no status history; the store's history has none either). Lines are the cached schedule's (closing lines in history and replay alike). The members were exported as plain data fitted exactly as the walk-forward fitted them (L2 weekly, M1 at its 4-week refit, the champion from the store's legacy columns) and scored by `live_score.py`, standard library only, **with numpy hidden** (`.cache/champcheck/nonumpy`).

**Result.** Every graded row of the four weeks was built live (RB 298, WR 517, TE 336; none missing).

| Position | Champion: live vs offline | Candidate | MAE live | MAE offline | Gap | Largest single move |
|---|---|---|---|---|---|---|
| RB | identical (0.000) | E6 / E6+s | 4.894 / 4.893 | 4.897 / 4.896 | −0.06% | 0.51 pt |
| WR | identical | E4 / E4+s | 4.582 / 4.586 | 4.581 / 4.586 | +0.02% / +0.01% | 0.31 pt |
| TE | identical | E6 / E6+s | 2.683 / 2.666 | 2.683 / 2.666 | +0.01% | 0.04 pt |

On the same rows the live candidates beat the champion's 4.911 (RB), 4.689 (WR) and 2.694 (TE).

**Every history-vs-live difference found.**
1. **Depth-chart snapshots** (`a_depth_ord`, `a_depth_n`, `a_depth_chg`, `a_depth_new`, `a_room_n`): history reads the last snapshot before the player's own kickoff; a build at `now` cannot see snapshots taken after it. Weeks 9 and 10 (built at 13:30 UTC) differ on 7–49 rows per position-week; Weeks 8 and 11 (built at 17:00) on 0–4. Size: mean move of the blend 0.00–0.03 points, largest 0.51 (RB), MAE effect within ±0.06%.
2. **Nothing else differs**: the other ~1,700 columns per row, the report finality (100% of rows final by Sunday morning) and the champion's number are identical. *Review correction 5:* the champion's rows (the legacy columns) come from `cache_universe()` on both sides and `now` does not bound them, so this agreement is a plumbing check, not independent evidence that the legacy columns are point-in-time; and the QB-upgrade layer's parameters are fitted through 2026 Week 11 (in-sample for the champion and E6's champion third).
3. **Not testable here, so not in the gap:** Sleeper's live statuses (history has none; P3 bounds the report-and-status column set at 0.35–0.56% of L2's gain), lines earlier than closing (P3 bounds lines at ≤ 0.2%), and a midweek build (before the final report). These are the same for the champion.
4. **A diagnostic that failed on purpose** (`STRICT=1`): also hiding the week's pre-game records dated after `now` hides the schedule rows of every later game (they are dated at kickoff), so most rows lose their team, opponent and game columns. A live build has the schedule, so this is not the replay; but it shows the cost of a row with no game: E6/E4 then move 0.1–0.4 points on average (MAE −0.55% RB, +0.23% WR, +0.18% TE). Phase 5 must never score a row whose game columns are missing without saying so.

**Time and memory (one week, this container).** Facts load (`fs_build.load`, cache only) about 60 s once a build; truncation 11–14 s (replay only); live rows 13–26 s (champion rows 1.5–16 s, which the board makes anyway; store compute about 9 s); join 0.2 s; scoring all three positions 0.15–0.25 s with the standard library. Peak 5.1 GB in the replay process (it holds the facts and a truncated copy; a live build holds one copy: Phase 2 measured 3.25 GB). The fast path for team-news builds (Phase 2: 2 s) plus scoring fits the 4–7.5-minute window, but only if the full result is cached from the last regular build; a cold team-news build pays the 60 s facts load too. CI runners have ~7 GB: the store's peak plus the board's own memory must be measured together in Phase 5.

**Not replayed:** RB E3, WR E3, TE E1. They need members with per-player state (A3, A4, H1) and fitted weights; replaying them means exporting that state, which is Phase 5 work only if one of them is chosen.

## 6. Later weeks (step 6)

> **Superseded by section 8d.** The next-week rows below had empty team, opponent and game columns and leaked week w's game into the legacy columns; the rolling-origin test in 8d rebuilds them point-in-time. Kept as the record of what was run.

The live page also needs next week (Future lineups) and a neutral-game value (weeks after next = (next week + neutral) / 2). From the Week 8, 9 and 10 builds, `fs_live.next_week_rows` and `fs_live.neutral` gave the rows and the same exports scored them (champion through the same path, for a fair comparison). Graded on the points actually scored:

| | Next week: champion | Next week: candidate (+s) | Later week (w + 2): champion | Later: candidate (+s) |
|---|---|---|---|---|
| RB, E6 (225 / 130 rows) | 4.722 | 4.693 (4.695) | 5.093 | 5.051 (5.059) |
| WR, E4 (390 / 221) | 4.762 | 4.732 (4.722) | 4.953 | 4.940 (4.931) |
| TE, E6 (257 / 144) | 2.575 | 2.639 (2.617) | 2.773 | 2.820 (2.795) |

- **Sane numbers.** Next-week candidates correlate 0.95–0.99 with the champion's next-week numbers. The neutral game moves the candidates less than the champion (mean change −0.02 to −0.14 points against −0.03 to −0.35): the blends lean less on the lines.
- **Under-projection a week ahead is shared.** Both models sit 0.3–2.5 points under the result on graded rows a week or two ahead (returns and role news not yet known); the candidates are 0.1–0.9 points less biased.
- **TE is worse a week ahead** (+2.5% next week, +1.7% later; 3 origins, small samples, not significant). Watch it. *Review correction 5:* those are unshifted E6; E6+s is −1.6% next week (z −1.08) and −0.8% later (z −0.5), paired and clustered by team-week. RB E6+s +0.6% (z 0.4), WR E4+s +0.8% (z 0.6) next week.
- *Found in the follow-up:* these next-week rows carry week w + 1's legacy columns built from the full cache (week w's game included), so this table is optimistic for every model. Section E is the leak-free rolling-origin test.
- This is three origins, not a rolling-origin test of `later_weeks`. A full one needs next-week and neutral rows for every week 2021–26 (about 15 s a week through fs_live, ~40 minutes); not run.

**What Phase 5 must build for the page:**
1. The weekly fit job (numpy, LightGBM; outside the build) writing L2 and M1 per position as data (`export_live.py`'s format), with the registry hash (`fs_live.check_export`).
2. In the build: `fs_build.load` + `fs_live.live_rows`, `next_week_rows` and `neutral` → `live_score` (standard library). The champion's number stays the board's own (identical to the store-based one here).
3. The median-shift constant: needs each candidate's graded numbers by week (the ledger, or the fit job's walk-forward). Without history it is 0 (the unshifted blend, still better than the champion).
4. `mean_pts` = candidate + the champion's (mean − median) for the row; ranges as today around it.
5. A warning when a row has no game columns (section 5, item 4), and the cached full result for the team-news fast path.
6. (Review) Neutral games run on **this week's** row, as `later_weeks` says (section 6's replay ran them on next week's row). A live build has week w + 1's schedule; a replay must add it (`live_replay.next_facts`). Next week's legacy columns must be built with this week unplayed (CLAUDE.md rule 3), never from a cache that already holds this week's game.
7. The page's factor table: a blend with trees has no per-factor list. The ledger can keep L2's contributions and the trees' gain per column privately (brief: the page shows no weights).

## 7. QB

Keep the champion. No challenger reached 1 SE in phase 3 (best +0.20%, z 0.5) and none was carried here.

## 8. Risks

- **RB still trails the matrix** (E3+s −0.67%, E6+s −0.94%), and starters are only level. The gain is in backups and low numbers, which matter less to lineups.
- **TE's evidence is thin** (honest selection +0.14%; worse a week ahead on a small sample). Its gain is mostly the shift.
- **Ranks.** Against the old champion that used expert ranks, RB and TE are probably still behind (removing the ranks cost the champion 1.95% and 1.52%); WR is probably ahead.
- **Untested live inputs:** Sleeper statuses, midweek lines and midweek reports. The champion shares them, but the absolute error on a Wednesday is higher than these tables.
- **Memory:** a live build adds the store's facts (about 3 GB) to the board's own; CI has ~7 GB.
- **The shift's history:** the constant is computed from the candidate's own past numbers; a model refit changes them, so the fit job must recompute it.

## 8a. Follow-up B: starter subsets (verified)

Recomputed here (`review.py subsets` → `.cache/champcheck/review_subsets.json`); the review's numbers reproduce exactly. Gain on the champion, team-game clusters. Top N = each week's top N at the position by the champion or the candidate (union), graded. Seasons: positive / z ≥ −1.

| Position, candidate | View (rows) | Pooled | Seasons + / z≥−1 | 2026 | 2021 · 22 · 23 · 24 · 25 · 26 (%) |
|---|---|---|---|---|---|
| RB E3 | all rows (7,630) | +1.36% (z 5.6) | 6/6, 6/6 | +1.90% (z 2.5) | +0.9 · +1.6 · +1.1 · +0.4 · +2.2 · +1.9 |
| RB E3 | top 12 a week (1,275) | +0.58% (z 1.3) | 4/6, 5/6 | +0.15% (z 0.1) | +2.6 · +0.9 · −0.2 · −1.4 · +1.1 · +0.1 |
| RB E3 | top 24 a week (2,425) | +0.21% (z 0.6) | 3/6, 5/6 | −0.34% (z −0.4) | +1.1 · +0.7 · −0.3 · −0.8 · +0.8 · −0.3 |
| RB E3 | lead backs (2,701) | +0.06% (z 0.2) | 3/6, 6/6 | −0.07% (z −0.1) | −0.3 · +0.5 · +0.1 · −0.5 · +0.6 · −0.1 |
| RB E3+s | all rows (7,630) | +1.46% (z 6.0) | 6/6, 6/6 | +1.89% (z 2.6) | +1.0 · +1.8 · +1.4 · +0.5 · +2.1 · +1.9 |
| RB E3+s | top 12 a week (1,275) | +0.56% (z 1.2) | 4/6, 5/6 | +0.07% (z 0.1) | +2.6 · +0.9 · −0.1 · −1.5 · +1.1 · +0.1 |
| RB E3+s | top 24 a week (2,425) | +0.17% (z 0.5) | 3/6, 5/6 | −0.29% (z −0.4) | +1.1 · +0.6 · −0.5 · −0.8 · +0.8 · −0.3 |
| RB E3+s | lead backs (2,701) | +0.05% (z 0.2) | 3/6, 6/6 | +0.12% (z 0.2) | −0.3 · +0.5 · −0.2 · −0.5 · +0.7 · +0.1 |
| RB E6 | all rows (7,630) | +1.15% (z 4.5) | 6/6, 6/6 | +1.20% (z 1.5) | +1.1 · +1.6 · +0.9 · +0.2 · +1.7 · +1.2 |
| RB E6 | top 12 a week (1,306) | −0.03% (z −0.1) | 3/6, 4/6 | −2.40% (z −1.4) | +3.0 · +1.4 · −0.3 · −2.3 · +0.2 · −2.4 |
| RB E6 | top 24 a week (2,445) | −0.15% (z −0.4) | 3/6, 4/6 | −1.61% (z −1.4) | +1.6 · +0.8 · −0.6 · −1.3 · +0.1 · −1.6 |
| RB E6 | lead backs (2,701) | −0.22% (z −0.6) | 3/6, 5/6 | −0.97% (z −0.9) | +0.2 · +0.6 · −0.3 · −0.9 · +0.0 · −1.0 |
| RB E6+s | all rows (7,630) | +1.25% (z 4.9) | 6/6, 6/6 | +1.17% (z 1.5) | +1.3 · +1.9 · +1.2 · +0.3 · +1.6 · +1.2 |
| RB E6+s | top 12 a week (1,306) | −0.17% (z −0.3) | 3/6, 4/6 | −2.56% (z −1.5) | +2.8 · +1.2 · −0.4 · −2.5 · +0.0 · −2.6 |
| RB E6+s | top 24 a week (2,445) | −0.29% (z −0.7) | 3/6, 3/6 | −1.58% (z −1.3) | +1.4 · +0.6 · −1.0 · −1.3 · +0.0 · −1.6 |
| RB E6+s | lead backs (2,701) | −0.34% (z −0.9) | 2/6, 5/6 | −0.86% (z −0.8) | −0.0 · +0.4 · −0.7 · −1.0 · +0.0 · −0.9 |
| WR E4 | all rows (12,918) | +2.29% (z 9.3) | 6/6, 6/6 | +2.55% (z 3.6) | +2.8 · +1.5 · +1.6 · +1.7 · +3.6 · +2.6 |
| WR E4 | top 12 a week (1,391) | +0.66% (z 1.1) | 4/6, 5/6 | +0.82% (z 0.5) | +2.0 · +2.8 · −0.7 · +0.7 · −1.6 · +0.8 |
| WR E4 | top 24 a week (2,637) | +0.86% (z 1.9) | 4/6, 6/6 | +2.30% (z 1.9) | +1.7 · +1.5 · −0.8 · +0.8 · −0.4 · +2.3 |
| WR E4+s | all rows (12,918) | +2.37% (z 9.5) | 6/6, 6/6 | +2.51% (z 3.6) | +2.9 · +1.8 · +1.6 · +1.7 · +3.7 · +2.5 |
| WR E4+s | top 12 a week (1,391) | +0.54% (z 0.9) | 4/6, 5/6 | +0.72% (z 0.4) | +1.5 · +2.9 · −0.8 · +0.4 · −1.6 · +0.7 |
| WR E4+s | top 24 a week (2,637) | +0.77% (z 1.7) | 4/6, 6/6 | +2.18% (z 1.8) | +1.6 · +1.6 · −1.1 · +0.6 · −0.3 · +2.2 |
| WR E3 | all rows (12,918) | +2.38% (z 11.1) | 6/6, 6/6 | +2.51% (z 3.9) | +2.9 · +1.5 · +1.9 · +1.8 · +3.6 · +2.5 |
| WR E3 | top 12 a week (1,335) | +1.01% (z 2.2) | 5/6, 6/6 | +1.48% (z 1.1) | +2.0 · +2.0 · −0.5 · +1.1 · +0.1 · +1.5 |
| WR E3 | top 24 a week (2,562) | +0.93% (z 2.5) | 5/6, 6/6 | +2.29% (z 2.3) | +1.4 · +0.9 · −0.5 · +0.9 · +0.5 · +2.3 |
| TE E6 | all rows (7,701) | +0.63% (z 2.8) | 6/6, 6/6 | +1.05% (z 1.8) | +1.4 · +0.1 · +0.5 · +0.4 · +0.3 · +1.1 |
| TE E6 | top 12 a week (1,269) | −0.17% (z −0.3) | 2/6, 6/6 | +0.47% (z 0.4) | +0.7 · −0.6 · −0.9 · −0.1 · −0.8 · +0.5 |
| TE E6 | top 24 a week (2,410) | +0.62% (z 1.8) | 5/6, 6/6 | +1.15% (z 1.2) | +1.2 · −0.0 · +0.6 · +0.2 · +0.6 · +1.2 |
| TE E6+s | all rows (7,701) | +0.93% (z 4.1) | 6/6, 6/6 | +1.36% (z 2.3) | +1.7 · +0.5 · +0.7 · +0.7 · +0.6 · +1.4 |
| TE E6+s | top 12 a week (1,269) | −0.25% (z −0.5) | 2/6, 5/6 | +0.45% (z 0.4) | +0.6 · −0.6 · −1.1 · −0.2 · −0.7 · +0.5 |
| TE E6+s | top 24 a week (2,410) | +0.56% (z 1.6) | 4/6, 6/6 | +1.21% (z 1.3) | +1.2 · −0.0 · +0.4 · −0.0 · +0.6 · +1.2 |
| TE E1 | all rows (7,701) | +0.70% (z 2.6) | 4/6, 6/6 | +1.18% (z 1.8) | +1.5 · −0.0 · +0.8 · +0.9 · −0.1 · +1.2 |
| TE E1 | top 12 a week (1,279) | −0.28% (z −0.5) | 3/6, 5/6 | +0.14% (z 0.1) | +0.4 · −1.8 · −0.1 · +1.0 · −1.5 · +0.1 |
| TE E1 | top 24 a week (2,423) | +0.60% (z 1.4) | 4/6, 6/6 | +1.37% (z 1.3) | +1.0 · −0.4 · +1.1 · +0.8 · −0.2 · +1.4 |

**What it says.** RB: E3/E3+s are level-to-positive on starters (top 12 +0.6%, top 24 +0.2%, lead backs +0.1%); E6/E6+s are level-to-negative (top 24 −0.3%, lead backs −0.3%) and clearly negative in 2026 (−1.6% to −2.6%). WR: every candidate gains on starters; E3 is the only one over 2 SE there (top 12 +1.01%, z 2.2; top 24 +0.93%, z 2.5), E4/E4+s +0.5% to +0.9% (z 0.9–1.9). TE: every candidate is slightly negative on the top 12 (−0.2% to −0.3%, positive in only 2–3 seasons) and positive on the top 24 (+0.6%, z 1.4–1.8): the gain is in the TE2/streamer range, not the TEs a lineup starts every week.

## 8b. Follow-up C: trailing-window shift

Named before running (`review.py trail` → `.cache/champcheck/review_trail.json`): **expanding** = every earlier graded row (Phase 4's shift); **last2** = only earlier rows inside the last two seasons (season s−2 from week w on, all of s−1, s before w); **decay1** = every earlier row, weighted median with weight 0.5^(age in seasons) (half-life one season). Same 300-row minimum, same floor at 0. Team-game clusters.

| Position, base / window | Shifted vs champion | The shift's own gain (vs unshifted) | Seasons + | 2026 | vs expanding | Under the number, all / 2026 | 2026 constant |
|---|---|---|---|---|---|---|---|
| RB E6 / expanding | +1.250% (z 4.9) | +0.104% (z 1.8) | 4/6 | −0.026% | – | 48.3% / 48.0% | −0.14 to −0.13 |
| RB E6 / last2 | +1.249% (z 4.9) | +0.103% (z 2.1) | 4/6 | −0.037% | −0.001% (z −0.0) | 49.0% / 49.2% | −0.08 to +0.00 |
| RB E6 / decay1 | +1.247% (z 4.9) | +0.101% (z 2.1) | 4/6 | −0.019% | −0.003% (z −0.2) | 49.1% / 49.2% | −0.09 to −0.03 |
| RB E3 / expanding | +1.458% (z 6.0) | +0.102% (z 2.4) | 4/6 | −0.016% | – | 49.2% / 48.9% | −0.15 to −0.13 |
| RB E3 / last2 | +1.456% (z 6.0) | +0.101% (z 2.7) | 4/6 | −0.020% | −0.001% (z −0.1) | 49.5% / 49.5% | −0.11 to −0.03 |
| RB E3 / decay1 | +1.451% (z 6.0) | +0.095% (z 2.6) | 4/6 | −0.010% | −0.007% (z −0.7) | 49.5% / 49.3% | −0.10 to −0.06 |
| RB champ / expanding | +0.021% (z 0.9) | +0.021% (z 0.9) | 3/6 | +0.000% | – | 48.1% / 46.6% | +0.00 to +0.00 |
| RB champ / last2 | +0.023% (z 1.0) | +0.023% (z 1.0) | 3/6 | +0.027% | +0.002% (z 0.3) | 48.4% / 47.3% | +0.00 to +0.11 |
| RB champ / decay1 | +0.016% (z 0.7) | +0.016% (z 0.7) | 3/6 | +0.024% | −0.005% (z −0.8) | 48.4% / 47.3% | +0.00 to +0.06 |
| WR E4 / expanding | +2.374% (z 9.5) | +0.082% (z 1.7) | 4/6 | −0.039% | – | 48.8% / 48.4% | −0.14 to −0.13 |
| WR E4 / last2 | +2.368% (z 9.4) | +0.076% (z 1.7) | 4/6 | −0.014% | −0.005% (z −0.5) | 49.3% / 49.0% | −0.07 to −0.04 |
| WR E4 / decay1 | +2.366% (z 9.5) | +0.073% (z 1.7) | 4/6 | −0.036% | −0.008% (z −0.9) | 49.3% / 48.5% | −0.12 to −0.07 |
| WR E3 / expanding | +2.497% (z 11.4) | +0.116% (z 2.5) | 5/6 | −0.027% | – | 48.8% / 47.7% | −0.17 to −0.16 |
| WR E3 / last2 | +2.494% (z 11.4) | +0.114% (z 2.8) | 5/6 | −0.003% | −0.003% (z −0.2) | 49.3% / 48.9% | −0.09 to −0.05 |
| WR E3 / decay1 | +2.485% (z 11.4) | +0.105% (z 2.6) | 5/6 | −0.024% | −0.012% (z −1.2) | 49.3% / 48.5% | −0.14 to −0.08 |
| WR champ / expanding | +0.052% (z 1.9) | +0.052% (z 1.9) | 2/6 | +0.000% | – | 48.5% / 47.3% | +0.00 to +0.00 |
| WR champ / last2 | +0.052% (z 2.0) | +0.052% (z 2.0) | 4/6 | +0.003% | +0.001% (z 0.1) | 48.9% / 48.7% | +0.00 to +0.13 |
| WR champ / decay1 | +0.045% (z 1.9) | +0.045% (z 1.9) | 2/6 | −0.007% | −0.006% (z −1.0) | 48.8% / 47.8% | +0.00 to +0.02 |
| TE E6 / expanding | +0.935% (z 4.1) | +0.307% (z 8.0) | 6/6 | +0.307% | – | 49.8% / 49.6% | −0.10 to −0.09 |
| TE E6 / last2 | +0.918% (z 4.1) | +0.290% (z 8.0) | 6/6 | +0.325% | −0.017% (z −3.8) | 50.2% / 49.8% | −0.11 to −0.09 |
| TE E6 / decay1 | +0.915% (z 4.1) | +0.288% (z 7.9) | 6/6 | +0.295% | −0.019% (z −5.1) | 50.1% / 49.6% | −0.10 to −0.08 |
| TE E1 / expanding | +1.042% (z 3.9) | +0.340% (z 8.8) | 6/6 | +0.417% | – | 50.0% / 51.7% | −0.10 to −0.09 |
| TE E1 / last2 | +1.021% (z 3.8) | +0.319% (z 8.7) | 6/6 | +0.417% | −0.021% (z −4.2) | 50.2% / 52.2% | −0.11 to −0.08 |
| TE E1 / decay1 | +1.023% (z 3.9) | +0.322% (z 8.7) | 6/6 | +0.396% | −0.019% (z −4.2) | 50.1% / 52.1% | −0.11 to −0.08 |
| TE champ / expanding | +0.009% (z 2.6) | +0.009% (z 2.6) | 2/6 | +0.000% | – | 49.1% / 50.2% | +0.00 to +0.00 |
| TE champ / last2 | +0.006% (z 1.8) | +0.006% (z 1.8) | 1/6 | +0.000% | −0.002% (z −1.7) | 49.1% / 50.2% | +0.00 to +0.00 |
| TE champ / decay1 | +0.010% (z 2.5) | +0.010% (z 2.5) | 2/6 | +0.000% | +0.001% (z 1.8) | 49.1% / 50.2% | +0.00 to +0.00 |

**What it says.** The window barely matters. At RB and WR the trailing windows are level with the expanding one (−0.001% to −0.012%, |z| ≤ 1.2) and calibrate slightly closer to 50% (49.0–49.5% under, against 48.3–49.2%); none makes the shift pass 2-SE at RB/WR (its own gain stays +0.07% to +0.12%, 4–5 of 6 seasons, 2026 −0.00% to −0.04%). At TE the expanding window is best (trailing −0.017% to −0.021%, z −3.8 to −5.1: tiny but consistent). The shift on the champion stays worth nothing at every position (+0.006% to +0.05%). **Keep the expanding window**; the shift is a TE fix, and at RB/WR it is optional (a calibration nicety worth +0.1%, not a 2-SE gain).

## 8c. Follow-up D: the midweek replay

**How.** 2026 Weeks 8–11, `now` = Wednesday 16:10 UTC (the regular build after the waiver run). Two states against the Sunday-morning build of section 5: **Wed, no report**: the week's nflverse report removed from both the store's facts and the champion's rows (`live_replay.no_report`, `champion_rows_midweek`): every row has `a_report_final` = 0 and every report column null (checked: 0 rows listed); **Wed + statuses**: the same, plus synthetic Sleeper statuses (Out/Doubtful/Questionable, a hashed half of the players the final report later listed: 18–36 a week) through the status-merged path (`fs_live.fast_rows`, champion rows with `sleeper_players`; Sleeper's projection read from the cache). RB is E6 (E3 cannot be replayed: section 5). Same exports and graded rows as section 5 (RB 298, WR 517, TE 336). `live_replay.py midweek 2026 8 11`, `live_score.py midweek 2026 8 11` → `.cache/champcheck/live/midweek_score_2026.json`.

| Position, number | MAE Sun / Wed / Wed+st | Move from Sunday, mean / max: Wed | Wed+st | Gain on the champion Sun → Wed → Wed+st | Extra loss over the champion's, Wed (z) | Wed+st (z) |
|---|---|---|---|---|---|---|
| RB champ | 4.911 / 5.014 / 4.964 | 0.35 / 9.00 | 0.27 / 8.95 | – | – | – |
| RB L2 | 4.942 / 4.975 / 4.972 | 0.37 / 2.25 | 0.21 / 3.23 | −0.62% → +0.77% → −0.16% | −0.069 (−2.0) | −0.023 (−0.9) |
| RB M1 | 5.011 / 5.003 / 5.011 | 0.40 / 3.16 | 0.16 / 3.82 | −2.03% → +0.22% → −0.94% | −0.111 (−2.6) | −0.053 (−2.0) |
| RB E6 | 4.894 / 4.938 / 4.920 | 0.34 / 4.79 | 0.20 / 5.33 | +0.36% → +1.51% → +0.88% | −0.058 (−2.3) | −0.026 (−1.6) |
| RB E6+s | 4.893 / 4.940 / 4.923 | 0.33 / 4.79 | 0.20 / 5.33 | +0.37% → +1.47% → +0.83% | −0.055 (−2.3) | −0.023 (−1.4) |
| WR champ | 4.689 / 4.715 / 4.715 | 0.19 / 3.26 | 0.15 / 1.61 | – | – | – |
| WR L2 | 4.584 / 4.583 / 4.600 | 0.32 / 1.92 | 0.14 / 1.43 | +2.24% → +2.81% → +2.43% | −0.028 (−1.6) | −0.010 (−0.9) |
| WR M1 | 4.616 / 4.686 / 4.619 | 0.68 / 2.59 | 0.09 / 1.55 | +1.55% → +0.63% → +2.03% | +0.043 (+1.1) | −0.023 (−2.0) |
| WR E4 | 4.582 / 4.601 / 4.590 | 0.45 / 1.69 | 0.10 / 1.49 | +2.28% → +2.43% → +2.64% | −0.008 (−0.3) | −0.018 (−1.8) |
| WR E4+s | 4.586 / 4.598 / 4.597 | 0.45 / 1.69 | 0.10 / 1.49 | +2.18% → +2.49% → +2.50% | −0.015 (−0.6) | −0.016 (−1.6) |
| TE champ | 2.694 / 2.678 / 2.694 | 0.11 / 2.39 | 0.08 / 1.99 | – | – | – |
| TE L2 | 2.700 / 2.735 / 2.703 | 0.17 / 0.84 | 0.08 / 1.02 | −0.19% → −2.11% → −0.35% | +0.051 (+3.5) | +0.004 (+0.5) |
| TE M1 | 2.710 / 2.765 / 2.715 | 0.21 / 0.71 | 0.02 / 0.59 | −0.59% → −3.24% → −0.79% | +0.071 (+3.3) | +0.005 (+0.6) |
| TE E6 | 2.683 / 2.708 / 2.689 | 0.13 / 1.03 | 0.06 / 1.17 | +0.41% → −1.11% → +0.19% | +0.041 (+3.5) | +0.006 (+1.1) |
| TE E6+s | 2.666 / 2.687 / 2.672 | 0.13 / 1.03 | 0.05 / 1.17 | +1.05% → −0.35% → +0.81% | +0.038 (+3.2) | +0.006 (+1.1) |

Extra loss = (candidate's Wednesday error − its Sunday error) − (the champion's), per row, clustered by team-week; + = the candidate degrades more than the champion.

**What it says, plainly.**
- **RB and WR: the candidates do not degrade more than the champion midweek; they degrade less.** With no report the champion loses 0.10 points of MAE at RB (its largest single move is 9 points: a player the Sunday report ruled out) against 0.04 for E6/E6+s; E6+s's gain on the champion grows from +0.4% (Sunday) to +1.5% (Wednesday). WR: champion +0.026, E4+s +0.012; the gain stays +2.2% to +2.5%. With statuses both sides come most of the way back.
- **TE: the candidates degrade more.** With no report E6+s loses 0.021 points of MAE while the champion gains 0.016 (z +3.2 for the difference; L2 and M1 alike), and E6+s's gain on the champion falls from +1.05% to −0.35%. With statuses it is back to +0.8% (difference z +1.1). TE's members lean on the report columns more than the champion does; on a Wednesday build without statuses TE E6+s is no better than the champion.
- Four weeks of one season; the TE effect is about 0.02 points a row. The live board always has Sleeper's statuses, so the Wed+statuses column is the realistic midweek state; the no-report column is the floor.

## 8d. Follow-up E: rolling-origin later weeks, 2021–26

**Two faults found in section 6's next-week rows, fixed here.** (1) `Facts.truncated(season, w)` drops every record of week w + 1, including its schedule, so the store's team, opponent and game columns of the next-week rows were **all empty** (0% non-null; the Sunday rows have 92–100%); the champion still had the lines through its legacy columns. (2) Those legacy columns were the champion's week w + 1 rows from the full cache, which already include week w's game. Section 6's table is therefore not usable; this section replaces it.

**How (named before scoring).** Every build week w = 2..16 of 2021–26 (90 builds, `live_replay.py later`, 12–36 s each). Week w + 1's rows: `fs_live.next_week_rows` on `next_facts` = the facts truncated at w plus week w + 1's schedule, play callers and bios (lines are posted a week ahead); the store columns come from these rows (point-in-time; the opponent's columns as of w). The champion's legacy columns are week w's own (the Sunday row, from the store), with week w + 1's game: implied, li, spread, total, rest and weather from w + 1; the opponent's points allowed to the position as of w (from week w's rows that faced him; his w + 1 value if he was on bye); the x-implied products rescaled by the implied ratio; `vol` and the QB inputs kept from week w (as `later_weeks.neutral_row` keeps them). This is the research's "own direct" (`reports/research_later_weeks.md`). Neutral = `fs_live.neutral` on week w's row. Next week = the members on that row; weeks w + 2 .. w + 5 = (next + neutral) / 2, graded where he played for the same team (≤ Week 17). Members fitted before each w exactly as the walk-forward (`review.py later export`: L2 weekly, M1 at its block's refit, champion); shift constant as of w. The champion is scored through the same path. Paired, clustered by target team-week, seasons at equal weight. 89% of next-week rows have a week-w row (the rest were on bye or new in week w, and are left out). `review.py later score` → `.cache/champcheck/review_later.json`.

| Position, view | Candidate vs champion | Seasons + | 2026 | 2021 · 22 · 23 · 24 · 25 · 26 (%) | Rows |
|---|---|---|---|---|---|
| RB next week: E6 | +0.97% (z 3.5) | 6/6 | +1.20% (z 1.5) | +1.3 · +0.6 · +0.9 · +0.7 · +1.1 · +1.2 | 6,010 |
| RB next week: E6+s | +1.00% (z 3.5) | 6/6 | +1.02% (z 1.2) | +1.4 · +0.7 · +1.2 · +0.7 · +1.0 · +1.0 | 6,010 |
| RB next week: E6+s, w + 1 legacy (leaks week w) | +0.04% (z 0.1) | 3/6 | −0.06% (z −0.1) | +0.9 · −0.7 · +0.9 · −1.6 · +0.8 · −0.1 | 6,010 |
| RB weeks w + 2..w + 5: E6 | +1.83% (z 8.8) | 6/6 | +2.99% (z 5.4) | +2.9 · +1.0 · +0.7 · +1.1 · +1.9 · +3.0 | 16,654 |
| RB weeks w + 2..w + 5: E6+s | +1.77% (z 8.5) | 6/6 | +2.62% (z 4.8) | +3.1 · +0.9 · +1.0 · +0.9 · +1.8 · +2.6 | 16,654 |
| RB weeks w + 2..w + 5: E6+s, w + 1 legacy (leaks week w) | +0.94% (z 4.3) | 5/6 | +2.19% (z 3.8) | +1.9 · −0.2 · +0.1 · +0.1 · +1.1 · +2.2 | 16,654 |
| RB weeks w + 2..w + 5: E6+s, next week held flat | +1.86% (z 8.2) | 6/6 | +3.09% (z 5.0) | +3.0 · +0.9 · +0.9 · +0.9 · +2.0 · +3.1 | 16,654 |
| RB week w + 2: E6+s | +1.68% (z 6.2) | 6/6 | +1.08% (z 1.5) | +3.3 · +1.2 · +1.2 · +1.4 · +1.7 · +1.1 | 4,910 |
| WR next week: E4 | +1.67% (z 5.7) | 6/6 | +1.91% (z 2.2) | +1.9 · +2.2 · +0.7 · +1.4 · +1.9 · +1.9 | 10,201 |
| WR next week: E4+s | +1.85% (z 6.4) | 6/6 | +2.03% (z 2.4) | +2.1 · +2.3 · +1.1 · +1.4 · +2.2 · +2.0 | 10,201 |
| WR next week: E4+s, w + 1 legacy (leaks week w) | +0.63% (z 2.0) | 3/6 | +1.97% (z 2.0) | +1.6 · −0.0 · −0.4 · −0.5 · +1.0 · +2.0 | 10,201 |
| WR weeks w + 2..w + 5: E4 | +2.09% (z 8.4) | 6/6 | +2.56% (z 3.2) | +2.0 · +2.1 · +1.8 · +1.5 · +2.6 · +2.6 | 28,390 |
| WR weeks w + 2..w + 5: E4+s | +2.18% (z 8.8) | 6/6 | +2.55% (z 3.3) | +2.1 · +2.2 · +2.0 · +1.5 · +2.8 · +2.5 | 28,390 |
| WR weeks w + 2..w + 5: E4+s, w + 1 legacy (leaks week w) | +1.43% (z 5.8) | 6/6 | +2.00% (z 2.6) | +1.2 · +1.5 · +1.2 · +0.8 · +2.0 · +2.0 | 28,390 |
| WR weeks w + 2..w + 5: E4+s, next week held flat | +1.95% (z 7.4) | 6/6 | +2.19% (z 2.6) | +2.0 · +2.0 · +1.6 · +1.4 · +2.6 · +2.2 | 28,390 |
| WR week w + 2: E4+s | +2.45% (z 8.2) | 6/6 | +3.33% (z 3.9) | +2.7 · +1.8 · +2.5 · +1.8 · +2.6 · +3.3 | 8,359 |
| TE next week: E6 | +0.43% (z 1.7) | 5/6 | +0.58% (z 0.9) | +0.8 · +0.4 · +1.0 · +0.2 · −0.3 · +0.6 | 6,091 |
| TE next week: E6+s | +0.66% (z 2.6) | 5/6 | +0.73% (z 1.1) | +1.0 · +0.7 · +1.2 · +0.5 · −0.1 · +0.7 | 6,091 |
| TE next week: E6+s, w + 1 legacy (leaks week w) | −0.63% (z −2.2) | 1/6 | −0.78% (z −1.0) | +0.4 · −0.6 · −0.7 · −1.4 · −0.7 · −0.8 | 6,091 |
| TE weeks w + 2..w + 5: E6 | +0.91% (z 4.5) | 6/6 | +0.21% (z 0.3) | +1.1 · +0.8 · +0.9 · +1.6 · +0.8 · +0.2 | 17,047 |
| TE weeks w + 2..w + 5: E6+s | +1.08% (z 5.4) | 6/6 | +0.30% (z 0.5) | +1.4 · +1.2 · +1.0 · +1.7 · +1.0 · +0.3 | 17,047 |
| TE weeks w + 2..w + 5: E6+s, w + 1 legacy (leaks week w) | +0.61% (z 3.0) | 5/6 | −0.00% (z −0.0) | +0.9 · +0.8 · +0.4 · +1.1 · +0.4 · −0.0 | 17,047 |
| TE weeks w + 2..w + 5: E6+s, next week held flat | +1.18% (z 5.3) | 6/6 | +0.49% (z 0.7) | +1.5 · +1.3 · +1.1 · +1.7 · +1.0 · +0.5 | 17,047 |
| TE week w + 2: E6+s | +0.99% (z 4.0) | 5/6 | −0.18% (z −0.2) | +1.4 · +0.8 · +1.0 · +1.9 · +1.0 · −0.2 | 5,005 |

**Review corrections (6 Dec 2026, Phase 5 review).** `review.later_export` stored each week's shift as `const[k][0]`, the shift of the week's first row; where that row had no candidate number the stored shift was 0 instead of the week's real constant (about −0.1). This affects 49 position-weeks over 2021–26 (RB 13, WR 27, TE 9; in 2026 TE Weeks 6–9 and WR Week 4), so the "+s" rows above are slightly off. Corrected: next week RB +1.04%, WR +1.83%, TE +0.74% (z 2.93); weeks w + 2..w + 5 RB +1.80%, WR +2.20%, TE +1.12%. No conclusion changes (TE next week now passes the 2-SE path more clearly). The Phase 5 exports use the real constant (`reports/foundation_wirein.md`).

Starters (each origin's top 24 RB / 36 WR / 12 TE by either next-week number), E+s vs the champion: RB next week +0.22% (z 0.5; 2026 −1.3%), later +1.69% (z 5.1); WR next +0.32% (z 0.7), later +1.33% (z 3.8); TE next +0.48% (z 1.0), later +0.85% (z 2.3).

**What it says.** Built point-in-time, the candidates beat the champion a week and more ahead at every position: next week RB +1.0% (z 3.5), WR +1.9% (z 6.4), TE +0.7% (z 2.6); weeks w + 2..w + 5 RB +1.8% (z 8.5), WR +2.2% (z 8.8), TE +1.1% (z 5.4), each won in 5–6 of 6 seasons. All but TE next week (+0.66%, 2-SE but just over the 0.5% floor; TE w + 2 in 2026 −0.2%) pass the 2-SE path cleanly. **Section 6's "TE is worse a week ahead" was an artifact of the empty game columns and the leaked legacy** (with the leaked legacy TE is −0.6% next week here too). Among starters the gain a week ahead is small (+0.2% to +0.5%, z < 1; RB 2026 −1.3%) and grows further out (+0.9% to +1.7%). Caveats: the champion here is own_model on the same rows, not the board's `later_weeks` path itself (which builds next week from matrix rows); `vol` and the QB inputs are week w's; 11% of rows (bye or new in week w) are not tested.

## 9. Recommendation (updated after the review, 6 Dec 2026)

- **WR: switch everything to E4+s** (this week, next week, later weeks, rest of season). +2.37% on the champion (z 9.5, 6/6), positive on starters (top 24 +0.77%), level with E3, no worse midweek than the champion (Wednesday +2.5%), and +1.9% next week / +2.2% later weeks rolling origin, every season. E3 is better on starters (top 12 +1.0%, z 2.2) but needs eight models and per-player state and was not replayed: not worth it now. The shift is optional at WR (+0.08%, z 1.7, does not pass 2-SE on its own); keep it for calibration.
- **RB: do not switch this week's numbers to E6+s.** Its gain is in backups; on the backs a lineup turns on it is level to worse (top 24 −0.29%, lead backs −0.34%, 2026 −1.6% to −2.6%). Two choices for this week: **E3+s** (level-to-positive on starters: top 12 +0.56%, lead backs +0.05%; +1.46% overall), only if the owner accepts the Phase 5 cost (nine models, per-player state, and a live replay first); otherwise **keep the champion this week**. **For later weeks and rest of season, E6+s is clearly better** (weeks w + 2..w + 5 +1.8%, z 8.5, every season, starters +1.7%); next week it is +1.0% overall but only +0.2% on starters (2026 −1.3%), so next week follows this week's choice. Midweek E6+s holds up better than the champion.
- **TE: switch everything to E6+s, on the sound-and-not-harmful path.** Rolling origin it is better a week ahead (+0.66%, z 2.6) and further out (+1.08%, z 5.4, 6/6): the earlier "worse a week ahead" was an artifact. This week +0.93% overall, but the gain is in TEs under 6 points (top 12 −0.25%, z −0.5; QB-change 2026 −2.85%, z −1.1), and on a Wednesday build without statuses it falls to −0.35% (with statuses +0.8%). Every z stays ≥ −1.1 and the shift is a real calibration fix (+0.31%, z 8.0), so the sound path holds; it should get the four-graded-week full check with the top-12, QB-change and midweek views. The fallback "shift on the champion" is worth nothing (+0.009%): if the owner wants caution, the alternative is nothing, not that.
- **QB: keep the champion.**
- **Mean:** `mean_pts` = max(**unshifted** candidate + the champion's mean − median for the row, 0); the shift applies to the median only. At RB this follows whichever median is chosen.
- **Shift window:** keep the expanding window (trailing windows are level at RB/WR and slightly worse at TE).

## 10. Reproduce

- Status and resume: `reports/foundation_status.md`, Phase 4.
- Rebuild: `python3 scripts/dev/bakeoff/champcheck.py store 2026` (after `features_store.py build 2026 --root .cache/champcheck/fstore`); `.cache/venv/bin/python scripts/dev/bakeoff/champcheck.py mat`; `... refit <POS>`; `... same`.
- Paths, views, calibration, mean: `.cache/venv/bin/python scripts/dev/bakeoff/champcheck.py analyse` → `.cache/champcheck/analysis.json`.
- Live: `PYTHONPATH=.cache/champcheck/nonumpy python3 scripts/dev/bakeoff/live_replay.py rows 2026 8 11` and `... next 2026 8 10`; `.cache/venv/bin/python scripts/dev/bakeoff/export_live.py 2026 8 11`; `PYTHONPATH=.cache/champcheck/nonumpy python3 scripts/dev/bakeoff/live_score.py 2026 8 11` and `... next 2026 8 10`.
- Review follow-up: `.cache/venv/bin/python scripts/dev/bakeoff/review.py subsets` (8a), `... review.py trail` (8c); midweek `PYTHONPATH=.cache/champcheck/nonumpy python3 scripts/dev/bakeoff/live_replay.py midweek 2026 8 11` then `... live_score.py midweek 2026 8 11` (8c); later weeks `PYTHONPATH=.cache/champcheck/nonumpy python3 scripts/dev/bakeoff/live_replay.py later 2026,2025,2024,2023,2022,2021` (rows, ~45 min), `.cache/venv/bin/python scripts/dev/bakeoff/review.py later export RB` (and WR, TE; ~30 min each), `... review.py later score` (8d). All restartable.
- Tests: `python3 -m unittest tests.test_bakeoff_live` (the scorer's tests run with numpy hidden; the walk-forward tests skip).
