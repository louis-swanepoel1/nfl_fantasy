# A QB's own in-doubt cut (24 Dec 2026)

Follow-up to `reports/play_calib_qb_k.md` §6, "the QB hair-trigger". A flag cut only: no chance of playing and no
projection changes. Registered before any score (24 Dec 10:40 SAST): `reports/registry/qb_in_doubt_cut.jsonl`
(`scripts/dev/qbdoubt/reg.py`); scored 10:48 SAST into `reports/registry/qb_in_doubt_cut.json`
(`scripts/dev/qbdoubt/run.py`). Board counts: `scripts/dev/qbdoubt/board.py`. Every number here is in
`reports/qb_in_doubt_cut.json`. Nothing is switched on. Round 2 (registered 24 Dec 11:20 SAST, `r2_repro`): the
re-run from durable inputs reproduced every number, and the page's fallback now follows the switch (§11).

## 1. Short version

- **Miss size and pick-right do not move, by construction.** The chance and expected points are identical on all
  5,255 QB rows under every variant (asserted in the run): MAE 6.8178 → 6.8178 (change 0); close-pair pick-right
  52.34% → 52.34% on 27,424 pairs (change 0). Only the "in doubt" flag of an unlisted QB can change.
- **Derived cut: 0.83** (today 0.95). An unlisted QB is in doubt under 83% to play, on his chance as served.
- **How often a flagged QB sat** (unlisted, active QBs, 2022-26, 2,529 rows):

  | Option | Flags | Flagged sat | Unflagged sat | Flags per sit caught | Starter-level flags (they sat) |
  |---|---|---|---|---|---|
  | Keep 0.95 | 1,861 | 18.1% | 1.6% | 5.5 | 568 (3.9%) |
  | **Derived 0.83 (nested)** | 447 | 64.2% | 2.9% | 1.6 | 36 (50%) |
  | Mapped calibration (q < 0.95) | 1,426 | 23.6% | 1.0% | 4.2 | 36 (50%) |
  | Served 0.45 | 429 | 66.0% | 3.0% | 1.5 | 34 (52.9%) |

  At 0.95 a starred starter-level QB sat 3.9% of the time and two in three were starred: the star said little. At 0.83 a starred one sat half the time.
- **Cost:** of the 24 times a starter-level QB sat in 2022-26, 4 would have had no star (18 starred against 22
  today), all in 2022-24; 2026's 3 sits are starred either way. In return, 532 fewer stars, and 528 of those QBs played.
