# Stage 8: the possible-keeper cut (`keepers.POSSIBLE_P` 0.25)

22 Dec 2026. Stage 8 of `reports/constants_inventory.md`. Owner, 22 Dec (option card): "Derive it". Research only:
no live number or advice changes, and no keeper model is touched. Code: `scripts/dev/stage8/keeper_cut.py`,
`keeper_cut_score.py`; registry: `reports/registry/stage8_possible_keeper.jsonl` (registered in commit `8d02eb4`,
before any score; the next-drop diagnostic was added before the first score too).

## Verdict

**Confirmed, now measured: 0.25 stays.** The cost-ratio cut is **0.23** (68% interval 0.13 to 0.35, 95% 0.02 to
0.50), and no grid value from 0.10 to 0.50 differs from 0.25 by 1 SE. The interval is wide, so this is "level
between 0.10 and 0.50, 0.25 in the middle", not a sharp estimate.

- **No new value, so no switch is wired** and nothing needs the owner. Live advice is unchanged.
- **The cut rarely decides anything.** A drop already costs the player's option (`keeper_loss`). On 173 bench rows
  at or above the cut, the cut changed the drop in 2 (1.2%). Removing it altogether reads −0.4 ± 0.4 points a
  team-season. It is a seatbelt; its exact height matters little.
- **Found beside it (a keeper-model follow-up, not done here):** in season, `p_worth` reads low under 20%. Players
  given 10–15% were worth keeping 25% of the time. At the cut and above it is sound.

## Data and method
- **Replay, point in time.** For each season 2022–25 and decision week (before Weeks 5, 8, 11, 14, on data through
  the week before), each player's keeper projection as the live code makes it: `keepers.project` on points a game
  and games so far, or the prospect model for a first- or second-year WR or TE. Both are refitted on outcome
  seasons before that season only. `p_worth` = `keepers.p_worth(margin, sd_proj)`, margin = projection −
  replacement − pick value.
- **Outcome.** S = max(next season's Weeks 1–14 points − replacement, 0) − pick value; "worth keeping" = S > 0.
  Outcomes run 2023–26.
- **General sample.** Every QB, RB, WR and TE at or above the relevance bar, priced at rounds 2–13: 38,916 rows on
  961 player-seasons.
- **League sample, 2023–25.** This league's bench players (not started the week before) at the round they would
  cost: 523 keepable rows, 321 player-seasons, 36 team-seasons; 168 player-seasons had a `p_worth` from 0.10 to 0.50.
- **SEs** by bootstrap over player-seasons (calibration, keeper value) and team-seasons (the spot, the grid).

## 1. Is `p_worth` calibrated in season?

Share worth keeping by `p_worth`, general sample, the four decision weeks pooled; the season's end beside it:

| `p_worth` said | Rows | In season: worth keeping | Season's end: worth keeping | League bench rows (n) |
|---|---|---|---|---|
| 0–5% (2%) | 11,301 | 6.4% ± 1.0 | 3.6% ± 0.9 | 12.8% ± 3.7 (156) |
| 5–10% (7%) | 6,283 | 15.3% ± 1.8 | 11.2% ± 1.9 | 18.5% ± 4.6 (81) |
| 10–15% (12%) | 4,032 | 24.6% ± 2.6 | 21.0% ± 3.0 | 25.4% ± 6.4 (63) |
| 15–20% (17%) | 3,058 | 24.5% ± 2.7 | 24.8% ± 3.6 | 15.1% ± 5.5 (53) |
| 20–25% (22%) | 2,256 | 25.0% ± 2.8 | 25.5% ± 3.8 | 27.3% ± 8.1 (33) |
| 25–30% (28%) | 1,788 | 33.5% ± 3.3 | 35.5% ± 4.9 | 29.4% ± 8.3 (34) |
| 30–40% (35%) | 3,294 | 39.0% ± 3.4 | 45.5% ± 4.3 | 28.9% ± 7.5 (38) |
| 40–50% (45%) | 1,943 | 46.2% ± 4.1 | 48.7% ± 5.0 | 42.3% ± 11.3 (26) |
| 50–60% (55%) | 1,423 | 53.3% ± 4.9 | 53.9% ± 6.6 | 35.3% ± 13.7 (17) |
| 60–80% (70%) | 2,092 | 65.9% ± 4.6 | 77.4% ± 5.1 | 60.0% ± 15.3 (15) |
| 80–100% (89%) | 1,446 | 72.3% ± 6.3 | 74.9% ± 8.1 | 7 of 7 |

- **From 20% up it is calibrated** (every bin inside 2 SE). **Under 20% it reads low**: the registered test fails
  there (10–15%: 4.7 SE; 15–20%: 2.6 SE). The slope of worth on `p_worth` is 0.81 ± 0.06 in season.
- **It is an in-season effect.** Slope by week: 0.68 before Week 5, 0.81 before Week 8, 0.86 before Week 11, 0.90
  before Week 14, 0.98 ± 0.06 at the season's end. `sd_proj` is the full-season fit's and does not widen for a
  part season. By season the slope is 0.93, 0.71, 0.73, 0.87.
- **What it means for the cut.** The share worth keeping is flat at 25% from a `p_worth` of 0.10 to 0.25 and climbs
  only above 0.25. A player at the cut is worth keeping about 29% of the time, not 25%.
- **League bench rows** follow the same shape with less slope (0.69 ± 0.14): owners hold low-rated players who
  come good more often than the model says (0–5% said, 13% happened).

## 2. The two costs

Both in points, one keeper point = one lineup point, as `waivers.DropCost` adds them.

**What holding him pays (C_keeper), given he turns out worth keeping:**
- Surplus when worth keeping, `p_worth` 0.10–0.50: **44.5 ± 2.8** points (general sample, 5,086 rows).
- Share of it that is marginal to the team's best two (league rosters): **0.54** (95% 0.38 to 0.69).
- So **C_keeper = 24.1** with perfect foresight in August (the upper bound).
- Lower bound, the league's own keeper choices (value counted only if someone kept him): × 0.45 (95% 0.02 to 1.0),
  so **10.7**. League bench players in that range were kept 15% of the time and worth keeping 26%.

**What his bench spot earns if freed (C_spot), from the decision week to Week 17:**

| Reading | Pooled | Before Week 5 | Week 8 | Week 11 | Week 14 |
|---|---|---|---|---|---|
| Stream: the best free RB/WR/TE each week (upper; registered primary) | **+5.6 ± 2.6** | +10.9 ± 4.2 | +7.2 ± 4.7 | +5.3 ± 3.9 | +1.4 ± 2.6 |
| Hold: one free agent chosen that week, kept (lower) | −5.1 ± 2.3 | +1.0 ± 4.0 | −12.6 ± 4.7 | −8.4 ± 3.7 | −0.6 ± 2.4 |
| Next drop: against dropping the weakest bench player instead | +0.2 ± 0.4 | 0.0 | +1.6 ± 1.0 | +0.3 ± 0.4 | −0.9 ± 0.9 |

- Each week's own roster is used, so a spot the team had already turned over counts 0 (he held it 5.6 weeks on
  average). Moves are made at a projected gain of 0.5+ and cost a $1 claim (0.39 points), as Stage 7.
