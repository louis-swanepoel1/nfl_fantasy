# Good stashes: measuring "if he sits" (16 Dec 2026)

BACKLOG "Good stashes: measure 'if he sits'" (owner, 16 Dec 2026: ship as is, "Make a note that we need to improve on it"). Research only; **no runtime code changed**.
Harness: `scripts/research_stash_if_sits.py` (`register`, `rows`, `check`). Results: `reports/research_stash_if_sits.json`. Pre-registration: `reports/registry/stash_if_sits.jsonl`, committed (a853548) before any event was scored.

## Verdict
**The measured form does not beat the 0.7 rule out of sample. `good_stash.py` is unchanged.** What does beat it is with / without's "sits" value, which the rule already prefers where it ran; the fix is to run it for every stash lead (new BACKLOG item).

Error in points (MAE) on the backup's score in the lead's first missed game, walk-forward by season (coefficients from earlier seasons; 2021 is the warm-up). n = events.

| Position | Season | n | 0.7 rule | Measured (primary) | with / without "sits" |
|---|---|---|---|---|---|
| RB | 2022 | 15 | 6.54 | 6.95 | **4.80** |
| RB | 2023 | 23 | 6.67 | 6.92 | 6.61 |
| RB | 2024 | 22 | 7.03 | 6.46 | 6.58 |
| RB | 2025 | 13 | 9.76 | 9.69 | 8.94 |
| RB | 2026 | 9 | 7.03 | 6.15 | 6.43 |
| **RB** | **pooled** | 82 | 7.41 | 7.23 (+0.17, z 0.55) | **6.67 (+0.74, z 2.06, 5 of 5)** |
| WR | 2022 | 18 | 7.16 | 7.81 | 7.36 |
| WR | 2023 | 21 | 3.90 | 4.32 | 3.51 |
| WR | 2024 | 23 | 5.99 | 5.91 | 6.06 |
| WR | 2025 | 21 | 7.89 | 7.40 | 7.42 |
| WR | 2026 | 16 | 3.35 | 3.58 | 4.02 |
| **WR** | **pooled** | 99 | 5.66 | 5.80 (−0.15, z −0.51) | 5.67 (−0.02, z −0.05) |
| TE | 2022 | 5 | 3.81 | no fit (2 events before) | 2.68 |
| TE | 2023 | 2 | 1.32 | 3.41 | 4.93 |
| TE | 2024 | 11 | 4.28 | 2.91 | 3.95 |
| TE | 2025 | 4 | 6.12 | 3.22 | 1.34 |
| TE | 2026 | 2 | 2.82 | 7.44 | 4.50 |
| **TE** | **pooled** | 19 / 24 | 3.63 | 4.25 (−0.62, z −1.51) | 3.48 (+0.19, z 0.28; n 24) |
| **All** | **pooled** | 200 / 205 | 6.20 | 6.20 (−0.00, z −0.01) | 5.77 (+0.35, z 1.57) |

Pooled = seasons at equal weight; gain + = better than the 0.7 rule; SE clustered by team-game.

- **Primary (`lin`): not adopted.** Pooled level (z −0.01), wins or ties in 3 of 5 seasons, worse on 2026 in the pool (4.53 → 4.72) and at WR; TE worse beyond noise.
  - `protocol.verdict` would pass it on the sound path at RB and WR (every z ≥ −1), not at TE. It is still not wired, for three reasons:
    - the brief's bar was "beats the 0.7 rule", and it doesn't;
    - the coefficients don't settle: RB's weight on the lead's number runs 0.34 to 0.86 across the walk, WR's from −0.97 to +0.26;
    - the final RB fit (−4.7 + 0.86 × lead + 0.98 × own) gives a committee back more than his lead (33.6 behind a 25.9 lead on the Week 15 caches).
  - This is a judgment call for the chief of staff and owner; the numbers above are what it rests on.
- **Diagnostics, none adoptable** (registered as diagnostics):

| Form | RB | WR | TE | All |
|---|---|---|---|---|
| `ratio`: a measured 0.7 (RB 1.09, WR 0.63, TE 0.36 × lead, floored) | +0.11 (z 0.4) | −0.01 (z −0.3) | −0.57 (z −0.9) | −0.01 (z −0.1) |
| `share`: a + b × lead × lead's share + c × own | −0.18 (z −0.5) | −0.01 (z −0.0) | −0.49 (z −1.3) | −0.08 (z −0.4) |
| `lin_raw`: the primary without the floor | +0.11 (z 0.4) | −0.17 (z −0.6) | −0.62 (z −1.5) | −0.04 (z −0.2) |
| `lin_all_games`: fitted on every missed game | +0.03 (z 0.1) | −0.08 (z −0.3) | −0.07 (z −0.2) | +0.01 (z 0.0) |
| `own`: his own number | −0.67 (z −2.5) | −0.18 (z −0.5) | −0.34 (z −0.4) | −0.35 (z −1.5) |
| `sits`: with / without's value | **+0.74 (z 2.1)** | −0.02 (z −0.1) | +0.19 (z 0.3) | +0.35 (z 1.6) |

- **With / without's "sits" where it runs today** (the lead listed Questionable or Doubtful on the final report, then missed): 66 events, MAE 6.71 (0.7 rule) → 5.70, +1.00 (z 2.8); RB +1.05 (z 2.0, n 28), WR +0.86 (z 1.8, n 32), TE n 6. Reading it first where it ran is right.

## What the history says about the list
Does a rule's number put a stash-like backup (his own number under the week's starter cut) at a starter's number, and did he then score a usable start (RB24 / WR36 / TE12 that week)? First missed games, 2022–26.

