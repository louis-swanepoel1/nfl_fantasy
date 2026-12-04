# Research, 4 Dec 2026: physical profile in the keeper prospect model

**The question.** The owner wrote on 4 Dec, about Caleb Douglas (Dolphins rookie WR, pick 75): "Little hit in late rounds, but his profile (height etc.) could be very useful in that offense." Does a combine profile (height, weight, speed) make the keeper prospect model (`keepers_fit.py prospect`) more accurate? Does it help most when combined with how the player is used?

**Verdict: no.**
- No profile variant improves the model.
- The pre-registered primary, V1 (size) for WR, is worse on every bar: pooled −1.8% (z −1.5) and late-round rows −3.5% (z −2.1).
- V2 WR and V3 WR stay inside the sound path's z bounds, but their pooled gains are negative.
- V3's pass comes from its role terms (red-zone share and aDOT), not from size. On top of those role terms, the size terms lose −2.1% (z −1.5).
- Held out, the model has no measured height effect left to capture.
- Nothing is implemented, and the production model is unchanged.

The 28 Nov test (`reports/research_2026_11_28.md`, speed score + height on the older model) reached the same answer. This run repeats it on top of today's model, which has the dynasty rank and the off-season context, and adds the owner's interaction with role.

## Protocol
Pre-registered before any fit in `reports/registry/prospect_profile_20261204.json` (commit a089e54). Results are in `reports/registry/prospect_profile_20261204_results.json`. Script: `scripts/research_prospect_profile.py`.

**Rows** come from the production path (`keepers_fit.prospect_rows`, with opportunity share, dynasty rank and off-season context):
- RB/WR/TE in their first or second season s, predicting Weeks 1–14 points in s+1;
- 1,084 rows, seasons 2020–25 predicting targets 2021–26.

**Base** is the production feature list per position (`keepers.prospect_feature_list`), fitted with the same ridge, weights and `fill` as `fit_prospect`.
- WR's base includes the dynasty rank and the off-season context.
- The refit reproduces the stored `data/keepers_params.json` coefficients to 3 decimals.
- The WR base error is 4.12, against 4.11 in `keepers_prospect.md`.

**Validation** is held out by target season:
- Each of 2022–25 is fitted only on earlier targets.
- The 2026 target is partial (Weeks 1–11 scaled to 14) and is graded as "the latest season".

**Grading** uses the error in expected points above replacement, the keeper unit. Rows are paired per player, with SE over players.

**Paths** are as in `prospect_eval.verdict`, the same bars the WR dynasty rank was adopted on:
- **2-SE path:** pooled z > 2, gain ≥ 0.5%, a win or tie in 3 of 4 held-out seasons, and 2026 z ≥ −1. The brief's "4 of 6" is the weekly harness's bar; this harness has 4 held-out seasons.
- **Sound path:** pooled, 2026 and targeted z all ≥ −1.

**Targeted rows:** pick 101+ or undrafted ("late", the protocol's targeted set). Also shown: rookie-season rows picked 50–150 (Douglas's group).

**Control:** base against base gives exactly 0 in every cell (below).

## Data
**Combine source:** nflverse release `combine` (`combine.csv`, downloaded to `.cache_profile/`). It covers drafted and undrafted invitees.

**Join:** Sleeper id → gsis → `pfr_id` through DynastyProcess `db_playerids.csv`. If that fails, the normalised name, combine season = draft year (or the year before) and position.

**Point-in-time:** the combine is held before the draft, so it is known before every row's season.

**Missing values** read the weighted training mean (`fill`), with a missing flag as an input (`no_size`, `no_forty`).

**Coverage:** rows with both height and weight, of all rows, by season s. Rows that also have a forty are in brackets.

| Pos | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | All (forty) |
|---|---|---|---|---|---|---|---|
| WR | 59/88 (48) | 64/86 (58) | 47/78 (44) | 61/80 (50) | 68/84 (57) | 60/79 (48) | 73% (62%) |
| TE | 32/43 (29) | 28/43 (23) | 28/40 (18) | 31/44 (21) | 31/42 (24) | 23/37 (15) | 69% (52%) |
| RB | 40/62 (38) | 41/58 (43) | 42/55 (41) | 44/58 (32) | 37/54 (26) | 45/53 (36) | 73% (64%) |

Late-round rows with a size: WR 194/322 (60%), TE 118/192, RB 181/270. Undrafted players without an invite have no combine row; that's what the missing flag carries.

**Role inputs for V3:**
- **Red-zone opportunity share:** his targets + rushes inside the 20 over his team's red-zone plays, in team games he played in s. Source: nflverse play-by-play aggregates (`pbp_agg_<s>.json`).
- **aDOT:** receiving air yards per target in s, shrunk 20 targets toward the position's league aDOT that season.

