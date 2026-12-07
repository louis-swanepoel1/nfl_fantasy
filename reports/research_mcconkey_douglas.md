# McConkey over Douglas: why the owner was right (research, 7 Dec 2026)

**Trigger (owner, 7 Dec 2026):** "I was so right about ranking ladd over douglas. Find out why. Most likely a better qb and ladd being a better wr than douglas overall"

Scripts: `scripts/dev/wrwhy/` (`case.py`, `diag.py`, `refit.py`, `evaluate.py`). Nothing is wired.

## 1. The case

**What happened (Week 13, league scoring from Sleeper's stat lines; nflverse targets):**

| | Published (ledger, 6 Dec 16:54, E4+s) | own_model | Sleeper | Actual | Targets (share) | Rec–yards |
|---|---|---|---|---|---|---|
| Ladd McConkey (LAC v TB, implied 17.75) | 7.6 | 9.5 | 12.4 | **17.2** | 9 of 27 (33%) | 6–112 |
| Caleb Douglas (MIA v DEN, implied 10.0) | 9.1 | 6.5 | 8.6 | **11.0** | 6 of 23 (26%) | 4–70 |

- Douglas did what the blend expected of his role: his 26% share matched the 27% conditional share it used, and he beat
  the published number by 1.9. MIA threw only 23 times, as the 10-point implied total said.
- McConkey is what the blend got wrong: a 33% share against the 17% it used (his season share, diluted by the
  games he played hurt: 12–49% of snaps in Weeks 1, 2, 4 and 6), and 12.4 yards a target. His long view said more:
  career and last season's share 20%, last season 11.3 PPR a game, career 1.12 receiving points per expected point
  (Douglas 0.96).

**Which rows.** The published build's rows are not saved, but the blend-lines round saved this week's WR rows at
6 Dec 17:36 UTC, before both kickoffs, with the same inputs (Douglas `om_xtgt_cq` 8.97, implied 10.0; Malik
Washington on IR). Main's QB columns (added after) are filled from the 7 Dec state (team-level, unchanged) and the
products recomputed. The rows the 7 Dec 00:44 build saved are not usable for the case: once MIA had kicked off,
Washington's IR (a Sleeper status) was no longer merged, so Douglas's conditional share fell to 21% (served 7.27).

**Scored with the published export and with main's** (`case.py`, the live scorer; champion from the ledger):

| Export | Player | L2 | M1 | E4+s (unleaned) | lean w | own_model | served |
|---|---|---|---|---|---|---|---|
| published (before PR 64) | McConkey | 8.40 | 6.96 | 7.55 | (none then) | 9.44 | **7.55** |
| | Douglas | 9.33 | 9.11 | 9.09 | (none then) | 6.49 | **9.09** |
| main (PR 64 + blendfix2) | McConkey | 8.43 | 6.96 | 7.56 | 0.07 | 9.44 | **7.69** |
| | Douglas | 9.27 | 9.11 | 9.06 | 0.50 | 6.49 | **7.77** |

The published export reproduces the ledger (9.1 / 7.6). **Main still has Douglas ahead, by 0.08.** The members
barely changed (L2 −0.06 for Douglas; M1 identical); all of main's correction is the line lean, which takes half of
own_model's 6.49 for a 10-point implied total.

**Why the members put Douglas 1.5 points higher** (main's export; family swaps: Douglas takes McConkey's values for one
family of inputs at a time, and the reverse, averaged; E4 = mean of the members):

| Input family | L2 | M1 | E4 (points to Douglas) | What it is here |
|---|---|---|---|---|
| availability | +0.53 | +0.73 | **+0.63** | Washington on IR: the room's active share (`a_room_best_act_sh` alone +0.58 in M1), a "new" teammate out with 19% of the targets |
| opponent | −0.06 | +0.95 | **+0.44** | M1 only: DEN's absent coverage player (`o_abs_cov_back` +0.32), DEN's red-zone TD rate and air-yard mix |
| usage, this season | +0.35 | +0.19 | +0.27 | conditional share 27% vs 17%, lead receiver, 9.0 vs 4.0 expected targets |
| team | +0.29 | +0.20 | +0.24 | MIA pass rate, personnel, protection |
| usage, short window | +0.49 | −0.06 | +0.21 | last-4 target share and deep-target share |
| other | +0.18 | +0.17 | +0.18 | |
| draft/age/rookie | +0.40 | −0.07 | +0.16 | L2 rewards rookies (+0.30 from the two rookie flags) and height |
| weather | +0.14 | +0.04 | +0.09 | |
| usage, prior season | −0.55 | +0.15 | −0.20 | McConkey's 2025 role |
| efficiency, prior season | −0.33 | −0.07 | −0.20 | McConkey's 2025 efficiency |
| points, short window | −0.06 | −0.16 | −0.11 | |
| lines | −0.18 | −0.00 | −0.09 | MIA implied 10, a 16.5-point underdog |
| efficiency, career | −0.14 | −0.05 | −0.09 | |
| QB | −0.22 | +0.09 | −0.07 | `qbq_x_tsh`/`qbq_x_xtgt` −0.53 in L2; the trees don't read them |
| **gap (Douglas − McConkey)** | +0.84 | +2.15 | **+1.50** | members' sum of shares +0.84 / +1.95 (trees interact) |

**So what made Douglas higher:** his role this week (teammate out, lead target: +1.1 from availability and the
season/short usage windows), the trees' reading of DEN's defence (+0.4), team context (+0.2) and the rookie flags
(+0.2). What spoke for McConkey, his 2025 role and efficiency and his career efficiency (−0.5 together), the lines
(−0.1) and the QB (−0.1), was too small to offset it. In the published export the QB family even pointed the other way
(+0.14 to Douglas); PR 64's QB columns turned it to −0.07. The lines enter mainly through the lean.

**The owner's two reasons in this case.** The QB is worth about 0.1 point in the members (and part of the lean). The
talent view (prior season and career) is worth about 0.5. Neither comes near the 1.5 points that the role inputs
gave Douglas. What actually decided the game was McConkey's share (33% vs the 17% used), which only the long view
(20%) and the injury-diluted history hinted at.

## Registry (written before any candidate was scored)

Base: main's WR blend (blendfix2 adopted: L2 with the derived inputs, M1, E4 + shift, line lean). In-model forms are
L2 block refits on blendfix2's schedule against its `combo_WR` refit (main's design); M1 is untouched, so a form moves
the served number by 0.5 x its L2 change, then the served lean is reapplied. Leans act on main's served number.
Scored rolling origin 2021–26, identical rows, paired, SE by team-game; control exactly 0. Targeted rows: WR rows
where main's served number and own_model (the champion) differ by 1.5+ points. Sound path: pooled, 2026, targeted
rows and targeted starters all z ≥ −1.

