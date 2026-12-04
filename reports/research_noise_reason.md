# Rule 3 by reason: is a 45+ pass game noise because of the score? (4 Dec 2026)

**Question (owner, 4 Dec):** a noisy game counts at half weight (`model.NOISE_WEIGHT` 0.5). "This should just be weighted or assigned a reason." Flat weights 0, 0.25 and 1 were level before (`reports/protocol.md`). Untested: the reason.

**Pre-registered** (`reports/registry/noise_reason_20261204.jsonl`, committed before the run). Primary: a game that is noise **only** because his team threw 45+ passes counts at **w = 1 − s**. Here s is the share of that game's pass attempts thrown while trailing by 9+ (nflverse play-by-play: no sacks or two-point tries; the score at the snap; `scripts/noise_reason.py`). Teammate-absence noise, a game with both reasons, and a game with no play-by-play stay at 0.5. The same weight applies in the 4-game window, last season's fill and the WR/TE season blend. Diagnostic: w = 1 − 0.5·s.

**Method** (`scripts/research_noise_reason.py`): every skill row from 2020 to 2026 has its role recomputed with the rule on. The volume model's points move by the share deltas (as in the rule3 family), and vacated moves pro rata. own_model is walked rolling origin 2021–26 (`own_model_exp.Runner`). The control, run through the same override path, scores exactly 0 at every position and season. Targeted rows have a 45+-only game in their window or WR/TE season games: 13,907 rows, 8,014 graded.

**The data:** 45+ attempt games split into two groups. 37% were played with s < 0.2 (a game plan) and 40–48% with s > 0.5 (chasing). The rule moves the volume input by about ±0.1 points, because a share in a chasing game is close to his usual share.

| Primary w = 1 − s | pooled | z | seasons won/tied | 2026 (z) | targeted rows (z) |
|---|---|---|---|---|---|
| RB | +0.00% | 0.19 | 6/6 | −0.01% (−0.98) | n 1,705, −0.02% (−0.65) |
| WR | −0.00% | −0.33 | 4/6 | −0.02% (−1.33) | n 4,337, −0.01% (−0.82) |
| TE | −0.01% | −1.05 | 4/6 | +0.03% (+1.68) | n 1,972, −0.02% (−1.01) |

Event subsets (primary): every |gain| is 0.07% or less. WR on QB change is −0.04% (z −2.0) and TE returners −0.07% (z −1.9). Diagnostic (1 − 0.5·s): RB +0.00 (z 0.3), WR +0.01 (z 1.35, 6/6), TE −0.01 (z −1.5). It is not adoptable.

**Verdict.** No position passes the 2-SE path, because every gain is under 0.03% against a 0.5% bar. **WR and TE fail** the sound path (WR 2026 z −1.33; TE pooled z −1.05). **RB clears the not-harmful z bars** (pooled 0.19, 2026 −0.98, targeted −0.65), but its gain is +0.00%: the reason exists in the data and does not move the projection. Keep 0.5 for every noisy game. The reason doesn't matter because a share (unlike volume) from a game spent chasing is already close to normal.

**Wiring:** removed from the live code on 4 Dec (code hygiene, `reports/hygiene_2026_12_04.md`): `model.NOISE_BY_REASON`, `NOISE_BY_REASON_POS` and `TRAIL_SHARE` are gone, and `model.noise_weight` is the half-weight rule only. The tested variant lives in `scripts/research_noise_reason.py` (`by_reason(k)`, `TRAIL_SHARE`), which reproduces these results. Results: `reports/research_noise_reason.json`. Was: `model.NOISE_BY_REASON` (OFF), `NOISE_BY_REASON_POS = ("RB",)` and `TRAIL_SHARE`, which no live build fills. With the switch off, every weight is as before. Tests: `tests/test_rules_volume.py` `NoiseByReason`. Breaking the weight rule fails a test. Results: `reports/research_noise_reason.json`.