## Variants (pre-registered)
- **V1 (size), WR and TE:** height, weight, BMI (703·wt/ht²) and `no_size`. Primary for WR.
- **V2 (speed), WR, TE and RB:** speed score (wt·200/forty⁴), height, `no_forty` and `no_size`.
- **V3 (role), WR and TE:** height, `no_size`, red-zone share, aDOT, height (centred on the 2000–19 invitee mean) × red-zone share, and height × aDOT. This is the owner's "useful in that offense".

## Results
Gains are against the production model. "Base err" is the base model's mean above-replacement error (points). Each % cell shows the gain with its z.

| Variant | Pos | Base err | Pooled % (z) | Held-out seasons z, 2022–25 | Late % (z) | 2026 gain (z) | Picks 50–150 rookies, gain (z) | Better/worse rows % | Path |
|---|---|---|---|---|---|---|---|---|---|
| control | RB | 6.429 | 0.0 (0.00) | 0 0 0 0 | 0.0 (0.00) | 0.000 (0.00) | 0.000 (0.00) | 0/0 | (exact 0) |
| control | WR | 4.120 | 0.0 (0.00) | 0 0 0 0 | 0.0 (0.00) | 0.000 (0.00) | 0.000 (0.00) | 0/0 | (exact 0) |
| control | TE | 1.125 | 0.0 (0.00) | 0 0 0 0 | 0.0 (0.00) | 0.000 (0.00) | 0.000 (0.00) | 0/0 | (exact 0) |
| **V1 size (primary)** | **WR** | 4.120 | **−1.8 (−1.50)** | −1.2 −1.3 0.0 −0.2 | **−3.5 (−2.07)** | +0.006 (0.21) | −0.049 (−1.42) | 60/40 | **none** |
| V1 size | TE | 1.125 | +0.1 (0.28) | +0.5 −0.3 +0.8 −1.3 | −0.2 (−1.71) | −0.042 (−2.10) | −0.001 (−0.27) | 64/36 | none |
| V2 speed | WR | 4.120 | −0.4 (−0.37) | −0.8 −0.2 +0.7 +0.5 | −0.6 (−0.65) | +0.090 (1.78) | −0.020 (−0.52) | 60/40 | sound bounds only |
| V2 speed | TE | 1.125 | −0.0 (−0.03) | −1.0 −1.1 +1.0 +1.0 | −0.2 (−1.04) | −0.106 (−1.15) | +0.001 (0.33) | 74/26 | none |
| V2 speed | RB | 6.429 | −0.2 (−0.10) | −0.4 +1.5 −0.1 −0.3 | −3.4 (−1.69) | −0.191 (−0.92) | +0.117 (1.20) | 64/36 | none |
| V3 role | WR | 4.120 | −1.1 (−0.34) | −1.0 +0.9 +0.9 −0.3 | +3.8 (0.89) | +0.038 (0.50) | +0.167 (0.68) | 69/31 | sound bounds only |
| V3 role | TE | 1.125 | −1.2 (−0.42) | −1.1 +0.9 +0.4 +0.6 | −1.2 (−1.37) | +0.283 (0.82) | +0.002 (0.30) | 78/22 | none |

**No variant passes the 2-SE path:** no pooled z is above 0.3.

**Why the two "sound bounds" cells aren't adopted.** The sound path is for "a change that models something real and measured" that isn't worse beyond noise. Neither cell qualifies:
- **Both pooled point estimates are negative.** Neither variant is an improvement; they are just not significantly worse. Of 9 non-control cells, two inside a −1 SE bound is what chance gives.
- **There's no measured size effect to model.** On the base model's held-out residuals (heteroskedasticity-robust OLS):
  - WR height −0.9 points an inch (z −0.9), and −2.2 (z −1.8) on late rows;
  - WR weight and speed score z +0.05 and −0.9;
  - TE height z −0.2.
  - The one effect leaning the owner's way is WR height × red-zone share, +54 (z 1.9, not significant).
- **V3's pass isn't the profile.** Split after the pre-registered run (diagnostics, not eligible for adoption):

| Diagnostic (not pre-registered) | Pos | Pooled % (z) | Seasons z | Late % (z) | 2026 z |
|---|---|---|---|---|---|
| Role terms only (red-zone share, aDOT) vs base | WR | +1.1 (0.44) | −0.8 +1.3 +1.1 −0.4 | +6.1 (1.33) | 0.39 |
| Role terms only vs base | TE | +0.8 (0.69) | −0.9 +1.3 +0.1 +0.8 | −1.0 (−1.23) | 0.93 |
| V3's size terms on top of the role terms | WR | −2.1 (−1.47) | −1.1 −1.2 −0.2 +0.7 | −2.5 (−1.41) | 0.56 |
| V3's size terms on top of the role terms | TE | −1.9 (−0.93) | −1.2 −1.1 +0.7 +0.5 | −0.2 (−1.53) | −1.75 |

