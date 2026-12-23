# K/DEF drop cost with no floor: the registered replay (23 Dec 2026)

Follows `reports/repl_rank_replay.md` ("Next" 2): its reference arm "no floor" scored +8.8 a team-season at K/DEF
(z 4.2, every season) but was a reference and adopted nothing. Here it is registered and replayed on a rule closer to
the live one (`reports/derivation_protocol.md`).

**Verdict: no floor passes the sound path by the letter but gains nothing (−0.6 a team-season, z −0.25, 1 of 4
seasons). K alone fails its own 2026 (z −3.8), so only DEF is named. Wired OFF as `derived_r6` `KDEF_NO_FLOOR`
(`{"DEF": True}`). Not recommended for switch-on: the +8.8 came from the simplified replay's rule, not from the floor.**

Registered before any new score: `reports/registry/kdef_no_floor.jsonl` (`scripts/dev/kdeffloor/reg.py`). Scores:
`scripts/dev/kdeffloor/replay.py`, results `reports/registry/kdef_no_floor.json`. Runs in about 10 seconds.

## Registration

| Variant | Role | What |
|---|---|---|
| `no_floor` | **primary** | No free-agent floor under a K/DEF switch's later weeks (worth = the full gap to mine) |
| `rank3` | secondary | The floor at the 3rd-best free agent |
| `ranks_1_2` | reported | Ranks 1 and 2 |
| `no_stream`, `flat`, `dollar_bid` | sensitivities, never gating | No rentals; flat later weeks; every switch bid $1 |
| `ladder` | diagnostic, registered after the first scores | From the simplified replay to this one, a step at a time |

Rule (sound path): pooled, 2026 and changed-decision z all ≥ −1, K and DEF together, on points a team-season net of
FAAB at 0.39 points a dollar, against rank 4 (today, exactly 0). A position whose own pooled or 2026 z is under −1 is
left out of the wired value.

## The replay, and how it is closer to live

This league 2023–26 (2026 to Week 15), 48 team-seasons, one K and one DEF a team from its real Week 1 roster, free
agents on no other team's real roster the week before.

- **Later weeks:** the stand-in for `waivers.kdef_ros_live` that Redo R2 built (`scripts/dev/r2/kdef.py`): his latest
  number plus our own slope × the change in the line input, each coming game's line rated from closing lines before
  the week. The live later weeks read each game's line, which the cache can't replay point-in-time.
- **Switch (the live "pivot"):** the free agent worth most, taken when he beats mine by `PIVOT_GAIN` 0.75 a week over
  the weeks left (never floored, as live) and his worth clears 1.5 weighted points. **The floor sits only in the
  worth** (`bid_value.lineup_impact`'s replacement, `DropCost`'s floor): later weeks count max(his, floor) −
  max(mine, floor).
- **Bid rule:** whole dollars of worth ÷ 0.39, capped at the usual contested win + 1 (DEF $9, K $6), 40% of FAAB and
  the FAAB left; it loses to a rival who really won him that week for as much.
- **Stream** (`DERIVED_R2` `STREAM_GAIN` 1.875, on): a one-week rental at $1 that keeps my holding; the same in every
  arm. The keep margin is 0 (the higher number starts).

## Results (against rank 4, today)

| Arm | Position | Net pts a season | Pooled (z) | 2026 (z) | Changed decisions (n, z) | Switches a season | First week a loss | Undone in 3 weeks | FAAB | Seasons won or tied |
|---|---|---|---|---|---|---|---|---|---|---|
| **No floor (primary)** | K + DEF | 248.8 | −0.56 ± 2.21 (−0.25) | −0.16 (−0.03) | +9.3 (112, +1.19); 2026 +26.1 (14, +1.02) | 9.46 | 37.7% | 56% | $76 | 1 of 4 |
| | K | 128.1 | −0.84 ± 0.64 (**−1.31**) | −4.15 (**−3.83**) | +12.8 (35, +1.17) | 3.98 | 35.6% | 47% | $24 | 3 of 4 |
| | DEF | 120.7 | +0.28 ± 2.12 (+0.13) | +3.99 (+0.81) | +7.6 (77, +0.80) | 5.48 | 39.2% | 63% | $51 | 2 of 4 |
| Rank 3 (secondary) | K + DEF | 246.7 | −2.65 ± 1.50 (**−1.76**) | −3.78 (−0.94) | −7.8 (61, **−1.92**) | 9.62 | 35.1% | 54% | $75 | 2 of 4 |
| | K | 129.6 | +0.70 ± 0.24 (+2.91) | +0.13 (+1.86) | −1.6 (27, −0.76) | 3.77 | 34.3% | 45% | $22 | 4 of 4 |
| | DEF | 117.1 | −3.34 ± 1.39 (**−2.40**) | −3.91 (−0.96) | −12.7 (34, **−1.82**) | 5.85 | 35.6% | 60% | $53 | 2 of 4 |
| Rank 2 | K + DEF | 242.4 | −6.93 (**−2.30**) | −5.80 (**−1.43**) | −3.7 (128, **−1.08**) | 9.85 | 36.8% | 56% | $76 | 2 of 4 |
| Rank 1 | K + DEF | 253.7 | +4.28 ± 5.11 (+0.84) | −0.89 (−0.14) | −7.2 (242, −1.00); 2026 −24.1 (58, −1.88) | 9.21 | 31.7% | 52% | $71 | 2 of 4 |
| | K / DEF | 124.9 / 128.8 | −4.01 (**−1.77**) / +8.29 (+2.38) | −10.9 (**−2.19**) / +10.0 (+2.34) | −6.9 / −7.3 | 3.17 / 6.04 | 20% / 38% | 24% / 67% | $18 / $53 | 2 / 3 of 4 |
| Rank 4 (today) | K + DEF | 249.4 | 0 | 0 | – | 9.54 | 33.8% | 54% | $75 | – |

