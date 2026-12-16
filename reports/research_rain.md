# Rain: catching gets harder (16 Dec 2026)

Branch `claude/rain`. Owner, 16 Dec 2026: "Also, I feel rain is much more relevant. It makes it much harder to catch
the ball. We've seen this in the past weeks, so this is something we should add to the off-season train."
Scripts: `scripts/research_rain.py` (`fill`, `coverage`), `scripts/research_rain_score.py` (`measure`, `bands`,
`catch`, `register`, `score`, `forecast`). Registry: `reports/registry/research_rain.jsonl` (registered and
committed, 82bd6e4, before any variant was scored). Design as `reports/research_strong_wind.md`.

## Verdict

- **The owner is right about catching.** In 1+ mm of rain an hour, WR, TE and RB catch 63.4% of their targets
  against 67.5% in dry outdoor games: 4.0 points lower than each player's own earlier rate (z −3.8, 2,532 targets).
  WR −4.4 (z −3.2), TE −5.2 (z −2.6), RB −1.5 (z −0.8). Five of six seasons; 2026 −3.9 (z −1.4).
- **The served numbers are a little high in rain.** RB −0.65 points in any rain (z −2.8), TE −0.57 (z −2.6), WR
  −1.13 in heavy rain (z −2.0) and −0.59 in 1+ mm (z −1.6); 2026 alone, WR in 1+ mm −1.89 (z −2.4, 92 rows), which
  is what he saw. QB −0.85 (z −1.4), K and DEF nothing. Snow is 14 to 63 rows a position: too few to act on.
- **It does not turn into accuracy.** Three primaries (RB, WR, TE). RB passes the sound path at +0.07% (z 1.0); WR
  passes by the letter at 0.00%; TE fails. No form reaches the small-win or 2-SE path. As with wind, the miss is
  mostly a missing big game (the mean), and we are graded on the median.
- **Wired, off:** `blend_model.RAIN_LAYER_POS = ()`. On as `("RB",)` it scales this week's RB number by −11% when
  the row carries 0.1+ mm of rain in the kickoff hour. It also needs the live row to carry the forecast's rain
  (section 5); until then it changes nothing even when on.
- **Live effect unknown.** Live reads a forecast; 17 logged forecasts can be checked, too few to size its skill.
- **Data gap:** Open-Meteo's daily limit stopped the three-hour backfill at 101 games. The bands read the hour ending
  at kickoff, which every outdoor game already had from the wind fill.

## 1. Coverage

| Season | Played | Indoor | Outdoor | Read | Missing | Open roof | none | light | moderate | heavy | snow |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2020 | 256 | 91 | 165 | 165 | 0 | 0 | 129 | 28 | 6 | 0 | 2 |
| 2021 | 272 | 79 | 182 | 182 | 0 | 11 | 147 | 24 | 5 | 4 | 2 |
| 2022 | 271 | 84 | 177 | 177 | 0 | 10 | 139 | 28 | 6 | 2 | 2 |
| 2023 | 272 | 81 | 180 | 180 | 0 | 11 | 145 | 26 | 6 | 3 | 0 |
| 2024 | 272 | 94 | 178 | 178 | 0 | 0 | 147 | 26 | 3 | 1 | 1 |
| 2025 | 272 | 92 | 180 | 180 | 0 | 0 | 153 | 20 | 2 | 2 | 3 |
| 2026 | 208 | 62 | 136 | 120 | 16 | 10 | 87 | 20 | 8 | 5 | 0 |

- **1,182 of 1,198 outdoor games read (98.7%).** The 16 missing are 2026's latest games (the archive lags about 5
  days). 42 open retractable roofs are left out, as for wind. A dome or closed roof is 0.
- **Source.** Open-Meteo's archive (ERA5) at the venue. 1,081 games read the wind fill's stored `rain_mm`
  (`data/weather/game_wx.json`): precipitation in the hour ending at the kickoff hour. 101 games read the new fill
  (`.cache/rain_wx.json`, git-ignored): that hour and the game's three hours, with snowfall and temperature.