- **The spot is worth little.** Streaming it earns about a point a week. One fixed pickup is worse than the bench
  player he replaces. And where another bench player can go instead, protecting him costs nothing.
- 2026 (no keeper outcome yet): streaming the same spots earned +10.3 ± 2.2, more than 2023–25.

## 3. The derived cut

Hold when chance × C_keeper > C_spot, so cut* = C_spot / C_keeper (the same as C_spot / (C_spot + C_net) with C_net
= C_keeper − C_spot). cut* is a true chance; near 0.25 `p_worth` reads about 4 points under it (section 1).

| Spot reading | August choice | C_spot | C_keeper | cut* | 68% | 95% |
|---|---|---|---|---|---|---|
| **Stream (primary)** | **perfect foresight** | 5.6 | 24.1 | **0.23** | 0.13–0.35 | 0.02–0.50 |
| Stream | the league's own keepers | 5.6 | 10.7 | 0.52 | 0.28–1.0 | 0.07–1.0 |
| Hold | either | −5.1 | 24.1 / 10.7 | 0 | 0–0 | 0–0.07 |
| Next drop | perfect foresight | 0.2 | 24.1 | 0.01 | 0–0.03 | 0–0.04 |

- **0.25 is inside the interval under both keeper bounds** on the primary reading: the registered "confirmed".
- **By week (stream, perfect foresight):** 0.45 before Week 5, 0.30 before Week 8, 0.22 before Week 11, 0.06 before
  Week 14. Early, the spot has more weeks to earn; late, almost any chance is worth holding. No week's 95%
  interval excludes 0.25 (Week 14's runs 0 to 0.29), so one cut for the season stands. A cut that falls through the season is
  a new idea to register.
- **Sensitivities.** A keeper point at half a lineup point (`FUTURE_DISCOUNT`): 0.47. The league's own surplus
  when worth keeping (28.5 ± 3.6, 65 rows) in place of the general 44.5: 0.36.

## 4. The grid on this league's bench rows

Policy: hold a bench player when `p_worth` ≥ cut, else free his spot. Net points a team-season against 0.25:

| Cut | Stream, foresight (primary) | 2023 | 2024 | 2025 | Stream, league's keepers | Hold, foresight | Next drop, foresight |
|---|---|---|---|---|---|---|---|
| 0.10 | −2.5 ± 3.0 | −6.1 | +10.0 | −11.3 | −5.0 ± 2.7 | +6.9 ± 2.8 | −0.5 ± 0.5 |
| 0.15 | −0.3 ± 2.2 | −3.5 | +8.2 | −5.6 | −1.9 ± 1.9 | +4.7 ± 2.1 | +0.2 ± 0.2 |
| 0.20 | −0.3 ± 1.3 | −0.2 | +2.5 | −3.2 | −0.8 ± 1.1 | +1.4 ± 0.9 | 0.0 |
| **0.25** | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 0.30 | +1.3 ± 1.9 | −0.4 | −1.2 | +5.4 | +1.6 ± 1.8 | −2.6 ± 1.6 | 0.0 |
| 0.40 | +1.2 ± 2.6 | −0.2 | −3.0 | +6.8 | +2.5 ± 2.4 | −6.4 ± 2.6 | 0.0 |
| 0.50 | +0.2 ± 3.1 | −1.2 | −6.6 | +8.5 | +1.6 ± 2.9 | −8.8 ± 3.4 | −0.4 ± 0.4 |
| no cut | −3.7 ± 4.8 | −10.6 | −9.8 | +9.3 | −2.1 ± 5.1 | −16.8 ± 4.4 | −0.4 ± 0.4 |

- **Primary: every value is inside 1 SE of 0.25.** Each season picks a different cut (0.25 in 2023, 0.10 in 2024,
  0.50 in 2025). Nested (each season at the cut the others chose): −4.2 ± 1.9, worse than 0.25. Walk-forward:
  2023–24 pick 0.15, which loses on 2025's outcomes (−5.6 ± 2.3, the 2026 confirmation).
- **The readings disagree on the side.** Stream leans higher, hold leans lower (0.10: +6.9 ± 2.8, z 2.4, but only
  z 1.5 on the league's own keepers). The hold column mostly says "one fixed pickup is worse than the bench player",
  which is not about the cut. No reading meets the registered bar for a new value.

## 5. Diagnostics
- **The exclusion beside the option.** Bench rows at or above 0.25, 2023–26: 173. Rows where dropping him still beat
  dropping the weakest bench player on projection by more than his option: 2 (McConkey, before Week 14 of 2024,
  0.41, who was then worth keeping, +8.4; Mooney, same week, 0.28, who was not).
- **This league's drops, 2023–25** (first drop of each keepable player, 353): from Week 5 on, 31 were at 0.25+, of
  whom 5 were worth keeping (42 points of surplus in all); 62 were at 0.10–0.25, 11 worth keeping (403 points,
  Hubbard's 134 the largest). Dropped players came good less often than held ones at the same `p_worth` (16–18%
  against 25–33%). Drops before Week 5 read the Week 5 number, so they are left out here.
- **End-of-season calibration** matches `reports/research_keeper_option.md` (slope 0.98; low bins a little
  conservative), on strict fits and one more outcome season.

## What this can't see
- One league: 36 team-seasons, three outcome seasons. 2026 rosters have no keeper outcome yet.
- The August choice sits between the two bounds; neither is the truth. Perfect foresight overstates the value; the
  league's own keepers understate it for a player who was dropped and never picked up.
- The spot's worth is on this week's served RB, WR and TE numbers (Stage 6's frames). A bench QB has no number, so
  his spot counts only the free agent's gain. Plain points: no playoff weight, and a team with no game still counts.
- The replayed drop choice is a stand-in (weakest unprotected bench player each week), not `waivers.DropCost`.
- The prospect model's replay uses the full season's opportunity share and team offence and the season-end dynasty
  page; its off-season inputs read the fill, as live. The 2022 fits rest on one outcome season.
- The keep round is today's cost rule; through 2026 the league reset a pickup to round 7. The pick curve was
  fitted on 2023–25 drafts, the same constant on both sides.
- Two freed spots on one team are each credited with the same best free agent.

## Follow-ups
- **Keeper model (M):** an in-season spread. `p_worth` under 20% reads low before the season ends (slope 0.68 at
  Week 5); a `sd_proj` that widens with games still to play would fix it and would also move `option` and
  `keeper_loss`. To register as its own job.
- **New idea (S):** a cut that falls through the season (0.45 early to 0.06 late on the primary reading).
- **Still chosen in the inventory's Stage 8 row (not in this brief):** `STASH_MIN_ADD` 0.5, `STASH_SUGGEST_ADD` 3.0,
  the contender 25%, `ROOKIE_COMP_PICK`, `UNDRAFTED_PICK`, `MARKET_BOUNDS`, `MARKET_MIN_TRADES`.
