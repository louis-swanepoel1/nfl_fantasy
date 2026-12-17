# Bid and bye-week fixes (17 Dec 2026)

Owner's decision (option card, 17 Dec 2026): "Fix the 3 bid/bye bugs (Recommended)", after the gap hunt
(`reports/research_gap_hunt.md` §(d), items 1, 3, 4 and 5). Mechanisms fixed for every team; tests are synthetic
(`tests/test_bid_bye_fixes.py`, 12 tests; 11 fail with the fix reverted, the twelfth is a guard that passes either way).

## 1. A bid under the price its words say wins (real)

- **Cause.** `bid_value.suggest_bid` compared the unrounded worth with the market (`v < likely`) and capped the bid
  at `floor(v)`, while the words printed `f"{v:.0f}"` (rounded). Worth $1.9, market $2: "worth $2 · market $2 · bid $1".
  The K/DEF switch did the same with `cap_v = floor(value_dollars)` and said "it wins an uncontested claim" at $1.
- **Fix.** One rounding, `bid_value.dollars` (half up; rounded down since the leftovers below): the worth is compared and capped in the whole dollars the
  words print (and never above the FAAB, also in whole dollars). Under $1 reads "worth under $1 · no claim" (it said
  "worth $1 · no claim" for $0.5–0.99). The bench override's words use the same rounding.
- **Before → after** (owner's board, Week 15, from the gap hunt): "Worth $2 · market $2 · bid $1" → "worth $2 ·
  market $2 · bid $2 (...)". With $1 of FAAB: "worth $1 · market $2 · bid $1" (the marks say it is under the market).
- **Tests.** `BidMatchesItsWords`: worth 1.9 / market 2 / FAAB 9 bids 2; FAAB 1 bids 1; a grid of 110 worths × 8
  markets × 4 FAABs × 3 classes: the bid equals the printed bid, ≤ worth, ≤ FAAB, and ≥ market whenever worth ≥ market.

## 2. Bye / no-game weeks talk about "this week" (real)

- **Cause.** The worth was right (a bracket bye weighs 0 in `bid_value.week_weights`), but four readers ignored it:
  `bid_value.importance` classified on every week (class "starter now", "Starts now, +3.5 ..."); `waivers.claim_plan`
  set the switch's `gain_week` from this week's numbers; `stakes.weigh` counted this week's gain ("Now +0.4 pts")
  and, when skipping, said "This week matters more"; `suggestions` wrote "Skip X: keep Y this week".
  Separately, a K/DEF switch was judged as a hold to Week 17: board 7's Texans (+4.1 bye, +1.8 semi, −2.7 final)
  netted to a skip, a Week 17 loss the team would undo with a switch back after the semi-final.
- **Fix.**
  - `bid_value.importance`: class, need, start weeks and the "+x over ..." words read only weeks whose weight is
    above 0, so a bye reads from the next week that counts ("Starts soon · W16").
  - `waivers` K/DEF block: `no_game_now` when this week is dead (`dead_wks`); `claim_plan` then sets the switch's
    `gain_week` to 0.
  - `stakes.weigh`: dead weeks (`stakes.dead_weeks`) drop out of the gains; `no_game_now` on the stakes; `marks`
    leaves out the "Now" part; a skip reads "It costs more than it adds in the games that count."
    `suggestions`: "Skip X: keep Y" without "this week" on such a week.
  - In playoff weeks a K or DEF's weeks after the first that counts are floored at 0, in both `stakes.weigh` and
    `bid_value.importance` (playoff weights only): a later week where mine is better is a switch back. The first week
    that counts keeps its sign, so a switch worse in the semi-final is still skipped.
- **Before → after** (board 7, Week 15 bye, from the gap hunt): "Skip Texans: keep Bills this week ... This week
  matters more" with stakes "Later −0.9 pts, title −0.5%" → a claim: stakes "Later +1.8 pts, title +x%", no "Now".
  Board 12: "Starts now, +3.5 this week" → "Starts soon · W16"; board 8: "Now +0.4 pts · ..." → only the "Later" part.
- **Tests.** `ByeWeekHasNoNow` (bye in Week 15, semi Week 16: not "starter now", no "Starts now", week 15 not a start
  week; the semi's +1.8 is not vetoed by the final's −2.7); `ByeWeekStakes` (no "Now", verdict worth it; a skip never
  says "this week"); `OneBidPerSwitch.test_bye_week_switch_has_no_this_week_gain`.

## 3. Two bid rules on one K/DEF switch (real)

- **Confirmed in code** (no saved board in this worktree): `claim_plan` bid `want = max contested claim + 1`, capped
  at 40% of FAAB, the money left and the floored worth, while the same row's `importance_pivot` carried
  `suggest_bid`'s price ("market $2 · bid $4 (over 75% of similar wins)"). A row worth $30+ bid $30 in the plan and
  $4 in its own line.
- **Fix.** The switch bids its row's rule (`importance_pivot.suggested`), capped at 40% of FAAB and the money left;
  the old price only where a row has no importance block. Words: "The bid follows his worth to your lineup, $W;
  uncontested DEF claims this season went for $U: it wins one, maybe not a bidding war." (or ", so it may lose."
  when the bid is under $U), or "Capped at 40% of your FAAB."