- **Why only 101.** The archive refused the rest: "Daily API request limit exceeded" for this network's shared
  address, with dropped connections between. No workaround was run. `python3 scripts/research_rain.py fill` resumes
  and stops at the first refused call (about 150 venue-season requests left).
- **So the bands use the kickoff hour for every game** (mm in that hour): none under 0.1, light under 1, moderate 1
  to 2.5, heavy 2.5+; snow is 0.1+ at 0 °C or colder. On the 101 games with all four hours: 24 wet in the kickoff
  hour, 24 wet over the game, 19 both. The kickoff hour is a fair stand-in, not the game.
- **Check against nflverse's weather text** (play-by-play; only 2026 is cached here, 102 outdoor games with a
  description): archive dry, text says rain in 0 of 72; light, 7 of 19 (37%); moderate, 6 of 6; heavy, 4 of 5. The
  1+ mm bands are real rain at the stadium; the light band is mostly drizzle nobody wrote down.
- Rain rows in a wind of 15+ mph: 15% (dry rows 8%). With wind 15+ held, the rain gap barely moves (section 2).

## 2. Residual by rain band, served numbers

Rolling origin 2021–26, graded rows, the served series of `research_strong_wind.measure` (the Blend's shipped
walk-forward at RB, WR, TE, leaned as the live build leans it; the Base walk at QB, K, DEF; MAE RB 4.672, WR 4.706,
TE 3.704, as that report). Each cell: mean points minus number; then the leftover against dry outdoor games given
the number (points regressed on the number and band flags, SEs clustered by team-game), z, rows. Negative: our
number is too high. "Any rain" is light to heavy; "1+ mm" is moderate and heavy.

