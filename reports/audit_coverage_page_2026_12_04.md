# Coverage audit: page and decision layers (4 Dec 2026)

This is a read-only audit. No code was changed.

**Scope:** `index.html` and the decision layers:
- `suggestions.py`, `future.py`, `coming.py`, `stakes.py`, `spikes.py`, `qb_changes.py`, `wrap.py`, `display.py`, `league_boards.py`, `build_board.py`;
- `model.py` (`_auto_subs`, `_swap_plan`, `_late_swaps`, `_score`, `_bye_grid`), `waivers.py` (plan and streams) and `trades.py` (deadline and `pick_hunt`).

**The question** (owner): "We have many rules in the ui and model and in the past we saw we missed some positions or data points for certain things or not taking it into account mistakenly. Check if we did that anywhere else."

**Evidence:**
- the saved board `scratchpad/p6/board_dec4.json` (Week 13, fast build, 2026-12-04T01:47Z);
- this worktree's code at `c010518`.
- No `data/boards/*.json` exists in the worktree, so the other teams' boards were checked by code path only.

**Severity:** wrong advice > wrong number shown > missing on some rows > latent > doc mismatch.

## Summary

| Severity | Count | Findings |
|---|---|---|
| wrong advice | 3 | P1, P2, P3 |
| wrong number shown | 2 | P4, P6 |
| missing on some rows | 4 | P5, P9, P10, P11 |
| latent | 4 | P7, P8, P16, P17 |
| doc mismatch | 4 | P12, P13, P14, P15 |
| **total** | **17** | |

## Findings

### P1. Waiver views ignore "after kickoff"
**Where:**
- `index.html` `addsCard` (L1557), `runOf` (L1506), `planCard` (L1643), `movesFallback`;
- `scripts/suggestions.py` `waivers_plan` (L654) and `waivers_kdef` (L742).

**What is skipped.** This week's views and This week's suggestions drop a player once his game has kicked off since the build (`playedP`, `renderSuggestions.fresh`). The waiver side doesn't:
- A free agent's row says "free now" / "Free" / "Add now" whenever `availability.status == "free_agent"`. That holds even after his kickoff, when the free-add window (`availability.free_until_sast`, `kickoff_utc`) has closed.
- A K/DEF stream ("Stream X at DEF") also stays after X's kickoff, or after my DEF slot has locked.
- The page's `fresh` filter keys on `item.players`. None of the waiver suggestion items (`claim`, `claim_later`, `claim_skip`, `k_stream`, `def_stream`, `*_pivot`) carries `players`, so the filter can never drop them.

**Rule.**
- CLAUDE.md, This week › After kickoff: no start/sit or late swap "mentions him".
- The `suggestions.played` rule.
- Rule 8: "K/DEF streams only when the claim lands before his game kicks off … and my slot isn't locked".
- The owner's board can be 8 hours old. Other teams' boards are up to 30 hours old, rebuilt once a day.

**Evidence.**
- `item(...)` calls at suggestions.py L694/702/712/724/761 pass no `players`.
- `runOf` returns "free now" from `status` alone.
- The board's target rows carry `availability.kickoff_utc`, so the data is there.

**Severity:** wrong advice (stale "Add X now" or "Stream X" after his game has started).

