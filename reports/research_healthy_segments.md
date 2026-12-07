# Healthy segments: a player's usage when healthy vs when he plays hurt (research, 7 Dec 2026)

**Owner, 7 Dec 2026:** "From the healthy lad games, him being projected higher because his share was then different is
something we need to take into account, because players do play differently when they're healthy and when not ... so
that we can put them almost into different segments, because when he is healthy, he's really good."

Scripts: `scripts/research_healthy.py` (labels and inputs, standard library; test `tests/test_research_healthy.py`),
`scripts/dev/healthy/` (`dip.py`, `refit.py`, `evaluate.py`, `case.py`, `returns_gap.py`; numpy, offline). Outputs in
`.cache/healthy/`. Nothing is wired; no live file, export or `data/models/` file changed.

## Verdict

**Drop, at every position. Not worth building.**

- **The dip is real but modest.** In games he plays while listed (Questionable/Doubtful, or a limited or
  did-not-practise line), a regular's usage share is 5–7% lower than in his other games of the same season (WR −7%,
  z −4.2; RB −7%, z −3.0; TE −5%, z −1.6), his snap share 6–10% lower and his points about 10% lower. The large dips
  (−55% to −60% of usage) are games he left early, which no report before kickoff can see.
- **A healthy-only share does not predict his next healthy game better.** In a game he plays unlisted after earlier
  listed games, his share over the earlier unlisted games is *further* from what he gets than his share over all earlier
  games: WR −1.1% (z −2.6), RB −1.6% (z −3.3), TE −1.4% (z −2.2); the best weight on the healthy share is 0–0.15. The
  healthy and all-games shares differ by 0.1–0.3 points of share on average: segments cost sample and buy almost no
  signal. The snap-load segment (past games at 70%+ snaps) is far worse (WR −8.6%, z −11.2; RB −26.5%) and wins only
  with hindsight (when we already know he played a full load), as the blend-lines round found for "played hurt".
- **In the Blend model the segment inputs are inert.** L2 gives them almost no weight: no row moves by more than 0.5
  points in any in-model form at WR, RB or TE except the λ/100 forms (WR 3 rows, TE 1); the mean move is 0.0003–0.02
  points. Pooled changes are within ±0.01% everywhere.
  - **WR:** every form is level (pooled −0.01% to +0.00%, z −0.8 to +0.5). H1–H6 formally clear the sound-path z bars,
    but they change nothing (H1: mean move 0.004 points, largest 0.13), so there is nothing to adopt. H7 (snap load)
    fails the sound path (targeted rows (b) z −1.6; bottom-10% player-seasons z −2.9).
  - **RB:** every form fails the sound path (H1 pooled z −1.4, H2 −1.8, H4 −2.3; H5 2026 z −1.9), at 0.00% size.
  - **TE:** H1, H2 and H5 fail (pooled z −1.2 to −1.4; (b) starters z −2.4 to −2.8); H4 is level (z −0.4).