The size terms make the model worse wherever they're added. V3's late-round gain is the red-zone share and aDOT.

The 50–150 rookie subsets are small (WR n 47, TE 32, RB 33), and every cell is within ±1.5 z.

**RB:** the speed score has a positive residual slope (z 2.4), but as an input V2 RB is −0.2% pooled and −3.4% on late rows (z −1.7). RB keepers stay on the carryover model anyway.

## Reference check: rookie WRs picked 50–150, by height
Rookie seasons 2020–24. A **hit** is a next season (Weeks 1–14) worth more than a 10th-round pick: above-replacement points over `round_value(10, 12)` = 10.2, i.e. more than about 154 points. Terciles are cut within the group. The CI is a 95% Wilson interval.

| Height tercile | Range (in) | n | Hits | Rate | 95% CI | Hits named |
|---|---|---|---|---|---|---|
| Short | 67–70 | 13 | 0 | 0% | 0–23% | |
| Middle | 71–72 | 15 | 2 | 13% | 4–38% | St. Brown (pick 112), Reed (50) |
| Tall | 73–77 | 24 | 1 | 4% | 1–20% | Van Jefferson (57) |
| No combine height | – | 1 | 0 | – | – | |

**All rookie WRs, any pick and undrafted** (n 213, 159 with a height), the same bar:

| Height tercile | Range (in) | n | Hits | Rate | 95% CI |
|---|---|---|---|---|---|
| Short | 67–71 | 47 | 6 | 13% | 6–25% |
| Middle | 72 | 31 | 4 | 13% | 5–29% |
| Tall | 73–78 | 81 | 6 | 7% | 3–15% |
| No combine height | – | 54 | 3 | 6% | 2–15% |

Tall rookie WRs don't hit more often, in Douglas's draft range or overall. Every interval overlaps, and the point estimates lean the other way. Hits in the 50–150 range are rare in any tercile: 3 of 52.

## Live check: Caleb Douglas (rookie, pick 75, 6-4, 206 lb, 4.39 forty)
Weeks 1–12 of 2026, today's dynasty rank (WR52), off-season inputs at the fill, fit as production (targets before 2026). The cost is a 10th-round pick, so `p_worth` is his chance to beat it.

| Model | Projection, 2027 Weeks 1–14 | SD | p_worth at a 10th |
|---|---|---|---|
| Base (production) | 93.3 | 39.1 | 0.060 |
| V1 size | 91.2 | 39.0 | 0.053 |
| V2 speed | 87.2 | 38.8 | 0.043 |
| V3 role | 98.4 | 38.8 | 0.075 |

**No variant wins, so his number is the base.**
- Today's board (`keepers.mine`, last build) shows 84.4 and p_worth 0.037.
- My reconstruction feeds the stored coefficients and reproduces them exactly, so the gap from 93.3 is in the build's season inputs (games and points to date), not the model.
- Even the most favourable variant, V3 (where his red-zone share of 0.117 and his height add points), leaves him at about a 1-in-13 chance of beating a 10th-round pick.
- Read the owner's point as a reason to watch his role (his red-zone share), not his measurements.

## Not adopted, and what's left
**Not implemented in `keepers_fit.py`.** No variant improves the model, so there's no switch to add.
- On the letter of the sound path's z bounds, V2 WR and V3 WR could be argued.
- If a reviewer wants either behind a switch anyway, V2 WR is four inputs with a combine pack (`data/training/`). Live use would also need `keepers.py` to supply the values; until then they would read the fill.

**A follow-up idea, not tested to the bar:**
- Red-zone share and aDOT as WR prospect inputs: +1.1% pooled (z 0.4), late rows +6.1% (z 1.3).
- They were not pre-registered as a group. The Dec run's healthy-game air-yards share and WOPR (`reports/research_prospects_2026_12.md`) were level or worse.
- It's a candidate for the §3 research queue, as its own pre-registered test (I did not edit `BACKLOG.md`).

## Files
- `scripts/research_prospect_profile.py`: research only (numpy). It reads the shared `.cache` without writing and keeps the combine download and its row cache in `.cache_profile/`.
- `reports/registry/prospect_profile_20261204.json` (pre-registration) and `reports/registry/prospect_profile_20261204_results.json` (all cells, coverage, terciles and the live check).