| Group | Indoor | None | Light | Moderate | Heavy | Snow | Any rain | 1+ mm |
|---|---|---|---|---|---|---|---|---|
| QB all | +0.53; −0.23 (z −0.5), n 913 | +0.95, n 1,595 | +0.33; −0.71 (z −1.0), n 266 | +0.31; −0.68 (z −0.4), n 54 | −1.75; −2.43 (z −1.4), n 29 | +3.64; +2.97 (z +1.2), n 14 | +0.16; −0.85 (z −1.4), n 349 | −0.41; −1.29 (z −1.0), n 83 |
| QB top 12 | −0.40; −0.87 (z −1.1), n 405 | +0.50, n 546 | +0.51; +0.11 (z +0.1), n 79 | +0.01; −0.48 (z −0.2), n 17 | −2.76; −3.06 (z −0.9), n 11 | +6.54; +6.84 (z +2.1), n 7 | +0.09; −0.31 (z −0.3), n 107 | −1.08; −1.50 (z −0.6), n 28 |
| RB all | +1.53; +0.03 (z +0.2), n 2,270 | +1.50, n 3,917 | +0.95; −0.54 (z −2.0), n 647 | +0.62; −0.88 (z −1.9), n 151 | +0.43; −1.07 (z −2.0), n 78 | +3.83; +2.34 (z +2.1), n 46 | +0.85; **−0.65 (z −2.8)**, n 876 | +0.55; **−0.94 (z −2.6)**, n 229 |
| RB top 24 | +2.07; +0.99 (z +2.5), n 746 | +1.11, n 1,224 | +0.98; −0.16 (z −0.2), n 191 | −0.54; −1.67 (z −1.4), n 40 | +1.59; +0.46 (z +0.3), n 24 | +2.41; +1.35 (z +0.4), n 12 | +0.80; −0.33 (z −0.6), n 255 | +0.26; −0.87 (z −0.8), n 64 |
| RB top 12 | +2.08; +1.51 (z +2.6), n 399 | +0.54, n 596 | +1.50; +0.98 (z +0.8), n 88 | −2.38; −2.88 (z −1.6), n 18 | +0.40; −0.13 (z −0.0), n 12 | −1.17; −1.73 (z −0.4), n 6 | +0.79; +0.28 (z +0.3), n 118 | −1.27; −1.78 (z −1.1), n 30 |
| WR all | +1.76; +0.30 (z +2.0), n 3,656 | +1.44, n 6,427 | +1.22; −0.22 (z −0.9), n 1,083 | +1.12; −0.32 (z −0.7), n 235 | +0.31; **−1.13 (z −2.0)**, n 118 | −0.23; −1.67 (z −3.9), n 63 | +1.13; −0.31 (z −1.5), n 1,436 | +0.85; −0.59 (z −1.6), n 353 |
| WR top 36 | +2.12; +0.67 (z +1.9), n 1,152 | +1.43, n 1,805 | +1.30; −0.13 (z −0.2), n 304 | +0.89; −0.56 (z −0.5), n 61 | −1.78; −3.21 (z −2.5), n 28 | −1.14; −2.57 (z −1.6), n 17 | +1.02; −0.42 (z −0.8), n 393 | +0.05; −1.40 (z −1.5), n 89 |
| WR top 12 | +2.57; +1.07 (z +1.7), n 444 | +1.48, n 564 | +2.87; +1.39 (z +1.2), n 89 | −1.87; −3.39 (z −1.7), n 18 | −2.77; −4.28 (z −2.2), n 8 | −5.62; −7.17 (z −2.5), n 5 | +1.74; +0.25 (z +0.2), n 115 | −2.15; −3.66 (z −2.4), n 26 |
| TE all | +1.26; −0.09 (z −0.6), n 1,711 | +1.35, n 2,884 | +0.82; −0.52 (z −2.2), n 463 | +0.56; −0.78 (z −1.5), n 108 | +0.81; −0.54 (z −0.8), n 57 | +2.31; +0.95 (z +0.8), n 30 | +0.78; **−0.57 (z −2.6)**, n 628 | +0.65; −0.70 (z −1.6), n 165 |
| TE top 12 | +0.98; −0.97 (z −2.0), n 405 | +1.95, n 573 | +1.54; −0.46 (z −0.6), n 93 | +0.02; −1.97 (z −1.2), n 23 | −0.57; −2.52 (z −1.6), n 13 | +0.65; −1.42 (z −0.5), n 8 | +1.05; −0.94 (z −1.3), n 129 | −0.19; −2.17 (z −1.8), n 36 |
| K all | +0.04; +0.08 (z +0.4), n 811 | +0.09, n 1,402 | +0.35; +0.24 (z +0.9), n 220 | +0.50; +0.42 (z +0.7), n 45 | +0.05; −0.05 (z −0.1), n 28 | −1.16; −1.35 (z −2.5), n 14 | +0.34; +0.24 (z +0.9), n 293 | +0.33; +0.24 (z +0.5), n 73 |
| K top 12 | +0.07; +0.04 (z +0.1), n 609 | +0.06, n 386 | −0.09; −0.14 (z −0.2), n 44 | +0.26; +0.21 (z +0.2), n 15 | +0.64; +0.58 (z +0.4), n 8 | −2.47; −2.50, n 3 | +0.08; +0.02 (z +0.0), n 67 | +0.39; +0.34 (z +0.4), n 23 |
| DEF all | +1.00; +0.02 (z +0.1), n 843 | +0.94, n 1,462 | +1.08; +0.16 (z +0.4), n 241 | +1.70; +0.77 (z +1.0), n 50 | +1.98; +1.05 (z +1.2), n 28 | −0.72; −1.67 (z −1.3), n 14 | +1.26; +0.34 (z +1.0), n 319 | +1.80; +0.87 (z +1.4), n 78 |
| DEF top 12 | +1.22; +0.33 (z +0.6), n 246 | +0.83, n 648 | +1.02; +0.24 (z +0.4), n 127 | +1.93; +1.10 (z +1.1), n 24 | +1.03; +0.29 (z +0.2), n 13 | +0.72; +0.01 (z +0.0), n 5 | +1.15; +0.37 (z +0.7), n 164 | +1.61; +0.81 (z +1.0), n 37 |