- **Before → after** (boards 2, 6, 9, 12, from the gap hunt): plan "bid $30 · The bid beats every contested DEF claim
  this season" beside the row's "bid $4" → one bid, $4 (the row's rule) in both places.
- **Tests.** `OneBidPerSwitch`: worth $9.6 / rule $4 bids 4 and never "beats every contested"; worth $1.9 / rule $2
  says "it wins one" and bids ≥ the uncontested $2; worth $1.2 bids 1 and says "may lose", never "it wins".

## Leftovers fixed (owner, 17 Dec 2026: "Yes")

From the review of this round. Tests in `tests/test_bid_bye_fixes.py`; each fails with its fix reverted (mutation run:
rounding half up again fails 3 tests, the switch's `max(1, ...)` back fails 2).

- **A bid above its worth.** `bid_value.dollars` rounded half up, so a $1.50 worth (or $1.90) bid $2, above my value
  to the lineup. It now rounds down (with a 1e-9 float tolerance), still the one rounding for the compare, the cap
  and the words: worth $1.9 / market $2 reads "worth $1 · market $2 · bid $1"; worth $2 / market $2 still bids $2.
  The market prints in the same whole dollars. Tests: `test_worth_2_market_2_bids_2`,
  `test_worth_19_never_bids_above_worth`, `test_worth_150_bids_1_not_2`, and the grid now asserts bid ≤ worth itself.
- **A switch claim with no FAAB.** `waivers.claim_plan` bid `max(1, ...)` even with $0 left (after earlier steps),
  where the bid rule says "worth under $1 · no claim". A claim switch now needs FAAB of at least $1 and the league's
  live minimum bid (`waiver_bid_min`, read in `waivers.timing` as `min_bid`; $0 here); otherwise "Switch to X not
  claimed: $0 of FAAB left · no claim" and the switch is refused. A bid is never under the minimum. A free-agent
  switch (no bid) is unaffected. The bid rule never says "$0", so no $0 claim arises. Tests: `SwitchSkippedBidIsNoClaim`.

## Not done (still open)

- Gap hunt item 2 (seven boards chase one DEF at the "uncontested" price; a demand count) stays open: it needs the
  2023–26 claims measured first.
- A re-claim after a K/DEF switch back costs FAAB ($1–2) but no points; the floor counts no cost for it.

## Live boards

A cold live build (`python scripts/build_board.py`) was started in this worktree but had not finished after about
35 minutes (empty cache: matrices, challengers) and was stopped within the call budget, so no board was rebuilt
here: the before → after lines above are the gap hunt's recorded Week 15 lines with the fixed mechanisms applied,
checked on synthetic cases. The chief of staff's board diff (12 boards, `scripts/dev/`) is the live check.
Offline gate: `scripts/dev/gate.py --no-numpy`, 3,299 tests OK (84 skipped); `docs_check.py`: missing 0.
