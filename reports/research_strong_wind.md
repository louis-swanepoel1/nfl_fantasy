# Strong wind: the served numbers in 15+ mph (16 Dec 2026)

Branch `claude/strong-wind`. Script: `scripts/research_strong_wind.py` (`measure`, `bands`, `register`, `score`,
`bias`). Registry: `reports/registry/research_strong_wind.jsonl`. Owner's list, row 2: "lead backs about 3 points
too high in 15+ mph (z −3.3), defences too low".

## Verdict

- **The gap is real in the average, and smaller than recorded.** Against calm outdoor games, lead backs (each
  week's top 24 by our number) score 1.5 points under the number in 15+ mph (z −2.6, 143 rows); the top 12 are 1.9
  under (z −2.1, 69 rows). The earlier −3.1 compared wind games with every other game, and lead backs indoors beat
  the number by 0.9 to 1.4 (z 2.3), which made the wind gap look larger.
- **It is not only backs.** All WR −0.8 (z −2.9), QB −1.9 (z −2.0), TE in 20+ mph −1.8 (z −3.8, 73 rows; 15+
  −0.6, z −1.9). DEF +1.0 (z 2.1), top 12 +1.9 (z 2.4). Kickers: nothing.
- **No registered form earns accuracy.** Five ideas, one primary each where the gap reached |z| 2 (RB, WR, QB,
  DEF). All four primaries pass the sound-and-not-harmful path by the letter and all are level: pooled −0.02% to
  +0.02%. We are graded on the median, and the gap is mostly in the mean (the big game goes missing in wind).
- **Wired, off:** `own_model.WIND15_POS = ()`. On, it adds a wind 15+ step (`om_w15`) to the Base at the named
  positions; the tested setting is `("QB", "DEF")`. No `FIELDS_VERSION` change, no Blend store rebuild.
- **Not wired:** the RB and WR served layers. They pass by the letter at zero or negative effect (RB wind rows
  −0.28%, RB 2026 z −1.0, on the bar; WR lead rows z −1.0) and over-correct lead backs (52% to 54% over the
  number). Recommendation: drop them.

## 1. Residual by wind band, served numbers

Rolling origin 2021–26, graded rows. Served number: at RB, WR and TE the Blend's shipped walk-forward series
(`blend-train-rz` stores, own_model `FIELDS_VERSION` 16, through 2026 Week 14: shifted, rank member where a fresh
scrape was served, leaned to the Base as the live build leans it); at QB, K and DEF the Base walk on main's rows.
Wind: `features.game_weather(game, live=False)` with the filled history (`data/weather/game_wx.json`); 889 rows of
open retractable roofs still on the default are left out. Each cell: mean points minus number; then the leftover
against outdoor 0–10 mph given the number (points regressed on the number and band flags, SEs clustered by
team-game), its z and rows. A negative leftover means our number is too high.

| Group | Indoor | 0–10 mph | 10–15 | 15–20 | 20+ | 15+ pooled |
|---|---|---|---|---|---|---|
| RB all | +1.53; +0.05 (z +0.3), n 2,270 | +1.48, n 3,395 | +1.34; −0.14 (z −0.7), n 986 | +0.51; −0.97 (z −3.5), n 370 | +2.71; +1.24 (z +1.4), n 93 | +0.95; −0.53 (z −1.7), n 463 |
| RB top 24 | +2.07; +0.93 (z +2.3), n 746 | +1.17, n 1,056 | +1.42; +0.24 (z +0.4), n 294 | −0.42; −1.59 (z −2.4), n 115 | −0.15; −1.35 (z −1.3), n 28 | −0.36; **−1.54 (z −2.6)**, n 143 |
| RB top 12 | +2.08; +1.40 (z +2.3), n 399 | +0.65, n 517 | +1.22; +0.55 (z +0.6), n 136 | −1.08; −1.74 (z −1.7), n 56 | −2.01; −2.65 (z −1.7), n 13 | −1.25; **−1.91 (z −2.1)**, n 69 |
| WR all | +1.76; +0.23 (z +1.5), n 3,656 | +1.51, n 5,618 | +1.19; −0.31 (z −1.6), n 1,585 | +0.76; −0.75 (z −2.5), n 582 | +0.53; −0.97 (z −1.4), n 150 | +0.71; **−0.79 (z −2.9)**, n 732 |
| WR top 36 | +2.12; +0.60 (z +1.7), n 1,152 | +1.50, n 1,610 | +0.97; −0.53 (z −1.1), n 418 | +1.31; −0.19 (z −0.3), n 159 | −1.45; −2.97 (z −1.5), n 31 | +0.86; −0.65 (z −0.9), n 190 |
| WR top 12 | +2.57; +1.09 (z +1.7), n 444 | +1.47, n 491 | +1.62; +0.15 (z +0.2), n 134 | +2.34; +0.87 (z +0.6), n 47 | −2.70; −4.17 (z −1.8), n 13 | +1.25; −0.22 (z −0.2), n 60 |
| TE all | +1.26; −0.06 (z −0.4), n 1,711 | +1.32, n 2,510 | +1.26; −0.06 (z −0.3), n 701 | +1.10; −0.21 (z −0.6), n 261 | −0.51; −1.81 (z −3.8), n 73 | +0.75; −0.56 (z −1.9), n 334 |
| TE top 12 | +0.98; −0.88 (z −1.8), n 405 | +1.86, n 501 | +1.58; −0.30 (z −0.4), n 149 | +1.58; −0.31 (z −0.3), n 50 | +0.91; −1.00 (z −0.6), n 11 | +1.46; −0.43 (z −0.4), n 61 |
| QB all | +0.53; −0.44 (z −0.9), n 913 | +1.12, n 1,386 | +0.47; −0.81 (z −1.4), n 389 | −1.06; −2.32 (z −2.2), n 142 | +1.08; −0.66 (z −0.3), n 43 | −0.56; **−1.94 (z −2.0)**, n 185 |
| QB top 12 | −0.40; −1.14 (z −1.5), n 405 | +0.75, n 500 | +0.27; −0.55 (z −0.5), n 116 | −3.77; −4.29 (z −1.8), n 38 | +9.35; +8.43 (z +1.8), n 8 | −1.49; −2.07 (z −0.9), n 46 |
| K all | +0.04; +0.01 (z +0.1), n 811 | +0.14, n 1,224 | +0.04; −0.16 (z −0.6), n 334 | +0.09; −0.14 (z −0.4), n 121 | +0.64; +0.30 (z +0.4), n 32 | +0.21; −0.05 (z −0.2), n 153 |
| K top 12 | +0.07; −0.03 (z −0.1), n 609 | +0.14, n 383 | −0.43; −0.60 (z −1.0), n 57 | −0.28; −0.45 (z −0.4), n 16 | −0.54; −0.76 (z −0.2), n 2 | −0.31; −0.49 (z −0.4), n 18 |
| DEF all | +1.00; +0.12 (z +0.5), n 843 | +0.85, n 1,275 | +1.06; +0.23 (z +0.7), n 358 | +2.28; +1.46 (z +2.7), n 130 | +0.18; −0.61 (z −0.6), n 34 | +1.84; **+1.03 (z +2.1)**, n 164 |
| DEF top 12 | +1.22; +0.48 (z +0.9), n 246 | +0.68, n 559 | +0.81; +0.13 (z +0.2), n 171 | +3.12; +2.52 (z +2.9), n 67 | +0.22; −0.25 (z −0.2), n 20 | +2.45; **+1.89 (z +2.4)**, n 87 |

- The mean sits above a median number, so the plain residual is positive in calm games; read the leftover.
- **15+ rows by season:** 575, 435, 272, 279, 446 and 24 (2026: one game). 2,031 rows in 89 games; 156 rows read
  the archive fill, the rest the schedule's as-played value. The 2026 check is nearly empty.
- **Median or mean?** Share of rows scoring over the number, 15+ against other outdoor games: RB top 24 44% vs
  50%, RB top 12 43% vs 49%, WR all 45% vs 49%, TE all 44% vs 50%, QB all 43% vs 50%, DEF all 56% vs 50% (top 12
  60% vs 49%). So the median is off by a few points of share on about 70 to 700 rows a position; none of that is
  enough to show in absolute error.
- **New here:** lead backs indoors beat the number (top 24 +0.93, z 2.3; top 12 +1.40, z 2.3). Untested; a
  research line (a dome term at RB in the Base or the Blend), registered before scoring.
- **Point in time.** History uses the wind the game was played in; the live build has Open-Meteo's forecast at the
  kickoff hour. No past forecasts are stored (`reports/wind_fill.md`), so the size of that error is unknown here.
  A 15 mph cut on a noisy forecast will miss some games and flag others: the archive agrees with the schedule at
  r 0.71 and reaches 15+ half as often. Any live effect is smaller than the table's. Logged forecasts
  (`.cache/wx_forecasts.json`) will let the 2027 check measure it.
- Reconstruction notes: the rank mask is the walk-forward file's rank-member rows with own_model's freshness gate at
  RB and WR; the QB-change lean reads the row's fields (the store's `q_swap` is not in the rows). MAE on the rows
  used: RB served 4.672 (Base walk 4.680), WR 4.706 (4.710), TE 3.704 (3.699).