- The mean sits above a median number, so the plain residual is positive in dry games; read the leftover.
- **Rows by season** (1+ mm / any rain / snow): 2021 216 / 735 / 43; 2022 166 / 699 / 47; 2023 188 / 661 / 0;
  2024 88 / 657 / 22; 2025 72 / 469 / 69; 2026 251 / 680 / 0. 2026 has the most 1+ mm rows of any season.
- **2026 alone, 1+ mm:** WR −1.89 (z −2.4, n 92), QB −4.23 (z −1.6, n 24), RB −1.14 (z −1.5, n 54), TE −0.92
  (z −0.8, n 42).
- **Median or mean?** Share of rows over the number, dry outdoor / light / 1+ mm: RB 51% / 44% / 45%; TE 50% /
  47% / 43%; WR 50% / 47% / 47%; WR top 12 49% / 53% / 27% (26 rows); QB 50% / 48% / 42%; DEF 50% / 52% / 58%.
- **With wind 15+ held:** any rain RB −0.63 (z −2.6), TE −0.55 (z −2.3), WR −0.28 (z −1.3). Rain is not wind
  under another name.
- **Backs do not gain in rain.** RB targets −0.16 a game in any rain (z −2.4), receptions −0.16 (z −2.8); no sign
  of extra rushing points making it up. "More runs" does not show in the served residual.
- Snow: WR −1.67 (z −3.9, 63 rows), RB +2.34 (z 2.1, 46 rows), K −1.35 (z −2.5, 14 rows). Eleven games in six
  seasons: hypotheses only.
- Lead backs indoors beat the number again (top 24 +0.99, z 2.5): the open line from the wind research.

## 3. Catch rate (receptions ÷ targets)

Every targeted WR, TE and RB row, 2021–26, target-weighted. Each cell: the band's catch rate; then the rate minus
the player's own earlier rate (all his targets since 2020 before this game, shrunk to his position's rate by 20
targets), against dry outdoor games, z clustered by team-game; n is targets.

| Group | Indoor | None | Light | Moderate | Heavy | Snow | Any rain | 1+ mm |
|---|---|---|---|---|---|---|---|---|
| WR | 63.8%; +0.7 (z +1.4), n 17,064 | 62.9%, n 27,945 | 61.9%; −1.0 (z −1.3), n 4,663 | 57.8%; −4.8 (z −3.0), n 1,010 | 59.6%; −3.6 (z −1.3), n 483 | 57.6%; −6.3 (z −3.6), n 243 | 61.0%; −1.8 (z −2.5), n 6,156 | 58.4%; **−4.4 (z −3.2)**, n 1,493 |
| TE | 71.0%; −0.4 (z −0.5), n 6,209 | 71.5%, n 10,621 | 69.6%; −1.5 (z −1.2), n 1,686 | 64.9%; −6.3 (z −2.5), n 385 | 68.2%; −3.2 (z −0.9), n 192 | 79.6%; +8.7 (z +2.4), n 98 | 68.7%; −2.5 (z −2.2), n 2,263 | 66.0%; **−5.2 (z −2.6)**, n 577 |
| RB | 78.1%; +0.2 (z +0.3), n 4,925 | 77.8%, n 8,649 | 76.5%; −1.3 (z −1.0), n 1,319 | 77.8%; +0.1 (z +0.0), n 284 | 73.6%; −4.1 (z −1.3), n 178 | 77.1%; −0.7 (z −0.3), n 83 | 76.4%; −1.3 (z −1.2), n 1,781 | 76.2%; −1.5 (z −0.8), n 462 |
| WR + TE + RB | 67.9%; +0.3 (z +0.8), n 28,198 | 67.5%, n 47,215 | 66.1%; −1.1 (z −1.7), n 7,668 | 62.8%; −4.2 (z −3.2), n 1,679 | 64.5%; −3.5 (z −2.3), n 853 | 66.5%; −1.6 (z −0.8), n 424 | 65.4%; −1.8 (z −3.1), n 10,200 | 63.4%; **−4.0 (z −3.8)**, n 2,532 |