- All sits, every QB: the derived cut catches 82.7% against 96.8%.
- **Auto-sub value: thin, level.** In 588 league team-weeks (48 team-seasons, 2023-26) only 2 starting QBs sat and
  neither had a sound bench QB; gain 0.0 points per team-season for every variant (z 0.0). Registered
  counterfactual (chance he sat × the 13th QB's points, starter-level, 2022-26): 349.2 points from 36 flags against
  428.6 from 568, so 79.4 points and 4 sits given up for 532 fewer flags.
- **Flag stability: better.** A starter-level QB's flag differed from his previous week's on 6.18% of rows against
  15.29% (2022-26: 1.97% against 13.01%). Share flagged by season, 2022-26: within 6.7 points against 81.8.
- **Verdict: the primary adopts.** `protocol.verdict` returns adopt on the small-win path, 5 of 5 seasons won or
  tied; the sound path's legs also pass: pooled z +3.15, 2026 z 0.0, starter-level z +11.06; both decision legs not
  worse.
- **2026 passes trivially: no 2026 flag changes**, and none changes on today's 12 boards either (§6). What the cut
  buys is margin: a settled QB reads 95.5%, 0.5 points above today's cut and 12.5 above the derived one. In
  2022-25, when the learned rate read 94%, 72-85% of healthy starter-level QBs were starred.
- **Wired, off:** `derived_r6` `QB_IN_DOUBT_P` = 0.83, named only (not in `ON`; `ON = True` does not reach it);
  `status.in_doubt_p(pos)`; `tests/test_qb_in_doubt.py` in the deploy gate. It changes on the owner's word only.
- **Recommendation: one pooled QB cut, 0.83,** the middle of a flat stretch (0.74-0.91). The cells diagnostic's
  starter-level and full-practice optima (0.50, 0.43; over 2 SE by the registered rule, for 0.30 and 0.15 of J) are
  not a second value without their own registration (§3).

## 2. The derived value

Objective: J(c) = sum over rows flagged at c of (sat − 0.05); highest when the flagged rows are those truly over 5%
to sit. Scored rows: 3,073 unlisted active QB rows in 2,605 team-games (1,018 starter-level), 2021-26, 2026 Weeks 2-15.

| Season flagged | Fitted on | Pick | Run of equal J |
|---|---|---|---|
| 2021 | nothing earlier | 0.95 (control kept) | – |
| 2022 | 2021 | 0.55 | 0.37-0.74 (grid extended to 0.35) |
| 2023 | 2021-22 | 0.83 | 0.81-0.86 |
| 2024 | 2021-23 | 0.83 | 0.81-0.86 |
| 2025 | 2021-24 | 0.83 | 0.81-0.86 |
| 2026 | 2021-25 | **0.83** (proposed) | 0.81-0.86 |

| Reading | Value |
|---|---|
| Nested walk-forward (2021-25 pick) | 0.83 |
| Pooled optimum 2021-26 | 0.83; bootstrap 95% 0.49-0.87, 68% 0.74-0.86 |
| Plateau centre | 0.83 (plateau 0.74-0.91) |

The three agree. J is flat at 326-329 from 0.50 to 0.93 (554 to 571 rows flagged), then falls: 316.0 at 0.94 (1,500
flagged), 300.25 at 0.95 (2,295), 276.4 at 0.99. The served chance has a gap: 25% of rows sit at or under 0.938 and
the median is 0.94, so any cut from 0.74 to 0.91 flags nearly the same rows.

**0.95 is the control only.** It is outside the plateau, no bootstrap draw picked 0.95 or higher, and the optimum
beats it by z 3.82. It is not "derived because inside the noise".

## 3. Every variant

2022-26, all scored rows. dJ = J over the control. z = pooled / 2026 / starter-level. Flip = week-to-week, all seasons.

| Variant | Cut | Flags | Flagged sat | Unflagged sat | Starter flags | dJ | z | Flip | Sound path |
|---|---|---|---|---|---|---|---|---|---|
| **qb_nested** (primary) | 0.55 in 2022, then 0.83 | 447 | 64.2% | 2.9% | 36 | +21.70 | 3.15 / 0.0 / 11.06 | 6.18% | pass |
| keep_095 (control) | 0.95 | 1,861 | 18.1% | 1.6% | 568 | 0 | 0 / 0 / 0 | 15.29% | – |
| mapped_calib | q < 0.95, walk-forward | 1,426 | 23.6% | 1.0% | 36 | +21.75 | 7.42 / 0.0 / 10.82 | 19.09% | pass, flips more than control |
| mapped_calib, implied cuts | 0.829 starter, 0.942 other | 1,143 | 29.0% | 1.2% | 36 | +30.90 | 12.98 / 0.0 / 11.24 | 13.34% | pass |
| served_045 | 0.45 | 429 | 66.0% | 3.0% | 34 | +18.60 | 2.52 / −1.3 / 10.99 | 2.28% | fail (2026) |
| healthy_base | 0.99 from 2023 | 2,101 | 15.4% | 5.6% | 670 | −25.00 | −5.7 / −100 / −2.14 | 4.56% | fail |
| bar_sensitivity 0.03 | 0.97, then 0.99 | 2,514 | 13.7% | 13.3% | 833 | −23.65 | −9.86 / −103 / −7.28 | 5.42% | fail |
| bar_sensitivity 0.10 | as the primary | 447 | 64.2% | 2.9% | 36 | +21.70 | 3.0 / 0.0 / 11.04 | 6.18% | pass |
| 0.83 on every season (extra row) | 0.83 | 448 | 64.3% | 2.8% | 36 | +22.65 | 3.31 / 0.0 / 10.71 | 3.47% | pass |

Per-season J gain of the primary: 2022 −3.15 (z −0.72, at the 0.55 picked from 2021 alone), 2023 +5.35 (+1.63),
2024 +3.75 (+1.0), 2025 +15.75 (+14.0), 2026 0.00 (no row changed).

- **mapped_calib** scores a little higher on J because it keeps 0.94 for backups (active, not top 12), who sit
  19.2%. It needs the QB recalibration that failed on points, and its flags flip more than today's. Its implied
  starter-level cut, 0.829, is the primary's 0.83 by another route.
- **served_045** flags 18 fewer rows than the primary and loses 2026 (z −1.3).
- **healthy_base** (bar = healthy incumbents' sit rate, 2.1-3.8%) picks 0.99: it stars every unlisted QB. This is
  why the fixed 5% bar was registered instead.
- **bar_sensitivity:** bar 0.10 gives the primary's cuts; bar 0.03 gives 0.97-0.99. The cut is stable for any bar
  from 5% up and flips to "star everyone" at 3%, because a settled QB's true sit rate is about 3%.
- **slight_read:** §5.
- **cells** (pooled optimum of J inside each cell, 2021-26; none is thin, all have 300+ rows):

  | Cell | n | Sat | Optimum | J there | J at 0.83 | z vs pooled |
  |---|---|---|---|---|---|---|
  | Starter-level | 1,018 | 3.4% | 0.50 (run 0.30-0.71) | 22.35 | 22.05 | **−2.24** |
  | Active, not top 12 | 2,055 | 19.2% | 0.83 | 306.55 | 306.55 | 0.0 |
  | Weeks 1-6 | 727 | 6.5% | 0.71 | 37.8 | 37.8 | −0.64 |
  | Weeks 7-12 | 1,145 | 14.8% | 0.44 | 126.65 | 126.1 | −1.51 |
  | Weeks 13-17 | 1,201 | 17.8% | 0.83 | 164.7 | 164.7 | 0.0 |
  | No practice line | 2,547 | 15.7% | 0.78 | 308.7 | 308.7 | −0.32 |
  | Full practice | 481 | 5.6% | 0.43 | 16.65 | 16.5 | **−2.97** |

  **Interaction test:** starter-level and full practice differ from the pooled 0.83 by more than 2 SE. By the
  registered rule that asks for a separate value in those cells. The J at stake is 0.30 and 0.15 (a handful of rows
  between 0.50 and 0.83), and both cells score far above 0.95 at either value (starter-level J at 0.95: −2.4). One
  pooled cut is wired; a second value would be its own registered test. Not decided here.

## 4. Decision legs

**Auto-sub value (leg 1): thin, passes at z 0.0.** Replay of `availcuts` `frame_b`/`subs_plan` with a QB bar: 588
team-weeks, 48 team-seasons (2023-26), equal to the availcuts replay at the control (asserted). 576 starting QBs, 2
sat, 0 with a sound bench QB who fits: 0 of 48 team-seasons hold the paying event (bar 30), so every variant wins
back the same 3.125 points per team-season, none through a QB sub. Counterfactual (starter-level, 2022-26):

| | Flags | Sits caught | Flags per sit | Sat × 13th-QB points |
|---|---|---|---|---|
| Keep 0.95 | 568 | 22 of 24 | 25.8 | 428.6 |
| Derived | 36 | 18 of 24 | 2.0 | 349.2 |

**Stability (leg 2): passes.** Starter-level rows, flag against the same QB's previous scored week (922 pairs):

| | Flips | 2022-26 only | Share flagged by season 2021 → 2026 |
|---|---|---|---|
| Keep 0.95 | 15.29% | 13.01% | 78.7, 82.1, 83.1, 72.6, 85.3, 3.5% |
| Derived | 6.18% | 1.97% | 78.7, 1.7, 1.2, 6.9, 7.9, 3.5% |

Season-to-season range of the share flagged: 81.8 → 6.7 points on 2022-26. The registered all-season range is
81.8 → 77.5, because 2021 has no earlier season and keeps 0.95.

## 5. Slight doubt for QBs

At 0.83, 568 unlisted rows are flagged (2021-26) and none has a miss chance under 10%: **no unlisted QB is left in
slight doubt**. The flagged ones by served miss chance: 10-30% n 9, sat 22.2%; 30%+ n 559, sat 63.5%. Questionable
QBs sat 51.2% (n 121; starter-level 39.5%, n 38). So an unlisted QB under the cut sits about as often as a
Questionable one and should get the full treatment (card, "check news"). The availcuts rule would pick 0.30, but no
row lies between 0.10 and 0.15 and only 9 under 0.30, so it does not disagree with 0.10. **`SLIGHT_MISS` stays 0.10
for QBs; no second constant.** Follow-up only if the 10-30% band fills (9 rows now).

## 6. Today's 12 boards

Latest saved full board: the ledger's Week 16 file, built 24 Dec 09:24 SAST. 21 QBs carry a chance (19 on rosters,
2 free agents), none kicked off; 20 are unlisted with a chance above 0 (the only ones a cut can move);
L. Jackson is ruled out (chance 0).

| Board (roster) | QBs | Keep 0.95 | Derived 0.83 | Mapped calib | Served 0.45 |
|---|---|---|---|---|---|
| 1 | 1 | 0 | 0 | 0 | 0 |
| 2 | 2 | 0 | 0 | 0 | 0 |
| 3 | 2 | 0 | 0 | 0 | 0 |
| 4 | 1 | 0 | 0 | 0 | 0 |
| 5 | 2 | 0 | 0 | 0 | 0 |
| 6 | 2 | 0 | 0 | 0 | 0 |
| 7 | 1 | 0 | 0 | 0 | 0 |
| 8 | 1 | 1 | 1 | 1 | 0 |
| 9 | 2 | 0 | 0 | 0 | 0 |
| 10 | 2 | 1 | 1 | 1 | 0 |
| 11 (owner) | 1 | 0 | 0 | 0 | 0 |
| 12 | 2 | 0 | 0 | 0 | 0 |
| Free agents | 2 | 0 | 0 | 0 | 0 |
| **Total** | **21** | **2** | **2** | **2** | **0** |

- Starred today: Burrow (CIN, no listing, 62%) on board 8 and Lawrence (JAX, no listing, 66%) on board 10. Both
  stay starred at 0.83 and under mapped calibration (their recalibrated chances are 72% and 75%). Neither is in
  slight doubt under any option.
- **Names that change: none at 0.83.** Only served 0.45 changes anything: it would drop both stars.
- **Hair-trigger margin.** All 18 settled unlisted QBs read 95.5%. Gap to the cut: 0.5 points at 0.95, 12.5 at
  0.83, 12.6 to mapped calibration's implied starter cut (0.829), 50.5 at 0.45. A dip of the learned rate back to
  2022-25's 94% would star all 18 today and none at 0.83.
- Cross-check: with `derived_r6.ON` patched in-process to include `QB_IN_DOUBT_P` (file untouched),
  `status.in_doubt(..., pos='QB')` and `status.slight_doubt(..., pos='QB')` match the derived column on all 21.

## 7. What turning the switch on would change

- **Changes:** only the in-doubt flag of an unlisted QB served 83% to under 95%. Through that flag: his asterisk and
  healthy number, an auto-sub suggestion for him, a late swap, and the "check news" line. Today that is nobody.
- **Never changes:** his chance of playing, any projection, expected points, ranges, lineup totals from points,
  odds, bids, trades; any listed, hurt-pending or ruled-out QB (in doubt or out at any cut); any other position.
  `SLIGHT_MISS` and every other cut.
- **Page:** the page reads `players[].in_doubt`, which every build stamps. A row without it falls back to the
  board's cut for his position (`board.in_doubt_p`, round 2), and only a board without that key to 0.95. So the page
  never re-decides: switch off, 0.95 everywhere, exactly as before; switch on, QB 0.83.
- **Full check owed after 4 graded weeks on:** from the ledger, unlisted QBs' flags under both cuts against who
  sat (flagged and unflagged sit rates, flags per sit caught); week-to-week flips; that MAE and pick-right are
  unchanged; and the cells question (starter-level, full practice) re-read on the added rows. With no 2026 row
  between 0.83 and 0.95, the check can only bite once the served rate moves; say so if it has not.

## 8. Registry and deviations

| Variant | Role | Registered (SAST) | Result |
|---|---|---|---|
| qb_nested | **primary** | 24 Dec 10:40 | adopts: proposed 0.83; z 3.15 / 0.0 / 11.06; both legs pass |
| keep_095 | control | 24 Dec 10:40 | scores exactly 0 |
| mapped_calib | diagnostic | 24 Dec 10:40 | dJ +21.75; implied cuts 0.829 / 0.942; flips 19.09% |
| served_045 | diagnostic | 24 Dec 10:40 | dJ +18.60; 2026 z −1.3 |
| healthy_base | diagnostic | 24 Dec 10:40 | picks 0.99; dJ −25.00 |
| bar_sensitivity | diagnostic | 24 Dec 10:40 | 0.03 → 0.99; 0.10 → 0.83 |
| slight_read | diagnostic | 24 Dec 10:40 | 0 rows in slight doubt at 0.83; agrees with 0.10 |
| cells | diagnostic | 24 Dec 10:40 | starter-level and full practice differ over 2 SE |
| r2_repro | diagnostic, never adoptable | 24 Dec 11:20 (commit 7e9fcc8d) | reproduced: 0 differences in 3,117 numeric leaves (3,379 leaves); nothing re-tuned |

Registration commit 089e37b7; scores 39e288d1; wiring 8347c286 and abc03d4e. Results recorded 24 Dec 10:48 SAST.
Round 2: registration 7e9fcc8d; durable inputs 28096c50, d4da8da7; page d4298d4a, 15de06bb; this report on top.

Deviations:
1. **Inputs are now durable.** Round 1 read the frame and league files from a session scratch folder and another
   worktree's cache. Now `reports/qb_in_doubt_cut/` holds the round-1 frame (`frame.json.gz`), the packed league
   inputs (`league_inputs.json.gz`), `board_flags.json` and `inputs.json` (every sha256); the private ledger week and
   the unpacked frame are rebuilt in `.cache/research/qbdoubt/` by `scripts/dev/qbdoubt/inputs.py`, which checks
   every sha256 (README there). `run.py`, `board.py` and `mkjson.py` read only these.
2. **The re-run reproduced.** `run.py` from the durable inputs, then `compare.py`: 3,379 leaves (3,117 numeric), 0
   differences; 25 new leaves under `inputs` record the sha256s read. Five path strings in the registry json were
   made repo-relative. The frame rebuilt from today's cache and the league pack from Sleeper's API are byte-identical
   to round 1's. Replay weeks as before: 3-14, and 3-15 in 2026.
3. `sim_proj.json` is gone, so availcuts `frame_a` could not run; RB/WR/TE/K rows were rebuilt without that row
   filter and QB rows taken from the qbkcalib frame.
4. "Thin" was not defined tightly in the registration. It was judged on team-seasons where a starting QB sat with
   a sound bench QB (0 of 48). Team-seasons with any fitting bench QB number 34; the leg's value is 0 either way.
5. `protocol.verdict` needs an error, so −J per team-game was passed. Its size share (−8.49%) means nothing for J,
   which is why its path reads "small win", not "2-SE". The sound path's legs also pass (z 3.15 / 0.0 / 11.06).
6. One dry run without recording preceded the recorded run, with identical output; only two reporting fields were
   added between them.
7. Two extra rows sit under their parents' entries: 0.83 on every season, and mapped_calib's implied cuts.
8. This report's board step reads the owner's roster from the ledger file's `players` (the `league` map leaves
   roster 11 out).