| # | Form | Owner's reason | What it is |
|---|---|---|---|
| K1 | `qbfree` | QB | the expected starter's quality columns already in L2 (`qb_good`, `qbq_x_tsh`, `qbq_x_xtgt`, `om_qvol`) at λ/100 |
| K2 | `qblev` | QB | new `qbl_x` = `qb_good` × `om_xpts_cq` (QB quality × usage level) in L2 at λ/100 |
| K3 | `talfree` | talent | long-view columns already in L2 (`p_fantasy_points_ppr_ps`, `p_fantasy_points_ppr_c`, `p_ep_rec_eff_c`, `p_ep_tgt_share_c`, `p_ep_tgt_share_ps`, `om_pick`) at λ/100 |
| K4 | `shgap` | talent | new `shgap_x` = (career target share − healthy last-4 share) × team expected targets, λ/100 |
| K5 | `effx` | talent | new `effx` = (career receiving points over expected − 1) × `om_xpts_cq`, λ/100 |
| K6 | `both` | both | K1 + K3 + K5 at once |
| K7 | `tal_lean` | talent | lean 0.5 toward the champion on rows where served and champion differ by 1.5+ and the player's career PPR a game (`p_fantasy_points_ppr_c`) lies on the champion's side of the served number |
| K8 | `qb_lean` | QB | lean 0.5 toward the champion (or the line lean, if larger) on rows whose expected starter is in the low QB tercile (`qb_good` < −0.022, blendfix2's cut) |

Also run: K0, the control (the base refit reproduced; must equal `combo_WR` exactly).

## 2. The owner's two reasons, on every WR row (2021–26)

`diag.py`. Main's served number (blendfix2's rebuilt walk-forward, leaned as served), own_model, actual points;
13,068 graded rows, 2,304 starters (top 24 a week by the served number). OLS with SEs clustered by team-game.
Diagnostics only.

