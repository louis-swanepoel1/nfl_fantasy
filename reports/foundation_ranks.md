# Ranks test: what expert ranks add on top of the new blends (RB, TE; 6 Dec 2026)

**Question (owner):** "Test the ranks as a blend input at RB and TE." The bake-off found rank-free blends that beat the rank-free champion: RB E3 +1.36%, TE E6 +0.63%. How much would the dated FantasyPros ranks add on top of them?

This is a test only. Nothing is adopted, and the feature store's banned-input guard is unchanged: the rank columns live only in `.cache/bakeoff_ranks/`, built by `scripts/dev/bakeoff/ranks/feats.py`.

## The plain answer

- **Yes, the ranks add more than 2 SE on top of both blends, but only in two of the four registered forms.**
  - **R3, a small rank-only member added to the blend**, adds the most. RB +0.69% (z 3.3, 6 of 6 seasons). TE +0.98% (z 8.2, 6 of 6).
  - **R2, the linear and tree members refitted with the rank columns**, adds about half as much. RB +0.45% (z 3.8, 6/6). TE +0.43% (z 5.8, 6/6).
  - **R1 (ranks in the stack layer) and R4 (a residual fix on the ranks) add nothing.** Each is level with or worse than its own rank-free reference.
- **In points:** R3 takes about 0.03 points a player-game off the error at both positions. RB's error is about 4.9 and TE's about 3.1.
- **2026 alone is weaker at RB.** R3 RB 2026 is +0.13% (z 0.3), level. TE 2026 is +0.99% (z 3.3).
- **Freshness is most of it.** If the rank must be at least 3 days old, R3's gain at RB falls from +0.69% to −0.05%, and at TE from +0.98% to +0.51%. In practice that means last week's ranks: the weekly scrape lands on Friday.
- **RB against the matrix:** E3 trails it by 0.70% (z −1.5). With R3 it is +0.15% (z 0.4), so the gap closes. R2 halves it (−0.26%).
- The bake-off's removal note put the cost of dropping the ranks from the old model at RB 1.95% and TE 1.52%. The new blends win back part of that without ranks, and R3 adds on top: R3 is +2.04% (RB) and +1.60% (TE) against the champion.

## Protocol

- **Rows:** exactly the bake-off's. `in_champ` = 1, played, points not null, Weeks 2–18 of 2021–26 (2026 to Week 11): RB 7,630, TE 7,701.
- **Rolling origin.** Every number for week w is fitted on rows before w. The members keep their own refit schedule: L2 and the rank-only member weekly, M1 every 4 weeks. Stack weights and residual fits are refitted weekly.
- **Tuning on earlier data only.** The refitted members reuse, season by season, the settings the rank-free member chose from earlier seasons.
- **Scoring:** d = |rank-free winner miss| − |variant miss| per row. Each season gets its mean and an SE clustered by team-game. The pooled figure weights the seasons equally. The tables also give z clustered by game, the bake-off's own clustering; it is never more than 0.2 different. "Won or tied" counts seasons with z ≥ −1.
- **Registry:** `scripts/dev/bakeoff/ranks/registry.json`, committed before any variant was fitted (commit 96bb5f7). Additions made after seeing results are listed there under `second_wave` and marked here.

### The rank columns (the removed live inputs, same definitions)

- **Weekly and rest-of-season:** log rank within position (capped), its square, 1/rank, and a "not on the page" flag.
- **Preseason:** log rank, the "not on the page" flag, and log rank faded by games played.
- **RB only:** `om_rb_esh`, his share of his team's backs' 1/weekly rank.
- **"No usable scrape":** one flag per kind.
- **Point-in-time rule:** each row reads the latest scrape dated strictly before his game's date, within `ecr_hist.MAX_AGE`. A row with no such scrape gets nulls and the flag, never a later scrape. `tests/test_bakeoff_ranks.py` proves this on synthetic scrapes:
  - a scrape dated on game day is never used;
  - nor is one dated after it;
  - the forced 3-day age picks the older scrape.

### Coverage (share of graded rows)

| Season | RB weekly rank | RB ROS | RB preseason | TE weekly rank | TE ROS | TE preseason |
|---|---|---|---|---|---|---|
| 2021 | 95.9% | 92.1% | 90.2% | 94.2% | 65.6% | 72.1% |
| 2022 | 97.6% | 92.9% | 92.6% | 96.9% | 90.5% | 69.5% |
| 2023 | 96.6% | 96.0% | 94.6% | 98.1% | 95.3% | 71.9% |
| 2024 | 97.4% | 98.5% | 97.8% | 97.0% | 95.2% | 80.9% |
| 2025 | 96.2% | 89.3% | 91.2% | 95.4% | 65.0% | 66.8% |
| 2026 | 96.7% | 88.0% | 94.1% | 99.3% | 60.4% | 66.7% |