## 9. For the chief of staff (not edited here)

**CLAUDE.md, rule 5, after "One "in doubt" rule" (only if the owner switches it on):**
"An unlisted QB is in doubt under 83%, not 95% (`derived_r6` `QB_IN_DOUBT_P`, `status.in_doubt_p(pos)`;
`reports/qb_in_doubt_cut.md`): his learned chance sits on 95%, so that cut starred every healthy starter. Flags only;
his chance and points are unchanged."
While it is off, one line under the derived switches: "`QB_IN_DOUBT_P` 0.83: wired, off, owner's word."

**BACKLOG.md note:**
"QB in-doubt cut 0.83 (`reports/qb_in_doubt_cut.md`): adopted on the small-win path, the sound path's legs also passing (z 3.15 / 0.0 / 11.06), wired off
behind `QB_IN_DOUBT_P`. Changes no flag in 2026 or on today's boards; it removes the hair-trigger (margin 0.5 →
12.5 points). Owner's call to switch on. Open: (a) cells say starter-level and full-practice QBs want about 0.50
(z −2.24, −2.97; J at stake 0.30 and 0.15): a separate registered test or leave; (b) full check after 4 graded
weeks on; (c) QB slight-miss re-read if the 10-30% band fills (9 rows). Closed: the page's own `c < 0.95` fallback
(the board carries the cut, `board.in_doubt_p`)."