## 2. Registered variants (`protocol.Registry`, `protocol.verdict`)

Registered and committed (f7e825f) before any was scored. One primary per idea; TE has none (15+ under |z| 2).
Paired on identical rows, SEs clustered by team-game, seasons pooled with equal weights. Targeted rows: outdoor
15+. The sound-path reason: strong wind cuts passing and scoring, is known before kickoff, and the served number
does not carry its full effect.

- **Served layers (RB, WR, TE; the Blend's matrices were not on this machine, so no member was refitted):** on
  15+ rows, served × (1 + g); g is the weighted median of points ÷ served − 1 on earlier 15+ rows minus the same
  on earlier other rows, walk-forward, 0 until 100 earlier 15+ rows, clipped ±0.3. The step form adds the
  difference in median residuals instead.
- **Base input (QB, DEF):** `om_w15` = 1 when the row's wind is 15+ mph, every week refitted (the Base keeps its
  linear `wind`). The control walked again differs by exactly 0.

| Variant | Role | Pooled | W/T | 2021 .. 2026 % | 2026 | Wind 15+ rows | Wind 15+ lead rows | Other rows | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| rb_prop | primary | −0.02% (z −0.4) | 5/6 | +0.11 −0.03 +0.17 +0.08 −0.35 −0.06 | z −1.0 | −0.28% (z −0.3, n 463) | +0.17% (z 0.1, n 143) | 0 | sound path, by the letter; not recommended |
| rb_step | diagnostic | +0.00% (z 0.2) | 5/6 | +0.03 +0.02 +0.05 +0.05 −0.10 −0.01 | z −1.0 | +0.08% (z 0.2) | +0.56% (z 1.1) | 0 | never adoptable |
| rb_prop_top24 | diagnostic | +0.00% (z −0.0) | 5/6 | +0.10 +0.14 +0.08 −0.02 −0.23 −0.06 | z −1.0 | +0.07% (z 0.1) | +0.17% (z 0.1) | 0 | never adoptable |
| wr_prop | primary | +0.00% (z 0.1) | 5/6 | −0.01 −0.04 −0.13 −0.06 +0.16 +0.09 | z 1.0 | −0.08% (z −0.1, n 732) | −1.36% (z −1.0, n 190) | 0 | sound path, by the letter; not recommended |
| wr_step | diagnostic | +0.02% (z 1.3) | 5/6 | +0.04 +0.05 −0.07 −0.01 +0.10 +0.04 | z 1.0 | +0.43% (z 1.3) | −0.11% (z −0.3) | 0 | never adoptable |
| te_prop | diagnostic | +0.00% (z −0.0) | 4/6 | +0.00 +0.07 −0.16 −0.11 +0.20 −0.01 | z −1.0 | +0.06% (z 0.1, n 334) | −1.42% (z −0.7, n 61) | 0 | never adoptable |
| qb_w15 | primary | +0.02% (z 0.2) | 6/6 | −0.01 −0.18 +0.05 +0.07 +0.28 −0.07 | z −0.3 | +1.25% (z 1.7, n 185) | +0.35% (z 0.3, n 46) | −0.05% (z −0.6) | **sound path**; wired off |
| qb_w15_filled | diagnostic | +0.03% (z 0.3) | 6/6 | −0.01 −0.20 +0.08 +0.08 +0.29 −0.07 | z −0.3 | +0.99% (z 1.2) | +0.37% (z 0.3) | −0.03% (z −0.3) | never adoptable |
| def_w15 | primary | +0.02% (z 0.2) | 6/6 | −0.16 −0.06 −0.12 +0.35 +0.22 −0.13 | z −0.5 | +0.38% (z 0.5, n 164) | +1.07% (z 0.9, n 87) | +0.00% (z −0.0) | **sound path**; wired off |
| def_w15_filled | diagnostic | +0.07% (z 0.6) | 6/6 | −0.16 +0.19 −0.01 +0.37 +0.23 −0.19 | z −0.7 | +0.67% (z 0.7) | +1.50% (z 1.1) | +0.04% (z 0.4) | never adoptable |