**Fix (general).**
- Every waiver and K/DEF item carries `players: [add id, drop id]`.
- The page applies one rule to every waiver row: an add whose `availability.kickoff_utc` (or a stream add's kickoff) is past `BUILT` and ≤ now is no longer "free now" or "Add now". A this-week-only stream is hidden.

**Test.**
- Smoke: a board with a free-agent target and a K stream whose `kickoff_utc` lies between `generated_at` and now. Assert no "Add now"/"Free" on that row and no stream suggestion.
- Unit: every `waivers_plan`/`waivers_kdef` item has `players`.

### P2. "In doubt" has three definitions
**Where:**
- `index.html` `inDoubt` (L947): `p_play < 0.95` or any listing;
- `scripts/model.py` `_in_doubt` (L1084): Questionable, unknown listing or `hurt_pending` only, ignoring `p_play`;
- `scripts/suggestions.py` `week_risks` (L502): `p_play < 0.85`.

**What is skipped.** A starter with no listing but a learned chance under 95% is handled two ways:
- The page marks him in doubt: asterisk, healthy number, starred Starters total.
- The auto-sub and late-swap planner never considers him, and no suggestion mentions him.

**Rule.**
- Rule 5: "each starter in doubt whose game is still to come gets an auto-sub".
- "Value = chance of playing × value if he plays", with the chance learned from reports, depth charts and practice.
- "One method per quantity".

**Evidence.** Saved board: Chig Okonkwo, starting TE, has `injury.status` None and `p_play` 0.921.
- The page shows him in doubt.
- `late_swap` holds only Smith, with 1 of 2 auto-subs used.
- Here no bench player could cover the TE slot (Warren is on bye), so the advice happened to come out the same. On another roster it wouldn't.

**Severity:** wrong advice (a starter the page calls "in doubt" gets no auto-sub).

**Fix (general).**
- One `status.in_doubt(status, p_play, hurt_pending)` in `status.py`, written to the board as `players[].in_doubt`.
- The planner (`_in_doubt`), `week_risks` and the page all read it.

**Test.**
- Unit: a starter with no listing at `p_play` 0.90 and an eligible later bench player gets an auto-sub.
- Smoke: the page reads `in_doubt` and has no threshold of its own.

### P3. The manual late-swap plan covers RB/WR/TE only
**Where:** `scripts/model.py` `_swap_plan` (L1886).
- Backups are required to be `b["pos"] in SKILL`.
- `weakest` and `close_call` consider SKILL only.
- The cost is `_skill_total`, which drops QB/K/DEF.
- `_late_swaps`' "held" list is also SKILL only.

**What is skipped.** A QB, K or DEF starter in doubt gets "no later bench cover" or "Start or sit by …" even when a later-kickoff bench QB/K/DEF fits the slot. This applies:
- in leagues without auto-subs;
- to starters beyond the allowance (`_auto_subs` hands those to `_late_swaps`);
- on other teams' boards.

`_auto_subs.fits` uses `LU.can_start` with no position limit, so the two paths disagree.

**Rule.** Rule 5: the manual plan applies to "leagues without auto-subs, and starters beyond the allowance" with no position limit. "The one lineup rule" is `lineup.py`.

**Evidence.**
- L1914: `if … b["pos"] not in SKILL …: continue`.
- L1906: `weakest` over SKILL starters.
- L1912: `close_call = q["pos"] in SKILL and …`.
- No stated reason in code or `reports/rules_detail.md` (L151 states the 15% bench band, not a position limit).

**Severity:** wrong advice (rare: a QB in doubt with a later bench QB, no auto-sub left).

**Fix (general).**
- Backups by `LU.can_start(b["pos"], sl)`.
- Cost from the whole lineup's worth (`lineup_worth` or the sum over all slots), not `_skill_total`.

**Test.** Unit, `max_subs` 0: a Questionable QB starter (Sunday 1pm) and a bench QB (SNF). The entry names the bench QB as backup. The same for K.

### P4. Stakes ignore the median game's slope
**Where:** `scripts/stakes.py` `week_values` (L79).

**What is skipped.**
- A projected point's value is `slope(h2h win_prob) × (playoff|title|last)_if_win − _if_lose`. The swing is conditioned on the head-to-head result only (`league_sim` L307).
- With `league_average_match` on, a point also raises the chance of beating the median, a second win point. That slope is not counted.
- `week_help` (L258, used by `prune_plan`) does add the median term, so the two stakes functions disagree within one module.

**Rule.**
- "Median game: on (`league_average_match`)".
- Rule 8: options are scored on goals, with "points converted week by week through the matchup's win-probability slope and `league_sim` swings".

**Evidence.**
- `week_values` has no `median` reference (grep).
- `week_help` L267–273 does.
- Board: `league_odds.median_game` True, `matchup.beat_median_prob` present.

**Severity:** wrong number (claim / wait / skip utilities). Points are under-valued by roughly the median win's share, so a "wait" can win when "claim now" should.

**Fix (general).**
- `league_sim` swings add median-conditional fields (`playoff_if_median_win/lose`, the same for title and last).
- `week_values` adds `slope(beat_median_prob, sd_my) × gap`.
- Until then, at least scale by `1 + slope_med/slope_h2h` with the h2h gap as a proxy.

**Test.** Unit: the same board with `median_game` True/False. The utility is strictly larger with the median on, and the no-change control stays 0.

### P5. "Key teammate out" misses teammates who were traded or released
**Where:** `scripts/spikes.py` `mates_out` (L209).

**What is skipped.**
- A teammate counts only if Sleeper still lists him on the team and `expected_out`.
- A core receiver or back traded away or released this season is skipped (his `sp.team` is no longer the team), so the `mate_out` trigger and `key_mate_out` never fire for his old teammates.

**Rule.**
- Rule 3: "A teammate traded or released this season is gone for good and counts as out" (`model.out_now_from_statuses`, `gone`).
- Waivers › Players to gamble on: "A key teammate out … always surfaces the up-to-3 free agents".

**Evidence.**
- L220: `if nfl_team(sp.get("team")) != team or not AV.expected_out(...): continue`.
- `out_now_from_statuses` L297–309 builds the `moved` set that spikes doesn't use.

**Severity:** missing on some rows (the biggest opportunity trigger, a WR1 traded, is the one that's silent).

**Fix (general).**
- One helper (`model.gone_players(inp, d)`) returns the moved set.
- `mates_out` includes those players with status "traded/released", with shares from `team_shares` for the team they left.

**Test.** Unit: a synthetic team whose 25%-share WR now has `team=None` or another team. His teammate's candidate gets a `mate_out` trigger and `key_mate_out`.

### P6. The page's injury chip uses its own status table
**Where:** `index.html`:
- `statusChip` (L1053): red only for `/^(Out|IR|Doubtful|PUP|Sus)/`;
- `inDoubt` (L951) and the waiver row's `wkDoubt` (L1589): `/^(Questionable|Doubtful)$/`.

**What is skipped.** NFI, COV, NA, DNR, Inactive and Suspended (the long form) are drawn in the amber "in doubt" colour, though `status.py` rules them out (LONG_TERM / NOT_WITH_TEAM).

**Rule.** CLAUDE.md, one status rule: "ruled out: Out, IR, PUP, NFI, suspended, COV, NA, DNR". The page's JavaScript is listed as a second-wave copy (`reports/lineup_status_inventory.md` §5). It's known, but these chips are wrong today.

**Evidence.**
- Regex at L1061.
- The board's `injury` object has no class field (`status, body_part, practice, source`), so the page can't read the board's rule.

**Severity:** wrong number shown (colour/wording of a ruled-out player).

**Fix (general).** The board writes `injury.class` (`status.classify`: healthy, questionable, doubtful, out_this_week, long_term, not_with_team). The page colours and decides "in doubt" by class (together with P2).

**Test.** Smoke: a fixture player with status "NFI" and one with "NA". Both chips are `bad`, neither gets an asterisk.

### P7. Other teams' boards use the owner's config
**Where:**
- `scripts/model.py` L1676: `board["goals"]` from `config.json` for every board;
- `scripts/trades.py` `trades_block` L1094: `config.json` `trade_targets` for every board.

**What is skipped.** `inp.primary` is not checked. Every league member's waiver stakes are weighted by the owner's goals. If the owner ever names `trade_targets`, his watch list appears on every team's Trades tab, which would show his trade interest to rivals.

**Rule.** CLAUDE.md, multi-user: "no text names the owner's team on another team's page". `goals` and `trade_targets` are the owner's personal settings.

**Evidence.** Today's goals equal `stakes.GOALS` and `trade_targets` is unset, so nothing shows yet.

**Severity:** latent.

**Fix (general).** Read `goals` and `trade_targets` from config only when `inp.primary`; other boards use `stakes.GOALS` and no watch list.

**Test.** Unit: `build_board` with `primary=False` and a config that holds goals and targets. The board has default goals and no `targets` watch list.

### P8. Future lineups and Coming weeks zero every later week for an IR-slot player
**Where:**
- `scripts/future.py` `week_projection` L87–89;
- `scripts/coming.py` `_unavailable` L73–75 and `classify` L106.

**What is skipped.** `slot == "IR"` or `on_ir` returns 0 with "IR" for every later week, whatever his card's priced return curve (`ros.weekly`, `ros.p_back`). Only a long-term status is a certain absence. A league may allow Out (and Doubtful or Sus) in the IR slot (`status.IR_SLOT_SETTING`), and such a player has a return curve.

**Rule.**
- "One absence rule on every card … Future lineups and Coming weeks call a week with a chance of being back under 0.5 'out'" (`coming.week_absence`).
- "Future lineups: … 0 on a bye or a long absence."

**Evidence.**
- The code paths above.
- On the saved board Stribling has status IR (curve 0), so the outcome matches today. A player listed Out in the IR slot would be zeroed against his card.

**Severity:** latent (it becomes a wrong number in later weeks once such a player exists).

**Fix (general).**
- Only `AV.is_long_term(status)` is a certain absence.
- An IR-slot player with a priced curve keeps his weeks, with the reason "activate from IR".

**Test.** Unit: a player in the IR slot with status Out and `p_back` {15: 0.8}. He is in the Week 15 pool, not marked out.

### P9. A K/DEF bye gets no bye suggestion
**Where:**
- `scripts/suggestions.py` `byes_single` L590: `r.get("pos") in ("K", "DEF")` → skip;
- `byes_clashes` includes K/DEF.

**What is skipped.**
- A lone K or DEF starter's bye in the next three weeks never yields "Week N: cover X's bye".
- Two starters sharing a bye, one of them the K, do yield a clash item, so the two rules disagree.

**Rule.** Rule 6: "Coming weeks shows what each position needs by week (byes, IR, Out)" (`coming.BASE` includes K and DEF). No reason is stated for the skip.

**Severity:** missing on some rows.

**Fix (general).** Either a K/DEF bye item that points at the stream ("Week N: stream a K for Bates's bye"; `waivers_kdef` holds the candidates), or state in code why waivers alone covers it.

**Test.** Unit: a board with a K starter on bye in week+1 and no bench K. One bye item.

### P10. QB changes ignore a kicker on the changed team
**Where:** `scripts/qb_changes.py` `MINE = ("QB",) + SKILL` (L44).

**What is skipped.** A K on the team whose starting QB changed doesn't make the row "mine", though his scoring depends on that offence.

**Rule.** Owner, 3 Dec: "QB changes should only show when it actually affects your team, or your defence who plays against them." No reason is given for leaving K out.

**Severity:** missing on some rows (low).

**Fix (general).** `MINE` = every position except DEF (DEF handled by `my_def`), or a comment with the reason.

**Test.** Unit: a roster with only a K on the changed team. The row is kept.

### P11. Wrap player review is empty for K and DEF
**Where:** `scripts/wrap.py` `review` (L136): `if pos not in ("QB","RB","WR","TE") or not box: return []`.

**What is skipped.** K and DEF rows have no review table, not even a Points line. The saved board's Week 12 review shows `[]` for Bates and the Buccaneers.

**Rule.** "Week N player review (`wrap.review`): per player, expected vs actual … and points, with the reason for the miss."

**Severity:** missing on some rows.

**Fix (general).**
- A Points row for every position.
- K: FG tries and makes, and XP.
- DEF: sacks, takeaways and points allowed, from the same sources as `def_card` and `own_model.add_k`.

**Test.** Unit: `review(...)` for a K and a DEF row returns at least the Points row.

### P12. "Must-win" left in two places
**Where:**
- `scripts/suggestions.py` `league_odds` L951–953: the fallback with no `path` says "Week N vs X is a must-win" when the swing ≥ 0.3;
- CLAUDE.md, Future lineups: "and a Must-win label". `future.py` (L19) says "No per-week must-win", and the page shows none.

**Rule.** Owner, 30 Nov: "Path, not must-wins".

**Severity:** doc mismatch (plus a fallback that contradicts the owner's rule).

**Fix.**
- The fallback says "swings your playoff odds" for any size.
- CLAUDE.md drops "Must-win label".

**Test.** Unit: `league_odds` on a board without `path` never contains "must-win".

### P13. Page notes describe an older model
**Where:** `index.html`:
- Lineup note (L1183): "QB, RB, WR and TE are ranked by the decision matrix; K and DEF kept as set in Sleeper unless unavailable";
- Wrap note (L1812): "matrix fitted only on earlier weeks".

**What is wrong.**
- Every position runs on `own_model` (owner, 30 Nov).
- `model._score` starts the higher-projected K/DEF unless they are within `KDEF_KEEP` (0.5).

**Severity:** doc mismatch (on the page).

**Fix.** Rewrite both notes: "ranked by our model; with two K or DEF, the higher projection starts unless within 0.5".

**Test.** Smoke: How this works has no "decision matrix" outside the accuracy benchmark.

### P14. League odds note hard-codes the median game
**Where:** `index.html` `renderLeague` L1967: "Wins = projected final wins, median games included …" whatever `L.median_game` is. The "Your path" text (L1978) and `league_sim.path_text` do read the flag.

**Rule.** "Read live settings from Sleeper; never hard-code them."

**Severity:** latent / doc mismatch.

**Fix.** Make the clause conditional on `L.median_game`.

**Test.** Smoke: a fixture with `median_game` false. No "median" on the League view.

### P15. CLAUDE.md's QB-change rule is out of date
**Where:** CLAUDE.md, rule 1 › League-wide QB-change alert: "every team whose expected starter isn't its last game's starter, with … my affected players and the free agents on that team".

**What the code does.** `qb_changes.rows` keeps only rows that touch the roster (owner, 3 Dec) and lists no free agents; free agents with a new QB surface in spikes.

**Severity:** doc mismatch.

**Fix.** Update CLAUDE.md to the 3 Dec rule. Out of scope here: don't edit it in this round.

### P16. Playoff weeks hard-coded
**Where:**
- `suggestions.byes_playoffs` L632–633 `(15,16,17)` / `w < 15`;
- `future.py` L281 `w >= 15`;
- `coming.PLAYOFF_WEEKS`;
- `model.PLAYOFF_WEEKS` and `_bye_grid` L2782 `>= 15`;
- `trades.PLAYOFF_WEEKS`;
- page text "Weeks 15–17".

**What is skipped.** `league_sim` reads `playoff_week_start` live, but these views don't, so a league with another start (or a future Sleeper setting change) would label and weight the wrong weeks.

**Rule.** "Read live settings from Sleeper; never hard-code them." `league_boards` serves every member's board from the same code.

**Severity:** latent (correct for this league).

**Fix.** One `lineup.playoff_weeks(settings)` (or `league_odds.playoff_week_start`, `playoff_teams` plus the last week), passed through `Ctx` and the board; the page reads `league_odds.playoff_week_start`.

**Test.** Unit: a board with `playoff_week_start` 14. `byes_playoffs`, `future.weeks[].playoff` and coming's playoffs follow it.

### P17. DEF names frozen before `def_name`
**Where:**
- `scripts/wrap.py` L295 and L622: `biggest_misses[].name` comes from ledger rows;
- the cached wrap kept after the week (fast builds reuse it);
- other teams' last-good boards in `.cache/boards`.

**What is skipped.** `def_name` (nickname, 4 Dec) is applied where names are built (`model.player_name`, `keepers`), not at the page choke point. Names written before it keep "Tampa Bay Buccaneers". The saved board has that form in `players`, `waivers.defense.*`, `wrap.*` and `trades.engine.players.*.n`; most of that came before the change, while the ledger-derived and cached parts persist after it. LAR is handled at the choke point (`page_board`).

**Severity:** latent (transitional, display only).

**Fix (general).** Apply `def_name` in `page_board` for DEF ids (map full name → nickname for the 32 teams), so every write path, cached or frozen, shows nicknames.

**Test.** Unit: `page_board` of a dict with "Tampa Bay Buccaneers" in `wrap.biggest_misses[0].name` returns "Buccaneers".

## Justified restrictions (not findings)

| Rule | Restriction | Stated reason |
|---|---|---|
| `spikes.triggers` | RB/WR/TE only | Each trigger's hit rate is measured per position (`spikes.RATE`). No QB/K/DEF rates exist. |
| `suggestions.byes_playoffs` | skips absence-priced cards | CLAUDE.md: "their weeks rise because he is returning, not because of the schedule". |
| `_swap_plan` close-call band | 15% for questionable bench players (vs 10% close calls) | `reports/rules_detail.md` L151. |
| `model._score` K/DEF | Sleeper's K/DEF keeps the slot within 0.5 points | `KDEF_KEEP` comment (noise); adding one is a waiver move (rule 8). Page note mismatch is P13. |
| `model._keep_qbs` | an unvalued QB keeps his slot only as Sleeper's starter | CLAUDE.md, "A QB we can't value never outranks one we can". |
| `coming.py` "thin" state | RB/WR/TE only | One QB, K or DEF is the normal roster; a second K/DEF is a spare (rule 8). |
| `with_without` | teammates with 20%+ targets / 40%+ carries | CLAUDE.md key-teammate thresholds; display only. |
| keepers | K/DEF never keepers | CLAUDE.md League › Keepers. |
| `qb_changes` | no free-agent rows | Owner, 3 Dec ("only show when it actually affects your team"); free agents surface in spikes. Doc gap is P15. |
| trades after deadline | offers and `pick_hunt` closed, "trades reopen after the season" | Sleeper's `trade_deadline` (read live). |
| wrap review | QB fields differ from RB/WR/TE fields | Different box-score stats by design (K/DEF gap is P11). |
| `waivers.py`, `trades.py`, `returns.py`, page JS | own copies of lineup and status tables | CLAUDE.md second wave (`reports/lineup_status_inventory.md` §5). P6 is the one copy that shows wrongly today. |
| `suggestions.week_late_swap` | bench close-call late swaps are not suggestions | The Late swap card shows them; suggestions are for the lineup's starters. |

## Checked and clean

- Theme: every colour comes from tokens. Position colours have light, dark and auto variants; K/DEF use `--muted`.
- Owner hard-coding: `index.html` reads `teams.json` `owner_roster_id`; scripts read `inp.roster_id`. No roster 11 or team name appears in the page or decision code.
- Week keys: no `d.get(str(w))` in scope. The `str(...)` lookups that remain (`trades.py` L1219 rounds, `wrap.py` L687 roster, `suggestions.py` L837/841 trade ids) are not week dicts.
- K/DEF and QB rows have `home`, `opp`, `range`, `p_play` and `experts` (K and QB) on the saved board. Fields missing on them are skill-only inputs.
- The page shows no Sleeper projections outside How this works:
  - `noSleeper` filters flags, QB notes and K/DEF advice;
  - the `sleeper_pts` on waiver targets is never drawn;
  - "Sleeper adds" (trending) and status sources are not projections.
- Suggestions: `top` caps every view at `MAX_ITEMS` = 3, the page re-caps at 3 (`suggCard`), and Future lineups caps at 3.
- After kickoff on This week: rows, close calls, late swaps and auto-subs, QB changes, `week_lineup`, `week_close_calls`, `week_risks`. Waivers are the exception (P1).
- Toilet bowl: in `league_odds.swing` (`last_if_*`), `playoff_swing`, `stakes.week_values` and the swing suggestion's why.
