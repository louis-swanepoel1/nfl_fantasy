# QB changes against our own projection: the upgrade layer

**The owner's ask:** Sleeper under-reacts when a team upgrades at QB. After an upgrade, WRs score 1.15× and
RBs 1.27× Sleeper's projection (`reports/qb_quality.md`). Take that into account on the board.

**The target is actual points, not Sleeper's number.** Everything here is measured and fitted against the
league-scored actual points.
- The baseline is **our board projection**: the live designs in `reports/design_selection.json`
  (`calibrate.py`'s walk-forward twin of `matrix.Models.predict`), times the game-script layer where it
  applies (TE).
- It covers every graded week of 2020–2026; 2026 runs through Week 11.
- Sleeper appears only as a benchmark column.

Code:
- `scripts/qb_upgrade_fit.py` (offline; writes `data/qb_upgrade_params.json` and `reports/qb_upgrade.json`)
- `qb_quality.qb_upgrade_adj(pos, value, row)` (runtime, stdlib)
- tests in `tests/test_qb_quality.py`

## 1. Actual ÷ projection by QB change, 2021–2026

**QB change** = the expected starter's index minus the index of the QBs behind the player's recent numbers
(`qb_good_delta`, point-in-time).

Our board sits below actual everywhere, on purpose. Points are skewed and MAE rewards the median, so even
rows with no QB change run at 1.063 (RB), 1.034 (WR) and 1.025 (TE). "vs unchanged" divides that level out:
it is the QB effect our projection misses.

| | Downgrade 0.08+ | Downgrade 0.05–0.08 | No change (±0.03) | Upgrade 0.03–0.05 | Upgrade 0.05–0.08 | **Upgrade 0.08+** |
|---|---|---|---|---|---|---|
| RB, ours vs unchanged | **0.90** (n 322) | 0.91 (232) | 1.00 (5,192) | 0.99 (302) | 0.96 (294) | 1.10 (292) |
| RB, Sleeper (benchmark) | 1.03 | 1.03 | 1.06 | 1.10 | 1.08 | **1.38** |
| WR, ours vs unchanged | **0.94** (473) | 0.96 (364) | 1.00 (8,633) | 0.98 (509) | 0.98 (417) | 0.99 (391) |
| WR, Sleeper (benchmark) | 0.99 | 0.98 | 1.01 | 1.03 | 1.02 | **1.18** |
| TE, ours vs unchanged | 0.89 (179) | 1.07 (163) | 1.00 (4,079) | 1.06 (199) | 1.07 (152) | 0.91 (136) |

**Our board already absorbs the upgrade effect that Sleeper misses.**
- After a big upgrade (+0.08 or more), WRs score 0.99× our projection. Sleeper's projection is 1.18× under
  on the same rows.
- Pooled over every upgrade of 0.03 or more (2,692 rows), the excess bias is **−0.02 ± 0.11 points** (ratio
  0.997).
- The only hint is RB +0.08 at 1.10, but RB upgrades of 0.03–0.08 run under 1.
- Sleeper-sized multipliers would make the board worse. ×1.27 for RB and ×1.15 for WR on those rows would
  put them at about 0.86× actual: a 14% over-projection.

**Downgrades are what our board misses.**
- After a downgrade, our projection is too high:
  - RB 0.90–0.91, an excess of −0.60 ± 0.20 points;
  - WR 0.94–0.96, −0.22 ± 0.18 points.
- Pooled over all downgrades of 0.03 or more (2,396 rows), the excess bias is −0.26 ± 0.11 (z −2.3).
- Sleeper is about right on those same rows.

## 2. The layer

**Form.** mult = 1 + b × delta when |delta| ≥ threshold, with b per position and side (upgrade or
downgrade), capped at 0.85–1.30. In the fit, actual = k × projection × (1 + b × delta), where k is the
unchanged-row level, so b is the QB effect alone.

**Shrinkage.**
- b = b_raw × b_raw² ÷ (b_raw² + se²). This is the empirical-Bayes posterior mean with a normal prior of
  variance b_raw².
- An estimate at 1 SE keeps half; at 2 SE it keeps 80%; at 3 SE it keeps 90%.
- Standard errors are clustered by team-game.

**Rolling origin.** For each season Y, the threshold (0.03, 0.05 or 0.08) and the b's are fitted on the
seasons before Y (2020 included) and applied to Y. The threshold chosen was 0.05 for 2021 and 0.08 for
2022–2026.

| Side, rolling 2021–26 | All-rows MAE | Affected rows MAE | Excess bias, affected rows (pts) | n |
|---|---|---|---|---|
| Upgrades, all positions | −0.03% (z −2.1): worse | −0.27% | −0.02 → −0.04 | 2,692 |
| RB upgrades | −0.06% (z −3.0) | −0.59% | +0.09 → 0.00 | 888 |
| WR upgrades | +0.01% (z 0.4) | +0.16% | −0.16 → −0.09 | 1,317 |
| TE upgrades | −0.10% (z −2.2) | −1.3% | +0.16 → +0.06 | 487 |
| **Downgrades, all positions** | **+0.05% (z 2.8, 6/6 seasons)** | +0.58% | **−0.26 → −0.13** | 2,396 |
| **RB downgrades** | +0.06% (z 1.2, 6/6) | +0.59% | **−0.60 → −0.33** | 746 |
| **WR downgrades** | +0.02% (z 3.3) | +0.30% | −0.22 → −0.20 | 1,161 |
| TE downgrades | +0.10% (z 1.9) | +1.5% | +0.16 → +0.36: worse bias | 489 |

**Adoption rule** (the owner's, per position and side): it must cut the bias on the affected rows without
making all-rows MAE worse (pooled z above −1).
- **Applied: RB and WR downgrades.**
  - Live b: RB 0.81 (raw 0.95 ± 0.39) and WR 0.50 (raw 0.64 ± 0.33), at threshold 0.08.
  - A back whose QB drops 0.15 is cut 12%; a receiver 8%. Example: DeVonta Smith with Milton in for Hurts
    is −8%.
- **Not applied: upgrades at every position, and TE downgrades.**
  - Live upgrade b's are RB +0.09 (raw 0.35 ± 0.60), WR −0.72 (raw −0.88 ± 0.42) and TE +0.02 (raw
    0.26 ± 0.82).
  - None of them finds an under-reaction to correct.
  - Applying them made all-rows MAE worse at RB and TE.

**How big and how certain.**
- The effect is small and rare. Only about 1 skill row in 8 has a downgrade of 0.08 or more.
- The applied layer moves those rows by 4–12% and halves their excess bias.
- All-rows MAE gains 0.05%, consistent across seasons (z 2.8) but far under the protocol's 0.5% bar.
  Adopted under the owner's rule, not `protocol.adopt`.

## 3. Hook (matrix.live, right after the script_adj block)

```python
        # QB-change layer (scripts/qb_quality.py, reports/qb_upgrade.md): our projection runs
        # too high after a QB downgrade (RB, WR); upgrades are already absorbed.
        qmult, qd = qb_quality.qb_upgrade_adj(r["pos"], v, r)
        if qmult != 1.0:
            contrib = contrib + [{"factor": "qb_change", "label": qd["label"],
                                  "value": round(qmult, 3), "points": qd["points"]}]
            v = v * qmult
```

**Board label** (situational adjustments): `qd["label"]`, e.g. "QB downgrade −8%: J.Milton in for
J.Hurts". An upgrade would read "QB upgrade +10%: S.Darnold in for G.Smith" if a side is ever switched on.

**Inputs.** The row fields `qb_good_delta`, `qb_name` and `qb_behind_name` come from
`qb_quality.factors()` in `matrix.week_rows`, which is already hooked. `qb_name` and `qb_behind_name` are new
keys. They are not needed in PACK_KEYS.

**Re-fitting.** Rerun `python scripts/qb_upgrade_fit.py` after any change to the designs or the rows; it
takes about 2 minutes.