### a. QB quality

**How much of the expected starter's quality each number carries** (coefficient on `qb_good` per +0.1, about 1.5 SD,
holding the usage core `om_xpts_cq`, the conditional share and the implied total):

| Rows | actual | served | own_model | leftover, actual − served | leftover, actual − own_model |
|---|---|---|---|---|---|
| all (13,068) | +0.19 (z 1.5) | +0.03 (z 0.9) | −0.00 | +0.16 (z 1.3) | +0.19 (z 1.6) |
| starters (2,304) | +0.76 (z 1.7) | **+0.39 (z 5.5)** | +0.27 (z 3.1) | +0.37 (z 0.9) | +0.48 (z 1.1) |

- The served number carries **more** of the QB's quality than own_model does on starters (0.39 vs 0.27 a +0.1 step).
  own_model carries it only through its volume and catch-rate inputs (`om_qvol`, `om_qcr` in `om_xtgt_cq`); the blend
  adds `qb_good` and its products with share and targets (PR 64) on top.
- What's left over (+0.4 a step on starters, actual − served) is not significant (z 0.9) and is no smaller for own_model.

**By QB tercile** (`qb_good` cut at −0.022 / +0.035):

| Tercile | starters | served vs own_model (MAE) | actual above served | actual above own_model |
|---|---|---|---|---|
| low | 496 | +0.24% (z 0.2) | 48.4% | 49.6% |
| mid | 759 | +2.53% (z 3.4) | 50.7% | 51.1% |
| high | 1,049 | +0.84% (z 1.4) | 52.5% | 53.4% |

- Starters with a better expected QB beat both numbers a little more often (52.5% above the served median against 48.4%
  in the low tercile). This drift is the same size in own_model, and the served number is no worse than own_model in any
  tercile. On main, the low tercile, where PR 64's served number had trailed own_model by 2.2%, is now level (+0.24%).
- **Answer:** the served WR number does not systematically under-project WRs with a better QB. There is a small,
  non-significant drift in both models. McConkey's QB edge was priced: about 0.1 point in the members, plus the lean.

### b. Player quality beyond the recent share

**Where they disagree.** On 3,050 rows (23%) the served number and own_model differ by 1.5+; own_model is closer on only
**43%** of them, and the served number beats it there by 6.2% of MAE (z 8.0, every season, 2.3% to 9.6%). The best
mix of the two on those rows is 0.87 served + 0.14 own_model. The Week 13 pair is the minority case.

