# Rule 3 by the player's own usage: does a big-share game deserve full weight? (16 Dec 2026)

**The answer.**
1. **Rule 3 is not what holds Pat Bryant at 8.6.** None of his games is marked noise (Denver threw 29–40 passes in his last five; nobody's absence inflated his role). With the rule off, or with the new form on, his Week 15 number is 8.6 either way.
2. **The rule barely reaches a served WR number.** It moves one Base input (`vol`, and `vacated` with it). The Blend serves WR from two members that almost ignore that input; the Base model itself moves 0.01 points on an affected WR row.
3. **The owner's form (a 45+ pass game counts fully when his own share in it was at or above his usual) passes the sound-and-not-harmful path at RB, WR and TE, and changes nothing:** pooled +0.00% / −0.00% / +0.00% (z 0.95 / −1.0 / 0.15). WR sits exactly on the z −1 bar, so it needs a full check before any adoption.
4. **Players with a recent season-high share game do not beat our number more than half the time:** WR 47.8% (all WR rows 47.7%), RB 49.6%, TE 49.9%. We are not under-reading a usage spike in general.
5. **Wired, off:** `model.NOISE_OWN_USAGE_POS = ()`. Turning it on changes `vol`/`vacated`, which the Blend's stores hold, so it needs a `FIELDS_VERSION` step and the stores rebuilt. Not worth it for a 0.00% effect; recommend leaving it off.

**Owner (16 Dec 2026):** "This needs to be revisited: It also counts one huge passing game at half weight, by our "one game is noise" rule. It can't be a flat rule. Big target game shows he gets used. Should help predictions."

## 1. Reach: what reads the noise weight

`model.role` weights each game of the 4-game window, last season's fill and the WR/TE season blend by `model.noise_weight`. The result is his weighted target and carry share, and only that.

| Reader | What it reads | Reach |
|---|---|---|
| Volume model (`Ctx.skill_week`) | share × team volume → `vol`, `exp_targets`; `vacated` scales with it | direct |
| Base model (`own_model.py`) | `vol` and `vacated`, two of its inputs | 0.026 (RB), 0.009 (WR), 0.015 (TE) points a changed row under the tested form |
| Blend, median regression (L2) | `vol` is one of 1,731 columns; WR coefficient 0.037 per SD (5.2 points), so 0.007 points per point of `vol` | about 0.002 points |
| Blend, trees (M1) | `vol` in 16 of 5,600 splits at WR (RB 6, TE 3) | near nil |
| Blend, Base as a member | RB this week (up to 0.77 of the stack on lead backs), RB/TE later weeks (a third), TE this week (a quarter to a third); WR never, except through the line, QB-change and return leans (weight up to 0.5) | RB ≤ 0.02, TE ≤ 0.005, WR ≈ 0 |
| The feature store's own share windows (`p_*_tsh_*`, `p_ep_tgt_share_*`) | raw games, no noise rule | none |
| Display (`weighted_share`, "excluded" games), waivers' role read | the share itself | display |

So at WR the rule touches the served number only through `vol` inside L2 and M1, where it is worth thousandths of a point, and through the leans. It reaches RB most, and there it is worth hundredths.

### Pat Bryant, Week 15 2026

| Week | Targets | Team passes | Target share | Marked noise |
|---|---|---|---|---|
| 14 | 6 | 37 | 18.2% | no |
| 13 | 8 | 29 | 29.6% | no |
| 12 | 7 | 40 | 17.5% | no |
| 11 | 4 | 35 | 12.5% | no |
| 9 | 5 | 37 | 14.7% | no |
| 5–8 | missed | | | |
| 4 | 3 | 42 | 7.9% | no (left hurt: not a healthy game) |
| 1–3 | 6, 1, 2 | 28–34 | 22.2%, 3.4%, 6.5% | no |

No game reaches 45 passes and no core teammate's absence inflated his share, so rule 3 marks nothing. Share with `NOISE_WEIGHT` 0.5, 1 and 0: 16.9% each. Served Week 15 (midweek, no fresh rank): L2 8.79, M1 8.74, shift −0.14 → **8.6 before, 8.6 after**. Base alone says 8.55.

What does pull his share down is rule 1's season blend, not rule 3: his last-four weighted share is 20.9%, his season share (Weeks 1–3 included) 15.6%, and WR share is 25% window + 75% season = 16.9%. On the window alone his `vol` would be about 14.1 instead of 11.4. But the Blend's members weight `vol` so lightly that this, too, would move 8.6 by a few hundredths. His 8.6 comes from the Blend's season-long and career columns (9 games, a low first month), which is the question to ask next (see "Next").

## 2. The hypothesis, pre-registered

`reports/registry/noise_by_usage_20261216.jsonl`, committed (09d1a86) before any score.

- **Primary:** a game that is noise only because his team threw 45+ passes counts fully when his own share in it (target share; carry share for an RB) is at or above the median of his other healthy games that season (2+ of them); otherwise 0.5. A role inflated by an absent teammate stays 0.5: that spike was the absence, and it already counts fully when the teammate is out again.
- **Secondary (reported, not adoptable):** the same for any noise game, the absence reason included.

Method as `research_noise_reason.py`: every skill row 2020–26 has its role recomputed with the variant, `vol` moves by the share deltas (`vacated` pro rata), and the Base model is walked rolling origin 2021–26. The control through the same override path scores exactly 0 at every position and season. 17,363 rows have a noise game; the primary changes 6,136 rows (mean +0.18 points of `vol`), the secondary 10,744 (+0.41).

## 3. Results (`protocol.verdict`)

**Primary**

| | pooled | z | seasons won/tied | 2026 (z) | changed rows (z) | 2-SE | small win | sound |
|---|---|---|---|---|---|---|---|---|
| RB | +0.00% | 0.95 | 6/6 | +0.00% (0.17) | n 642, +0.03% (1.08) | fail | fail | **pass** |
| WR | −0.00% | −1.0 | 3/6 | +0.01% (1.11) | n 2,100, +0.01% (1.21) | fail | fail | **pass, on the bar** |
| TE | +0.00% | 0.15 | 6/6 | +0.01% (1.64) | n 945, +0.00% (0.18) | fail | fail | **pass** |

Per season z, 2021 → 2026: RB 0.7, 0.9, 0.7, 0.0, −1.0, 0.2; WR −1.1, −1.4, −0.7, 1.4, −1.0, 1.1; TE −0.9, 0.9, −0.5, 1.4, 0.6, 1.6. Every season's effect is 0.03% or less.

Event views (primary): every |effect| ≤ 0.02%. Worst: TE with a teammate out −0.02% (z −1.6), RB returners −0.02% (z −1.3).

**Secondary (any noise game)**

| | pooled | z | seasons | 2026 (z) | changed rows (z) |
|---|---|---|---|---|---|
| RB | +0.01% | 0.7 | 5/6 | +0.03% (0.9) | n 1,148, +0.07% (1.41) |
| WR | +0.01% | 1.11 | 6/6 | +0.00% (0.4) | n 3,533, +0.03% (2.3) |
| TE | −0.01% | −0.89 | 4/6 | +0.02% (1.9) | n 1,731, −0.03% (−1.12): fails the sound path |

Events: new team RB +0.12% (z 1.9), all positions +0.07% (z 2.05); TE on a QB change −0.06% (z −1.4). A diagnostic, so nothing adopts; WR's changed-rows z 2.3 on a 0.03% effect is the one lead (inflated-role games counting fully at WR), and it is the old flat-weight question, already level.

**Served effect.** Base moves 0.026 / 0.009 / 0.015 points on a changed RB / WR / TE row. Through the Blend that is at most 0.02 at RB and under 0.01 at WR and TE. On the Week 15 board the switch would change the role of 50 of 215 WRs, 26 of 126 TEs and 16 of 127 RBs, each by hundredths.

**Verdict.** No position reaches the 2-SE or small-win path. All three pass the sound path, with a pooled effect of zero; WR's pooled z is −1.0, on the bar, so the rules ask for a full check before adoption. The reason it does nothing is the one found on 4 Dec: a *share* is already scaled by the team's volume, so a 45+ pass game's share is close to his usual share whether it counts half or fully. The flat rule is not costing us accuracy.

## 4. The direct test: do usage spikes beat our number?

Flag (point-in-time): one of his last three healthy games was his season-high share at the time, 1.5× his earlier median and 6 points of target share above it (RB: 10 points of carry share), with 3+ earlier games. "Beats" = scored above the Base model's rolling-origin number, graded rows 2021–26. All rows: RB 48.7%, WR 47.7%, TE 48.7% (a median model on a skewed score sits just under 50%). SEs clustered by team-game.

| Spike | RB beat (n) | WR beat (n) | TE beat (n) |
|---|---|---|---|
| 1 game ago | 50.6% (350) | 47.2% (750) | 52.3% (440) |
| 2 games ago | 47.2% (252) | 50.6% (561) | 46.1% (347) |
| 3 games ago | 51.1% (188) | 45.3% (422) | 50.9% (271) |
| **within 3** | **49.6% (790), z −0.2** | **47.8% (1,733), z −1.8** | **49.9% (1,058), z −0.1** |
| within 3, marked noise by rule 3 | 44.2% (326), z −2.2 | 47.7% (767) | 49.5% (477) |
| within 3, not noise | 53.5% (464), z 1.5 | 47.9% (966) | 50.3% (581) |
| within 3, share 2×+ usual | 48.0% (367) | 48.6% (952) | 50.7% (651) |

z is against 50%. Against all rows at the position, none of the "within 3" cells differs (z 0.5, 0.2, 0.8). Mean miss (scored − ours) on spike rows: RB +1.37, WR +0.99, TE +1.35, against +1.30, +1.12, +1.19 on all rows.

- **No.** After a recent season-high share game players beat our number as often as anyone else. At WR, Bryant's own class (a spike two games ago) beat it 50.6% of the time.
- **Rule 3 picks the right RB games:** a back whose spike the rule marked as noise beat our number 44.2% of the time (z −2.2 against 50%), one whose spike it left alone 53.5% (z 2.05 against all RB rows). The second is a lead for a trigger, not a finding (one of 21 cells).
- Limit: this grades the Base model's rolling-origin number, not the Blend's walk-forward one. The Blend reads raw share windows (`p_*_l1`, `_l4`), so it should under-read a spike less, not more.

## What was tried, what failed

- Primary: sound path at all three, zero effect. Wired off.
- Secondary: not adoptable; TE fails the sound path on its changed rows (z −1.12).
- Spike trigger as a direct test: no under-read at any position or lag.
- Earlier: flat weights 0, 0.25, 1 level (`reports/protocol.md`); by chasing share failed (`reports/research_noise_reason.md`).

## Wiring

- `model.NOISE_OWN_USAGE_POS = ()` (off). On for a position, `_mark_noise` marks a 45+-only noise game `own_usage_high` when his share is at or above the median of his other healthy games (2+), and `noise_weight` returns 1 for it. Off, no game dict gains a key and every weight is as before. Checked against the research form on 909 real roles (2026 Weeks 10 and 15): identical.
- Tests: `tests/test_rules_volume.py` `NoiseByOwnUsage` (off changes nothing; on: high share counts fully, equal share counts, low share stays half, only the listed position, an inflated role stays half, 2+ other games needed). Flipping the comparison fails two tests. Runs with numpy hidden.
- **To turn it on:** `vol` and `vacated` are columns in the Blend's stores (`fsg/champ.py`) and in every export's column list, so it is an input change: bump `own_model.FIELDS_VERSION`, merge, rebuild the stores and walk-forward files on `blend-train`, then a full check (WR is on the bar). Stopped here, as briefed.

## Next (for the backlog; not started)

1. **Why the Blend holds a returner with a new role near his season line** (Bryant: 9 games, a low first month, 4 missed). Test a point-in-time "role since return" trigger: share over the games since a 3+ game absence against the share before it, on all eligible player-weeks, as an L2 input. The spike test above says a spike alone is not it.
2. **Rule 1's season blend after an absence** (75% season share): a WR/TE whose season games straddle a long absence. Cheap to test in the same harness; expect a small Base effect for the reason in section 1.
3. RB spikes that rule 3 does not mark (53.5% beat, n 464): register it as a trigger before looking again.

Files: `scripts/research_noise_by_usage.py`, `reports/research_noise_by_usage.json`, `reports/registry/noise_by_usage_20261216.jsonl`.
