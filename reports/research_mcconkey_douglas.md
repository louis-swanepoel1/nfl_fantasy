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
