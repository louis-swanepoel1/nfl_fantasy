# Replaced wording, branch claude/delivery-on (29 Dec 2026)

Job 7's derived delivery settings switched on (owner, 29 Dec 2026: "Switch on anyway"), `delivery.TABLE` refitted to 15 horizons.

## From .claude/rules/injuries.md

  - **Later weeks are counted at what players deliver** (`scripts/delivery.py`, `waivers.delivered` after `absence_ros`): 0.919, 0.896, 0.875, 0.854, then 0.847 from five weeks out (QB/RB/WR/TE/K; DEF full; this week never). Never on an absence-priced card, never under `p_back`. Delivered: `ros.weekly`, `value`, `playoff_avg`; beside them `ros.weekly_if_plays`, `ros.delivery`, `value_if_plays`, `playoff_avg_if_plays`. Importance sims draw misses from the same table (`bid_value._hazard`, `waivers.sim_weeks`). The page shows if-plays per week: every shown rest-of-season week reads `players[].ros.value_if_plays` (`rosWk`: lineup row, Waivers K/DEF "Yours", drop lines; a spare K/DEF shows "spare"); gains, costs and bids stay delivered (audit row 7). (d: Model › Later weeks are counted at what players deliver)