**Closed in round 2: the page's own 0.95.** The build writes `board.in_doubt_p` = {default, QB} from
`status.in_doubt_cuts()` in `model.build_board`, so every league member's board has it; the page's fallback reads it
by `p.pos`. Tests: `tests/test_qb_in_doubt.py` `TheBoardCarriesTheCut` (page rule = `status.in_doubt` on a grid,
off and on) and two browser tests in `tests/test_page.py`; restoring `c < 0.95` fails both.

**To confirm against the owner's rule (no model on the page):** the published board now carries the in-doubt cut,
0.95 today and 0.83 for QBs only if switched on. It is a display threshold, not a weight or factor, but once on it
shows that QBs use their own cut. Also at switch-on: the Lineup ⓘ note says "under 95% to play", wrong for QBs then.

## 10. Project manager's review (24 Dec)

- **Recomputed from the frame, independently of `run.py`:** 3,073 scored rows (1,018 starter-level); J 328.6 at 0.83,
  300.25 at 0.95, 316.0 at 0.94; nested picks 0.55 (run 0.37-0.74) for 2022 and 0.83 (run 0.81-0.86) for 2023-27;
  2022-26 flags 1,861 → 448 at a flat 0.83, flagged sat 18.1% → 64.3%, unflagged 1.6% → 2.8%; starter-level 568
  flags (22 sat) → 36 (18 sat). All match §1-§3.