- **None passes the 2-SE path.** This is a quick check (L2 block refits on blendfix2's schedule; the control
  reproduces blendfix2's refits exactly); a full check was not run because nothing is a candidate for adoption.
- **McConkey:** the point-in-time labels do not put him in the "really good when healthy" segment. His best 2026 game
  (Week 11, 38% share, 20.7 points) was played while listed Questionable (back), and his low-snap games (Week 1, 49%;
  Week 6, 12%) were unlisted. Before Week 13 his healthy-game share was 16.0% against 16.2% in all games. Only the
  snap-load view separates him (+35%), and that segment predicts worse for players in general.

**What a build would have changed** (not recommended): a point-in-time per-game hurt label from the nflverse report
(and Sleeper's live status) in the feature store (`scripts/fsg/avail.py` or a new group), the derived input
`hs_x` = likely-healthy × healthy-share gap × level in `blend_model.DERIVED_X`/`INPUT_EXTRA` (WR), `bakeoff/data.add_derived`,
a matrix rebuild, a walk-forward rebuild (`rebuild_wf.py`), a WR export refit and the derived-input tests.

## 1. The dip (within player-season, regulars: median snap share 50%+ in his other games)

Each player-season with 1+ labelled game and 2+ other games gives (mean over labelled games − mean over the others);
averaged with the labelled games as weights; z clustered by player-season.

### The dip: hurt games vs his other games, same player-season (regulars)

| Label | Pos | Player-seasons | Hurt games | Usage share | Snap share | PPR points | Points per opportunity | Yards per target |
|---|---|---|---|---|---|---|---|---|
| point-in-time: listed (Q/D or limited/DNP) | RB | 113 | 265 | -7% (z -3.0) | -10% (z -4.9) | -10% (z -3.2) | -5% (z -2.0) | — |
| point-in-time: listed (Q/D or limited/DNP) | WR | 398 | 844 | -7% (z -4.2) | -6% (z -6.4) | -11% (z -4.6) | -3% (z -1.5) | -3% (z -1.1) |
| point-in-time: listed (Q/D or limited/DNP) | TE | 159 | 280 | -5% (z -1.6) | -8% (z -4.7) | -10% (z -2.3) | -8% (z -1.8) | -3% (z -0.6) |
| point-in-time: any injury listing | RB | 175 | 580 | -4% (z -2.2) | -5% (z -3.5) | -9% (z -3.2) | -7% (z -2.9) | — |
| point-in-time: any injury listing | WR | 579 | 1808 | -5% (z -4.2) | -4% (z -5.5) | -10% (z -5.3) | -4% (z -2.1) | -6% (z -3.0) |
| point-in-time: any injury listing | TE | 259 | 722 | -3% (z -1.5) | -5% (z -4.3) | -6% (z -2.2) | -3% (z -1.2) | -2% (z -0.8) |
| point-in-time: listed now or in the 2 previous game weeks | RB | 134 | 583 | -7% (z -3.6) | -8% (z -4.8) | -6% (z -2.4) | +0% (z +0.1) | — |
| point-in-time: listed now or in the 2 previous game weeks | WR | 474 | 1966 | -4% (z -2.9) | -4% (z -4.3) | -4% (z -2.0) | -2% (z -0.9) | -3% (z -1.5) |
| point-in-time: listed now or in the 2 previous game weeks | TE | 204 | 748 | -4% (z -1.7) | -5% (z -5.2) | -6% (z -2.0) | -3% (z -1.1) | -1% (z -0.4) |
| ex post: low snaps, then listed or missed next game | RB | 74 | 91 | -59% (z -23.8) | -64% (z -28.9) | -61% (z -13.9) | -5% (z -0.7) | — |
| ex post: low snaps, then listed or missed next game | WR | 287 | 358 | -60% (z -24.6) | -66% (z -50.0) | -60% (z -16.9) | -0% (z -0.1) | +4% (z +0.5) |
| ex post: low snaps, then listed or missed next game | TE | 116 | 147 | -55% (z -14.5) | -64% (z -32.8) | -54% (z -10.1) | +7% (z +0.8) | +5% (z +0.6) |

### By body part (point-in-time label, usage share and points)

| Pos | Body | Hurt games | Usage share | Snap share | PPR points |
|---|---|---|---|---|---|
| RB | soft tissue (hamstring, groin, calf, quad, hip...) | 64 | +4% (z +1.1) | +0% (z +0.1) | -5% (z -0.8) |
| RB | knee/ankle/foot | 130 | -10% (z -3.2) | -15% (z -5.5) | -14% (z -3.3) |
| RB | upper body / trunk | 45 | -11% (z -2.4) | -12% (z -2.6) | -7% (z -0.9) |
| RB | concussion | 0 | — | — | — |
| RB | illness/other | 23 | -8% (z -1.5) | -10% (z -2.8) | -9% (z -1.4) |
| WR | soft tissue (hamstring, groin, calf, quad, hip...) | 269 | -7% (z -3.0) | -9% (z -5.4) | -8% (z -1.9) |
| WR | knee/ankle/foot | 332 | -8% (z -2.8) | -6% (z -3.6) | -12% (z -3.5) |
| WR | upper body / trunk | 178 | -8% (z -2.4) | -5% (z -2.8) | -12% (z -2.8) |
| WR | concussion | 21 | -7% (z -0.9) | +5% (z +1.1) | -12% (z -1.5) |
| WR | illness/other | 44 | -4% (z -0.7) | -3% (z -0.9) | -13% (z -1.6) |
| TE | soft tissue (hamstring, groin, calf, quad, hip...) | 79 | -7% (z -1.3) | -8% (z -2.4) | -5% (z -0.7) |
| TE | knee/ankle/foot | 124 | -5% (z -1.2) | -7% (z -3.2) | -14% (z -2.0) |
| TE | upper body / trunk | 57 | -3% (z -0.4) | -12% (z -3.0) | -12% (z -1.2) |
| TE | concussion | 8 | -5% (z -0.2) | +4% (z +0.5) | -38% (z -2.0) |
| TE | illness/other | 12 | +13% (z +1.2) | +4% (z +0.6) | +27% (z +1.8) |

### All players, not just regulars (point-in-time label)

| Pos | Hurt games | Usage share | Snap share | PPR points |
|---|---|---|---|---|
| RB | 589 | -5% (z -2.5) | -7% (z -3.5) | -7% (z -2.2) |
| WR | 1114 | -7% (z -3.9) | -5% (z -5.4) | -10% (z -4.5) |
| TE | 411 | -4% (z -1.4) | -6% (z -3.7) | -11% (z -2.9) |

### Recovery: usage against his clean healthy level, k-th healthy game after a hurt spell (regulars)

| Pos | Label | In the spell | 1st game after | 2nd | 3rd | 4th |
|---|---|---|---|---|---|---|
| RB | pit | -6% (n 233, z -2.4) | +3% (n 143, z +1.0) | +1% (n 108, z +0.4) | +1% (n 91, z +0.2) | +4% (n 74, z +0.9) |
| WR | pit | +0% (n 655, z +0.0) | +7% (n 449, z +2.7) | +6% (n 372, z +2.1) | +10% (n 309, z +2.4) | +9% (n 244, z +2.2) |
| TE | pit | +1% (n 235, z +0.3) | +6% (n 173, z +1.4) | +13% (n 151, z +2.2) | +23% (n 118, z +3.5) | +13% (n 103, z +2.0) |
| RB | expost | -59% (n 68, z -25.0) | -12% (n 60, z -2.4) | +2% (n 54, z +0.3) | +1% (n 46, z +0.2) | +8% (n 41, z +1.1) |
| WR | expost | -58% (n 262, z -29.8) | -11% (n 234, z -2.9) | -1% (n 184, z -0.1) | +5% (n 160, z +1.0) | +10% (n 146, z +2.1) |
| TE | expost | -46% (n 99, z -6.3) | -14% (n 89, z -2.2) | +9% (n 82, z +0.9) | +22% (n 76, z +1.5) | +12% (n 71, z +1.4) |

### Point-in-time usage level in a healthy game after hurt games (no model)

| Pos | Label | Rows | MAE of the share, all earlier games | healthy earlier games only | gain | z | best weight on the healthy share | mean healthy - all |
|---|---|---|---|---|---|---|---|---|
| RB | pit | 1598 | 0.0728 | 0.0740 | -1.6% | -3.3 | 0.00 | +0.0031 |
| WR | pit | 3052 | 0.0622 | 0.0629 | -1.1% | -2.6 | 0.15 | +0.0017 |
| TE | pit | 1167 | 0.0529 | 0.0536 | -1.4% | -2.2 | 0.10 | +0.0013 |
| RB | pit_any | 2672 | 0.0687 | 0.0698 | -1.6% | -3.1 | 0.00 | +0.0010 |
| WR | pit_any | 4755 | 0.0587 | 0.0599 | -2.1% | -5.4 | 0.05 | +0.0019 |
| TE | pit_any | 2110 | 0.0497 | 0.0507 | -2.1% | -3.7 | 0.00 | +0.0015 |
| RB | pit_carry | 1313 | 0.0686 | 0.0710 | -3.5% | -3.9 | 0.00 | +0.0011 |
| WR | pit_carry | 2607 | 0.0605 | 0.0624 | -3.2% | -5.1 | 0.00 | +0.0017 |
| TE | pit_carry | 1145 | 0.0519 | 0.0532 | -2.5% | -2.5 | 0.05 | +0.0008 |

### The snap-load segment (H7): share in earlier 70%+-snap games vs all earlier games

| Pos | Rows | MAE, all earlier games | 70%+ games only | gain | z | Hindsight: games he then played at 70%+ (gain, z) |
|---|---|---|---|---|---|---|
| RB | 1502 | 0.0801 | 0.1014 | -26.5% | -12.2 | +18.0% (z +6.3, n 617) |
| WR | 4664 | 0.0644 | 0.0699 | -8.6% | -11.2 | +2.7% (z +3.2, n 2746) |
| TE | 1838 | 0.0566 | 0.0598 | -5.7% | -5.4 | +2.0% (z +1.6, n 1016) |


Reading:
- **Body part:** at RB the dip is in knee/ankle/foot (usage −10%, snaps −15%) and upper body/trunk; soft-tissue listings
  show none (+4%, z +1.1). At WR every body group dips about 7–8% in usage. TE is noisy (concussion points −38% on 8 games).
- **Recovery:** a spell's own games sit at his "clean" level (healthy games outside 4 games after a spell), and the
  games right after a spell sit *above* it (WR +6% to +10%, TE +6% to +23%). The "dip" against all other games is
  partly a later-season rise, not a healthy-vs-hurt difference. After an ex-post (left-early) game, the first game back
  is 11–14% low and the second is back to level: the usage half-life after a real in-game injury is about one game.

## 2. The test per position (rolling origin 2021–26, against main's served number)

Paired, SE clustered by team-game; seasons equally weighted; control exactly 0. Targeted rows: (a) 2+ listed games in
his last 8 this season; (b) likely healthy this week (not listed) right after a listed game. Starters: top 24 WR, 12 RB/TE
a week by base or candidate. "Sound" = pooled, 2026, (a) and (b) z all ≥ −1.

### WR (13,068 rows; (a) 1,013, (b) 626)

| Form | Pooled | W/T | 2021 .. 2026 % | 2026 | (a) 2+ hurt in last 8 | (a) starters | (b) healthy after hurt | (b) starters | Top 12 | Top 24 | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| control | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| H1_hs | -0.00% (z -0.5) | 5/6 | -0.00 -0.00 -0.00 -0.00 +0.01 -0.00 | -0.00% (z -0.3) | -0.00% (z -0.2) | +0.01% (z +0.3) | +0.01% (z +1.0) | +0.00% (z +0.2) | -0.01% (z -1.4) | -0.00% (z -0.8) | fail | pass |
| H2_hs_hu | -0.00% (z -0.8) | 4/6 | -0.00 -0.00 -0.00 -0.00 +0.01 -0.00 | -0.00% (z -0.4) | -0.01% (z -0.7) | -0.01% (z -0.4) | +0.02% (z +1.2) | +0.01% (z +0.3) | -0.01% (z -0.9) | -0.00% (z -0.8) | fail | pass |
| H3_raw | +0.00% (z +0.4) | 6/6 | -0.01 +0.01 -0.01 +0.01 +0.00 -0.00 | -0.00% (z -0.1) | +0.03% (z +0.6) | +0.03% (z +0.5) | -0.01% (z -0.3) | +0.01% (z +0.3) | -0.00% (z -0.0) | +0.00% (z +0.0) | fail | pass |
| H4_carry | +0.00% (z +0.4) | 6/6 | +0.00 -0.00 -0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | -0.00% (z -0.1) | -0.01% (z -0.5) | +0.00% (z +0.8) | +0.01% (z +1.2) | -0.01% (z -0.9) | -0.00% (z -0.7) | fail | pass |
| H5_hs_free | -0.01% (z -0.8) | 5/6 | -0.01 -0.03 -0.01 -0.00 +0.02 -0.01 | -0.01% (z -0.1) | -0.01% (z -0.2) | +0.06% (z +0.5) | +0.07% (z +1.1) | +0.09% (z +0.7) | -0.04% (z -1.3) | -0.01% (z -0.5) | fail | pass |
| H6_hs4 | -0.00% (z -0.7) | 6/6 | -0.00 -0.00 -0.00 +0.00 +0.00 -0.00 | -0.00% (z -0.9) | -0.00% (z -0.5) | -0.01% (z -1.0) | -0.00% (z -0.3) | -0.02% (z -1.1) | -0.01% (z -1.6) | -0.00% (z -1.5) | fail | pass |
| H7_full | +0.00% (z +0.5) | 4/6 | +0.00 -0.01 +0.00 +0.01 -0.01 +0.00 | +0.00% (z +1.3) | -0.01% (z -1.3) | -0.00% (z -0.4) | -0.01% (z -1.6) | -0.01% (z -0.7) | -0.01% (z -1.3) | -0.00% (z -0.1) | fail | fail |

| Form | QB change | a key teammate out | returners | a new team | rows moved > 0.5 |
|---|---|---|---|---|---|
| H1_hs | +0.00% (z +0.2) (n 1286) | +0.01% (z +1.2) (n 3526) | -0.00% (z -0.1) (n 1734) | +0.09% (z +0.8) (n 30) | 0 |
| H2_hs_hu | +0.00% (z +0.5) (n 1286) | +0.00% (z +0.8) (n 3526) | -0.00% (z -0.2) (n 1734) | +0.10% (z +0.9) (n 30) | 0 |
| H3_raw | +0.02% (z +1.0) (n 1286) | +0.01% (z +0.6) (n 3526) | +0.01% (z +0.3) (n 1734) | -0.04% (z -0.2) (n 30) | 0 |
| H4_carry | +0.00% (z +0.8) (n 1286) | +0.01% (z +1.9) (n 3526) | +0.00% (z +0.9) (n 1734) | +0.02% (z +0.4) (n 30) | 0 |
| H5_hs_free | -0.03% (z -1.1) (n 1286) | +0.01% (z +0.5) (n 3526) | -0.03% (z -0.8) (n 1734) | +0.12% (z +0.5) (n 30) | 3 |
| H6_hs4 | -0.01% (z -1.1) (n 1286) | -0.00% (z -0.3) (n 3526) | +0.01% (z +2.1) (n 1734) | +0.06% (z +0.8) (n 30) | 0 |
| H7_full | +0.01% (z +1.2) (n 1286) | +0.00% (z +1.1) (n 3526) | +0.00% (z +0.2) (n 1734) | -0.00% (z -0.1) (n 30) | 0 |

| Form | top 10% player-seasons | their later half | bottom 10% | their later half  |
|---|---|---|---|---|
| H1_hs | -0.01% (z -1.3) (n 1304) | -0.00% (z -0.6) (n 675) | +0.01% (z +0.8) (n 1147) | +0.02% (z +1.3) (n 596) |
| H2_hs_hu | -0.00% (z -1.0) (n 1304) | -0.01% (z -0.7) (n 675) | +0.01% (z +0.6) (n 1147) | +0.02% (z +1.1) (n 596) |
| H3_raw | +0.01% (z +0.4) (n 1304) | +0.02% (z +0.9) (n 675) | +0.02% (z +1.1) (n 1147) | +0.02% (z +0.6) (n 596) |
| H4_carry | +0.00% (z +0.4) (n 1304) | +0.01% (z +1.2) (n 675) | +0.01% (z +1.7) (n 1147) | +0.02% (z +1.4) (n 596) |
| H5_hs_free | -0.01% (z -0.5) (n 1304) | -0.01% (z -0.2) (n 675) | +0.05% (z +1.1) (n 1147) | +0.09% (z +1.6) (n 596) |
| H6_hs4 | -0.00% (z -0.2) (n 1304) | +0.00% (z +0.6) (n 675) | +0.00% (z +0.7) (n 1147) | +0.00% (z +0.1) (n 596) |
| H7_full | +0.00% (z +0.4) (n 1304) | +0.02% (z +3.0) (n 675) | -0.02% (z -2.9) (n 1147) | -0.03% (z -2.7) (n 596) |

### RB (7,717 rows; (a) 500, (b) 320)

| Form | Pooled | W/T | 2021 .. 2026 % | 2026 | (a) 2+ hurt in last 8 | (a) starters | (b) healthy after hurt | (b) starters | Top 12 | Top 24 | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| control | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| H1_hs | -0.00% (z -1.4) | 4/6 | -0.00 +0.00 -0.00 +0.00 -0.00 -0.00 | -0.00% (z -1.4) | -0.00% (z -0.7) | +0.00% (z +0.8) | +0.00% (z +0.6) | -0.00% (z -0.9) | -0.00% (z -0.9) | -0.00% (z -0.5) | fail | fail |
| H2_hs_hu | -0.00% (z -1.8) | 4/6 | -0.00 +0.00 -0.00 +0.00 -0.00 -0.00 | -0.00% (z -1.1) | -0.00% (z -0.5) | +0.00% (z +0.6) | +0.00% (z +0.3) | -0.00% (z -1.2) | -0.00% (z -1.0) | -0.00% (z -0.7) | fail | fail |
| H4_carry | -0.00% (z -2.3) | 4/6 | -0.00 +0.00 +0.00 +0.00 -0.00 -0.00 | -0.00% (z -1.9) | -0.00% (z -1.1) | +0.00% (z +1.4) | -0.00% (z -1.4) | +0.00% (z +1.3) | +0.00% (z +1.6) | +0.00% (z +1.1) | fail | fail |
| H5_hs_free | -0.00% (z -0.8) | 4/6 | -0.00 +0.00 -0.00 +0.00 -0.00 -0.01 | -0.01% (z -1.9) | -0.00% (z -0.4) | +0.01% (z +0.4) | +0.01% (z +0.2) | -0.03% (z -0.8) | -0.01% (z -0.8) | -0.00% (z -0.3) | fail | fail |

| Form | QB change | a key teammate out | returners | a new team | rows moved > 0.5 |
|---|---|---|---|---|---|
| H1_hs | -0.00% (z -1.1) (n 820) | -0.00% (z -1.3) (n 2007) | -0.00% (z -0.3) (n 938) | +0.00% (z +1.5) (n 28) | 0 |
| H2_hs_hu | -0.00% (z -0.9) (n 820) | -0.00% (z -0.5) (n 2007) | +0.00% (z +0.4) (n 938) | +0.01% (z +0.8) (n 28) | 0 |
| H4_carry | -0.00% (z -0.4) (n 820) | +0.00% (z +0.1) (n 2007) | -0.00% (z -2.0) (n 938) | +0.01% (z +0.7) (n 28) | 0 |
| H5_hs_free | -0.00% (z -0.9) (n 820) | -0.00% (z -1.4) (n 2007) | -0.01% (z -1.0) (n 938) | +0.02% (z +1.7) (n 28) | 0 |

| Form | top 10% player-seasons | their later half | bottom 10% | their later half  |
|---|---|---|---|---|
| H1_hs | -0.00% (z -0.3) (n 767) | -0.00% (z -1.1) (n 398) | -0.00% (z -1.0) (n 652) | +0.00% (z +0.8) (n 341) |
| H2_hs_hu | +0.00% (z +0.6) (n 767) | -0.00% (z -0.4) (n 398) | +0.00% (z +0.2) (n 652) | +0.00% (z +2.0) (n 341) |
| H4_carry | +0.00% (z +1.4) (n 767) | +0.00% (z +0.6) (n 398) | -0.00% (z -2.6) (n 652) | -0.00% (z -3.0) (n 341) |
| H5_hs_free | -0.00% (z -0.4) (n 767) | -0.00% (z -2.0) (n 398) | -0.01% (z -1.8) (n 652) | -0.00% (z -0.2) (n 341) |

### TE (7,801 rows; (a) 311, (b) 246)

| Form | Pooled | W/T | 2021 .. 2026 % | 2026 | (a) 2+ hurt in last 8 | (a) starters | (b) healthy after hurt | (b) starters | Top 12 | Top 24 | 2-SE | Sound |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| control | +0.00% (z +0.0) | 6/6 | +0.00 +0.00 +0.00 +0.00 +0.00 +0.00 | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | +0.00% (z +0.0) | fail | pass |
| H1_hs | -0.00% (z -1.3) | 6/6 | -0.00 -0.00 -0.00 +0.00 -0.00 -0.00 | -0.00% (z -0.5) | -0.01% (z -0.8) | -0.01% (z -0.6) | -0.01% (z -0.7) | -0.04% (z -2.4) | -0.00% (z -1.9) | -0.00% (z -1.7) | fail | fail |
| H2_hs_hu | -0.00% (z -1.4) | 5/6 | -0.00 -0.00 +0.00 -0.00 +0.00 -0.00 | -0.00% (z -0.5) | -0.01% (z -0.7) | -0.01% (z -0.7) | -0.01% (z -0.7) | -0.04% (z -2.5) | -0.00% (z -1.7) | -0.00% (z -1.6) | fail | fail |
| H4_carry | -0.00% (z -0.4) | 6/6 | -0.00 +0.00 -0.00 +0.00 -0.00 -0.00 | -0.00% (z -0.6) | -0.01% (z -0.7) | -0.01% (z -0.8) | -0.00% (z -0.6) | +0.01% (z +1.0) | -0.00% (z -0.4) | -0.00% (z -0.5) | fail | pass |
| H5_hs_free | -0.01% (z -1.2) | 6/6 | -0.03 -0.03 -0.00 -0.00 -0.00 -0.01 | -0.01% (z -0.6) | -0.06% (z -1.1) | -0.11% (z -1.1) | -0.09% (z -0.7) | -0.41% (z -2.8) | -0.03% (z -1.4) | -0.02% (z -1.4) | fail | fail |

| Form | QB change | a key teammate out | returners | a new team | rows moved > 0.5 |
|---|---|---|---|---|---|
| H1_hs | -0.00% (z -0.5) (n 680) | -0.00% (z -0.6) (n 2223) | -0.00% (z -0.4) (n 1782) | +0.05% (n 10) | 0 |
| H2_hs_hu | -0.00% (z -0.9) (n 680) | -0.00% (z -1.1) (n 2223) | -0.00% (z -0.7) (n 1782) | +0.05% (n 10) | 0 |
| H4_carry | -0.00% (z -1.1) (n 680) | +0.00% (z +0.8) (n 2223) | -0.00% (z -0.9) (n 1782) | +0.09% (n 10) | 0 |
| H5_hs_free | +0.00% (z +0.4) (n 680) | -0.01% (z -0.4) (n 2223) | +0.00% (z +0.2) (n 1782) | -0.18% (n 10) | 1 |

| Form | top 10% player-seasons | their later half | bottom 10% | their later half  |
|---|---|---|---|---|
| H1_hs | -0.00% (z -0.6) (n 811) | +0.00% (z +0.7) (n 417) | +0.00% (z +0.7) (n 718) | +0.00% (z +0.7) (n 371) |
| H2_hs_hu | +0.00% (z +0.1) (n 811) | +0.00% (z +1.3) (n 417) | +0.00% (z +0.5) (n 718) | -0.00% (z -0.2) (n 371) |
| H4_carry | -0.00% (z -0.2) (n 811) | -0.00% (z -0.0) (n 417) | +0.00% (z +0.6) (n 718) | +0.01% (z +1.4) (n 371) |
| H5_hs_free | -0.03% (z -1.2) (n 811) | -0.00% (z -0.0) (n 417) | +0.01% (z +0.2) (n 718) | +0.01% (z +0.4) (n 371) |

Size of the moves (served number, points): WR H1 mean 0.004 (99th percentile 0.04, largest 0.13), H3 0.016 (0.11, 0.32),
H5 0.019 (0.20, 0.56), H7 0.005 (0.04, 0.10); RB H1 0.0003 (largest 0.03), H5 0.002 (0.45); TE H1 0.001 (0.04),
H5 0.008 (0.62).

## 3. Tried and dropped

- H1 healthy-segment share gap × likely healthy × level; H2 plus the hurt-segment gap × listed now; H3 the raw segment
  columns; H4 the "listing still active" label (listed now or in the two previous game weeks); H5 H1 at λ/100; H6 the
  last 4 healthy games; H7 the snap-load segment (70%+ snaps). All inert or worse (section 2).
- Not repeated (earlier rounds, same direction): dropping or half-weighting games played hurt
  (`reports/research_blend_lines.md` §8: −0.20 points of share MAE, z −4.9), the post-hoc correction on the cleaned share
  (fails both paths), "left his last game hurt" inputs (`reports/research_2026_12_01.md`), K4 `shgap` (career − healthy
  last-4 share, `research_mcconkey_douglas.md`).
- Not tested: M1 (the tree member) with the segment columns: L2 found no signal and the point-in-time usage check says
  there is little to find; RB/TE H3, H6, H7 (registered only if WR gained).

## 4. McConkey and similar cases (a check, not a criterion)

2026 graded rows: McConkey, then the six rows likely healthy with 2+ listed games in the last 8 and the largest
|healthy-share gap| (chosen by the input, not the outcome). Week 13 is not graded in the matrix; its inputs, point-in-time:
likely healthy, 3 listed games in the last 8, healthy-share gap −0.01 (16.0% vs 16.2%), snap-load gap +0.35.

| Player | Week | likely healthy | hurt in last 8 | healthy-share gap | snap-load gap | main served | H1_hs | H2_hs_hu | H5_hs_free | actual |
|---|---|---|---|---|---|---|---|---|---|---|
| Ladd McConkey | 2 | 0 | 0 | +0.00 | +0.00 | 10.86 | 10.87 | 10.86 | 10.91 | 6.5 |
| Ladd McConkey | 3 | 1 | 1 | +0.00 | +0.00 | 9.24 | 9.24 | 9.24 | 9.26 | 10.6 |
| Ladd McConkey | 4 | 0 | 1 | +0.15 | +0.00 | 7.95 | 7.96 | 7.95 | 7.93 | 0.0 |
| Ladd McConkey | 6 | 1 | 2 | +0.38 | +0.00 | 6.44 | 6.49 | 6.49 | 6.71 | 2.7 |
| Ladd McConkey | 8 | 1 | 2 | +0.15 | +0.00 | 3.57 | 3.59 | 3.59 | 3.68 | 13.6 |
| Ladd McConkey | 11 | 0 | 2 | +0.15 | +0.33 | 6.37 | 6.37 | 6.37 | 6.38 | 20.7 |
| Ladd McConkey | 12 | 1 | 3 | -0.04 | +0.44 | 8.12 | 8.10 | 8.10 | 8.06 | 5.8 |
| Jakobi Meyers | 5 | 1 | 2 | +0.58 | +0.10 | 8.12 | 8.25 | 8.25 | 8.67 | 5.7 |
| Jakobi Meyers | 6 | 1 | 2 | +0.30 | +0.05 | 7.16 | 7.20 | 7.20 | 7.46 | 13.3 |
| DJ Moore | 10 | 1 | 4 | -0.22 | +0.00 | 9.05 | 8.97 | 8.97 | 8.66 | 21.4 |
| Treylon Burks | 11 | 1 | 3 | -0.22 | +0.00 | 5.82 | 5.75 | 5.75 | 5.45 | 5.0 |
| Treylon Burks | 12 | 1 | 3 | -0.19 | +0.30 | 4.92 | 4.86 | 4.86 | 4.63 | 2.8 |
| Carnell Tate | 12 | 1 | 2 | +0.14 | +0.00 | 10.31 | 10.35 | 10.35 | 10.63 | 23.1 |

No form moves any of these rows by more than 0.6 points; H1 by at most 0.13.

## 5. Side question: return yards (not fixed)

**The Blend model's target includes return yards; its points-history inputs do not.** The matrix's `y` is league scoring:
y − nflverse PPR rises 0.97–0.98 points per return point (1 per 15 yards) at WR and RB. Returns are 6.6% of WR target
points and 5.2% of RB. The matrix carries kickoff and punt return yards and counts as their own inputs in every window
(28 columns at WR/RB), but every `p_fantasy_points_ppr_*` column is nflverse PPR without them (BACKLOG plan row 3 is right).
The served number under-projects return men, more at RB:

| Pos | Graded rows | Share of target points from returns | y − nflverse PPR per return point (slope) | Return columns in the matrix | Points-history columns with returns |
|---|---|---|---|---|---|
| WR | 11910 | 6.6% | 0.97 | 28 (kickoff/punt return yards and counts, every window) | none (`p_fantasy_points_ppr_*` is nflverse PPR) |
| RB | 7109 | 5.2% | 0.98 | 28 (kickoff/punt return yards and counts, every window) | none (`p_fantasy_points_ppr_*` is nflverse PPR) |
| TE | 6096 | 0.1% | 1.51 | 21 (kickoff/punt return yards and counts, every window) | none (`p_fantasy_points_ppr_*` is nflverse PPR) |
  bias.append(f"| {pos} | {lab} | {int(m.sum())} | {np.nanmean(ret[m]):.2f} | {np.median(M.y[m] - sv[m]):+.2f} | "
  return _methods._mean(a, axis=axis, dtype=dtype,
  ret = ret.dtype.type(ret / rcount)
  f"{100 * np.mean(M.y[m] > sv[m]):.0f}% | {sv[m].mean():.2f} | {M.y[m].mean():.2f} |")

| Pos | Return yards a game this season (before the row) | Rows | Return points that game | Median actual − served | Actual above served | Served mean | Actual mean |
|---|---|---|---|---|---|---|---|
| WR | none | 9404 | 0.04 | -0.04 | 47% | 6.67 | 8.09 |
| WR | under 20 | 1903 | 0.71 | +0.02 | 50% | 5.42 | 6.87 |
| WR | 20–40 | 767 | 2.16 | +0.48 | 56% | 4.03 | 5.59 |
| WR | 40+ | 979 | 3.60 | +0.64 | 57% | 5.52 | 7.32 |
| RB | none | 5494 | 0.09 | -0.06 | 46% | 7.89 | 9.17 |
| RB | under 20 | 1139 | 0.79 | +0.40 | 53% | 5.33 | 7.21 |
| RB | 20–40 | 649 | 1.79 | +0.71 | 56% | 4.80 | 7.20 |
| RB | 40+ | 430 | 2.58 | +1.46 | 66% | 3.69 | 6.13 |
| TE | none | 7633 | 0.00 | -0.00 | 44% | 3.48 | 4.58 |
| TE | under 20 | 167 | 0.02 | +0.00 | 43% | 2.23 | 2.98 |
| TE | 20–40 | 1 | 0.00 | +10.30 | 100% | 0.40 | 10.70 |
| TE | 40+ | 0 | nan | +nan | nan% | nan | nan |

Rashid Shaheed 2026 (8 graded rows): actual 11.4 a game, of which returns 5.9; main's served number 9.7 a game; nflverse PPR 5.3.


So the gap is about +0.5 to +0.6 points a game at the median for WR returners with 20+ return yards a game and +0.7 to
+1.5 for RB returners (66% of RB rows with 40+ a game score above the number). For Shaheed it is about 1.7 points a game.

## Registry (written before scoring)


Labels (`scripts/research_healthy.py`, point-in-time: a game's label reads only that week's final report and earlier
weeks' reports):
- `pit`: listed with an injury (not rest, personal or coach) and a game status (Questionable/Doubtful) or a limited or
  did-not-practise line.
- `pit_any`: any injury listing, full-practice lines included.
- `pit_carry`: `pit`, or a `pit` listing in either of his team's two previous game weeks.
- `expost` (measurement only): snap share under 0.6 x his median in his other games, then listed or missing the next game.

Candidate inputs for a row (season s, week w): his games of season s before week w; usage share = target share (WR/TE),
opportunity share (carries + targets over the team's, RB). `gap_h` = clip(share in healthy games / share in all games − 1,
−0.5, 1) when he has 2+ healthy and 1+ hurt games (else 0); `gap_u` the same for hurt games (2+ hurt games); `gap_h4`
over his last 4 healthy games; `lh` = 1 unless this week's final report lists him hurt; level = the position's
`common2.LEVEL` (WR/RB `om_xpts_cq`, TE `om_xpts_q`).

Variants (L2 block refits on blendfix2's schedule; M1 untouched; carried onto main's served number by the recipe's L2
weight, then served as live):

| # | Variant | Columns added to L2 |
|---|---|---|
| H0 | control | none: must reproduce blendfix2's base refit (WR `combo_WR`, TE `combo_TE2`, RB `base`) |
| H1 | `hs` | `hs_x` = lh × gap_h × level |
| H2 | `hs_hu` | `hs_x` + `hu_x` = (1 − lh) × gap_u × level |
| H3 | `raw` | gap_h, gap_u, lh, n_hurt8 (hurt games in his last 8 this season) |
| H4 | `carry` | `hsc_x`: H1 on the `pit_carry` label |
| H5 | `hs_free` | H1 at λ/100 |
| H6 | `hs4` | `hs4_x` = lh × gap_h4 × level |

Order: WR all; RB and TE H1, H2, H4, H5 (H3/H6 only if WR shows a gain). Targeted rows: (a) 2+ `pit` games in his last 8
this season; (b) this week likely healthy (`lh` 1) and his last game was a `pit` game. Adoption: CLAUDE.md
(2-SE path; sound path with pooled, 2026 and targeted-rows z ≥ −1).

Added before scoring (7 Dec, after the labels showed McConkey's best 2026 game, Week 11, 38% share, was played while
listed Questionable, and his low-snap Weeks 1 and 6 were unlisted):

| H7 | `full` | `fl_x` = lh × gap_full × level; gap_full = clip(share in his past games at 70%+ snaps / share in all − 1) with 2+ such games and 1+ other (each past game's snaps are published before the row's kickoff, so the row stays point-in-time; the game's label is not) |