| Position | Rule | Events | Listed | Usable of listed | Usable starts missed | Mean number | Mean scored |
|---|---|---|---|---|---|---|---|
| RB | 0.7 rule | 73 | 9 | 8 | **26** | 10.8 | 20.0 |
| RB | measured (`lin`) | 73 | 32 | 18 | 16 | 12.1 | 17.0 |
| RB | measured ratio (1.09) | 73 | 32 | 18 | 16 | 12.4 | 16.2 |
| RB | with / without "sits" | 73 | 34 | **22** | 12 | 12.3 | 18.2 |
| WR | 0.7 rule | 82 | 37 | 15 | 14 | 10.6 | 10.1 |
| WR | measured (`lin`) | 82 | 30 | 12 | 17 | 10.4 | 10.3 |
| WR | with / without "sits" | 82 | 25 | 8 | 21 | 10.2 | 9.0 |
| TE | 0.7 rule | 24 | 7 | 1 | 3 | 8.1 | 3.6 |
| TE | with / without "sits" | 24 | 0 | 0 | 4 | – | – |

- **RB: the 0.7 rule is too low.** A back who takes over scored about the lead's own number: mean 13.9, median 10.8, against the lead's healthy 10.9 and his own 6.4. The 0.7 rule lists 9 of 73 and misses 26 usable starts; every other rule lists about 32 with 18 to 22 usable. This is why Hill misses the list.
- **WR: 0.7 is about right on average** (measured ratio 0.63; listed rows score what the rule says), but only 4 in 10 listed are usable, and nothing sorts them better. A receiver's absence spreads over the team.
- **TE: the 0.7 rule is too high** (measured ratio 0.36; 1 usable of 7 listed, 3.6 scored against 8.1 shown). Few events (24).
- MAE can't separate these at RB: the error is about 7 points a game either way, and a median-fitted form under a skewed outcome (mean 13.9, median 10.8) gains little.

Averages, first missed games 2021–26 (n RB 111, WR 119, TE 28):

| Position | Scored (mean / median) | Lead's healthy number | Backup's own | "Sits" | Lead's share | Backup's share |
|---|---|---|---|---|---|---|
| RB | 13.9 / 10.8 | 10.9 | 6.4 | 10.3 | 54% of carries | 20% |
| WR | 9.8 / 9.2 | 12.6 | 6.5 | 8.2 | 26% of targets | 12% |
| TE | 5.9 / 4.5 | 10.5 | 1.8 | 3.3 | 24% of targets | 5% |

## Week 15 check (local caches, today's rule; a check only)
Starter cuts: RB 11.2, WR 8.9, TE 8.5. 21 free agents qualify; the page's five:

| Stash | Behind | If he sits | Lead's chance to miss |
|---|---|---|---|
| Ryan Flournoy (WR, DAL) | Lamb | 14.2 | 28% |
| Andrei Iosivas (WR, CIN) | Chase | 15.5 | 8% |
| Cooper Kupp (WR, SEA) | Smith-Njigba | 14.3 | 8% |
| Isaac TeSlaa (WR, DET) | St. Brown | 14.2 | 8% |
| Khalil Herbert (RB, ATL) | Robinson | 12.4 | 8% |

- **Sean Tucker (TB, behind Irving): qualifies, not in the five.** 0.7 × 16.7 = 11.7 over the 11.2 cut; 9th of 21 by number × chance.
- **Justice Hill (BAL, behind Henry): doesn't qualify.** 0.7 × 12.3 = 8.6, floored at his own 9.1, under 11.2.
- Four of the five are receivers behind a star, the group the history gives 4 in 10. With the back's number near the lead's (measured ratio 1.09) Tucker reads 18.1 and Hill 13.4 and both list; with / without's flip was not run for them here.

## Method
- **Events.** Every graded week 2021–26 (2026 to Week 12, the protocol's weeks). A lead by the page's rule (`spikes.KEY_SHARE` of team carries at RB or targets at WR/TE over the team's last four games, `spikes.team_shares`) who did not play, and the backup `good_stash.backup` picks that week (most used over those four games, `waivers.stash_usage`; not ruled out, not a lead; history has no depth chart, so usage alone), who did play. 321 events; **258 first missed games** (the lead played the team's previous game: the state a live stash is in), the primary set. 2020 has no rolling-origin prediction, so it only trains the model.
- **Numbers known before the game**, from the Base model walked rolling origin (`own_model_eval.fit_np`, as `research_teammate_doubt.py`): the lead's healthy number and the backup's own number from `matrix.week_rows` with the lead's listing forced off; "sits" from the same rows with him forced Out (the page's with / without mechanism). The Blend isn't walked here.
- **Forms.** Least absolute deviations (we are graded on absolute error), per position, on the seasons before the scored one; floored at the backup's own number as the page floors it. Primary `lin` = max(a + b × lead + c × own, own). Baseline = max(0.7 × lead, own).
- **Scoring.** Paired on identical events, SE clustered by team-game, seasons pooled at equal weight, `protocol.verdict` with the registry entry. Targeted rows: stash-like backups (own number under the starter cut).
- Lead's listing in the 258: Out 113, Questionable 62, none 59, Doubtful 24.

## Caveats
- Small samples: 9 to 23 events a position-season at RB and WR, 2 to 11 at TE.
- No free-agent filter (history has no rosters); the stash-like subset stands in.
- "Sits" here is the Base model's; live it is our served model's (Blend at RB/WR/TE).

## Next (BACKLOG)
- Run with / without's flip for the lead of each stash candidate (one extra league pass a round, about the cost of today's pass for leads in doubt), so "if he sits" is the model's own number for every stash; then check Hill and Tucker.
- Owner's call meanwhile: nothing here supports a different constant on MAE, but the list evidence says 0.7 is low at RB and high at TE.