- A weekly scrape exists for 99.5–100% of rows. The rest of each weekly column is players with a scrape but not on the page.
- About 250 rows per position (3%) have no weekly rank at all.

## Control

The harness rebuilds each stored winner from its stored members: RB E3's three context stacks, with members from E3's stored list, and TE E6's plain average. The rebuilt numbers equal the stored ones on every row: largest difference 0.0, 0 rows different. Re-scoring the stored winner gives exactly the bake-off's own figures (RB +1.3568%, TE +0.6294%; difference 0). The winner scored against itself gives 0. Files: `.cache/bakeoff_ranks/control_{RB,TE}.json`.

## Variants

- **R1:** the winner's stack layer with a free intercept and free coefficients on the rank columns. RB uses E3's six context stacks. TE has no stack, so E6's three members are put in one LAD stack. **R1-0** is the same stack with the intercept only; R1 against R1-0 is the rank part.
- **R2:** L2 and M1 refitted with the rank columns added to the store's columns, then the same recipe.
  - TE: (champion + L2r + M1r) / 3.
  - RB: E3 with M1 → M1r, and A3, A4 and H3 rebuilt on L2r, since they are built on L2's residuals. L5, L3, H1 and H5 are rank-free fits of their own and stay as they were.
- **R3:** a rank-only member, refitted weekly: a median fit of points on a spline in weekly log rank, plus the not-ranked flag (RB also `om_rb_esh`).
  - RB: E3 with it as a sixth member.
  - TE: an average of four.
  - Rows with no weekly scrape read the mean of the other members there, so those rows are unchanged.
- **R4:** the winner plus a weekly walk-forward median fit of its residual on the rank columns. **R4-0** is the intercept only, a walk-forward median shift; R4 against R4-0 is the rank part.
- **Second wave** (after first results):
  - R2s and R3s: R2 and R3 with R4-0's shift, scored against R4-0, to separate rank content from calibration.
  - R3.age3: R3 with ranks at least 3 days old.
  - R3.noesh (RB): R3 without the backfield share.

## RB (winner E3)

| Variant | vs E3 | z (game) | Won or tied | 2026 | vs champion | Rows with a weekly rank | Rows without (n 248) |
|---|---|---|---|---|---|---|---|
| R1 | −0.40% (z −1.4) | −1.2 | 4/6 | −0.06% (z −0.2) | +0.96% (z 2.6) | −0.10% (z −0.5) | −26.7% (z −1.5) |
| R1-0 (ref.) | +0.17% (z 3.4) | 3.4 | 5/6 | +0.01% | +1.53% (z 6.3) | +0.13% | +2.74% |
| **R2** | **+0.45% (z 3.8)** | 3.8 | 6/6 | +0.30% (z 1.0) | +1.80% (z 6.4) | +0.43% (z 3.7) | +1.65% (z 1.0) |
| **R3** | **+0.69% (z 3.3)** | 3.2 | 6/6 | +0.13% (z 0.3) | +2.04% (z 6.6) | +0.70% (z 3.4) | +0.49% (z 0.2) |
| R4 | −0.12% (z −0.8) | −0.7 | 4/6 | −0.07% (z −0.3) | +1.24% (z 4.3) | −0.14% | +1.45% |
| R4-0 (ref.) | +0.09% (z 2.3) | 2.3 | 6/6 | −0.02% | +1.45% (z 6.0) | +0.06% | +1.99% |
| R3.age3 (2nd wave) | −0.05% (z −0.7) | −0.7 | 5/6 | −0.01% | +1.31% (z 5.3) | −0.02% | −1.69% |
| R3.noesh (2nd wave) | +0.66% (z 3.3) | 3.2 | 6/6 | +0.19% (z 0.4) | +2.01% (z 6.6) | +0.67% | +0.77% |

