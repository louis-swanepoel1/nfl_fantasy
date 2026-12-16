# Review: waiver tiers, weeks in my lineup, good stashes (16 Dec 2026)

Branch `claude/waiver-tiers` (72abc4f, 06b0171). Independent review, decision logic. Verdict: **adopt with fixes** (one fix made here). The owner's two named stash examples still aren't listed; that needs a decision, below.

## Tiers and Go for it (rule 8, bids)
- `go_for_it.find` skips a candidate with no week in `weeks_in_lineup`. The old band showed such rows with "he wouldn't start for you now" and no bid, so dropping them changes no bid.
- Starts now: the bid path is unchanged (`bid_of` → `bid_value.go_for_it_bid`, class "starter now").
- Starts later: `bid_of` runs, but `go_for_it_bid` returns None for any class other than "starter now", so his Best adds bid stands. `pending[pid] = None` marks the row `go_for_it` without moving its bid. Checked by `test_a_later_starter_is_go_for_it_on_his_ordinary_bid`.
- `weeks_in_lineup` reads `importance.weeks[].starts`, the flag `bid_value.classify` and `start_week_gain` already set (rule 8's test). It is not a second lineup method. `last_week` comes from the settings (15 + 3 rounds − 1 = 17).
- The plan and suggestions read `board.waivers.go_for_it` rows that carry a bid, which are now only rows that play for me. So no "Go for it on X" names a row outside the band.
- Minor change: a later starter's plan claim now reads "Go for it on X: bid $7" (before: "Claim X for $7"), which matches the band ("Starts for you from Week 16; bid $7").
- **Minor (not fixed):** `go_for_it.tier` reads the price and chase only. A later starter on his ordinary bid, or a team with $0 FAAB, can be `all_in`. It never sets a bid, and the All in panel already showed on every band row. The open BACKLOG question to the owner (what All in should mean) covers this.

## Good stashes
- **Fixed (major):** the 0.7 × lead fallback could put "if he sits" under the backup's own number with the lead playing. Example: Justice Hill, 8.7 healthy, reads 0.7 × Henry's 10.4 = 7.3. "If he sits" is now never under his own healthy number (`good_stash.find`). Test: `test_the_lead_sitting_never_lowers_his_number`; removing the floor makes it fail. CLAUDE.md updated.
- **Fixed (minor):** the docstring said "40%+ of the backs' carries". `spikes.team_shares` divides by the team's carries, QB runs included.
- **BAL answer.** Justice Hill is not cut by the share bar: Henry has 62% of BAL's carries over Weeks 10–14 (73% of the backs'), with Brissett at QB. He is not cut by the depth chart either: Sleeper has Hill at RB order 2. He is cut by the number. "If he sits" was 0.7 × Henry's healthy 10.4 = 7.3 (now 8.7 with the floor), and the RB24 cut is 11.1 (Week 15 values, `.cache/next_values_2026_14.json`). Sean Tucker (TB) is out for another reason: Sleeper lists him RB3 behind Josh Williams, though Tucker out-carried Williams over the last 4. (0.7 × Irving's 17.6 = 12.3 clears the cut, so TB's stash would be Williams if he were free.)
- Key-teammate share: CLAUDE.md's "40%+ of the carries" is implemented everywhere as team carries (`spikes`, `with_without`, `matrix.vacated`), so the build follows the shared meaning. With a running QB, a lead back can fall under 40% of team carries while holding 55% of the backs'. Proposal, for stashes only: read the RB bar on carries among backs. Not changed, since it is a judgment for the owner. Recorded in BACKLOG §3.
- **Measured number for the fallback:** none in the repo. `q_backup.md` measures the rate of usable starts (RB backup 30% when the starter sits), not points. `research_teammate_doubt.md` measures the with/without flip (`matrix.week_rows force`). That flip is the measured mechanism, but running it for every key lead each build is not cheap. 0.7 stays, flagged in the code, in CLAUDE.md and in BACKLOG §3.
- **Proposals (BACKLOG §3, not built):**
  - Pick the backup from the last 4 games' carries and snaps among backs where Sleeper's chart disagrees.
  - Make "if he sits" = his own number + a measured share of the lead's.
  - Either would list both of the owner's examples. Decide before the page shows the list to the owner.
- Determinism: the final sort is (−score, −if_starter, id), and a stash's best lead breaks ties on `behind_id`. Rostered players are excluded: `owned` holds every roster's players, reserve and taxi, plus this week's drops. Inputs are point-in-time live (this week's shares, values, chart). On a replay the depth chart is today's Sleeper file; this is display only.
- Empty inputs return `[]`. A failure warns ("Good stashes unavailable") and leaves the section out.

## Every board
- `go_for_it_rows` with no rows returns `[]`.
- With $0 FAAB it runs; the later starter reads "goes for about $37" and no bid.

## Tests
- `tests.test_waiver_tiers` + `tests.test_go_for_it`: 48 pass, numpy hidden (one test added).
- Mutation:
  - Removing the start gate in `go_for_it.find` makes 2 tests error.
  - Removing the new floor makes 1 test fail.
- Gate (`scripts/dev/gate.py --no-numpy`, numpy hidden): 3154 tests OK, 79 skipped. `docs_check --base origin/main`: missing 0.