- **Where the gain comes from:** the 532 starter-level rows the derived cut stops starring (served under 0.95 and
  at or over the nested cut, 0.55 in 2022 and 0.83 after; 2022-26) sat 4 times, 0.75%. No scored 2026 row lies in that band, so 2026 neither supports nor contradicts.
- **0.83 is the middle of a flat stretch, not a sharp optimum:** any cut from 0.74 to 0.91 flags nearly the same rows.
  What is established is "below the 0.938-0.955 mass of settled QBs", not the second decimal.
- **The cells call:** leave one pooled cut. The starter-level and full-practice optima (0.50, 0.43) differ on 0.30
  and 0.15 of J, a few rows, inside the same flat stretch; a second value would need its own registration.
- **Switch:** `QB_IN_DOUBT_P` is in `VALUES`, not in `ON`. With numpy hidden, `test_qb_in_doubt`, `test_derived_r6`,
  `test_availability_cuts`, `test_play_calib`, `test_play_calib_qbk`, `test_plays_hurt`: 97 tests pass.
- `reports/qb_in_doubt_cut.json` is written by `scripts/dev/qbdoubt/mkjson.py` from
  `reports/registry/qb_in_doubt_cut.json` and `reports/qb_in_doubt_cut/board_flags.json`; it carries the
  hand-written `round2` block over unchanged.