- **By season, 1+ mm, all three positions:** 2021 −4.5 (z −4.8), 2022 −2.5 (z −1.6), 2023 −7.0 (z −3.1), 2024
  +2.7 (z 0.9), 2025 −2.5 (z −2.5), 2026 −3.9 (z −1.4).
- The step is at about 1 mm an hour: light rain costs 1 point of catch rate, moderate and heavy 4.
- In points: a WR with 7 targets loses about 0.3 catches in 1+ mm. Receptions given the number: WR −0.20 a game
  (z −1.6), TE −0.32 (z −2.0). That is the size of the points gap in section 2.

## 4. Registered variants (`protocol.Registry`, `protocol.verdict`)

One primary per position whose gap reached |z| 2 (RB, TE in any rain; WR in heavy rain, registered on 1+ mm, the
catch-rate step). QB, K and DEF had no rain band at |z| 2: diagnostics only. Paired on identical rows, SEs clustered
by team-game, seasons pooled with equal weights. Targeted rows: the variant's rain rows.

- **Served layers (RB, WR, TE):** on rain rows, served × (1 + g); g is the weighted median of points ÷ served − 1
  on earlier rain rows minus the same on earlier other rows, walk-forward, 0 until 100 earlier rain rows, clipped
  ±0.3. The step form adds the difference in median residuals. The Blend's matrices are not on this machine, so no
  member was refitted.
- **Base input (QB, K, DEF):** `om_rain` = 1 on rain rows, every week refitted. The control walked again differs by
  exactly 0.

| Variant | Role | Pooled | W/T | 2021 .. 2026 % | 2026 | Rain rows | Rain lead rows | Verdict |
|---|---|---|---|---|---|---|---|---|
| rb_rain_prop (0.1+ mm) | primary | +0.07% (z 1.0) | 6/6 | −0.01 +0.01 +0.07 +0.40 −0.07 +0.04 | z 0.2 | +0.60% (z 1.1, n 876) | +0.94% (z 0.8, n 255) | **sound path**; wired off |
| rb_rain_step | diagnostic | +0.08% (z 1.4) | 6/6 | −0.02 +0.09 +0.25 +0.11 −0.06 +0.10 | z 0.7 | +0.63% (z 1.4) | +0.83% (z 1.3) | never adoptable |
| rb_wet_prop (1+ mm) | diagnostic | +0.02% (z 0.9) | 6/6 | +0.00 +0.00 +0.02 +0.05 +0.08 −0.02 | z −0.1 | +0.89% (z 1.3, n 229) | +2.79% (z 1.6, n 64) | never adoptable |
| te_rain_prop (0.1+ mm) | primary | −0.07% (z −1.1) | 5/6 | +0.02 −0.09 −0.04 −0.06 −0.04 −0.21 | z −0.8 | −0.56% (z −1.1, n 628) | −1.15% (z −0.9, n 129) | **fail** |
| te_wet_prop | diagnostic | +0.02% (z 0.3) | 6/6 | +0.00 +0.00 +0.00 +0.04 −0.03 +0.09 | z 0.3 | +0.37% (z 0.3, n 165) | −0.31% (z −0.1) | never adoptable |
| wr_wet_prop (1+ mm) | primary | +0.00% (z −0.1) | 5/6 | +0.00 −0.03 −0.12 −0.13 +0.04 +0.22 | z 1.0 | −0.61% (z −0.4, n 353) | −0.95% (z −0.3, n 89) | sound path by the letter; not recommended |
| wr_rain_prop | diagnostic | −0.03% (z −0.4) | 6/6 | +0.05 +0.03 +0.02 −0.11 −0.06 −0.12 | z −0.6 | −0.21% (z −0.3, n 1,436) | −0.72% (z −0.6) | never adoptable |
| wr_wetsnow_prop | diagnostic | +0.02% (z 0.5) | 6/6 | +0.00 +0.06 −0.11 −0.11 +0.08 +0.23 | z 0.9 | +0.34% (z 0.2, n 416) | +0.64% (z 0.2) | never adoptable |
| wr_wet_step | diagnostic | −0.01% (z −0.8) | 5/6 | +0.00 −0.05 −0.03 −0.02 +0.00 +0.03 | z 0.9 | −0.44% (z −1.0) | −0.11% (z −0.2) | never adoptable |
| qb_rain | diagnostic | −0.18% (z −1.1) | 6/6 | −0.29 −0.03 −0.44 −0.03 −0.09 −0.16 | z −0.7 | −0.11% (z −0.1, n 349) | −0.63% (z −0.3) | fails |
| def_wet | diagnostic | −0.03% (z −0.2) | 5/6 | +0.26 −0.42 +0.10 −0.11 +0.12 −0.16 | z −0.3 | −1.63% (z −0.4, n 78) | −2.81% (z −0.5) | level |
| k_rain | diagnostic | +0.00% (z −0.1) | 5/6 | +0.05 +0.15 −0.03 −0.14 +0.01 −0.05 | z −0.6 | −0.04% (z −0.1, n 293) | −0.44% (z −0.6) | level |

