# Return ramp: do players keep climbing after an absence? (1 Dec 2026)

Owner, 1 Dec, on Etienne: "Remember Etienne was out, and workload has been increasing since he's been back... I believe he will continue improving into full fitness. That might be something the model is missing."

`scripts/research_return_ramp.py` → `reports/research_return_ramp.json`. 2020–26, RB/WR/TE. A return episode is an absence of 1+ team games inside a season; return game k is his k-th game back. His level is his last 4 games before the absence. own_model is walked rolling origin 2021–26, on identical rows and columns, against itself (the control scores 0 ± 0).

## What the data says

Usage in return game k against the pre-absence level (medians; the means are pulled up by tiny pre-absence levels):

| RB | game 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| snap share | 0.90 | 1.02 | 1.06 | 1.17 | 1.16 |
| share of RB carries | 0.83 | 0.99 | 0.98 | 1.09 | 1.05 |
| own_model error (actual − ours), mean | +0.81 | +1.20 | +0.63 | +0.77 | +1.11 |
| own_model error, median | −0.00 | −0.08 | −0.11 | −0.22 | −0.32 |
| rows | 696 | 408 | 295 | 227 | 177 |

On all RB rows, own_model's mean error is +1.28, because we publish the median. WR and TE follow the same pattern (`describe` in the JSON).

- **The dip is the first game back.** A back's carry share is 83% of his old level in game 1 and back to it from game 2. Games 4–5 sit a little above, but only the backs who stayed healthy reach them.
- **Our projection doesn't under-rate returners in games 2–5.** The mean error is at or under the all-rows level, and the median error is slightly negative, so we're a touch high if anything.

## Tested as inputs (return games 2–5; game 1 is `om_back` / `nw_r_inj`'s)

| Variant (all three positions) | RB | WR | TE |
|---|---|---|---|
| pre-absence share gap | −0.06% (z −1.4) | −0.04% | −0.03% |
| snap gap | −0.07% (z −1.3) | +0.01% | −0.17% (z −2.0) |
| share + snap gap | −0.08% | −0.05% | −0.12% |
| gaps ÷ games since return | −0.13% (z −2.1) | −0.02% | −0.08% |
| gaps + gaps ÷ games since | −0.13% (z −2.0) | −0.05% | −0.21% |
| points gap (pre-absence points − last 2) | −0.11% (z −2.9) | −0.02% | −0.05% |
| flag + games since return | −0.11% (z −1.9) | +0.03% | +0.18% (z 2.1) |

- **None adopted.** Every variant is worse at RB, the position the owner asked about.
- `own_model.adopt_verdict`'s sound path accepts several WR/TE variants, but some of those are negative, and 21 tests were run. The best (TE "flag + games since", +0.18%, z 2.1) is under the 0.5% floor and expected by chance among 21. It's a TE challenger candidate, not a change.

## Etienne (NO, Week 12 board)

- Carries since his return: 8, then 14, then 15 (Week 12). As a share of NO's RB carries that's 0.47, 0.88 and 0.71, against 0.44–0.48 before his absence. His carries are already at (above) his old level.
- His snap share is lower (0.33 and 0.44, against 0.54–0.59 in Weeks 1–2). Our model reads that as a decline: `om_b_snap_step` costs −0.87 points.
- The ramp inputs above are what would correct it, and they don't help out of sample.
- His value this week: 8.1 (median), 9.5 (mean). Sleeper has 13.3; experts rank him RB29 this week, RB32 rest of season.

## What would settle it

The written news the ledger now records (`news_text`, "limited", "workload" phrases) gives a dated signal for an eased-in returner. Test it once about 24 weeks are recorded (`reports/research_news_text.md`).