## 11. Round 2: what changed and why

Chief of staff review of 311a1468, point by point. Registered first (`r2_repro`, 24 Dec 11:20 SAST, 7e9fcc8d): the
primary is unchanged and nothing was re-tuned. Round-2 facts are in `reports/qb_in_doubt_cut.json` under `round2`.

1. **The page's fallback follows the switch.** Done. `status.in_doubt_cuts()` (scripts/status.py) feeds
   `board.in_doubt_p` = {default, QB}, written once in `model.build_board`; `display.public_board` keeps it. The
   page's `inDoubt` reads `doubtCut(p.pos)` and waiver rows pass `pos`; `tests/smoke.mjs` reads the same cut.
   Off, the key reads 0.95 for both; on (in-process), QB 0.83. Tests: `TheBoardCarriesTheCut` (3 tests) and two
   browser tests; the mutation back to `c < 0.95` fails both suites. Partly done: the before/after diff of the 12
   real boards could not run (no cached Sleeper league files; the live site is blocked here). Fixture boards
   before and after differ in one leaf, `/in_doubt_p`.
2. **Durable inputs, and the re-run reproduced.** Done (§8, deviations 1-2; `reports/qb_in_doubt_cut/README.md`).
   Re-run again for this report: `inputs.py` all ok; `run.py`; `compare.py` 0 differences in 3,117 numeric leaves.
   MAE 6.8178 → 6.8178; pick-right 52.34% on 27,424 close pairs; J 328.6 at 0.83, 300.25 at 0.95; nested picks
   0.55 (2022), then 0.83; z 3.15 / 0.0 / 11.06; control 0; replay 588 team-weeks, 48 team-seasons, 2 sits.
   `board.py` and `mkjson.py` rewrite their files byte for byte. No scratch path is left in the scripts or files.