Per season, against E3 (%, z):

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| R1 | −0.05 (−0.1) | −1.87 (−1.3) | +0.38 (+0.6) | +0.01 (0.0) | −0.82 (−2.2) | −0.06 (−0.2) |
| R2 | +0.68 (+2.5) | +0.77 (+2.4) | +0.32 (+1.0) | +0.29 (+1.0) | +0.31 (+1.3) | +0.30 (+1.0) |
| R3 | +1.51 (+2.5) | +0.76 (+1.4) | +0.53 (+1.0) | +0.77 (+1.7) | +0.38 (+1.0) | +0.13 (+0.3) |
| R4 | −0.56 (−1.0) | +0.23 (+0.6) | +0.08 (+0.2) | +0.03 (+0.1) | −0.34 (−1.3) | −0.07 (−0.3) |

**Views (against E3):**

| View | R2 | R3 | R4 | R1 |
|---|---|---|---|---|
| Starters (lead back, n 2,701) | −0.09% (z −0.7) | +0.21% (z 0.8) | −0.59% (z −2.3) | −0.81% (z −2.7) |
| Backups (not the lead, n 4,929) | **+0.99% (z 5.0)** | **+1.18% (z 3.6)** | +0.35% (z 2.1) | +0.01% |
| Returners (n 928) | +0.76% (z 1.1) | −0.49% (z −0.4) | +1.36% (z 2.7) | +1.12% (z 1.6) |
| Teammate out (n 2,216) | +0.34% (z 1.5) | +0.79% (z 1.9) | −0.13% | −0.39% |
| QB change (n 786) | +1.20% (z 2.9) | +1.10% (z 1.5) | +0.82% (z 1.6) | +0.45% |

- The gain is in the backups. That matches the old finding: the RB gap was the ordering of backups, and the experts' view of the backfield fixed part of it. Starters are level.
- **Against the matrix** (rows with one; + = better than the matrix): E3 −0.70% (z −1.5). R3 +0.15% (z 0.4), R3.noesh +0.08%, R2 −0.26% (z −0.6), R4 −0.83%, R1 −1.16%.

## TE (winner E6)

| Variant | vs E6 | z (game) | Won or tied | 2026 | vs champion | Rows with a weekly rank | Rows without (n 259) |
|---|---|---|---|---|---|---|---|
| R1 | −0.00% (z 0.0) | 0.0 | 4/6 | −0.46% (z −1.2) | +0.63% (z 2.3) | +0.08% (z 0.4) | −5.78% (z −1.3) |
| R1-0 (ref.) | +0.26% (z 4.1) | 4.1 | 6/6 | −0.01% | +0.89% (z 4.5) | +0.24% | +2.41% |
| **R2** | **+0.43% (z 5.8)** | 5.7 | 6/6 | +0.73% (z 3.5) | +1.05% (z 4.6) | +0.44% (z 6.1) | −0.48% |
| **R3** | **+0.98% (z 8.2)** | 8.2 | 6/6 | +0.99% (z 3.3) | +1.60% (z 6.2) | +0.99% (z 8.3) | +1.85% (z 1.5) |
| R4 | +0.28% (z 1.8) | 1.8 | 6/6 | +0.13% (z 0.3) | +0.91% (z 3.3) | +0.26% | +0.42% |
| R4-0 (ref.) | +0.29% (z 7.8) | 7.8 | 6/6 | +0.29% (z 3.0) | +0.92% (z 4.1) | +0.26% | +2.42% |
| R3.age3 (2nd wave) | +0.51% (z 3.1) | 3.0 | 6/6 | +0.46% (z 1.0) | +1.14% (z 4.1) | +0.57% | −1.96% |

Per season, against E6 (%, z):

| Variant | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| R1 | +0.23 (+0.4) | −1.44 (−1.8) | +0.57 (+1.4) | +0.96 (+2.5) | +0.11 (+0.3) | −0.46 (−1.2) |
| R2 | +0.53 (+3.8) | +0.44 (+2.7) | +0.43 (+2.4) | +0.21 (+1.1) | +0.21 (+1.1) | +0.73 (+3.5) |
| R3 | +1.29 (+4.3) | +0.76 (+2.6) | +0.98 (+3.5) | +1.11 (+3.7) | +0.72 (+2.6) | +0.99 (+3.3) |
| R4 | +0.44 (+1.3) | −0.03 (−0.1) | +0.32 (+1.0) | +0.88 (+2.1) | −0.06 (−0.2) | +0.13 (+0.3) |

**Views (against E6):**

