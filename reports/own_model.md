# Our own projection, with no Sleeper input (Nov 2026)

The owner asked us to stop depending on Sleeper's projection in model training. This adds a separate projection that never reads it: `scripts/own_model.py` (stdlib, runtime) and `scripts/own_model_eval.py` (numpy, offline). Numbers are in `reports/own_model.json`. Since 26 Nov, QB, DEF and TE run on it (`data/own_switch.json`; TE as an owner override).

## Update, Dec 2026: kicker inputs (`reports/research_k_2026_12.md`)
- **What was added** (`add_k`, from nflverse weekly stats' distance lists):
  - `om_k_ppa`, expected points a field-goal try: the team's distance mix × his make chance at each distance × the league's 3/4/5 and −1 a miss;
  - `om_k_imp2`, implied points squared.
- **Gain over 2021–26:** +0.44% (z 2.5), wins or ties every season (2024 −0.05%). Adopted on the sound path.
- **vs the matrix's K design:** −0.35% → +0.10% (z 0.35). The K switch verdict is now yes. vs Sleeper's projection: +0.68% (z 1.2).
- **Not adopted** (level or worse, alone and on top): play-by-play drive and stall models, 4th-down choices, weather × distance, opponent red zone, XP volume, new kickers.

## Update, 29 Nov 2026: dated expert ranks (`reports/research_2026_11_29.md`)
- **What was added:** FantasyPros weekly, rest-of-season and preseason ranks within position, from the latest scrape dated before the game (`scripts/ecr_hist.py`). RB and WR use all three, TE weekly. The set was chosen rolling-origin and adopted on the 2-SE path.
- **Gain over 2021–26:** RB +1.53% (z 5.0), WR +1.29% (z 5.7), TE +0.94% (z 3.6), level or better in every season.
- **Rows with no usable scrape** run on the model without the ranks (`NEEDS`, also in `own_model_eval.walk`).
- **vs Sleeper's projection**, pooled: +1.27% → **+2.17%** (z 8.3). RB −0.10%, WR +3.60%, TE +4.10%.
- **vs the live designs:** RB −2.79% → −1.21%, WR −0.20% → **+1.10%** (z 3.5), TE +0.71% → **+1.64%** (z 3.6).
- **Switch verdicts:** QB, WR, TE and DEF yes; RB and K no. WR stays on the matrix until the owner turns it on.
- **Not adopted:** QB, K and DEF gained nothing from ranks. Next Gen Stats added nothing on top. Route share is dormant until 2026 participation is published.

## Update, 28 Nov 2026: two adoption paths, QB-specific volume, in-season changes
**Changelog**
- New adoption path for own_model (owner): a sound change (it models something real and measured) is adopted when it isn't worse beyond noise, rolling-origin 2021–26 on identical rows: pooled z ≥ −1, 2026 z ≥ −1, and z ≥ −1 on the rows it targets (`own_model.adopt_verdict`). The 2-SE path stays for everything else.
- Every evaluation now adds event subsets (QB change, a WR1/WR2/TE1/RB1 teammate out, returner, new team) and a player-season view (`scripts/own_views.py`).
- **Part A** adopted (sound path, greedy per position, `scripts/own_model_exp2.py`, `reports/own_model_exp2.json`):
  - RB: conditional shares, QB-quality inputs, EW usage (half-life 6), QB-specific volume and ratios, QB-downgrade layer, rule 3 conditional;
  - WR: conditional shares, QB layer, QB-specific volume (overall catch rate), rule 3;
  - TE: QB layer (TE side applied), EW usage, QB-specific volume (overall catch rate).
- **Part B** adopted (sound path, `scripts/own_model_breakout.py`, `reports/own_model_breakout.json`):
  - all three: snap-share step-up;
  - RB: usage step-up, efficiency vs prior, Kalman levels of points and of opportunities;
  - WR: Kalman opportunities, acclimation ramp, team pass-rate shift (trigger × size), hot form (trigger × size).
- Rule 3 conditional (`model.NOISE_IF_BACK_ONLY`) is on for RB and WR. `out_now` is wired in `matrix.week_rows` (p_play < 0.5) and in `build_board` (Sleeper's Out/IR/PUP/Sus/Doubtful). data/training's `vol`/`vacated` were updated once (`data/training/repack.json`).
- **Result, own_model vs Sleeper pooled 2021–26:** +1.00% → **+1.27% (z 4.6)**.
  - vs the live designs: RB −3.11% → −2.79%, WR −0.63% → −0.20%, TE +0.35% → +0.71%; QB, K, DEF unchanged.
  - None of it clears 2 SE and 0.5% on its own. It is all on the sound path.
- **Switch verdicts (re-run 28 Nov, `reports/own_model.json`):**
  - QB and DEF: yes (unchanged inputs).
  - TE: still no, only on 2026 (−1.3%, z −1.04 against a −1 bar; was z −1.77); pooled +0.71%, 5 of 6 seasons. It stays on as an owner override.
  - WR: no, only on seasons. Pooled −0.20% (z −0.7) and 2026 −0.2% (z −0.2) now pass, but it wins or ties in 3 of 6 (needs 4). It is the next candidate.
  - RB: no (−2.79%, z −5.3). K: no (3 of 6).

### Week 12 of 2026: Warren vs Okonkwo and our rostered players
Fresh `week_rows(live=True)` (`scripts/own_week.py --week 12`), own_model's value if he plays.

| Player | Pos | Before (26 Nov) | Part A | Parts A+B | Sleeper |
|---|---|---|---|---|---|
| Tyler Warren (IND, Richardson's first start) | TE | 9.23 | 9.16 | **9.40** | 10.85 |
| Chig Okonkwo (WAS) | TE | 8.34 | 8.13 | **8.18** | 10.63 |
| Chase Brown | RB | 16.94 | 17.48 | 17.71 | 16.84 |
| George Pickens | WR | 15.63 | 15.45 | 14.16 | 13.95 |
| DeVonta Smith | WR | 12.66 | 13.64 | 13.39 | 14.45 |
| Rome Odunze | WR | 11.63 | 11.85 | 11.61 | 13.18 |
| Ladd McConkey | WR | 8.54 | 8.63 | 9.15 | 11.80 |
| Travis Etienne Jr. | RB | 8.45 | 8.52 | 7.84 | 11.74 |
| Caleb Williams / Jayden Daniels (QB), Bates (K), CLE / TB (DEF) | | unchanged | | | |

- **The call doesn't flip.** TE is switched to own_model, so these are the board's TE values. Warren is 1.2 points ahead (was 0.9). RB and WR still run on the matrix on the board, where only rule 3's `vol` moves them (Pickens 13.75 → 13.61).
- **Warren:**
  - Richardson's indices cut his QB-adjusted targets 7.31 → 6.79 and his component points 9.59 → 7.80 (volume ×0.92, TE catch rate ×0.88 overall).
  - But in the TE ridge, component points carry a negative weight given targets (+2.35 for `om_xtgt_q`, −0.99 for `om_xpts_q`: collinear inputs), so the catch-rate drop is cancelled.
  - Part B's snap step and the QB layer add little (`qb_good_delta` +0.02: the QB index sees no downgrade).
  - This is why the QB catch-rate effect, real in the mean, doesn't show in MAE through the ridge.
- **Okonkwo:** his EW-usage share (0.171 vs 0.19 last-6) takes him down.

### Part A, each change alone (own_model vs the change; % of MAE, z; subset = the rows it targets)
| Change | RB | WR | TE | Subset (RB / WR / TE z) | Path |
|---|---|---|---|---|---|
| Conditional shares (K 3) | +0.09 (1.2) | +0.06 (1.1) | −0.07 (−0.9) | teammate out: 0.2 / 0.5 / −0.1 | sound RB, WR; TE fails 2026 (z −1.8) |
| QB-quality inputs | +0.11 (1.1) | +0.03 (0.4) | −0.09 (−0.7) | QB change: 0.3 / 1.3 / 0.0 | sound (alone) |
| EW usage, half-life 6 | +0.07 (0.9) | +0.05 (0.9) | +0.07 (0.7) | – | sound (alone) |
| QB-downgrade layer + TE side | +0.03 (0.7) | +0.02 (1.1) | +0.10 (1.6) | QB change: 0.8 / 0.7 / 1.7 | sound |
| Rule 3 conditional | +0.01 (0.7) | +0.00 (0.3) | +0.02 (0.6) | rows it changes: 1.1 / −0.1 / −0.2 | sound |
| QB volume + catch rate by position | +0.02 (0.5) | +0.02 (0.8) | −0.12 (−1.5) | QB change: 0.7 / 0.9 / −1.4 | sound RB, WR; TE fails |
| QB volume + overall catch rate | 0.00 (0.0) | +0.01 (0.5) | −0.05 (−1.0) | QB change: −0.1 / 1.2 / −1.0 | sound (TE narrowly) |
| QB volume as a layer (b fitted walk-forward) | +0.01 (0.1) | +0.03 (0.8) | −0.08 (−1.4) | QB change: −1.4 / −0.1 / −0.7 | not adopted |

**Greedy per position.** Candidates go in order of their own gain. Each is kept only if the running set still passes against the control and the step isn't worse beyond noise:
- RB +0.14% (z 1.0; 2026 z 2.3);
- WR +0.05% (z 0.9): EW usage and QB inputs were dropped (2026 z −1.3 / −1.5 in combination);
- TE +0.19% (z 1.5; QB-change rows +2.1%, z 2.0): rule 3 and QB inputs were dropped (step z −2.4 / −1.0).

**QB-specific volume and catch rate (new, `History.qb_index`):**
- **Indices.** For each QB, from his clean starts (10+ attempts, 80%+ of the team's) on any team: team RB/WR/TE targets, RB carries and dropbacks a game against that week's league mean, and the catch rate on his targets against the league rate (overall and by position).
  - Last season's starts count 0.75, older ones less.
  - Shrunk toward what QBs did in their first 8 starts, by draft group (8 starts for volume, about 185 targets for catch rate, 40 expected catches toward his overall rate for the by-position rate).
  - Point-in-time: only starts before the week.
- **What it says about the Colts:** Richardson has targets ×0.91, catch rate ×0.86 and TE catch rate ×0.77 against the league. Jones has 0.98, 0.99 and 0.96. So at IND, Richardson means volume ×0.92 and, for Warren, catch rate ×0.80 by position (×0.88 overall).
- **The effect is real in the mean, not in the median.** Regressing the control's residual on (ratio − 1) × projection over all rows: WR volume b +1.02 ± 0.36, RB volume +0.86 ± 0.40, TE catch rate +0.78 ± 0.40 (+1.66 ± 0.83 on QB-change rows). In other words, the model misses most of the multiplicative effect on average.
- **But as MAE it is level** in every form tried (replace the components, add the ratios, a fitted layer). TE's by-position catch rate is worse (−0.12%, z −1.5).
  - QB changes are rare (2,096 graded RB/WR/TE rows in six seasons).
  - The effect moves the mean of a skewed outcome more than its median.
- **The volume model's team pass attempts** (`model.TeamModel`) are unchanged. Changing them would move every design's `vol`; the own_model test says the gain is level.

### Event subsets: Parts A and B against the model of 27 Nov
| Rows | RB | WR | TE |
|---|---|---|---|
| QB change (n 697 / 1,019 / 380) | Part A −0.36% (z −0.4) | +0.32% (z 1.0) | **+2.10% (z 2.0)** |
| Teammate out (1,937 / 3,222 / 1,489) | +0.03% | +0.06% | −0.27% (z −1.4) |
| Returner (696 / 1,188 / 729) | +0.28% | −0.41% (z −1.9) | −0.02% |
| New team (360 / 636 / 237) | −0.14% | +0.35% (z 1.5) | −0.09% |

Part B on top of Part A: QB change +0.53% RB / +0.54% WR / −0.06% TE; new team +0.7% / +1.25% (z 1.7) / +0.9% (z 1.5); returner +0.1% / +0.3% / +0.3%.

### Part B: in-season changes, tested as hypotheses
**The case studies are where the hypotheses came from. They are not the test.**
- **Kenneth Walker, KC 2026:**
  - What changed: a new team. He went from 13 carries a game in SEA's 2025 committee to 18–24 as the clear RB1 from Week 1, at 5+ yards a carry.
  - Early signals: a carry-share and snap-share step-up, bell-cow work, efficiency above his prior.
- **Jaxon Smith-Njigba, SEA 2025:**
  - What changed: Metcalf and Lockett gone, Darnold in. His target share went from 0.24 in 2024 to 0.33–0.59 from Week 1, and his air-yards share to 0.4–0.9.
  - His late-2024 surge (Weeks 9–16, share 0.3+) was an earlier sign.
  - Early signals: target-share, air-yards-share and WOPR step-ups, a teammate leaving, a new QB.

**How each hypothesis was tested.** Each signal became a point-in-time rule (`own_model.trend`, only games before the week), run on every RB/WR/TE player-week 2021–26:
- **Fires:** player-seasons where it first fires.
- **Beats prior:** over his next 4 games, the share where he out-scores his prior level (`om_shr`), and by how much.
- **Model residual after:** the control's mean residual on those games. The all-rows figure is about +1.4 RB, +1.3 WR, +1.0 TE, because a median projection sits under the mean.
- **Lasts:** median games until his trailing 3-game average falls back under the prior.
- **MAE:** rolling-origin vs the control, as a continuous signal and as trigger + trigger × size. * = passes the sound path alone.

| Hypothesis | Pos | Fires | Beats prior (next 4) | by | Model resid after / all | Lasts | MAE: signal | MAE: trigger | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| Usage step-up (share, last 3 vs earlier) | RB | 238 | 65% | +2.8 | 1.29 / 1.39 | 4 | +0.09% (1.1)* | −0.08% (−1.5) | **adopted** (signal) |
| | WR | 360 | 58% | +1.6 | 1.12 / 1.34 | 3 | −0.01% (−0.3)* | −0.04% (−1.1) | no (dropped in combination) |
| | TE | 121 | 64% | +1.5 | 1.17 / 0.97 | 3 | −0.19% (−2.1) | −0.19% (−1.9) | no |
| Usage step-down | RB | 228 | 39% | −0.3 | 1.11 / 1.39 | 3 | (as above) | +0.08% (0.8)* | no (same signal) |
| | WR | 294 | 47% | +0.5 | 1.48 / 1.34 | 4 | | −0.05% (−1.4) | no |
| | TE | 81 | 51% | +0.8 | 1.56 / 0.97 | 4 | | −0.18% (−2.3) | no |
| Air-yards share step-up | WR | 415 | 56% | +1.4 | 1.21 / 1.34 | 3 | −0.04% (−1.2) | −0.08% (−2.0) | no |
| | TE | 91 | 64% | +1.7 | 1.55 / 0.97 | 3 | −0.11% (−1.3) | −0.11% (−1.0)* | no |
| WOPR step-up | WR | 425 | 55% | +1.3 | 0.99 / 1.34 | 3 | −0.03% (−0.8)* | −0.04% (−1.3) | no |
| | TE | 139 | 64% | +1.9 | 1.68 / 0.97 | 3 | −0.10% (−1.4) | −0.27% (−1.9) | no |
| Efficiency 25%+ over prior (4 games) | RB | 311 | 59% | +1.5 | 1.03 / 1.39 | 3 | +0.08% (1.5)* | −0.08% (−1.2) | **adopted** (signal) |
| | WR | 503 | 58% | +1.4 | 1.19 / 1.34 | 3 | −0.02% (−0.3) | −0.06% (−1.3) | no |
| | TE | 193 | 60% | +1.1 | 1.12 / 0.97 | 3 | −0.06% (−0.8)* | −0.25% (−2.3) | no |
| Snap share step-up (+15 pts) | RB | 223 | 70% | +3.2 | 1.77 / 1.39 | 4 | **+0.15% (1.4)*** | +0.05% (0.7)* | **adopted** (signal) |
| | WR | 373 | 55% | +1.2 | 1.41 / 1.34 | 3 | **+0.13% (1.8)*** | −0.03% (−0.9)* | **adopted** (signal) |
| | TE | 173 | 59% | +1.1 | 1.39 / 0.97 | 3 | +0.09% (0.6)* | +0.07% (0.5)* | **adopted** (signal) |
| New role after a change (step-up + new team / new QB / teammate out) | RB | 145 | 66% | +3.0 | 1.32 / 1.39 | 4 | | +0.01% (0.1)* | no (same signal) |
| | WR | 184 | 65% | +2.4 | 1.79 / 1.34 | 3 | | +0.03% (0.8) | no (subset z −1.3) |
| | TE | 57 | 72% | +2.3 | 1.61 / 0.97 | 3 | | −0.14% (−1.3) | no |
| Bell cow emerges (60%+ of RB carries, under 50% before) | RB | 87 | 74% | +3.4 | 0.85 / 1.39 | 5 | +0.08% (1.2) | −0.07% (−0.9) | no (subset z −1.7) |
| Broken tackles + yards after contact per carry (talent) | RB | 195 | 62% | +2.6 | 1.99 / 1.39 | 3 | −0.03% (−0.4) | 0.00% (−0.1)* | no (no gain) |
| Team pass-rate shift ≥ +5 pts (play caller) | WR | 685 | 52% | +0.7 | 1.19 / 1.34 | 4 | −0.04% (−1.8) | +0.03% (0.6)* | **adopted** (trigger) |
| | TE | 298 | 43% | 0.0 | 0.94 / 0.97 | 3 | 0.00% (0.0)* | −0.07% (−0.8)* | no (no gain) |
| Hot form (last 3 ≥ level + 30%) | RB | 301 | 70% | +3.1 | 1.52 / 1.39 | 4 | −0.03% (−0.6) | −0.07% (−1.0)* | no |
| | WR | 495 | 62% | +1.8 | 1.38 / 1.34 | 3 | 0.00% (0.1)* | +0.02% (0.3)* | **adopted** (trigger) |
| | TE | 206 | 56% | +1.2 | 1.17 / 0.97 | 3 | −0.13% (−2.0) | −0.07% (−0.7)* | no |
| Cold form | RB/WR/TE | 204 / 344 / 116 | 41% / 42% / 47% | −0.4 / −0.2 / +0.4 | 1.38 / 1.07 / 1.22 | 3 | | 0.00 / −0.11% (−2.2) / −0.10% | no |

**What the table says:**
- **Most step-ups persist for 3–4 games, but the model already follows most of them.**
  - After a usage step-up its residual is the all-rows level (RB 1.29 vs 1.39).
  - After a bell-cow emergence it's lower (0.85): it catches up.
- **The signals it misses are snap share and RB talent.**
  - After a snap-share step-up an RB beats the model by 1.77 (vs 1.39). After a broken-tackle season, by 1.99. A TE after a WOPR or air-yards jump, by 1.7 (vs 0.97).
  - Of these, only snap share lowers MAE. Broken tackles move the mean, not the median.
- **Down-steps are the model's over-reaction.** After a usage step-down a TE beats it by 1.56 (vs 0.97), and after a WR one by 1.48. As an input this was worse (TE −0.18%), so the model can't use it.
- **Play caller:** no free source names offensive coordinators, so this uses the team's pass rate (dropbacks / plays) over its recent games vs last season. Head-coach PROE is already the `coach` input. The shift fires often (685 WR seasons) and barely persists (52% beat the prior).
- **Game script × role** (lead back × spread, bell cow × spread, lead receiver × total, step-up × total): all within ±0.04%, except TE step-up × total −0.12% (z −2.0). Not adopted.

**Adaptive levels (Kalman local level, variance by position, a season break adds 4 games of process variance):**

| Variant | RB | WR | TE |
|---|---|---|---|
| + level of points, q/r 0.02 | +0.09 (1.0)* | +0.01 | −0.08 (−0.7)* |
| + level, q/r 0.05 / 0.15 | −0.08 / −0.04 | −0.04 / −0.04 | −0.18 / −0.20 |
| + level with a change-point boost (3 same-sign innovations > 1 SD: variance ×3) | 0.00* | −0.04* | −0.12 |
| om_shr replaced by the level (0.05; with boost) | −0.01 / +0.08 | **−0.31 (−3.2) / −0.27** | −0.24 / −0.31 |
| + level of opportunities (and with boost) | +0.06 (0.6)* | +0.08 (1.1)* | −0.21 (−1.6) |

- The slow level helps RB a little.
- Faster levels are worse everywhere.
- Replacing the season-long level is clearly worse at WR and TE, as found on 27 Nov.

**Acclimation:**
- New-team veterans' volume ramps up over their first games, but their efficiency doesn't:

  | Games with the new team | WR targets a game | WR catch % | WR pts/target | TE targets a game | RB targets a game |
  |---|---|---|---|---|---|
  | 1–2 | 2.7 | 61.5% | 1.65 | 2.1 | 1.3 |
  | 3–4 | 3.1 | 60.4% | 1.59 | 2.3 | 1.6 |
  | 5–8 | 3.4 | 60.4% | 1.63 | 2.5 | 1.8 |
  | 9–16 | 3.6 | 62.5% | 1.69 | 2.9 | 2.0 |

  Part of this is survivorship: players who keep playing get more.
- The model's residual by game number shows no early under-projection for rookies or new-team players (it's at or under the all-rows level in Games 1–2).
- A ramp input, log games with the team (and in the league for rookies), passes for WR (+0.04%) and is kept there. It's level elsewhere.

**Part B combined (greedy, one encoding per idea):** RB +0.25% (z 1.6), WR +0.34% (z 2.6), TE +0.09% (z 0.6), all +0.27% (z 3.2). Every season is positive except 2021 (−0.5). WR is over 2 SE but under the 0.5% floor, so it's on the sound path.

### Player-season view (decile over- and under-performers; selection symmetric between the two models)
| | Over-performers (158): bias in games 1–4 / 13+ | late residual | Under-performers (158): bias 1–4 / 13+ | late residual |
|---|---|---|---|---|
| own_model (27 Nov) vs live | 5.2 / 6.0 vs 5.1 / 6.0 | 5.67 vs 5.52 | −1.4 / −2.1 vs −1.6 / −1.4 | −1.86 vs −1.69 |
| own_model vs Sleeper | 5.2 / 6.0 vs 4.1 / 4.7 | **5.53 vs 4.22 (Sleeper closer, z 7.9)** | −1.2 / −2.2 vs −3.0 / −3.2 | **−1.85 vs −3.25 (ours closer, z 8.3)** |
| Parts A+B vs own_model | 5.24 / 5.78 vs 5.23 / 5.80 | 5.74 vs 5.75 | −1.59 / −2.17 vs −1.64 / −2.26 | **−1.78 vs −1.85 (z 3.5)** |

- **We don't catch up with breakouts.** The decile who beat us by most are under-projected by about 5 points in their first 4 games and still by about 6 in games 13+. The median residual halves in about 5 games only because single games are noisy.
- Sleeper is 1.3 points closer on them, and 1.4 points further off on the under-performers. It is more reactive and more optimistic about stars.
- Part B helps the under-performers (z 3.5), not the over-performers.
- The open problem is the top of the range. A median projection with shrunk levels sits well under a star's mean. The next thing to test is a level that shrinks less for players whose usage and efficiency are both high, which is the top of the projection bins.

**Case studies** (projection before each game; cumulative bias after it):
- **Walker, KC 2026:** actuals 23.8, 21.3, 31.9, 27.9, 9.7, 12.4, 36.3.
  - own_model 19.2–22.0 early; Parts A+B +0.2 to +1.2 in Weeks 3–6.
  - Cumulative bias +4.6 → +4.3 by Week 9 (Sleeper +2.4).
- **JSN, SEA 2025:** own_model 16–17 through Week 6 while he scored 19–33; 20–22 from Week 9.
  - Cumulative bias +6.9 by Week 7, then +4.2 by Week 17 (Sleeper +1.8).
  - Parts A+B are 0.5–1 point lower than own_model mid-season. His Kalman level and step-up inputs don't outweigh the QB layer and share inputs.

## Update, 27 Nov 2026: teammate absences, rule 3, form, QB change
The owner's direction: own_model is the model we develop. Recent games matter, and players have purple patches. The Week 12 TE call (Warren 9.2 vs Okonkwo 8.3) raised four ideas. Each was tested rolling-origin 2021–26 against the current own_model on identical rows (`scripts/own_model_exp.py`, `reports/own_model_exp.json`). The control against itself scores exactly 0 ± 0.

**Bottom line: none of the four passes the adoption rule.** Every variant is within ±0.25% of the error pooled, and the floor is 0.5% at more than 2 SE. own_model's inputs are unchanged, so the switch verdicts are unchanged. The new fields are computed (`own_model.add_fields`, FIELDS_VERSION 3) but are not inputs.

### 1. What a teammate's absence does (`scripts/own_model_study.py`, `reports/own_model_study.json`)
nflverse weekly stats and snap counts, 2020–26. Each week, the team's WR1, WR2, TE1 and RB1 are ranked by target share (RB1 by carry share) over the season's earlier games. "Out" means no snap or stat line that week, and no games for another team later that season.

The change is a difference in differences: this week minus his own mean in earlier games with the absent player, net of the same drift in weeks the absent player played. SEs are clustered by team-season.

| Absent | Beneficiary | n | Targets a game | PPR a game | Share of team targets |
|---|---|---|---|---|---|
| WR1 | WR2 | 263 | **+1.56 (+28%)** ± 0.28 | +3.0 (+29%) | +5.4 pts |
| WR1 | TE1 | 306 | **+0.79 (+15%)** ± 0.23 | +1.6 (+18%) | +3.0 pts |
| WR1 | RB1 | 297 | −0.14 (−4%) ± 0.16 | +0.2 | −0.1 pts |
| WR2 | WR1 | 369 | +0.57 (+7%) ± 0.23 | +0.3 (+2%) | +3.0 pts |
| WR2 | TE1 | 370 | +0.18 (+4%) ± 0.15 | −0.3 | +1.2 pts |
| WR2 | RB1 | 345 | +0.09 ± 0.15 | +0.4 | +0.8 pts |
| TE1 | WR2 | 298 | +0.66 (+11%) ± 0.24 | +1.4 (+13%) | +2.6 pts |
| RB1 | TE1 | 379 | +0.50 (+10%) ± 0.21 | +0.7 (+8%) | +1.0 pts |
| RB1 | WR1 | 378 | −0.24 ± 0.19 | −1.4 (−9%) | −1.1 pts |

- **Persistence:** the bump doesn't fade while he stays out.
  - WR1 out, WR2: +1.15, +1.11, +1.85 and +2.38 targets in the absence's 1st, 2nd, 3rd and 4th+ games. It grows.
  - WR1 out, TE1: +0.64, +0.85, +1.25 and +0.76. It holds.
  - WR2 out, WR1: small throughout (+0.3 to +1.2).
- **Pro rata gets the receivers roughly right but over-credits backs.** Spreading a WR1's targets evenly over everyone left gives every teammate about +30% (for a 25% share). The data: WR2 +28%, TE1 +15%, RB1 −4%.

### 2. Conditional shares in own_model (idea 1)
When a core teammate is expected out (p_play < 0.5, with 10%+ of team targets or 30%+ of RB carries), the player's share comes from his games without that teammate (last 16, last season's at half weight). It is shrunk toward the pro-rata share by K games, then × team volume and points per touch (`om_tsh_c`, `om_xtgt_c`, `om_xpts_c` and so on).

| Variant (gain vs own_model, % of MAE, z, wins or ties of 6) | RB | WR | TE |
|---|---|---|---|
| Replace the shares (K 3) | +0.09 (1.2, 6) | +0.06 (1.1, 6) | −0.07 (−0.9, 3) |
| Replace, K 1 / K 6 | −0.03 / +0.11 (1.9) | +0.05 / +0.04 | −0.03 / −0.07 |
| Replace, core 15% / 40% | +0.05 | +0.00 | −0.01 |
| Beside the shares (all `_c`, or the difference + games) | −0.05 / −0.06 | +0.03 / −0.04 | −0.12 / −0.07 |

- On the rows it touches (a teammate out, 7,119 graded rows): RB +0.05%, WR −0.03%, TE −0.01%, all with z under 0.3.
- With 3+ games without him: RB +0.20%, WR −0.16%.
- **Not adopted.** The pro-rata renormalisation already in `om_tsh` (a teammate listed Out gives his volume to those left) captures what's measurable. The precise redistribution adds nothing out of sample.

### 3. Rule 3 conditional on the teammate's status (idea 2: `model._mark_noise` / `role`)
- **What changed in `scripts/model.py`:**
  - `_mark_noise(..., out_now=None)` and `role(..., out_now=None)` take the gsis ids of teammates expected out this week. They default to `d.out_now` when the caller sets it.
  - With `model.NOISE_IF_BACK_ONLY = True`, a game inflated by an absence that continues this week is not noise. It is marked `inflated_out_again` and listed under `role()["counted"]`.
  - Last season's fill games keep the old rule.
  - **The flag is False as merged, so the old rule holds whatever `out_now` says.**
- **Test:** the volume model was recomputed for every row whose role changed (1,114 of 2020–26; `own_model_study.py rule3`, out = p_play < 0.5 in that week's rows). That's +0.53 points of `vol` on average.
  - own_model: RB +0.01%, WR +0.00%, TE +0.02% (z 0.7, 0.3, 0.6).
  - The live designs: +0.01%, −0.01%, −0.01%.
  - On the changed rows only: RB +0.44% (n 98), WR −0.03% (n 317), TE −0.21% (n 222, z −1.1).
- **Not adopted.** It is logically right and measurably neutral. Turning it on would cost no accuracy (hook below), but it would not earn any.

### 4. Form, the "purple patch" (idea 3)
**How long form persists.** Take each player's game residual against his season-to-date mean and look at its autocorrelation by lag (2020–26, players averaging 5+ points with 8+ games).

| | Lag 1 | Lag 2 | Lag 3 | Lag 4 | Implied half-life |
|---|---|---|---|---|---|
| Points: QB | 0.10 | 0.05 | 0.03 | 0.00 | about 1 game |
| Points: RB | 0.09 | 0.09 | 0.00 | 0.05 | 1–2 |
| Points: WR | 0.03 | 0.02 | 0.02 | 0.01 | (noise) |
| Points: TE | 0.04 | 0.02 | 0.00 | 0.05 | (noise) |
| Targets + carries: RB | 0.23 | 0.16 | 0.10 | 0.06 | about 2 |
| Targets + carries: WR | 0.09 | 0.06 | 0.05 | 0.05 | 3–4 |
| Targets + carries: TE | 0.09 | 0.01 | 0.02 | 0.05 | about 1 |

Hot and cold streaks in points are almost all noise: a good game says 3–10% about the next one beyond his level. Changes in usage persist more, especially for backs, and own_model already reads usage (last-4 volume, last two games, availability-adjusted shares).

**Tested:**
- exponentially weighted points, targets and carries at half-lives 1–4 (each alone, in pairs, all of them);
- the last two games against his level (points and usage);
- a hot/cold count over the last three games;
- EW usage behind the shares (half-lives 2, 3, 4 and 6 in place of the last-6 mean);
- EW points replacing the season-long level (`om_shr`, `om_ppg`).

**Results:**
- Best: EW usage in the shares, half-life 6: +0.06% (z 1.4, RB/WR/TE +0.07/+0.05/+0.07). Next, all EW inputs at WR: +0.17% (z 1.6), but RB −0.16%.
- **Replacing the season-long level with recent form is worse:** WR −0.23% (z −2.5), TE −0.21%. The longer view earns its weight.
- **Not adopted.**

### 5. QB change for RB/WR/TE (idea 4)
- **Inputs:** `qb_good`, `qb_good_delta`, `qb_up`, a downgrade (`om_qbdown`), and a new-starter flag (`om_newqb`: no 10+ attempt game for the team in its last 6).
  - Each alone is within ±0.11%. All together: RB +0.11%, WR +0.03%, TE −0.09%.
- **The QB-downgrade layer on own_model** (`qb_quality.qb_upgrade_adj`, RB and WR sides as live): RB +0.03%, WR +0.02% (z 1.1). With TE's fitted side applied as well: TE +0.10% (z 1.6), all +0.04% (z 1.9), wins or ties in 6 of 6.
  - On the QB-change rows (1,134): RB +0.9%, WR +0.4%, TE +2.2% (z 1.4); +0.87% together (z 1.9).
  - Under the 0.5% floor pooled, because such rows are rare.
  - It does meet the bar the live design's layer was adopted on: it cuts the error on those rows without hurting all-rows MAE. Using it is the owner's call. The hook is below.

### Week 12 of 2026: Warren vs Okonkwo (fresh `week_rows(live=True)`)
| | own_model | Rule 3 on | Conditional shares | + EW form (hl 2) | + QB inputs | + QB layer (TE side) | Sleeper |
|---|---|---|---|---|---|---|---|
| Tyler Warren (IND) | 9.2 | 9.2 | 8.9 | 9.0 | 9.4 | 9.2 | 10.9 |
| Chig Okonkwo (WAS) | 8.3 | 8.4 | 8.2 | 8.3 | 8.3 | 8.3 | 10.6 |

- **No tested variant flips the call, and Sleeper has Warren ahead too.** It's close: inside a point, well within the floor–ceiling ranges.
- **Okonkwo:** McLaurin's absence is already in his number. The pro-rata share gives him 19% of WAS targets, and his actual share in the 5 games without McLaurin is about 17%, so the shrunk conditional share (18%) takes him slightly down. Rule 3 lifts his volume model 7.8 → 8.1, and own_model 8.3 → 8.4.
- **Warren:**
  - The QB index doesn't see a downgrade. Richardson (index −0.07) is level with the QBs behind Warren's recent games (delta +0.02), so the downgrade layer does nothing. His low last two (2.8) are already in `om_l2` and `recent`.
  - His season level (`om_shr` 9.6) is what holds him up. Replacing it with recent form is worse out of sample (section 4).
- **Our other rostered players** move by at most 0.5 under any variant: Chase Brown 16.9, Pickens 15.6, D. Smith 12.7, Odunze 11.6, McConkey 8.5, Etienne 8.4.

### Switch verdicts (re-run 27 Nov, `reports/own_model.json`)
No input changed, so the verdicts are as before:
- QB: yes;
- DEF: yes;
- TE: no, only 2026 (z −1.77; on as an owner override);
- WR: no (pooled −0.63%, z −2.15);
- RB: no (−3.11%, z −5.84);
- K: no (3 of 6 seasons).

QB's pooled figures moved by 0.004 points of MAE, because the 2026 cached rows were rebuilt (`qb_av`/`p_play` on 392 rows). RB, WR and TE are identical.

### Hooks (not wired; the chief of staff's call)
1. **Rule 3 conditional** (neutral, so optional). In `matrix.week_rows`, after `recent_players` is built and before the player loop:
   ```python
   out_now = set()
   for g_, last_ in recent_players.items():
       st_, pr_ = report.get(g_, (None, None))
       p_ = pplay.p(st_, pr_)
       if st_ is None:
           back_ = absent(g_, last_["team"])
           p_ = back_ if back_ is not None else p_
       if p_ < 0.5:
           out_now.add(g_)
   d.out_now = out_now
   ```
   - The board's own `Ctx` (`model.build_board`) needs the same: `ctx.cur.out_now = {gsis of rostered/league players whose Sleeper status is Out, IR, PUP, Sus or Doubtful}`.
   - Then set `model.NOISE_IF_BACK_ONLY = True`.
2. **QB-downgrade layer on switched positions** (optional, owner's call). In `matrix.live`'s switched branch, apply only the QB layer from `_layers`:
   ```python
   m_, det_ = qb_quality.qb_upgrade_adj(r["pos"], v, r)
   ```
   - Then multiply `v` and add a `qb_up` contribution, as `_layers` does.
   - For TE, also set `positions.TE.down.apply` in `data/qb_upgrade_params.json`.
3. **Nothing to pack.** `ensure_fields` refills packed rows only when an input they lack is in `FEATURES`. The new fields cost little: `add_fields` took 10 s for all 54,400 rows of 2020–26, so a live week's share is negligible.

## Bottom line
- **Overall, our own projection now beats Sleeper's: +1.0% of MAE pooled 2021–26 (z 3.6).** The previous no-Sleeper designs were −1.2% (z −3.8). Against those designs the gain is +2.1% (z 13.9), and it is better in every season.
- **It still trails the live designs, which use Sleeper's number as a factor: −0.86% pooled (z −4.7).** Almost all of that gap is at RB (−3.1%). WR is −0.6%. QB, TE and DEF are level or ahead.
- **RB was the target.** Against Sleeper, RB went from −7.4% to −2.0% pooled. It is +1.1% on 2026, and level on 2025.
- **Under the switch rule below, QB and DEF could switch now.** DEF already runs on our own design, and its value is identical to the live one. QB is level with the live "all" design: +0.05% pooled, 2026 −0.9% (z −0.9).
- **TE misses only on 2026.** It is +0.35% pooled and wins or ties in 5 of 6 seasons, but it is −2.0% on 2026 (z −1.8).
- **RB, WR and K don't qualify.**

## Model
One ridge model per position (QB, RB, WR, TE, K, DEF), each fitted only on its own rows. Fitting uses the data policy's ramp weights and only games the player played, as `matrix.fit` does.
- **Inputs:** the matrix's own factors, minus Sleeper's.
- **Median:** an offset per projection bin from this season's and last season's training rows (QB, RB, WR, TE and DEF).
- **QB backups:** a QB who isn't the expected starter gets his backup share, `qb_proj.own_value`.
- **Value:** chance of playing × (ridge + offset). The board shows every input's points.

### New inputs (`own_model.add_fields`)
All of these are point-in-time, built from nflverse weekly stats, the schedule and the ID map.

**History** (`History.features`):
- points a game this season and last season, and games played this season;
- a shrunk blend of the two seasons (3 games of position prior, last season's games at half weight);
- the last two games;
- non-touchdown points a game over the last 6 games, and touchdowns a game over the last 8;
- games missed in a row before this week, and a "back from an absence" flag;
- rookie, log draft pick and years in the league.

**Availability-adjusted components:**
- each back's share of his team's RB carries and each receiver's share of targets, renormalised over the teammates expected to play (each weighted by his p_play). He counts fully himself, because the value is "if he plays".
- Those shares × team RB carries and targets a game (last 4 games), and × his own shrunk points per carry and per target.
- The same component points × implied points, and a lead-back / lead-receiver flag.

A teammate listed Out pushes volume to the others, and a starter coming back takes it back.

### What each group adds
Leave-one-group-out, rolling 2021–26:

| | RB | WR | TE |
|---|---|---|---|
| History | +1.1% (z 3.8) | +1.3% (z 6.3) | +1.5% (z 4.1) |
| Availability components | +1.1% (z 4.3) | +0.3% (z 2.2) | +0.4% (z 2.1) |

**Never reads Sleeper.** `clean_row` drops every field named or derived from Sleeper's projection (`sleeper`, `sleeper_pts`, any `*sleeper*` key except `sleeper_id`) before the model sees a row. Missing inputs fall back only on our own fields, never on Sleeper's. The matrix's `_vector`, for comparison, can fall back to `sleeper`. Sleeper's number remains only a benchmark on the page.

## Results
**Protocol:**
- Rolling origin 2021–26, with each week fitted only on earlier weeks.
- Identical graded rows: played, actual known, someone projected him for 3+.
- Paired SEs clustered by team-game, equal season weights.
- "Live" is each season's design as the protocol chose it before that season (`design_selection.json` "rolling"), with median offsets as live. The live TE script layer and the QB downgrade layer are not included, the same as in protocol.md.
- Gains are % of MAE; + means own_model is better.

**own_model vs the live designs**

| Pos | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled (z) |
|---|---|---|---|---|---|---|---|
| QB | +3.2 | +0.0 | −2.0 | −1.4 | +1.1 | −0.9 | +0.05 (0.1) |
| RB | −5.8 | −4.5 | −2.8 | −3.1 | −1.5 | −1.1 | −3.11 (−5.8) |
| WR | −0.4 | +2.5 | −1.9 | −1.9 | −1.3 | −1.0 | −0.63 (−2.2) |
| TE | −1.2 | +2.9 | +3.3 | −0.0 | −0.6 | −2.0 | +0.35 (0.8) |
| K | +0.5 | −1.7 | −0.5 | +0.5 | −0.1 | −0.9 | −0.35 (−1.5) |
| DEF | +0.6 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | +0.11 (0.8) |
| All | −0.9 | +0.2 | −1.1 | −1.5 | −0.7 | −1.1 | −0.86 (−4.7) |

**own_model vs Sleeper's projection as is (benchmark only)**

| Pos | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Pooled (z) |
|---|---|---|---|---|---|---|---|
| QB | +7.7 | +2.3 | −4.0 | −1.8 | +1.5 | −1.6 | +0.86 (0.95) |
| RB | −3.7 | −3.5 | −2.5 | −3.7 | −0.1 | +1.1 | −1.99 (−3.1) |
| WR | +5.9 | +0.7 | +0.8 | −0.2 | +2.6 | +1.6 | +1.93 (4.3) |
| TE | +5.5 | +4.7 | −1.1 | +1.7 | +2.6 | +3.2 | +2.84 (4.0) |
| K | +1.0 | −0.8 | −1.3 | +2.4 | +1.9 | −2.0 | +0.23 (0.4) |
| DEF | +3.3 | +4.3 | +1.5 | +0.5 | +2.7 | +2.6 | +2.50 (4.2) |
| All | +3.6 | +0.7 | −0.9 | −0.7 | +1.8 | +1.1 | +1.00 (3.6) |

For reference, live vs Sleeper is +1.85% pooled (z 8.8): RB +1.1, WR +2.5, TE +2.5.

**own_model vs the existing own designs** (`own` / `own_split`)

| | QB | RB | WR | TE | K | DEF | All |
|---|---|---|---|---|---|---|---|
| vs `own` | 0.0 | +5.05 (z 10.7) | +2.02 (z 7.5) | +2.27 (z 5.1) | +0.03 | 0.0 | +2.14 (z 13.9) |

Against `own_split` the gains are RB +4.5 and WR/TE +2.1. RB, WR and TE are better in all 6 seasons. At QB, K and DEF, own_model is the same model as the existing own design.

**Median check.** The share of results under the projection is QB 51%, RB 50%, WR 50%, TE 52%, K 53% and DEF 50%. For Sleeper it is 53–59%.

### Where ours wins and loses
Pooled 2021–26.
- **RB vs live:**
  - fringe backs (projected under 6): −4.5% (z −4.9);
  - returners from an absence: −10.6% (z −4.4);
  - players with under 4 games this season: −4.8% (z −4.7);
  - established backs (4+ games): −2.4%;
  - projected 12+: −1.3% (z −1.5).
  - So the gap is still fringe, returners and low-history players: the slices `own_gap.md` found. Against Sleeper, returners are −10.6% as well.
- **WR vs live:** level for established receivers (4+ games: −0.0%), behind on fringe receivers (−1.5%), on players with under 4 games (−1.9%) and in Weeks 2–4 (−2.0%). Against Sleeper, WR is ahead in every slice except Weeks 2–4.
- **TE:** ahead of Sleeper in every slice, and level with live in every slice.
- **QB:** level with live. Returners (−5.0%, z −1.3) and rookies (−3.6%) are behind, within noise.

## Switch mechanism (nothing changes until the owner turns a position on)
- **`data/own_switch.json`:** `{"positions": {"QB": false, …}}`.
- **`own_model.load_switch()`:** a missing or unreadable file, or any value that isn't `true`, means off. A test checks that the committed file is all off.
- **Recommended rule** (`own_model.switch_verdict`, the non-inferiority mirror of `protocol.adopt`). A position may switch when, against its live design over 2021–26 on identical rows:
  1. the pooled loss is under 0.5% of MAE (the adoption floor) and not significant (z ≥ −2);
  2. it wins or ties (within 1 SE) in at least 4 of 6 seasons;
  3. it is within 1 SE on 2026.

| Pos | Verdict | Why |
|---|---|---|
| QB | **qualifies** | pooled +0.05% (z 0.1), 4/6, 2026 z −0.9 |
| DEF | **qualifies** | identical to the live `own` design |
| TE | no | pooled +0.35%, 5/6, but 2026 z −1.8 |
| WR | no | pooled −0.63% (z −2.2), 2/6, 2026 z −1.1 |
| K | no → **yes (Dec 2026)** | was 3/6, 2026 z −1.5 (pooled −0.35%); with `om_k_ppa` and `om_k_imp2`: +0.10% (z 0.35), 6/6 within 1 SE |
| RB | no | pooled −3.1% (z −5.8), 1/6 |

The rule leaves it to the owner whether to give up Sleeper's input where we are not measurably worse. It doesn't apply that choice on its own. Re-run `python scripts/own_model_eval.py` (about 1 minute) each week or month: TE is the next candidate once 2026 settles.

## Tried and not kept
All tested rolling 2021–26.
- **More inputs:**
  - points a game two seasons ago, best season's points a game, raw depth rank, and "starter on the depth chart, not yet the lead in usage" (and the reverse): RB −0.23%, WR −0.06%, TE −0.18%;
  - QB history inputs: −0.6 to −0.8%. `qb_proj` already carries them; games missed and rookie flags at QB are level;
  - K history (points a game, last two): −0.1 to −0.5%. The kicker model's shrunk residual already has it; a K median offset is level.
- **Fit and model class:**
  - **Rolling factor selection** (`protocol.keep_factor` on each season's past): −0.8% overall, worse at RB, WR and TE in most seasons. With ridge, the full set is better.
  - **Ridge strength** 0.1–100: within ±0.1%, except QB +0.2–0.3% at 10–100 (z under 2.2).
  - **Median regression** (LAD by IRLS) instead of least squares plus offsets: RB +0.46% (z 2.2), TE +0.43% (z 1.5), WR 0, QB −0.4%. This is under the floor, and about 8× the stdlib fitting time.
  - **LAD-boosted residual trees** (60 depth-2 trees, refit every 4 weeks): WR +0.31% (z 3.1), TE +0.46% (z 4.0), RB 0, QB −0.3%. Under the floor, as in architecture.md.
  - Training only on players with a role (our volume or last-4 at 2 or 3+): level. A square-root target: −0.15%.

## Caveats
- **The inputs weren't chosen blind to 2026.** The input groups were designed from `own_gap.md`'s slices and tested pooled over 2021–26. Each week's fit is strictly walk-forward, but 2026 isn't untouched by the input choice. Rolling factor selection, which is blind, was worse.
- **The live check needs fresh rows.** On 2026 Week 12 (fresh `week_rows(live=True)` + `add_fields` + `ensure_fields` on the packed seasons), values were sensible: McBride 16.2 vs Sleeper 16.3, Chase 23.1, Gibbs 25.1. The cached `matrix_rows_2026_12.json` from Nov 24 lacks snap4 and opp_x_imp. With it, TEs came out about half their value: the cached file is stale, not the runtime. `value()` now falls back to snap4 × implied and to an om_ estimate for those two inputs.
- **The gap to live comes from Sleeper's input.** On RB returners, fringe backs and early-season roles, Sleeper's number carries news we don't have: practice reports beyond status, depth-chart moves after the chart is dated, and coach comments.

## Hooks (not wired in; matrix.py, model.py and build steps are the chief of staff's)
1. **`matrix.week_rows`**, after the K/DEF rows and before the `actual` loop:
   ```python
   try:  # our own projection's inputs (scripts/own_model.py)
       import own_model
       own_model.add_fields(rows, own_model.history_for(U))
   except Exception:  # noqa: BLE001
       pass
   ```
2. **PACK_KEYS** += `own_model.NEW_FIELDS`: om_ppg, om_g, om_ppg_prev, om_shr, om_l2, om_ntd, om_td, om_miss, om_back, om_rookie, om_pick, om_yrs, om_csh, om_tsh, om_xcar, om_xtgt, om_xpts, om_xpts_imp, om_lead.
   - Repack 2020–2025 without a rebuild: in `matrix.pack`, before writing, call `own_model.ensure_fields(rows, own_model.history_for(U), lambda r: r.get("gsis") or U.id_map.get(r.get("sleeper_id") or ""))`.
   - Until then, `ensure_fields` at runtime fills them (about 5 s).
3. **`matrix.live`:**
   ```python
   import own_model
   switch = own_model.load_switch()
   train = training_rows(U, season, week)
   own_model.ensure_fields(train, own_model.history_for(U), lambda r: r.get("gsis") or U.id_map.get(r.get("sleeper_id") or ""))
   models, own_models = Models(train, U.current, helped), own_model.OwnModels(train, U.current)
   # per row:
   if switch.get(r["pos"]):
       v, contrib = own_models.predict(r)
       m = own_models.model(r["pos"]); intercept = round(m["beta"][0], 2) if m else 0.0
       # design note: "our own projection (no Sleeper input)"; skip the script_adj / qb_quality
       # layers (own_model was scored without them)
   else:
       v, contrib, intercept = models.predict(r, design)   # + existing layers
   own = v if switch.get(r["pos"]) else own_models.predict(r)[0]   # the board's own_pts
   ```
   - `mean` needs no change, because the median offset is labelled `calib`.
   - Cost: about 10 s of stdlib fitting (RB 3 s, WR 5 s, TE 2 s).
4. **`wrap.py` / `challengers.py`:** score a switched position through `OwnModels`. The ledger needs nothing.

## Tests (`tests/test_own_model.py`, offline)
16 tests. They pass with numpy hidden, as on CI; the numpy parity test is skipped there.
- **Poison:** garbage in `sleeper`, `sleeper_pts` and `sleeper_proj_raw` changes no fit, value or contribution.
- **Inputs:** no input or fill chain is a Sleeper field.
- **Point in time:** history uses only earlier weeks, and a team's volume moves to those expected to play when a teammate is out.
- **Fitting:** `ensure_fields` fills only missing weeks, and the fit ignores games he didn't play.
- **Median:** about half score under the projection at RB, WR and TE, and K has no offset. Also checked: `mean_value` and the QB backup hook.
- **Switch:** it defaults off and the committed file is all off. The rule's verdicts are tested.
- **Parity:** the numpy and stdlib fits give the same predictions at every position.