- No variant reaches the 2-SE or small-win path. Expected realised gain of rb_rain_prop: 0.01%.
- The layers' factor today: RB any rain −11% (step −0.65 points), RB 1+ mm −10%, WR 1+ mm −18%, TE any rain −6%.

**What the layers do to the level on their rain rows** (walk-forward; mean points minus number, share over it)

| Variant | Group | Rows | Mean, before → after | Over the number, before → after |
|---|---|---|---|---|
| rb_rain_prop | RB all | 876 | +0.85 → +1.47 | 44% → 48% |
| rb_rain_prop | RB top 24 | 263 | +0.82 → +1.97 | 45% → 53% |
| rb_rain_prop | RB top 12 | 120 | +0.84 → +2.16 | 44% → 53% |
| rb_rain_step | RB all | 876 | +0.85 → +1.45 | 44% → 50% |
| rb_rain_step | RB top 24 | 263 | +0.82 → +1.44 | 45% → 49% |
| te_rain_prop | TE all | 628 | +0.78 → +1.02 | 46% → 48% |
| wr_wet_prop | WR all | 353 | +0.85 → +1.60 | 47% → 50% |
| wr_wet_prop | WR top 12 | 27 | −2.21 → −0.51 | 26% → 30% |

- RB: the layer brings the share over the number from 44% to 48% (dry games 51%) and lead backs a little past
  it (53%). The step form is the better behaved (49% to 50%) but is the diagnostic, so it cannot be adopted.
- WR: the layer centres the average and still loses accuracy on its rows: the miss is a few lead receivers' lost
  big games (top 12: 26% over the number, 27 rows), not a level a factor can fix.

## 5. What is wired, and what turning it on takes

- `scripts/blend_model.py`: `RAIN_LAYER_POS: tuple = ()` (off), `RAIN_COL = "rain_mm"`, `RAIN_MM = 0.1`,
  `RAIN_G = {"RB": -0.11}`, `RAIN_CLIP`, `rain_factor(row, pos, on=None)`, `rain_layer(median, mean, row, pos)`.
  A freezing game (`cold`) is never scaled (snow was measured apart).