- **No floor by season** (K + DEF): 2023 +10.1 (z 2.5), 2024 −1.0, 2025 −11.2 (z −4.5), 2026 −0.2. Two large swings
  that cancel. Team-seasons better 11, worse 28.
- **Nested** (each season at the arm the other seasons chose among 4, 3 and none; picks 3, 4, none, 4): −5.7 a season
  (z −4.6). The walk-forward reading does not pick no floor.
- **Switches a season, no floor v today:** 2023 5.2 v 5.8, 2024 8.3 v 8.4, 2025 15.3 v 15.3, 2026 9.1 v 8.7.
- **Rank 3** fails together (pooled z −1.76, changed z −1.92). At K alone it wins every season, by 0.7 points.
- **Rank 1** is unstable: best arm at DEF here (+8.3), worst at DEF 2026 in the simplified replay (z −6.1), and K
  fails. Reported only.

Sensitivities, no floor, K + DEF:

| Replay | Pooled (z) | 2026 (z) | Changed decisions (z) |
|---|---|---|---|
| Primary | −0.56 (−0.25) | −0.16 (−0.03) | +9.3 (+1.19) |
| No rentals | −0.37 (−0.17) | −2.54 (−0.69) | +9.8 (+1.31) |
| Every switch bid $1 | +1.43 (+0.79) | +10.2 (+2.53) | +30.4 (+1.78) |
| Flat later weeks | −10.97 (**−3.78**) | −35.4 (**−6.70**) | +28.5 (+2.09) |

## Mechanism: why the simplified replay showed +8.8

The ladder (diagnostic, registered after the first scores; no floor against rank 4, K + DEF):

| Step | Pooled (z) | 2026 (z) | Switches a season (no floor v today) | Seasons |
|---|---|---|---|---|
| 1. Simplified rule (flat weeks, one 1.5 bar, $1 bids, no rentals) | +7.34 (+3.85) | +15.3 (+2.76) | 21.8 v 21.7 | 4 of 4 |
| 2. + the 0.75-a-week switch bar | −7.05 (−3.80) | −17.5 (−4.51) | 14.9 v 14.7 | 1 of 4 |
| 3. + the bid rule | −10.82 (−3.73) | −34.9 (−6.04) | 16.0 v 15.6 | 1 of 4 |
| 4. + the stand-in later weeks | −0.37 (−0.17) | −2.5 (−0.69) | 9.5 v 9.5 | 2 of 4 |
| 5. + rentals (the primary) | −0.56 (−0.26) | −0.2 (−0.03) | 9.5 v 9.5 | 1 of 4 |

- **It wasn't less churn.** In the simplified replay both arms switched 22 times a season. In the primary, no floor
  switches as often as today (9.46 v 9.54), undoes as many within 3 weeks (56% v 54%) and loses the first week a
  little more often (37.7% v 33.8%).
- **It was a lower bar.** The simplified rule had one gate, 1.5 weighted points, on flat later weeks. With the floor,
  two streamers under the floor count 0 later, so a switch needed 1.5 points this week. With no floor the same edge
  is multiplied by the weeks left: 0.15 points with ten weeks to go clears 1.5. So "no floor" there meant "hold the
  top-projected K and DEF every week, $1 a move", and that paid +7.3.
- **The live rule already has that comparison.** The live switch bar (0.75 a week over mine) is not floored. Add it
  and the gain turns into a loss (step 2). The floor then acts only on the switch's worth and bid.
- **What no floor still changes** (112 of the control's team-week-positions): 31 switches only it makes (−2.1 points
  that week, +21.9 over the 9 weeks left with the holding frozen, z 1.6), 41 other targets (+12.7, z 0.7), 39 same
  switches at a higher bid (−0.7 points of FAAB each, z −2.3) and 1 switch only the floor makes. The frozen-holding
  gain doesn't reach the season total: the floor arm makes most of those switches a week or two later.

## Wiring (OFF)

- `scripts/derived_r6.py`: `VALUES["KDEF_NO_FLOOR"] = {"DEF": True}`, dated note; `ON` unchanged (empty).
- `scripts/waivers.py`: `kdef_no_floor(pos)`, read by `weekly_floors` (DropCost's K/DEF floor: none) and the new
  `kdef_repl_level` (the level a K/DEF switch's importance is simulated over: none). Off, both read today's value.
- `tests/test_derived_r6.py` (already in `OFFLINE_TESTS`): default off; on, DEF only; a DEF drop then costs his full
  later week (8.0, not 2.0 over the floor); the rank's own switch untouched. A mutation (default on) fails 6 tests.

## Limits

- Later weeks are a stand-in for `kdef_ros_live`; the result moves a lot with it (flat: −11.0; stand-in: −0.6).
- One K and one DEF a team: a K/DEF dropped for a skill add, a spare, and the stream's bench drop are not replayed,
  so the DropCost side of the switch is wired but untested here.
- No delivery, importance sims, contest odds or second choice; the bid rule is a three-cap stand-in.
- One league, 48 team-seasons; seasons swing by ±10 points in opposite directions.

## Next (for the owner)

1. Leave `KDEF_NO_FLOOR` off. Retire "no floor helps K/DEF": it measured a lower bar in a one-gate replay.
2. If anything here is worth a follow-up it is K at rank 3 (+0.7 a season, every season, z 2.9): small and steady,
   but rank 3 fails at DEF, so it would need its own registration as a K-only value.
