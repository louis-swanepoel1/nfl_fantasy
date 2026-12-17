# Block moves: what a drop (or a claim) gives my opponent (build, 17 Dec 2026)

Owner, 17 Dec 2026: "Something we need to build in, and I only realized this after I made the waiver, but is on the
players you drop. I'm starting Caleb Williams throughout the playoffs, so when I did the waiver transaction, I dropped
Jaden Daniels. But now he is by far the best QB, I believe, on waivers available, and much better than the QB I will be
playing against on the team of Once Upon a Time. So, in essence, if he picks him up on waivers today, I gave him that
player. So, keeping him could have been a nice block move, and that's not something we're taking into account. During
the normal season, this could have an effect, but definitely much more so in the playoffs."

Plan: `BACKLOG.md` §3 "Block moves". Code: `scripts/block_value.py`, `waivers.DropCost` (`block`, `bl`),
`waivers.block_claims`, `ledger.py` (decisions), `display.STRIP_PLAYER`, `index.html` (`blockBand`, "Block" chip).
Tests: `tests/test_block_value.py` (in `board.yml` OFFLINE_TESTS).

## 1. History (measured first)

This league's Sleeper transactions 2023–26 (every completed drop, Weeks 1–17): **1,198 drops; 261 were claimed by
someone within 7 days; 25 by the dropper's opponent in the week of the claim; 12 of those started against him**
(2023 3, 2024 2, 2025 4, 2026 3). About 1 drop in 100 is a gift to the opponent that week: rare, so the block is
priced only where the gain to the opponent is large, and is 0 for most drops.

## 2. Design

Block value of player X for my board, in DropCost's weighted lineup points:

    weight(this week) x h2h_share x P(add) x X's gain to my opponent's best lineup this week

- **Opponent:** this week's head-to-head game (Sleeper's matchups, the bracket's game in a playoff week as
  `build_board.playoff_matchups` writes it). No opponent (a bracket bye): no block.
- **weight:** `bid_value.week_weights(wk)[wk]`, the table the rows and DropCost read: 1 in a regular week; in a
  playoff week 1.5 x (title x P(title game) + avoid_last x P(last-place game)); a bye, place game or finished season 0.
- **Points, not win chance.** A point my opponent gains moves our margin exactly as a point I lose does, so the win
  slope is the same on both sides and cancels: the block is in the same lineup points DropCost already sums.
- **h2h_share** `H2H_SHARE_MEDIAN = 0.5` in a regular week with the league's median game (two results decided; X
  reaches only the head-to-head one; judgment: the two games weigh alike in the standings), 1 otherwise (every
  playoff week). The median-game route (X reaching a rival who moves my median) is left out: too small to price.
- **P(add)** = min(1, gain / `FULL_GAIN`), `FULL_GAIN = 2.0` points (a judgment constant, like `POSSIBLE_P`): a player
  who'd start for them by 2+ points is added for sure, less in proportion. 0 when he can't be added before his game
  this week (`waivers.addable_before`: a claim run before kickoff, or a game-day free add), when they can't pay the
  league's minimum bid (`waiver_bid_min`, $0 here), or when he has no game.
- **Their gain:** `lineup.best_total` on the league's slots, their roster with X minus without, on this week's
  values (`ctx.matrix_values`: our number x chance of playing). QB/RB/WR/TE only (`BLOCK_POS`; no league-wide K/DEF
  numbers on the Ctx). They make room by dropping their worst bench player, which leaves their lineup as it is.
- **Later weeks are left out:** next week's opponent can add him at next week's runs like any team, and the later
  playoff opponents are not known yet.

**Drops.** `DropCost` takes `block={id: points}` for my drop candidates; `key` (every `best_drop`: a target's drop,
plan steps, the second look), `mark` (`lineup_cost`: the list and a stream's cost) and `drop_worth` add it beside
keeper value. A drop row carries `block` when nonzero.

**Claims** (`waivers.block_claims`, after the plan). A row that plays for me gets `block` and `block_mark` ("Block"
chip on the page); its gain, rank and bid are unchanged. A **pure block** row (`waivers.blocks`, at most
`BLOCK_ROWS` 3): a free agent I'd not start, **my recent drops included** (the only way a recent drop comes back;
rule 8's no-flip-flopping line now says so), listed only when block − its drop's cost (`DropCost.key`: lineup
points + keeper value + that drop's own block) ≥ `MIN_NET` 0.5, never with an add or a drop the plan uses, after every
real add (its own band under Best adds). Bid: net points x the rows' dollars a point, at least the league's minimum
bid, capped at my FAAB. Mark: "Block: keeps Daniels from <team>" (team name as the page shows it).

**Published board:** `block` and `block_net` are stripped (`display.STRIP_PLAYER`); the page shows the mark, bid and
drop. **Ledger:** `decisions.waiver_targets[].block`, `decisions.drop_blocks`, `decisions.blocks`.

## 3. Before → after (offline replay, snapshot of 16 Dec 2026 19:35 UTC, Week 15, all 12 boards)

Owner's board (FAAB $0; opponent Wentz upon a time, QB 11.5; this week's weight 0.75 = 1.5 x 0.5):

| | before | after |
|---|---|---|
| Daniels (dropped this week, recent_drops) | never shown | block row: "Block: keeps Daniels from Wentz upon a time", bid $0, drop Josh Williams; block 3.26, net 2.96 |
| Block rows | none | Nix (block 5.27), Daniels (3.26), Mayfield (2.96), each over Josh Williams (cost 0.3) |
| Drop list | J. Williams 0.3, Bryant 0.3, Douglas 0.4 | unchanged (none would start for the opponent) |

Other boards: 4 of the other 11 show block rows (1: Okonkwo, Barner, Valdes-Scantling; 2: Valdes-Scantling, plus
"Block" marks on two real adds; 9: Valdes-Scantling); 7 show none. No new build warnings.

## 4. Build time

Owner-only build on the snapshot: 122 s before, 118 s after (noise; the block is about 400 two-lineup solves a
board). All 12 boards: 202 s.

## 5. Open for the owner

- `FULL_GAIN` 2.0 and `H2H_SHARE_MEDIAN` 0.5 are judgment constants, not fitted (the event is too rare to fit: 12 in
  four seasons).
- A block claim can lose a bidding war (the opponent may bid more); with $0 FAAB it is a $0 claim that wins only on
  waiver order.
- Later weeks (the next opponent, the later playoff rounds) are not priced.
