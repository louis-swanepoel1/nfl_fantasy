# Traded and released defenders: gone, not "out"

**Question (owner, 5 Dec 2026).** "Jeffrey simmons is listed as out for tennesee on daniels' card, but he got traded away so that is wrong". Should a defender who has left his team count as gone, both on the cards and in the DEF model's inputs?

**Answer.**
- **Display: fixed.** A defender (or an opposing offensive lineman on the DEF card) who has left is now named as gone, for example "now with CHI" or "released", and not as out. The QB card words him separately: "Simmons (now with CHI) is no longer on TEN". He is no longer shown as "missed the last game while off the report (90% of such players miss the next)".
- **Model inputs: gone too, adopted on the owner's rule (5 Dec 2026).** A gone player counts as certainly absent in `d_rush`, `d_cov` and `ol_out`, so his measured share (pressures, sacks, coverage snaps; a lineman's starts) leaves the defense or line. He is also left out of the off-report chance's learning (`def_absences.GONE_IN_MODEL = True`).
  - **Adopted on the owner's rule: facts are modelled even when the score is level or worse.** Owner: "It doesn't matter if it scored worse. It's a fact/truth. Simmons is great! Him missing should worsen the defense. Trading away bad players could make a team better though."
  - On the test below it failed the sound path (pooled z −1.8), at 0.02% of the error.
  - A good player's departure weakens the defense through the shares the model already uses. A weak player's departure barely moves it.

## The rule (`scripts/def_absences.py`, `scripts/def_components.py`)
- **Gone, from snap counts (point-in-time).** A player is gone for team A at (season, week) when he has played for another team after his last game for A and before that week (`Absences.moved_to`; for linemen, `History.ol_moved_to`). He shows as "now with B". Snap counts can't tell a trade from a release followed by a new signing, so the label doesn't say "traded".
- **Gone, from Sleeper (live week only).** In the live week (`_live_roster`: the current season's next unplayed week, whether or not the report is out), Sleeper's player file decides for any name it knows:
  - on another team: "now with B";
  - a free agent (no team, still active): "released".
  - An inactive entry with no team (for example, a retired namesake) is ignored. A replay of an earlier week never reads today's rosters.
- **What a gone player gets.**
  - `p_out` is 1.0, with `source` "roster" and `gone: True` in the out list.
  - On the QB card his note reads "no longer on TEN (now with CHI)", and the summary keeps injured players ("TEN without …") apart from gone ones.
  - The DEF card's `key_out` and `opp_line.out` show the same status.

## Data fields (after review, 5 Dec 2026)
- **Gone players have their own lists.** The page's out lists read only injured or absent players:
  - QB card: `def_out` holds injured players and `def_gone` holds gone ones, at most 2 (`MAX_GONE_SHOWN`).
  - DEF card: `defense.key_out` against `defense.def_gone`, and `opp_line.out` against `opp_line.ol_gone`.
  - The DEF card notes are split into "BBB line starters out: …" and "No longer on BBB's line: X (now with Y)".
  - The QB note lists injured players first, then gone ones: "TEN without A; Jeffery Simmons is no longer on TEN (now with CHI)". The per-player note no longer repeats the status in brackets.
- **The "missing" share counts gone players.** With the switch on, the card's share and multipliers count gone players at 1.0.
  - Training rows find gone players from snap counts only.
  - In the live week, a player Sleeper has moved after he played the team's last game counts too. Opposing linemen get the same live check, from `def_components.LiveOL.roster`, built from the player file that `live_ol_status` already reads.
- **Same-name guard** (`def_absences.moved_since`, shared with linemen): a week in which one id or name played for both teams is treated as two namesakes, not a move.

## Model check (rolling origin 2021–26, `scripts/def_components_eval.py`)
Both versions were rebuilt from raw data with the eval's own `load(rebuild=True)`, walk-forward and `evaluate`. The comparison is paired on identical rows, with SEs clustered by game. Targeted rows are those whose `d_rush` moved by 0.01 or more, or whose `ol_out` moved by 0.1 or more. The no-change control (HEAD with `GONE_IN_MODEL` off against the code before the change) scores exactly 0 on every variant.

| variant (change: gone in the inputs) | pooled | z | 2026 | z | targeted rows | z | win/tie |
|---|---|---|---|---|---|---|---|
| **Component model (`comp`, b7 = `d_rush`, b6 = `ol_out`)** | −0.019% | **−1.80** | +0.002% | +0.25 | −0.118% (n 429) | −1.63 | 2/6 |
| Defenders only | −0.018% | −1.72 | +0.006% | +0.69 | −0.115% (n 423) | −1.58 | 2/6 |
| Linemen only | −0.001% | −0.77 | −0.003% | −1.54 | −0.37% (n 6) | −0.94 | 2/6 |
| Board with the component model | −0.009% | −0.32 | −0.034% | −0.35 | +0.056% | +0.58 | 2/6 |
| Current model + `d_rush` term | +0.003% | +0.16 | −0.007% | −0.28 | +0.087% | +1.25 | 3/6 |
| Current model + `ol_out` term | +0.002% | +0.69 | +0.013% | +1.36 | +0.011% | +0.77 | 4/6 |

- **Sound path** (pooled, 2026 and targeted z all ≥ −1): **fails**. On the component model the pooled z is −1.80 and the targeted z is −1.63, for an effect of 0.02% of the error. The linemen part fails on 2026 alone (z −1.54).
- **First verdict: not adopted** (display only, switch off). **Then adopted on the owner's rule** (switch on): facts are modelled even when the score is level or worse.
- None of these inputs reach a published projection either way:
  - the component model is display only (`reports/def_components.md`);
  - `qb_proj.ABS_EXP` is 0;
  - the `d_rush` and `ol_out` terms were never adopted.

## What the data shows
- **2021–26:** 1,898 of 3,078 defense-weeks have a gone player in their 8-game window, which makes 6,516 gone defender-weeks. 455 of them were key players (a 10%+ pressure share or a 15%+ coverage share) who were listed as "out" on the card.
- **They are 31% of the off-report population.** Gone players make up 4,244 of the 13,790 "missed last game, unlisted" cases. Removing them lowers the learned chance he misses the next game from 90.3% to 86.0% (2026 table).
  - That chance was mostly right for a gone player (he never comes back), which is why the input barely moves.
  - It was too high for everyone else, but correcting it costs a little error, not gains it.

## Tests
- `tests/test_def_absences.py` (`Gone`):
  - a player who moved teams is gone (1.0, "now with BBB"), point-in-time;
  - he isn't in the off-report counts (model variant on);
  - a plain missed game keeps the learned chance;
  - Sleeper's team change or free agency counts only in the live week, and an inactive namesake is ignored;
  - the model inputs are unchanged while the switch is off;
  - the QB card words him as gone.
- `tests/test_def_components.py`: a lineman now with another team is gone (display); the input is unchanged while the switch is off.
- Breaking each rule fails a test.