| View | R2 | R3 | R4 | R1 |
|---|---|---|---|---|
| Starters (lead, n 2,729) | +0.33% (z 3.3) | +0.57% (z 3.9) | −0.30% | −0.67% (z −2.2) |
| Not the lead (n 4,972) | +0.56% (z 4.8) | +1.50% (z 7.5) | +1.02% (z 6.4) | +0.85% (z 3.7) |
| Returners (n 1,757) | +1.00% (z 3.9) | +2.33% (z 5.1) | +1.78% (z 5.0) | +1.64% (z 3.5) |
| Teammate out (n 2,315) | +0.46% (z 3.0) | +0.73% (z 3.1) | +0.24% | −0.18% |
| QB change (n 633) | +1.07% (z 3.4) | +1.14% (z 2.2) | +1.48% (z 2.6) | +1.22% (z 1.4) |

At TE, R3 gains in every view, starters included.

## Which part carries the gain

| Check | RB | TE |
|---|---|---|
| R3 vs R4-0, both with the same median shift (R3s; rank part net of calibration) | +0.70% (z 3.3) | +0.88% (z 7.4) |
| R2 vs R4-0, the same (R2s) | +0.48% (z 4.1) | +0.40% (z 5.4) |
| Member L2r vs L2 | +0.43% (z 8.0) | +0.22% (z 4.7) |
| Member M1r vs M1 | +0.70% (z 2.9) | +0.94% (z 4.8) |
| R3 without the backfield share vs R3 | −0.02% (z −0.6) | — |
| R4 weekly only / ROS only / preseason only / backfield share only vs R4-0 | −0.02 / −0.05 / −0.18 / +0.17% | +0.05 / −0.05 / +0.01 / — |
| R1 weekly only vs R1-0 | −0.26% (z −1.3) | −0.06% (z −0.4) |

- **The weekly rank carries it.** R3 reads only the weekly rank (and at RB the backfield share), and beats R2, which reads every rank column. Dropping the backfield share from R3 changes nothing (−0.02%): the share adds nothing once the weekly rank is in a member of its own.
- ROS and preseason ranks show nothing anywhere they were tested alone. That was only inside R4, which finds nothing with any rank.
- **Why R1 and R4 fail and R3 works.** R3 pulls each player part of the way toward the number his rank implies; it acts like a shrinkage toward the experts' level. A linear residual fit on rank columns (R4) can't do that, because it cannot see the blend's own number. The free stack terms (R1) overfit the rare "no scrape" rows (−27% and −6% on those 250 rows).
- **The calibration part is separate.** A plain walk-forward median shift (R4-0) gains RB +0.09% (z 2.3) and TE +0.29% (z 7.8) on its own. This is the "blends sit above the median" flaw that Phase 4 is fixing. The rank figures above are net of it (R2s, R3s).

## Freshness

The live scrape can be a few days old. With every rank forced to be at least 3 days old (dated on or before game day − 3):

| | RB | TE |
|---|---|---|
| R3 fresh vs E3 / E6 | +0.69% (z 3.3) | +0.98% (z 8.2) |
| R3, ranks at least 3 days old | −0.05% (z −0.7) | +0.51% (z 3.1) |
| Loss from staleness (R3.age3 vs R3) | −0.74% (z −3.8) | −0.47% (z −3.4) |
| R4 aged vs R4-0 | −0.33% (z −2.3) | −0.10% |
| R1 aged vs R1-0 | −5.79% (z −4.9) | −0.50% (z −2.4) |

- Weekly scrapes land on Friday, so "3 days old" in practice means the previous week's ranks for a Sunday game. The ranked share also drops from about 97% to 86–91%.
- At RB the whole gain depends on the week's own Friday ranks. At TE about half survives a week's delay.
- A live build would need the current week's scrape before kickoff to get these numbers.

## Anything suspicious

- **R1's unpenalised stack terms blow up on the rows without a weekly scrape** (RB −27%, TE −6% on about 250 rows). Those rows are rare in training, so their flag's coefficient is barely determined. That is a design weakness of R1, not a leak. On the rows with a rank R1 is still level or worse.
- **RB's gain is front-loaded.** R3: 2021 +1.51%, then +0.4–0.8%, and 2026 +0.13% (z 0.3). R2 is steadier (+0.3% each of the last four seasons). TE holds every season.
- **Every gain is well under the bake-off's 5% leak line.** The point-in-time rule is enforced in one place (`ecr_hist.ECR.scrape`, strictly before), and the tests break if it isn't.
- **The git-history scrapes (2024–26) are dated by the later of scrape and commit**, as in the live model. A scrape that was published late would count from when it appeared.
- **R3's extra member is rank-specific, not a "more members" effect.** In the bake-off, E1 (five members) was only 0.07% better than E6 (three) at TE.
- R3's knots and penalty were fixed in the registry, not tuned.

