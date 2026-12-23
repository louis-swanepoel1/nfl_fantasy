# Stage 11: the Base model's prior and shape constants

22 Dec 2026. Stage 11 of `reports/constants_inventory.md` (owner, 22 Dec: every number must show how it was
derived). Code: `scripts/dev/stage11/run.py`, `table.py`; registry: `reports/registry/stage11_base_priors.jsonl`
(each family's grid and its primary, the nested pick, registered before any grid score); every number below:
`reports/registry/stage11_base_priors.json`. **Nothing live changes and no switch is added:** no value beats
today's, so there is nothing to wire. `tests/test_base_priors.py` (in the deploy gate) pins the measured values
to `FIELDS_VERSION` 18.

## Verdict

| Constant | Today | Verdict | Evidence (Base MAE, rolling origin 2021–26, + = better than today) |
|---|---|---|---|
| `SHRINK_K` (games of position prior in `om_shr`) | 3 | **MEASURED, stands** | Level from 0.5 to 9: RB within +0.02%, WR −0.02% to +0.04% (4.5: z 1.5), TE +0.02% (1.5) to −0.07% (9). Nested pick: RB −0.02% (z −0.8), WR −0.05% (z −1.0), TE −0.00% (z −0.2) |
| `PREV_W` (last season's games count half) | 0.5 | **MEASURED, stands** | 0.25 to 1.0: RB +0.00% to −0.03%, WR +0.04% to −0.07%, TE −0.05% to +0.03% (WR and TE pull opposite ways), K +0.01% (z 2.0) to −0.02% (z −2.5). Nested: RB −0.02% (z −0.9), WR +0.04% (z 1.0; 2026 −0.04%), TE +0.02% (z 1.0), K +0.01% (z 1.6). 0 cannot run (the code divides by it) |
| `PRIOR_PPG` (QB 10, RB 5, WR 5, TE 4), scaled as one | ×1 | **MEASURED, stands** | ×0.5 to ×1.5: RB −0.04% to +0.00%, WR +0.05% (×0.5, z 1.6) to −0.01%, TE +0.01% to −0.02%. Nested: RB −0.00%, WR −0.02% (z −0.6), TE −0.05% (z −1.8) |
| `PPC_PRIOR` / `PPT_PRIOR` (points a carry / a target), scaled together | ×1 | **MEASURED, stands** | ×0.5 to ×1.5: RB +0.05% (×0.5, z 1.1) to −0.03%, WR −0.01% to +0.03% (×1.5, z 1.5), TE +0.03% to −0.02%. Nested: RB +0.02% (z 0.6), WR +0.02% (z 1.2), TE −0.00% |
| `COND_K` (games of pro-rata share a conditional share is shrunk toward) | 3 | **MEASURED, stands** | 0.75 to 9: RB −0.03% to +0.01%, WR +0.02% to −0.02%; TE does not read it. Nested: RB −0.01% (z −1.0), WR −0.01% (z −0.5) |
| `PART_N` (team's last games in the share denominator, WR and TE) | 4 | **MEASURED, stands** | 2 to 8: WR within +0.01% (6: z 2.6 on a gain of 0.0006 points), TE within ±0.01%. Nested: WR +0.01% (z 1.6; 2026 −0.00%), TE −0.00% (z −0.4) |
| `COND_CORE_TGT` 0.10 / `COND_CORE_CAR` 0.30 | | **MEASURED at ±50%, stands** (low influence, no grid) | 0.05/0.15 and 0.15/0.45: RB ∓0.01% (z ∓0.3), WR ∓0.01% (z ∓0.8) |
| `LEVEL_K` | 1 | **Not a model input: stays CHOSEN, moot** | ±50% moves no Base input at any position (exactly 0). It shapes `om_pl`, "computed, not inputs" |
| `FORM_HL` (1, 2, 3, 4) | | **Not a Base input: untested here** | No Base input reads the `om_ew*` fields (tested as additions in `own_model_exp.py`'s form family, never inputs). The Blend's store builds `p_form_*` on these half-lives, so only a Blend rebuild can judge them |

**No owner decision.** Every curve is flat: the largest move at any position for any value run is 0.07% of the
error (0.003 points a player-week), and no nested pick passes any adoption path (`protocol.verdict`: path None
on all 17 position × family results). Why: the fit sets a weight on each input, and a prior only changes how
fast an input settles in a player's first games; the model also holds `om_ppg`, `om_g`, `om_ppg_prev` and the
weekly ranks beside `om_shr`, which soak up the difference.

## Method
- **Rows and control.** `own_model_eval`'s rows (every player-week 2020–26, graded 2021–26), `FIELDS_VERSION`
  18. A variant sets one module constant, re-makes every `om_*` field from history (`own_model.add_fields`,
  the method of `own_model_exp.refields`), refits the Base model each week on earlier weeks
  (`own_model_eval.walk`: median fits at RB/WR/TE, the rank gate as live) and is compared with today's value
  on identical rows, paired, SEs clustered by team-game, seasons at equal weight. **The no-change control
  re-made the fields and scored exactly 0** (no field moved).
- **Sensitivity first** (one at a time, ±50%), then a grid for every family that moves an input:
  `SHRINK_K` 0.5–9, `PREV_W` 0–1, `COND_K` 0.75–9, `PART_N` 2–8, `PRIOR_PPG` and `PPC/PPT` ×0.5–1.5.
  36 variants walked, all reported in the registry.
- **Nested pick (the primary, one per family and position):** each test season 2022–26 is scored at the grid
  value with the lowest equal-season-weight MAE over the seasons before it (2021 on), against today's value.
  2026 is the last test season. Ties go to the value nearest today's.
- **Positions.** None of these constants is an input at QB or DEF (no field in their feature lists moved under
  any variant), so the two served Base positions cannot move; K reads `PREV_W` only (`om_k_ppa`). RB, WR and TE
  are served by the Blend: Base MAE is reported here, and a served verdict would need the Blend's stores and
  members rebuilt under the new value.
- **The 75/25 target-share split was not touched** (a later stage, owner: "Re-derive it").

## Sensitivity ranking
Largest |pooled change| at any position, any value run:

| Rank | Constant | Largest move | Inputs it shapes |
|---|---|---|---|
| 1 | `SHRINK_K` | 0.07% (TE at 9) | `om_shr` and the news × share input: RB 3, WR 5, TE 2 inputs |
| 2 | `PREV_W` | 0.06% (WR at 1.0) | RB 11, WR 10, TE 2 inputs, K 1 (`om_k_ppa`) |
| 3 | `PRIOR_PPG` | 0.05% (WR at ×0.5) | RB 5, WR 6, TE 4 |
| 4 | `PPC_PRIOR`/`PPT_PRIOR` | 0.05% (RB at ×0.5) | 2 inputs each (expected points) |
| 5 | `COND_K` | 0.03% (RB at 0.75) | RB 6, WR 4 |
| 6 | `COND_CORE_*` | 0.01% | RB 6, WR 4 |
| 7 | `PART_N` | 0.01% | WR 4, TE 4 |
| 8 | `LEVEL_K`, `FORM_HL` | 0 | none |

For scale: one adopted input this season was worth +0.3% to +1.7% (league points, the long view).

## Curves (pooled MAE change against today's value, 2021–26)

| `SHRINK_K` | 0.5 | 1 | 1.5 | 2 | **3** | 4.5 | 6 | 9 |
|---|---|---|---|---|---|---|---|---|
| RB | +0.02% | +0.01% | +0.01% | +0.00% | 0 | +0.00% | +0.01% | +0.00% |
| WR | −0.02% | −0.02% | −0.02% | −0.00% | 0 | +0.04% | +0.03% | +0.02% |
| TE | −0.01% | +0.02% | +0.02% | +0.02% | 0 | −0.02% | −0.04% | −0.07% |

| `PREV_W` | 0.25 | 0.375 | **0.5** | 0.625 | 0.75 | 1 |
|---|---|---|---|---|---|---|
| RB | +0.00% | +0.01% | 0 | −0.01% | −0.02% | −0.03% |
| WR | +0.04% | +0.03% | 0 | −0.01% | −0.03% | −0.07% |
| TE | −0.05% | −0.02% | 0 | +0.01% | +0.02% | +0.03% |
| K | +0.01% | +0.01% | 0 | −0.01% | −0.01% | −0.02% |

| `COND_K` | 0.75 | 1.5 | 2 | **3** | 4.5 | 6 | 9 |
|---|---|---|---|---|---|---|---|
| RB | −0.03% | −0.01% | −0.01% | 0 | +0.00% | +0.01% | +0.01% |
| WR | +0.02% | +0.01% | +0.01% | 0 | −0.01% | −0.01% | −0.02% |

| `PART_N` | 2 | 3 | **4** | 5 | 6 | 8 |
|---|---|---|---|---|---|---|
| WR | +0.00% | −0.00% | 0 | +0.00% | +0.01% | +0.01% |
| TE | +0.00% | −0.01% | 0 | −0.00% | −0.00% | +0.00% |

| Scale | ×0.5 | ×0.75 | **×1** | ×1.25 | ×1.5 |
|---|---|---|---|---|---|
| `PRIOR_PPG` RB | −0.04% | −0.02% | 0 | +0.00% | −0.01% |
| `PRIOR_PPG` WR | +0.05% | +0.01% | 0 | +0.00% | −0.01% |
| `PRIOR_PPG` TE | +0.00% | +0.01% | 0 | −0.01% | −0.02% |
| `PPC/PPT` RB | +0.05% | +0.03% | 0 | −0.02% | −0.03% |
| `PPC/PPT` WR | −0.01% | −0.01% | 0 | +0.01% | +0.03% |
| `PPC/PPT` TE | +0.03% | +0.02% | 0 | −0.02% | −0.02% |

## Nested pick (the primary): each season at the value its earlier seasons chose

| Family | Pos | Picks 2022 → 2026 | Pooled 2022–26 | 2026 | Seasons won or tied | Path |
|---|---|---|---|---|---|---|
| `SHRINK_K` | RB | 1, 0.5, 9, 0.5, 0.5 | −0.02% (z −0.8) | +0.04% (z 0.6) | 4 | none |
| | WR | 9, 9, 6, 6, 4.5 | −0.05% (z −1.0) | +0.07% (z 1.6) | 4 | none |
| | TE | 1, 1.5, 1.5, 2, 2 | −0.00% (z −0.2) | +0.04% (z 1.2) | 5 | none |
| `PREV_W` | RB | 0.375, 0.5, 0.25, 0.25, 0.25 | −0.02% (z −0.9) | −0.09% (z −1.0) | 4 | none |
| | WR | 0.25 every season | +0.04% (z 1.0) | −0.04% (z −0.3) | 5 | none |
| | TE | 1.0 every season | +0.02% (z 1.0) | +0.11% (z 1.7) | 5 | none |
| | K | 1, 0.25, 0.25, 0.25, 0.25 | +0.01% (z 1.6) | +0.03% (z 1.3) | 5 | none |
| `COND_K` | RB | 1.5, 0.75, 1.5, 1.5, 3 | −0.01% (z −1.0) | 0 | 4 | none |
| | WR | 0.75 every season | −0.01% (z −0.5) | −0.00% (z −0.1) | 4 | none |
| `PART_N` | WR | 6 every season | +0.01% (z 1.6) | −0.00% (z −0.0) | 5 | none |
| | TE | 4, 2, 2, 2, 2 | −0.00% (z −0.4) | −0.02% (z −1.1) | 3 | none |
| `PRIOR_PPG` | RB | ×1.25 every season | −0.00% (z −0.2) | −0.00% | 5 | none |
| | WR | ×0.5 every season | −0.02% (z −0.6) | −0.04% (z −0.8) | 4 | none |
| | TE | ×1.5, 1.5, 1.25, 0.75, 0.75 | −0.05% (z −1.8) | +0.00% | 3 | none |
| `PPC/PPT` | RB | ×1.5, 0.5, 0.5, 0.5, 0.5 | +0.02% (z 0.6) | +0.13% (z 1.7) | 5 | none |
| | WR | ×1.5 every season | +0.02% (z 1.2) | −0.00% (z −0.1) | 5 | none |
| | TE | ×0.5 every season | −0.00% (z −0.1) | +0.06% (z 0.5) | 4 | none |

The picks wander (RB's `SHRINK_K` goes 1, 0.5, 9, 0.5) or sit at a grid edge with a result inside 1–2 SE of
zero: the signature of a flat curve. Positions also disagree on direction (`PREV_W`: WR lower, TE higher;
`PPC/PPT`: RB lower, WR higher), so one shared value has no better setting, and a per-position value would
be six more numbers chosen on z 1–1.6.

## Pick-right (`scripts/pairwise.py`)
- **QB (served by Base): 66.97% of 46,775 pairs, close pairs (within 3 points) 54.66%.** Unchanged by every
  variant: no constant here is a QB input.
- `PREV_W` 0.25 against today, same pairs: K 55.35% v 55.32%, RB 74.65% v 74.64%, WR 71.97% v 71.95%,
  TE 71.70% v 71.71%. At 1.0: K 55.27%, RB 74.61%, WR 71.90%, TE 71.71%. Level.

## Watch list (nothing to adopt)
- **K, `PREV_W` 0.25:** pooled +0.01% (z 2.0), nested +0.01% (z 1.6), 5 of 5 seasons won or tied; 0.0005 points
  a kicker-week and pick-right +0.03 points. Under the small-win path's bar (pooled over 2 SE on the nested
  path: it is 1.6). K is the one served position this touches without a Blend rebuild. Re-read at season end.
- **WR, `PART_N` 6:** pooled +0.01% (z 2.6), nested z 1.6, 2026 level. The gain is 0.0006 points.

## If a value were changed later
Every constant here except `LEVEL_K` shapes fields the Blend reads (`fsg/champ.py` rebuilds the champion's
`om_*` fields; `fsg/player.py` reads `SHRINK_K`, `PREV_W`, `PRIOR_PPG` and `FORM_HL` directly). A new value is a
field change: a `FIELDS_VERSION` bump, rebuilt stores and members, and a `blend-train` push on the owner's
word. `tests/test_base_priors.py` fails if one is edited at version 18.

## Found beside it (not tuned; still CHOSEN, low reach)
- Unnamed literals in the same formulas: the efficiency priors' weights (20 carries, 15 targets), `om_ret`'s
  one game of prior, `level_fields`' 2 games and 4-game reliability, the Kalman opportunity prior (5.0, 16.0).
- `FORM_HL` and the `p_form_*` half-lives are a Blend question (a member-level test on a rebuilt store).
- `usage_hl` (the usage behind availability-adjusted shares) was tested in the form rounds (hl 2, 3, 4, 6).

## Reproduce
`STAGE11_OUT=<scratch> python scripts/dev/stage11/run.py base`, then `vars`, then `table` (about 15 minutes on
4 cores; numpy; reads `.cache`, writes only to the scratch folder and the registry).