3. **The `.cache` link.** Done: it points at `nextw`'s cache, which exists; `git ls-files .cache` is empty, and the
   link stays untracked.
4. **Owner cost line.** Done (§1): 4 of 24 starter-level sits lose their star (18 against 22), all in 2022-24; 532
   fewer stars, 528 of them on QBs who played. The recommendation stays one pooled cut, 0.83.
5. **CLAUDE.md and BACKLOG.md not edited** (§9 is text for the chief of staff). Full offline gate, numpy hidden
   (`scripts/dev/gate.py --no-numpy`): 151 modules, "Ran 3803 tests in 555.026s ... OK (skipped=89)", no failures. It ran on the committed code; only this report and `mkjson.py` changed after it.
6. **Commit trailers.** Every round-2 commit ends with exactly the brief's two lines except the registration
   commit 7e9fcc8d, which carries `Co-Authored-By: Claude Fable 5.2` (that session's attribution instruction named
   it). History was not rewritten.

One small script change outside the report: `mkjson.py` now carries the hand-written `round2` block over, so a
re-run of it still leaves this json unchanged.

**Project manager's round-2 review (24 Dec 12:40 SAST), at ac0ae970.**
- Re-ran `inputs.py` (six sha256 ok), `run.py` and `compare.py`: 0 differences in 3,117 numeric leaves, no path
  string differs. Primary `qb_nested`: `protocol.verdict` adopt (path "small win"; the sound path's legs also pass, z 3.15 / 0.0 / 11.06).
- Recomputed from the frame, apart from the scorer: 5,255 QB rows, 3,073 scored; 2022-26 flags 1,861 (336 sat)
  at 0.95 against 447 (287 sat) nested; starter-level 840 rows, 24 sits, 568 flags (22 sat) against 36 (18 sat);
  stars lost by season 1, 1, 2, 0, 0. The cost line in §1 holds.
- Switch: `QB_IN_DOUBT_P` 0.83 is not in `derived_r6.ON`; `status.in_doubt_cuts()` reads 0.95 / 0.95.
- Full offline gate again on the head commit, numpy hidden: 151 modules, "Ran 3803 tests in 549.952s ... OK
  (skipped=89)".
- Still open: the before/after build of the 12 real boards for the page change (needs a cache with Sleeper's league
  files); the browser tests ran in the worker's run (148 tests OK), not in this gate run.


## Switched on, 24 Dec 2026

The owner, 24 Dec 2026 (option card): **"Switch on (Recommended)"**; and on how a change is judged: "You mention 2026
when stating whether or not something is successful. That view is too narrow. What happened previous season? 2026
should not be the final call every time". `derived_r6` `QB_IN_DOUBT_P` 0.83 is now in `ON` (commit 33a0df77); the
page's Lineup note reads the board's cuts (24c50a38): "in doubt (a listing, or under 95% to play; a QB under 83%)".

**Miss size and pick-right, every season: no change.** QB MAE 6.8178 → 6.8178 and close-pair pick-right 52.34% →
52.34% (27,424 pairs), pooled 2022-26 and in each of 2022, 2023, 2024, 2025 and 2026: the cut moves a flag, never a
chance or a number. What it changes is the star's meaning, season by season (from the stored json; nothing re-scored):

| QB in-doubt cut 0.83 | Pooled 2022-26 | 2022 | 2023 | 2024 | 2025 | 2026 | Won or tied (1 SE) | Pooled without 2026 |
|---|---|---|---|---|---|---|---|---|
| Miss size (QB MAE) and close-pair pick-right | 0 change (MAE 6.8178 -> 6.8178; pick-right 52.34% -> 52.34%, 27,424 pairs) | 0 | 0 | 0 | 0 | 0 | 5 of 5 (tied) | 0 |
| Flag quality J gain (z) | +21.7 (z 3.15) | -3.15 (z -0.72) | +5.35 (z 1.63) | +3.75 (z 1.0) | +15.75 (z 14.0) | +0.00 (z 0.0) | 5 of 5 (2022 lost by sign, within 1 SE) | +21.7 (2026 moved no row); z not available without a re-score |
| Rows whose flag changed | | 357 | 367 | 355 | 335 | 0 | | |
| Starter-level QBs starred, 0.95 -> 0.83 | 568 -> 36 | 82.1% -> 1.7% | 83.1% -> 1.2% | 72.6% -> 6.9% | 85.3% -> 7.9% | 3.5% -> 3.5% | | |
| Flagged QB sat (unlisted, active) | 18.1% -> 64.2% (starter-level 3.9% -> 50%) | not stored by season ||||| | |
| Starter-level sits that lose their star (of 24) | 4 | 1 | 1 | 2 | 0 | 0 | | |

Flag quality J is better pooled (+21.7, z 3.15) and in 2025 (+15.75, z 14.0), 2024 (+3.75) and 2023 (+5.35); 2022
is the one loss (−3.15, z −0.72, within 1 SE, so a tie by `protocol.verdict`), and 2026 moved no row (0.00). Seasons
won or tied: 5 of 5 (4 of 5 by sign). The four starter-level sits that lose their star fell in 2022-24; none in 2025
or 2026. Per-season flagged-sat rates are not stored; pooled 2022-26 a starred QB sat 64.2% of the time against 18.1%.

Registry: `reports/registry/qb_later_on_20261224.jsonl` (idea `qb_later_on`, registered at 47966fdf before any score,
committed 42d7ef38; primary `switch_on_as_approved`, diagnostics `off_control`, `by_season_view`, `rb_by_season`).
Branch `claude/qb-later-on`, not pushed, not merged: nothing is live until the chief of staff's PR is merged.

Result of the round (all four registered conditions pass):
1. QB frame re-run (`scripts/dev/qbdoubt/inputs.py`, `run.py`, `compare.py`; no `--record`): 0 differences in
   3,117 numeric leaves against `reports/registry/qb_in_doubt_cut.json`. `inputs.py` printed MOVED for the cache's
   2026 matrix rows (weeks 2-15 now hash 23cdfe8c..., round 1 b7379f77...); the scores did not move.
2. WR-only frame re-run (`scripts/dev/r1flat/r1_flat_wr.py run dry`: nothing recorded or written): reproduction
   gates (a)-(d) pass, RB and TE rows identical to the control; mean leg ROS-sum MAE 9.424 → 9.367, +0.58% (z 5.16),
   6 of 6 seasons, WR starters +0.93% (z 2.33), pick-right +1.96 points (z 6.08).
3. The 12 boards of 24 Dec 13:45 SAST (Week 16, `scripts/dev/boards.py`, offline, snapshot of the shared cache),
   switches on against both patched off: 14 leaves differ in all, one per file, `in_doubt_p.QB` 0.95 → 0.83. No
   number, chance or flag moved for any player; no QB asterisk changed (unlisted QBs all read 95.5%; Burrow 62% and
   Lawrence 66%, both Questionable, stay starred). No WR later-week sum moved: Week 16's `ros.weekly` holds only
   weeks 16 and 17, so no week after next exists this season. `off_control`: the both-off tree's 12 boards equal a build of commit 47966fdf on the same snapshot, leaf for leaf (0 differing leaves in 15 files).
4. `scripts/dev/gate.py --no-numpy`, full: 157 modules, "Ran 3890 tests in 415.697s ... OK (skipped=89)".

### Project manager's review, 24 Dec 2026 (switch-on round)

- **Primary `switch_on_as_approved`: passes, 4 of 4 registered conditions.** `protocol.verdict` on the stored frame
  (unchanged, re-run with 0 differences): adopt, path "small win"; the sound path's legs also clear (z pooled 3.15,
  2026 0.0, starter-level 11.06). Miss size and pick-right do not move in any season (QB MAE 6.8178, pick-right
  52.34%, 27,424 pairs); seasons won or tied 5 of 5 (4 of 5 by sign: 2022 −3.15, z −0.72; 2025 +15.75, z 14.0).
- Checked against the files: the by-season figures against `reports/registry/qb_in_doubt_cut.json`; the on and off
  boards diffed again leaf by leaf (14 leaves, all `in_doubt_p.QB` 0.95 → 0.83; no QB star, chance or number moved);
  `QB_IN_DOUBT_P` taken out of `ON` in a scratch copy fails 5 tests; the full gate re-run on the head
  (`gate.py --no-numpy`: 157 modules, 3890 tests, OK, 89 skipped). The QB frame was not re-run a second time.
- Open: the board gives no live example of a star removed (every unlisted QB reads 95.5% this week); the page note
  was checked by the rendered test, not by eye; the owner's approval is known only from the relayed option card.