**Which inputs tell who was right** (coefficient per SD in actual ~ served + input; on disagreement rows,
actual ~ served + own_model + input; own_model's hit rate when the input sides with it or against it):

| Input | leftover, all | leftover, starters | leftover on disagreement rows | own closer: input agrees / disagrees |
|---|---|---|---|---|
| career PPR a game | +0.03 | **+0.90 (z 2.3)** | −0.47 (z −1.9) | 44% / 42% |
| prior-season PPR a game | +0.08 | **+0.69 (z 2.1)** | −0.29 | 43% / 43% |
| career − healthy last-4 target share | +0.01 | **+0.37 (z 2.0)** | −0.21 | 41% / 45% |
| career target share | −0.03 | +0.52 (z 1.5) | −0.19 | 44% / 43% |
| prior-season target share | +0.02 | +0.50 (z 1.4) | −0.05 | 44% / 42% |
| career catch rate | +0.01 | +0.70 (z 1.6) | +0.03 | 45% / 42% |
| prior-season rec. points over expected | +0.01 | +0.65 (z 1.0) | −0.15 | 42% / 45% |
| career rec. points over expected | −0.02 | −0.21 | −0.14 | 44% / 43% |
| draft capital (log pick) | −0.17 (z −2.3) | +0.01 | +0.00 | 43% / 44% |
| rookie | **+0.23 (z 4.3)** | +0.27 | **+0.43 (z 3.4)** | 44% / 43% |
| age | **−0.25 (z −4.4)** | −0.21 | −0.35 (z −2.7) | 42% / 45% |
| expected QB quality | +0.07 | +0.29 | −0.04 | 44% / 43% |

- **No long-view input tells who is right when the two disagree**: own_model's hit rate is 41–45% whichever side the input
  is on. On disagreement rows, given both numbers, the long-view inputs add nothing or point the wrong way (career PPR
  −0.47, z −1.9).
- **Among starters the served number under-uses the long view**: career and last season's production and the
  career-over-recent share gap leave +0.4 to +0.9 points per SD (z 2.0–2.3). That is the owner's "better WR overall",
  and it is measurable. But it is a mean effect, and the median is not biased: starters whose career PPR a game is
  2+ above this season's score above the served median 50.2% of the time (414 rows), those within 2 points 52.6%,
  those 2+ below 49.2%. So the served number doesn't lean too hard on the short window at the median; the
  long view mostly predicts the upside tail, which MAE doesn't reward.
- **The leftover the data shows is the reverse of Douglas's case.** The served number under-projects rookies
  (+0.23, z 4.3) and young players (age −0.25, z −4.4), on disagreement rows too. Douglas, a rookie the blend rated
  highly, was the exception.

## 3. The registered forms, scored

`refit.py` (L2 block refits; K0, main's design refitted, equals blendfix2's `combo_WR` exactly, max difference 0),
`evaluate.py` (served as live: `final_eval.served`, whose re-serve of main's unleaned number equals
`final_WR.npy`; control 0 everywhere), `pair.py` (L2 fitted as of 2026 W13 on every earlier graded row. K0
reproduces the export's L2 on both rows, 8.43 and 9.27). 13,068 rows; 3,050 disagreement rows. Gains are the fall in
MAE against main's served number, % (z).

| Form | Pooled | W/T | 2021 .. 2026 | 2026 | Disagreement rows | Disagreement starters | Top 12 | Top 24 | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| control | +0.00% | 6/6 | 0 0 0 0 0 0 | 0 | 0 | 0 | 0 | 0 | — | — |
| K1 `qbfree` | −0.00% (z −0.2) | 5/6 | +0.00 −0.07 +0.02 +0.02 −0.01 +0.01 | +0.01% | −0.06% (z −1.6) | −0.05% | +0.01% | +0.02% | fail | **fail** |
| K2 `qblev` | −0.00% (z −0.3) | 5/6 | −0.00 −0.06 +0.02 −0.00 −0.01 +0.03 | +0.03% | −0.02% | −0.01% | +0.01% | +0.01% | fail | pass (level) |
| K3 `talfree` | **+0.04% (z 1.6)** | **6/6** | +0.04 +0.08 +0.02 −0.05 +0.02 +0.15 | **+0.15% (z 2.4)** | +0.03% | −0.02% | −0.02% | +0.02% | fail | **pass** |
| K4 `shgap` | −0.00% (z −0.6) | 4/6 | −0.00 −0.02 +0.00 −0.01 +0.00 +0.01 | +0.01% | −0.02% (z −2.1) | −0.01% | −0.01% | −0.01% | fail | fail |
| K5 `effx` | −0.00% | 6/6 | +0.02 −0.01 −0.01 −0.00 +0.00 −0.00 | −0.00% | −0.00% | −0.01% | −0.01% | +0.00% | fail | pass (level) |
| K6 `both` | **+0.06% (z 1.6)** | **6/6** | +0.04 +0.04 +0.08 −0.00 +0.01 +0.17 | **+0.17% (z 2.3)** | −0.03% | −0.05% | −0.02% | +0.07% (z 0.9) | fail | **pass** |
| K7 `tal_lean` | −0.37% (z −4.0) | 1/6 | −0.60 −0.32 +0.18 −0.30 −0.72 −0.45 | −0.45% | −1.42% (z −3.9) | +0.02% | −0.10% | +0.04% | fail | fail |
| K8 `qb_lean` | −0.08% (z −1.1) | 5/6 | −0.16 +0.05 +0.03 +0.10 −0.42 −0.09 | −0.09% | −0.10% | +0.65% (z 2.2) | +0.14% | +0.15% | fail | fail (pooled) |

| Form | Low-QB starters | Starters with career 2+ above this season | Rows moved > 0.5 | Week 13 McConkey / Douglas (gap) |
|---|---|---|---|---|
| main | — | — | — | 7.69 / 7.77 (−0.08) |
| K1 | +0.08% | +0.15% | 17 | 7.60 / 7.58 (+0.02) |
| K2 | +0.06% | +0.04% | 8 | 7.66 / 7.62 (+0.04) |
| K3 | +0.07% | +0.16% (z 1.4) | 124 | 7.76 / 7.68 (**+0.07**) |
| K4 | −0.01% | −0.02% | 0 | 7.65 / 7.75 (−0.10) |
| K5 | −0.01% | −0.03% | 7 | 7.69 / 7.77 (−0.08) |
| K6 | +0.20% (z 1.2) | +0.30% (z 1.8) | 258 | 7.67 / 7.53 (**+0.14**) |
| K7 | +0.20% | +0.27% | 2,127 | unchanged (Douglas's gap to own_model is 1.28, under 1.5) |
| K8 | +0.27% | +0.28% | 1,609 | unchanged (Douglas already takes the 0.5 line lean) |

**Verdicts.**
- **Nothing passes the 2-SE path.** The best gain is 0.06% against a 0.5% bar.
- **QB (owner's reason a):** freeing the QB columns (K1) fails on the disagreement rows (z −1.6). The QB × level input
  (K2) is level, and the QB lean (K8) helps starters (+0.65% on disagreement starters, z 2.2) but costs pooled
  (z −1.1, 2025 −0.42%). The data has nothing more to give the WR blend here: it already carries the QB more than
  own_model does (section 2a).
- **Talent (owner's reason b):** letting L2 use the long-view columns it already has (K3: last season's and career PPR a
  game, career efficiency, career and last season's share, draft capital at λ/100) passes the sound path: +0.04%,
  6/6 seasons, 2026 +0.15% (z 2.4). The other two talent forms, the share gap (K4, fails on disagreement rows) and the
  efficiency × level input (K5), are level or worse. The rule-based lean toward own_model when the long view agrees
  with it (K7) clearly loses (−0.37%, z −4.0).
- **K6 (K1 + K3 + K5)** has the largest pooled gain among the forms that pass (+0.06%, z 1.6, 6/6, 2026 +0.17%, top 24
  +0.07%) and flips the pair most (+0.14). Its parts: K3 carries the gain, K1 fails alone and K5 is level.
- Both K3 and K6 flip Week 13 to McConkey, but only by 0.07–0.14 points. **No measured form would have made the
  call clearly.** What decided the game was McConkey's 33% share, which no input before kickoff showed.

## 4. What to build next

1. **Full check of K3, then K6** (CLAUDE.md: before adopting anything that changes a fit; both are block-refit quick
   checks). Rebuild the WR walk-forward with `scripts/dev/blendfix/rebuild_wf.py` and the penalty vector, serve it with
   `final_eval.served` and compare against `final_WR.npy`. Adopt K3 if it holds the sound path; K6 only if its extra
   +0.02% over K3 holds, since its QB part failed alone.
   - **Wiring for K3** (no new input, no live code beyond the fit): add the six columns to
     `train_blend.L2_PENALTY["WR"]` at 0.01 (`p_fantasy_points_ppr_ps`, `p_fantasy_points_ppr_c`, `p_ep_rec_eff_c`,
     `p_ep_tgt_share_c`, `p_ep_tgt_share_ps`, `om_pick`). Then refit the WR export as of the current week
     (`blendfix2/export2.py` pattern) and rebuild the bt store's WR walk-forward file. The export records the penalties
     in its params. Add a test that breaking the multiplier fails (as `test_blend_derived` does for `qd_x`), and run
     parity (`parity_new.py`).
   - **K6 additionally:** the four QB columns at 0.01, and `effx` = (`p_ep_rec_eff_c` − 1) × `om_xpts_cq`, which is not
     a flag × level product. It needs a new kind of `DERIVED_X` entry (offset 1) in `blend_model`, the matching
     `data.add_derived` and `INPUT_EXTRA`, a matrix rebuild and the derived-input tests.
2. **The role-news gap, not talent or the QB.** The case turned on a teammate's status (Washington on IR gave Douglas
   +0.6) and on McConkey's healthy share (33% vs 17%). Round two's "played hurt" test already showed that cleaning the
   hurt games loses. The open question is narrower: a player whose **healthy** games (70%+ snaps) show a share well
   above his season share. Register it for the Tuesday research queue: input `share_healthy70 − share_s` × team
   targets, tested on returners to a full snap load.
3. **Rookies and young WRs are under-projected** on all rows and on disagreement rows (+0.23 a SD, z 4.3; age −0.25,
   z −4.4). It runs against the anecdote and was found while looking, so it is a hypothesis, not a result. Next round:
   register a rookie × level input and test it.
4. **A post-kickoff quirk** (not this research's change): the blend's saved state after a team kicks off drops
   Sleeper-only statuses for that team (Washington's IR), so a fast build or a re-score after kickoff would see a
   different row (Douglas 7.27 instead of 7.77). The published number is protected by the pregame ledger. A replay
   or wrap that re-scores from the saved state is not. Worth a guard or a note in `blend_live`.

## Full check (7 Dec 2026): K3 adopted

**Decision: K3 is adopted on the sound path** (WR's long-view columns at λ/100 in the Blend model's L2). **The
result is level:** +0.03% (z 1.1): no measurable gain, not harmful. Nothing passes the 2-SE path; the change models
something real (a player's long view) and every sound-path z is ≥ −1, so it is adopted on the sound path, not as an
improvement. It is a regularisation setting picked from eight quick-check candidates and confirmed on the same
history, and the quick check's +0.04% shrank to +0.03% when rebuilt. **K6 was not checked:** it needs a new offset-form derived input (`effx`, a `DERIVED_X` kind
with offset 1, a matrix rebuild, new derived-input tests), and its extra over K3 does not hold clearly in the quick
check (+0.02% pooled, but disagreement rows −0.03% against K3's +0.03%, and its QB part failed alone).

**Method.** Rows rebuilt from scratch: the WR walk-forward file rebuilt with `scripts/dev/blendfix/rebuild_wf.py` on
blendfix2's matrix (`.cache/blend/fix2/mat2_WR`; all six columns present) with the K3 penalties, every week 2021 W2 →
2026 W12 fitted by `train_blend.extend` as the weekly job does (L2 weekly, M1 at its refit weeks), into
`.cache/blend/wrwhy/wf_k3/WR.json.gz` (23 minutes). A control rebuild of main's design the same way
(`scripts/dev/wrwhy/rebuild_control.py`, `.cache/blend/wrwhy/wf_k0`). Both served as the live build serves them
(blendfix2 `final_eval.served`) and scored against main's served number (the bt store's `wf/WR.json.gz` at 868ff03,
re-served equal to `final_WR.npy`, checked) by `scripts/dev/wrwhy/full_check.py`: identical rows, paired, SE by
team-game. Targeted rows: |served − own_model| ≥ 1.5. Starters: each week's top 24 by base or candidate.

**Controls.** The control rebuild equals main on every row (max difference 0, control scores exactly 0). M1's series
in the K3 rebuild equals the control's exactly (max difference 0): the whole change is L2's.

| Against main's served number | Pooled | W/T | 2021 .. 2026 % | 2026 | Disagreement rows (3,050) | Disagreement starters | Top 12 | Top 24 | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| control (main's design rebuilt) | +0.00% (z 0.0) | 6/6 | 0 0 0 0 0 0 | +0.00% | +0.00% | +0.00% | +0.00% | +0.00% | — | — |
| **K3 rebuilt, served** | **+0.03% (z 1.1)** | **6/6** | +0.03 +0.06 −0.00 −0.01 +0.01 +0.10 | **+0.10% (z 1.6)** | −0.01% (z −0.1) | −0.01% (z −0.1) | −0.02% (z −0.3) | +0.00% (z 0.1) | fail | **pass** |
| K3 unleaned vs main unleaned | +0.04% (z 1.5) | 6/6 | +0.06 +0.08 +0.01 −0.01 +0.00 +0.11 | +0.11% (z 1.7) | +0.01% | −0.03% | −0.01% | +0.00% | fail | pass |

The rebuilt gain is smaller than the block refits' (pooled +0.03% vs +0.04%, 2026 +0.10% vs +0.15%, disagreement
rows −0.01% vs +0.03%), but every sound-path z is ≥ −1. Against own_model: main +2.42% (z 10.2), K3 +2.45% (z 10.4).
Served move on history: mean +0.009, SD 0.142, largest 1.50; 91 of 13,068 rows move more than 0.5.

Event subsets (`own_views` list), the research's own subsets and the player-season view (main's mean residual per
player-season, 4+ rows; "second half" = the later half of each such season, how fast we catch up):

| Subset | Rows | K3 vs main | Mean residual main → K3 |
|---|---|---|---|
| QB change | 1,286 | −0.09% (z −1.0) | +1.15 → +1.14 |
| a key teammate out | 3,526 | +0.08% (z 1.7) | +1.76 → +1.75 |
| returners | 1,734 | −0.00% (z −0.0) | +1.06 → +1.05 |
| a new team | 30 | −0.24% (z −0.4) | −0.43 → −0.45 |
| rookies | 1,801 | +0.08% (z 0.8) | +1.99 → +1.95 |
| low-QB starters | 510 | +0.06% (z 0.5) | +0.97 → +0.94 |
| starters with career PPR 2+ above this season | 426 | +0.15% (z 1.3) | +1.95 → +1.88 |
| top 10% of player-seasons (under-projected) | 1,304 | +0.08% (z 1.3) | +5.43 → +5.42 |
| ... their second half | 675 | +0.12% (z 1.8) | +6.12 → +6.13 |
| bottom 10% (over-projected) | 1,147 | +0.08% (z 0.7) | −1.38 → −1.41 |
| ... their second half | 596 | −0.15% (z −1.1) | −1.30 → −1.33 |

Watch: QB-change rows (z −1.0) and the over-projected seasons' second half (z −1.1). Neither is an adoption bar.

**Week 13 pair** (the WR export refitted as of 2026 W13 on the rebuilt file; `case.py`, pregame rows of 6 Dec 17:36
UTC): main McConkey 7.69 / Douglas 7.77 (−0.08); **K3 McConkey 7.76 / Douglas 7.69 (+0.07)** (L2 8.43 → 8.58 and
9.27 → 8.93; M1 unchanged). The quick check's pair is reproduced. The call flips by 0.07 points, which is within
noise: it is not evidence for K3.

**What changed.**
- `scripts/blend_model.py`: `L2_PENALTY` now lives here (one definition; `train_blend.L2_PENALTY` is the same
  object), WR adds `WR_LONG_VIEW` at 0.01. The penalty is part of the input design: `input_tag(pos)` =
  {"extra", "l2_penalty"}, written by `rebuild_wf.py` on the file and by `extend` on every week.
  `wf_input_problem` refuses a file or week fitted with other multipliers; a tag without "l2_penalty" reads as
  `L2_PENALTY_UNTAGGED` (the multipliers before this round, frozen), so TE's and RB's existing files still load and
  main's old WR file is refused. `export_penalty_problem` compares an export's L2 `fit.params.penalty`.
- `scripts/dev/train_weekly.py`: `check_export_penalty` in verify and `check_export` (the overlay), so an export
  fitted before a penalty change is never committed or overlaid as current.
- `data/models/blend_WR/`: L2.json and export.json refitted as of 2026 W13 with full guards (the six columns are in
  the input guard); M1.json and champ.json byte-identical.
- Tests (`tests/test_blend_derived.py`, `PenaltyDesign` and the registry): the registered penalties; the tag; an old
  WR file, a week from older code or another penalty refused; TE/RB untagged files still load; an export with other
  penalties refused; **the shipped exports were fitted with the current penalties** (breaking `L2_PENALTY` fails
  it and the registry test); `fit_l2`'s vector applies λ/100 to the long-view columns. Fixtures in
  `test_train_workflow.py` and `test_blend_extra_train.py` carry the new tag.

**Checks.** `scripts/dev/rankdrift_check.py --season 2026 --week 13`: RB 108, WR 182, TE 104 rows, 0 differ, every
position on its blend recipe (WR E4+s), kicked-off moved 0, no warnings. `python3 scripts/dev/gate.py --no-numpy`:
2,412 tests OK (66 skipped). Preflight checks with the new code on the bt store: RB and TE files and exports
accepted; its WR file and export refused (penalty); the rebuilt WR file and the new export accepted.

**For `blend-train`** (not pushed): replace exactly
- `wf/WR.json.gz` ← `.cache/blend/wrwhy/wf_k3/WR.json.gz` (sha256 c922caab…7f3cab; 96 weeks, every week tagged);
- `models/blend_WR/L2.json` ← `data/models/blend_WR/L2.json` (sha256 e9fc6149…5ca7);
- `models/blend_WR/export.json` ← `data/models/blend_WR/export.json` (sha256 5d775525…b241).
M1.json, champ.json and every RB/TE file stay as they are.
- **Push order:** merge this branch to main first, then push the three WR files before Tuesday 13:17 UTC, or at the
  latest before Wednesday's 13:17 retry. Never push them before the merge: main's code would extend the K3 file with
  the old penalties silently (`reports/wr_longview_review.md` §1, case c). A late push stops RB and TE training too,
  because `ready()` refuses the whole job when any position's file is refused (train_weekly.py, case b).

**CLAUDE.md wording (proposed, under the Blend model's WR line):** "WR's L2 fits the player's long view (last season's
and career PPR a game, career efficiency, career and last season's target share, draft capital) at λ/100 (gap-wr,
7 Dec 2026, `reports/research_mcconkey_douglas.md`: level, +0.03% (z 1.1), not harmful; adopted on the sound path).
L2's penalties are part of the input design: the walk-forward tag and the export record them, and a file or export
fitted with others is refused. On `blend-train`, merge first, then push the WR files before Tuesday's 13:17 UTC run
(at the latest before Wednesday's retry); never before the merge."
