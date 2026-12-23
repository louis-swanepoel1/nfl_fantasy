# The plays-hurt discount, and the pair with the recalibrated chance (23 Dec 2026)

Owner (23 Dec 2026, option card): "Add plays-hurt discount, then both". Follows `reports/play_chance_calib.md` §4 and §8.
Registered before any score: `reports/registry/plays_hurt.jsonl` (`scripts/dev/playshurt/reg.py`). Scripts:
`scripts/dev/playshurt/` (`frame.py`, `effect.py`, `run.py`, `params.py`). Nothing is switched on.

## 1. Short version

- **The effect is real and small.** A listed RB/WR/TE who plays scores above our number 48.1% of the time; a player
  with no line 51.1%. Starter-level: 46.0% against 51.8%, median 0.8 points under. This is after the listing terms
  the Blend already holds. It grows with the practice line: full practice none, limited about 6%, no practice about 17%.
- **The pair passes the sound path** (recalibrated chance + discount against today): pooled +0.50% (z 2.2), 2026
  z 1.4, listed rows z 0.4, starter-level z 1.5. Five of six seasons gain (2025 z −0.2).
- **Neither half passes alone.** The recalibration alone: listed rows z −1.3. The discount alone, on today's low
  chance: starter-level z −2.4 (today's low chance is already the discount, so it counts twice).
- **Where the discount's gain comes from:** on listed rows that played, its error is level (z −0.4) and the share
  above the number moves 48.1% → 52.2% (starter-level 46.0% → 51.6%, the no-line starters' 51.8%). Its gain in the
  pair (z 2.9 on listed rows over the recalibration alone) is on rows that sat. So it balances the number and is
  not harmful; it is not a points win on its own.
- **Wired off:** `scripts/plays_hurt.py` behind `derived_r6` `PLAYS_HURT`, read only while `PLAY_CALIB` is on.
  The pair is `ON = {"PLAY_CALIB", "PLAY_CALIB_CUTS", "PLAYS_HURT"}`.

## 2. The effect

Rows: the play-chance frame (RB/WR/TE matrix rows 2021-26, 2026 to Week 11, reserve-list rows out) that played.
Number = the Blend's rank-free this-week walk-forward series (WR `E4`, RB `E3`, TE `E6`) + the walk-forward median
shift; no lean, lift or rank member. "Factor" = the multiplier on the number that minimises absolute error, less 1.

| Line | n | Number (median) | Scored above it | Median scored − number | Factor |
|---|---|---|---|---|---|
| No line | 22,383 | 4.3 | 51.1% | +0.05 | +2% |
| Unlisted, a practice line | 3,540 | 7.7 | 49.9% | 0.00 | −1% |
| Questionable, full | 214 | 5.6 | 51.9% | +0.10 | +3% |
| Questionable, limited | 802 | 7.3 | 48.0% | −0.19 | −6% |
| Questionable, DNP | 151 | 6.9 | 41.7% (z −2.0 against 50) | −0.59 | −17% |
| **All listed** | 1,188 | | **48.1%** | −0.14 | −5% |

| Starter-level | n | Scored above | Median | | Number 8+ | n | Scored above | Median |
|---|---|---|---|---|---|---|---|---|
| No line | 4,250 | 51.8% | +0.27 | | | 6,039 | 52.0% | +0.37 |
| Unlisted, a practice line | 1,183 | 50.0% | +0.03 | | | 1,708 | 50.2% | +0.04 |
| Questionable, full | 37 | 54.1% | +0.70 | | | 70 | 57.1% | +1.47 |
| Questionable, limited | 275 | 45.1% (z −1.7) | −0.87 | | | 357 | 46.8% | −0.62 |
| Questionable, DNP | 54 | 46.3% | −0.43 | | | 67 | 37.3% (z −2.1) | −1.65 |
| All listed | 372 | 46.0% | −0.82 | | | | | |

| Position | Listed: n, above, factor | Listed starter-level | Unlisted line | No line |
|---|---|---|---|---|
| RB | 328, 47.6%, −4% | 116, 48.3%, −7% | 51.4% | 50.5% |
| WR | 629, 49.3%, −4% | 210, 47.1%, −6% | 48.7% | 51.8% |
| TE | 231, 45.9%, −15% | 46, 34.8% (z −2.1) | 50.7% | 50.7% |

- **Body part** (listed rows; no cell reaches 300, so the registered table is pooled over body parts): ankle 42.5%
  above, factor −18% (n 181, z −2.0); upper body 44.9% (127); hamstring 47.8% (115); trunk 47.3% (129); foot 48.5%
  (97); soft tissue 49.6% (238); knee 50.9% (167; starter-level 34.9% on 43 rows); illness 57.9% (76); concussion
  55.3% (38). The body-part diagnostic (§4) scores no better than the practice-line cells.
- **By level of the number** (listed): 0-4 48.2%, 4-7 44.4%, 7-10 53.1%, 10-13 46.7%, 13+ 41.0% (n 139, z −2.1).
- **By season** (listed): 46.7%, 43.0%, 50.0%, 50.0%, 53.0%, 49.5% (2021 → 2026, 95 rows in 2026). The effect is
  mostly 2021-22; the walk-forward d falls with it (pooled 0.16 late 2021 → 0.09 in 2024 → 0.06 now).
- **The hurt family** (left-over Out, no ruling) is live-only: the packed history has none, so it is not measured
  and gets no discount.

**Already priced?** Share scoring above each number, listed rows that played (no median shift):

| Rows | Base model | Median-regression member (`L2`, holds the listing × level terms) | The served series | + shift |
|---|---|---|---|---|
| Listed | 42.3% (median −0.60) | 48.4% (0.00) | 45.8% (−0.30) | 48.1% (−0.14) |
| Listed, starter-level | 41.4% (−1.17) | 48.1% (−0.34) | 45.2% (−0.98) | 46.0% (−0.82) |
| No line | 46.8% | 46.8% | 46.7% | 51.1% |
| No line, starter-level | 52.1% | 50.2% | 50.6% | 51.8% |

The Blend's listing terms (`qd_x` at WR/TE, `rqdc_x`/`rqdt_x` at RB) close about half of the Base model's gap
(42.3% → 48.4% in their own member); the tree member and RB's stack give most of it back for starters. What is
left is the 3 points of rate (6 at starter level) against no-line players. The discount is fitted on that remainder.

## 3. Registration

Primary `line_cells`: a listed row's number if he plays × (1 − d[cell]), this week only; cells FULL, LIMITED, DNP by
the final practice line (no line: LIMITED). Walk-forward on earlier (season, week)s, rows that played with a number
of 1+, positions pooled: c[X] = the number-weighted median of scored / number; raw[cell] = c[rows with no game
status] − c[cell]; d = (n × raw + 300 × pooled) / (n + 300), clipped to 0-0.30; 0 until 100 listed rows. Seen
before registering: §2's in-sample table (stated in the registry). Diagnostics: `pooled`, `line_level`, `by_pos`,
`body`, `dnp_only`. Adoption: the pair on the sound path (pooled, 2026, listed, starter-level z ≥ −1).

Latest table (`data/plays_hurt.json`, through 2026 Week 11): **FULL 3.2%, LIMITED 6.1%, DNP 10.2%** (pooled 6.1%;
193 / 764 / 138 rows).

## 4. Scores

Absolute error of chance × number against points scored (0 if he sat), 5,435 in-scope rows, a row that sat priced
at the Blend's match from his points a game. Gain = today's error − the arm's; z paired, clustered by team-game.
Today 4.690.

| Arm | MAE | Pooled | 2026 | Listed (1,827) | Starter-level | Listed starters | Unlisted | RB / WR / TE | Seasons 2021-26 (z) |
|---|---|---|---|---|---|---|---|---|---|
| Recalibration alone | 4.679 | +0.23% (z 0.9) | z 1.1 | **z −1.3** | z 0.8 | z −0.4 | z 2.5 | −0.4 / 1.4 / −0.2 | −0.3, 0.6, 0.1, 1.3, −0.3, 1.1 |
| Discount alone (today's chance) | 4.692 | −0.03% (z −0.4) | z 0.3 | z −0.4 | **z −2.4** | z −2.3 | 0 | −0.2 / −1.3 / 1.9 | −0.5, 0.7, −0.3, −0.3, −1.1, 0.3 |
| **The pair** | 4.667 | **+0.50% (z 2.2)** | **z 1.4** | **z 0.4** | **z 1.5** | z 0.2 | z 2.3 | 0.5 / 2.0 / 1.1 | 0.2, 1.7, 0.9, 1.8, −0.2, 1.4 |
| The pair over the recalibration alone | | z 3.0 | z 0.3 | z 2.9 | z 1.3 | z 1.3 | 0 | 2.0 / 0.9 / 3.0 | 1.2, 2.3, 1.8, 0.7, 0.4, 0.3 |

The discount's own leg (listed rows that played, |number − scored| before − after): pooled z −0.4, 2026 z 0.0,
starter-level z 0.0; scored above the number 48.1% → 52.2%, starter-level 46.0% → 51.6%.

Diagnostics (the pair against today, pooled / listed / starter-level z): `pooled` 2.0 / 0.1 / 1.4; `line_level`
2.2 / 0.2 / 1.5; `by_pos` 2.1 / 0.2 / 1.5; `body` 2.1 / 0.1 / 1.5; `dnp_only` 1.5 / −0.6 / 1.1. `dnp_only` is the
one form that is not harmful alone (z 2.3 pooled, starter-level z −0.1) but leaves the pair's listed rows at −0.6.
The primary stays.

**Brier** is the recalibration's (pooled z 8.5, 2026 z 2.8, starter-level z 7.2): a value term does not touch the chance.

## 5. Verdict

- **The pair passes the sound-and-not-harmful path as registered** (pooled z 2.2, 2026 z 1.4, listed z 0.4,
  starter-level z 1.5; nothing under −1; 2025 the one losing season, z −0.2). Expected: about +0.5% on rows with a
  report line, which are a sixth of all rows.
- **Read it for what it is.** The points gain is the recalibration's on unlisted rows (z 2.3) plus the discount
  undoing its loss on listed rows. On rows that played the discount is level on error; it moves the coin rate to
  where unlisted players sit. Listed-row gains over the recalibration alone come from players who sat, where a
  lower number is always nearer 0; that is part of the graded quantity, but it is not evidence about value if he plays.
- **Do not switch on either half alone.**

## 6. Wiring (off)

- `scripts/plays_hurt.py` (standard library): `is_on` (PLAYS_HURT named **and** PLAY_CALIB on), `load`, `cell`,
  `in_scope`, `discount`, `apply`; reads `data/plays_hurt.json`. A missing table, or one fitted on this week or
  later, changes nothing.
- `scripts/model.py`: `plays_hurt_values`, called once a build inside `blend_values` on the shared Ctx after the
  Blend (and after its fallback): live builds only, this week's and the pre-kickoff values; never next week's.
- `scripts/derived_r6.py`: `PLAYS_HURT` in `VALUES` (named, like the play-chance switches; `ON = True` does not
  reach it). `PLAY_CALIB` and `PLAY_CALIB_CUTS` unchanged.
- `tests/test_plays_hurt.py` in `OFFLINE_TESTS` (numpy hidden: passes); `tests/test_derived_r6.py`'s value list.

**What would change with the pair on, beyond the recalibration's list** (a listed RB/WR/TE this week; `healthy`
and `value` of his values entry):
- his healthy number with the asterisk and his if-plays range's middle, his expected number, Start/Sit's number;
- slot worth, lineup choice, close calls, the Starters total, auto-sub and late-swap order;
- waivers this-week gains and drops, bids' this-week part, block rows, stakes, trades' this-week term;
- `with_without`'s numbers through `blend_live.shift` (healthy − Base);
- the values entry gains `plays_hurt` (d), not yet in the ledger's keys.
- **Unchanged:** the mean (`mean_pts`: team totals, win %, league odds, ranges' spread), next week, later weeks,
  rest of season, the Blend's own output and guards, unlisted and no-line players, the hurt family, the return
  curve's rows, QB, K, DEF, history rows and replays.

## 7. Not done, and open

- No live build or board comparison with the switches on.
- The number is a stand-in (no line lean, high-line lift, triggered recency or rank member), 2026 to Week 11.
- The mean is not discounted (tested on the median only); odds for a listed starter keep today's mean × the new chance.
- With a position fallen back to the Base model the same d is served; the Base model's gap on listed rows is wider (42.3%).
- Body parts: ankle (−18%, n 181) and the 13+ band (41.0%, n 139) are the cells to re-read when they reach 300 rows.
- The 4-week check: the share of listed starters above the served number, and d's drift (it has fallen every season).
- The ledger does not keep `plays_hurt` or `p_play_report` yet.

## 8. Tests run
- The 138 suites of `OFFLINE_TESTS` with numpy hidden: 3,542 tests, all pass (`tests.test_plays_hurt` among them).
- Five deliberate breaks of `plays_hurt.py` (no pair requirement, the hurt family served, no point-in-time refusal,
  the discount applied twice, no clip) each fail `tests/test_plays_hurt.py`.
- The browser job (`tests.test_page`) was not run to the end here (it timed out); two of its waiver-row tests failed
  in this worktree before it did. No page file or fixture is in this change; not checked against the parent commit.
