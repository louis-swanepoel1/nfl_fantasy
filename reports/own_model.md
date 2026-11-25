# Our own projection, with no Sleeper input (Nov 2026)

The owner asked us to stop depending on Sleeper's projection in model training. This adds a separate projection that never reads it: `scripts/own_model.py` (stdlib, runtime) and `scripts/own_model_eval.py` (numpy, offline). Numbers are in `reports/own_model.json`. The live board is unchanged: every position's switch in `data/own_switch.json` is off.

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
| K | no | 3/6, 2026 z −1.5 (pooled −0.35%) |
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