- No variant reaches the 2-SE or small-win path. Expected realised gain of each primary: 0.00%.
- 2026 holds 24 wind rows, so its z is five backs in one game at RB, and the refit's noise at QB and DEF.
- The layers' factor today: RB −7%, WR −12%, TE −13% (step: RB −0.26, WR −0.40 points).

**What the primaries do to the level on 15+ rows** (walk-forward; mean points minus number, share over the number)

| Group | Rows | Mean, before → after | Over the number, before → after | Other outdoor rows |
|---|---|---|---|---|
| RB top 24 (rb_prop) | 143 | −0.36 → +0.94 | 44% → 52% | 50% |
| RB top 12 | 69 | −1.25 → +0.35 | 43% → 54% | 49% |
| WR all (wr_prop) | 732 | +0.71 → +1.22 | 45% → 49% | 49% |
| WR top 12 | 60 | +1.25 → +2.56 | 50% → 58% | 49% |
| QB all (qb_w15) | 185 | −0.56 → −0.30 | 43% → 44% | 50% |
| DEF all (def_w15) | 164 | +1.84 → +1.34 | 56% → 53% | 50% |
| DEF top 12 | 87 | +2.45 → +1.95 | 60% → 55% | 49% |

- The Base step closes about a quarter of the level gap at DEF and QB walk-forward (the ridge shrinks a flag with
  130 to 190 events). QB, K and DEF are fitted on the mean, and the mean feeds team totals, win chances and league
  odds, so that is where a turned-on switch would show: a defence in a wind game about half a point higher.