- `scripts/blend_live.py`: `finish` applies the layer after the lean on this week's row only (`RAIN_KINDS`), median
  and mean alike, and records `rain_layer` on the result; `median_raw`, the output guard's number, is untouched.
  Off, none of it runs and the result is today's, key for key.
- `tests/test_rain_layer.py` (run in the deploy gate through `tests/test_blend_lean.py`, which `board.yml` already
  lists; `board.yml` itself is untouched): off is today's numbers for RB, WR, TE on every kind; the factor's cut,
  missing and unreadable rain, the freezing guard, the clip, only the named position, this week only; the
  research's hour and band reading. Five mutations, all caught (switch on: 3 failures; cut moved to 1.0 mm, cut
  made exclusive, freezing guard removed, next week added: 1 each).
- **Not wired:** WR (level, worse on its rows), TE (fails), and any Base input (QB fails, K and DEF level).
- **An owner decision would turn on** `RAIN_LAYER_POS = ("RB",)`, and it needs one more job first, because the
  Blend's live row does not carry rain today (so, on, the layer still changes nothing; a row without rain is never
  scaled). That job, not done here because it touches the Blend's live row and stores:
  1. `matrix.week_rows` (`common`): add `rain_mm` from `features.game_weather` to the row (live: the forecast, or
     the one logged before kickoff). A new row key: `matrix.PACK_KEYS` and the cached rows change.
  2. `fs_live` / `blend_live`: pass the row's `rain_mm` into the vector `finish` reads, as a pass-through no member
     fits (like `implied` for the lean). The input guards' column lists and the fast-state version must know it.
  3. History: `features.game_weather` returns `rain_mm: 0.0` for every schedule-sourced game, so stored rows read
     dry. A history row needs the archive's value (commit the finished rain fill to `data/weather/`, as the wind
     fill). Only needed if a member is to learn rain (below); the layer itself needs live rain only.
  4. `RAIN_G` refit weekly in the training job (walk-forward as here) instead of the constant.
- **A Blend input (not done; what it would take):** a rain column in the feature store (e.g. `rain1` = 1+ mm,
  and × expected targets at WR and TE in the median-regression member's `DERIVED_X`, the events-scale-with-the-player
  form): step 3's history, a new store column, `FIELDS_VERSION` 17 if the Base rows carry it, stores rebuilt and
  pushed to `blend-train` after the code is on main, RB's pooled member left on its pinned columns. That is the
  off-season train the owner asked for, and the route that can reach lead receivers, which a flat layer cannot.

## 6. Forecast skill

- `.cache/wx_forecasts.json` on this machine holds 17 pre-kickoff forecasts for played games the archive has
  (2026 Weeks 11 and 12, fetched 3 to 11 days ahead). Forecast wet (0.1+ mm) in 6, archive wet in 8, both 6: no
  false alarm, 2 wet games missed. 1+ mm: forecast 3, archive 3 (Bills at home forecast 23.8 mm, archive 5.5).
- Too few to size, and the archive is the same model family's analysis, so this flatters the forecast. The text
  check in section 1 is the harder test, and there the light band is right about one time in three.
- So the live effect is unknown and smaller than the tables'. A 0.1 mm cut on a forecast days out will flag dry
  games. A build-day forecast log on CI (the log exists; it needs keeping across the season) settles it in 2027.

## 7. Dropped, and open

- Dropped: te_rain_prop (fails); wr_wet_prop, wr_rain_prop, wr_wet_step (level or worse on their rows); qb_rain
  (worse); def_wet and k_rain (level, no gap to begin with); every snow form (too few rows).
- Open, registered first when run: rain in the Blend's WR and TE median-regression member × expected targets
  (section 5); the three-hour rain once the backfill finishes (does the game's rain beat the kickoff hour?);
  catch rate as a Base input for expected receptions in 1+ mm; QB in 1+ mm (−1.29, z −1.0; 2026 −4.23 on 24 rows);
  snow as its own event at season end; forecast skill from a season of logged forecasts.
