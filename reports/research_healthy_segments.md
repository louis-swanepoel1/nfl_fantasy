# Healthy segments: a player's usage when healthy vs when he plays hurt (research, 7 Dec 2026)

(Draft: registry written before any candidate was scored. Results follow below once run.)

## Registry (written before scoring)

Labels (`scripts/research_healthy.py`, point-in-time: a game's label reads only that week's final report and earlier
weeks' reports):
- `pit`: listed with an injury (not rest, personal or coach) and a game status (Questionable/Doubtful) or a limited or
  did-not-practise line.
- `pit_any`: any injury listing, full-practice lines included.
- `pit_carry`: `pit`, or a `pit` listing in either of his team's two previous game weeks.
- `expost` (measurement only): snap share under 0.6 x his median in his other games, then listed or missing the next game.

Candidate inputs for a row (season s, week w): his games of season s before week w; usage share = target share (WR/TE),
opportunity share (carries + targets over the team's, RB). `gap_h` = clip(share in healthy games / share in all games − 1,
−0.5, 1) when he has 2+ healthy and 1+ hurt games (else 0); `gap_u` the same for hurt games (2+ hurt games); `gap_h4`
over his last 4 healthy games; `lh` = 1 unless this week's final report lists him hurt; level = the position's
`common2.LEVEL` (WR/RB `om_xpts_cq`, TE `om_xpts_q`).

Variants (L2 block refits on blendfix2's schedule; M1 untouched; carried onto main's served number by the recipe's L2
weight, then served as live):

| # | Variant | Columns added to L2 |
|---|---|---|
| H0 | control | none: must reproduce blendfix2's base refit (WR `combo_WR`, TE `combo_TE2`, RB `base`) |
| H1 | `hs` | `hs_x` = lh × gap_h × level |
| H2 | `hs_hu` | `hs_x` + `hu_x` = (1 − lh) × gap_u × level |
| H3 | `raw` | gap_h, gap_u, lh, n_hurt8 (hurt games in his last 8 this season) |
| H4 | `carry` | `hsc_x`: H1 on the `pit_carry` label |
| H5 | `hs_free` | H1 at λ/100 |
| H6 | `hs4` | `hs4_x` = lh × gap_h4 × level |

Order: WR all; RB and TE H1, H2, H4, H5 (H3/H6 only if WR shows a gain). Targeted rows: (a) 2+ `pit` games in his last 8
this season; (b) this week likely healthy (`lh` 1) and his last game was a `pit` game. Adoption: CLAUDE.md
(2-SE path; sound path with pooled, 2026 and targeted-rows z ≥ −1).

Added before scoring (7 Dec, after the labels showed McConkey's best 2026 game, Week 11, 38% share, was played while
listed Questionable, and his low-snap Weeks 1 and 6 were unlisted):

| H7 | `full` | `fl_x` = lh × gap_full × level; gap_full = clip(share in his past games at 70%+ snaps / share in all − 1) with 2+ such games and 1+ other (each past game's snaps are published before the row's kickoff, so the row stays point-in-time; the game's label is not) |