- The RB and WR layers push lead players past the median. That is why they are not wired.

## 3. What is wired

- `scripts/own_model.py`: `WIND15_POS: tuple = ()` (off), `W15 = "om_w15"`, `W15_MPH = 15.0`,
  `wind15_features(features, on=None)`; `value()` derives `om_w15` from the row's `wind` (a dome or closed roof
  reads 0, a row without wind 0); label "Wind 15 mph or more". No stored field, so no `FIELDS_VERSION` change and
  no Blend store rebuild: the Blend's champion is RB, WR and TE only, and the tested positions are QB and DEF.
- `scripts/model.py`: `om_w15` joins the Weather effect group, so a turned-on input shows in the Weather chip's
  percent. Absent from every factor table while off.
- `tests/test_own_model.py` `Wind15Switch` (4 tests, already in `board.yml`'s offline list): off is today's input
  lists and today's fit and prediction exactly; the flag's derivation; on adds the step only where named and finds
  a planted 3-point step. Two mutations, both caught (switch turned on: 3 failures; threshold moved: 2).
- **An owner decision would turn on:** `WIND15_POS = ("QB", "DEF")`. Level on accuracy (+0.02% each), wind rows
  +1.25% (QB) and +0.38% (DEF), sound path. The first build after must be a full one (cached fits carry the old
  input list). Full check after 4 graded weeks will have almost no 2026 wind rows; judge it at season end.

## 4. Open

- Lead backs in wind stay about 1.5 points high on average. A route that reaches them needs the Blend's stores on
  this machine (a wind term in the RB stack's lead split, or in H5 with the pin moved); `reports/blendrb_round.md`
  found L2 and L3 can't carry it. Registered first.
- The indoor lift for lead backs (section 1).
- TE in 20+ mph (−1.8, z −3.8, 73 rows): a band chosen after seeing the table, so a hypothesis only.
- The parked wind refit (`claude/wind-refit`) would move 156 more rows to 15+; `def_w15_filled` and
  `qb_w15_filled` are that case (level as well).
- Forecast against as-played wind, once a season of logged forecasts exists.