## What this does not decide

- Whether to bring ranks back is the owner's call (rule of 5 Dec). This only says what they would add.
- **If ranks did return, R3 is the shape that works:** one small rank-only member in the blend. Its value depends on a fresh weekly scrape; without one it is level at RB.
- **Not run:**
  - R3 on top of a shifted or weekly-tree blend (Phase 4's work);
  - R2 with ROS and preseason dropped;
  - the members' own rank columns tuned separately;
  - an age-3 version of R2.

## Reproduce

- `scripts/dev/bakeoff/ranks/go.sh`: columns, controls, members, variants, tables. It is resumable; units on disk are skipped.
- Outputs: `.cache/bakeoff_ranks/` (units per variant, `control_*.json`, `tables.md`, `results.json`, `masks_*.npz`).
- Tests: `python3 -m unittest tests.test_bakeoff_ranks`. 10 tests; 3 are skipped with numpy hidden.

## Review corrections (6 Dec 2026, independent review)

Every headline number was recomputed and matches. No row of 15,331 uses a scrape dated on or after its game day (48 rows checked by hand). The form of R3 was registered before any fit. These points correct or add to the text above.

**Freshness (corrects the section above).** The "at least 3 days old" run is not a proxy for live use. Scrapes are dated Fridays. The live file lands by about 01:00Z Saturday and the build refetches it within 12 hours, so a Saturday or Sunday build reads this Friday's scrape, the same age as the backtest; a Thursday build reads last Friday's, also the same. The 3-day run models a missed Friday file.

Scrape age on graded rows (RB; TE similar) and R3's gain there:

| Rows | Share | RB R3 | TE R3 |
|---|---|---|---|
| Age 1-2 days (Saturday, Sunday) | 76% | +1.15% (z 5.2) | +0.87% (z 6.7) |
| Monday (3 days) | 7% | -0.02% | +2.42% (z 5.0) |
| Thursday (6 days, last Friday's scrape) | 6% | -2.05% (z -1.8) | +0.54% |
| Week 18 (8-9 days, no Week 18 scrape) | 6% | -1.47% (z -1.3) | +1.39% |

The whole RB gain sits on Saturday and Sunday rows.

**Starters, by the base projection each week (R3 / R2):**

| Group | RB R3 | RB R2 | TE R3 | TE R2 |
|---|---|---|---|---|
| Top 12 | +0.09% (z 0.3) | -0.21% (z -1.1) | +0.13% (z 0.7) | +0.12% (z 1.0) |
| Top 24 | +0.21% (z 0.7) | -0.14% (z -1.0) | +0.25% (z 1.7) | +0.19% (z 1.9) |
| Rank 25+ | +1.06% (z 3.6) | +0.90% (z 5.1) | +1.72% (z 9.2) | +0.67% (z 5.9) |
| Lead back / lead TE | +0.21% (z 0.8) | -0.09% (z -0.7) | +0.57% (z 3.9) | +0.33% (z 3.3) |

2026, top 24, R3: RB -0.00%, TE +0.44%. The gain is mostly outside fantasy starters: it helps waivers and depth more than lineups.

**RB is declining.** In every recipe tried the per-season gain falls from about 1.2-1.7% in 2021 to 0.0-0.2% in 2026. A forward-looking RB figure of about +0.3% is more honest than +0.69%. The gap to the matrix closes to level (z 0.4), not ahead.

**Sensitivity of R3's form (after the fact, not registered).** TE: +0.97-0.98% across penalties and knots; linear log rank +0.73%; the fixed member weight matters (0.10: +0.47%, 0.25 registered: +0.98%, 0.40: +1.27%), so the registered form is conservative. TE's rank-only member alone beats E6 by +0.59% (z 1.3). RB: fixed weight 0.2 gives +0.59% (z 6.0); linear log rank only +0.34% (z 1.9); a stack gated to scrapes at most 3 days old +0.78% (2026 +0.00%). None of these is to be tuned on these seasons; register before pursuing.

**Not auditable from the cache:** the commit dates behind the git-history versions' dating (max of scrape and commit). Keep that input with the pack.

**Realistic live gain.** TE: about +0.9-1.0% pooled and on 2026; starters +0.1-0.6%. RB: about +0.3-0.7% pooled, 0-0.2% on recent seasons; starters about 0.
