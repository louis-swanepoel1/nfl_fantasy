### What a passing table would need beyond the constant (not done here)

- **sim, d = 0.9.** The table [0.1917, 0.1725, 0.1553, 0.1397, 0.1258, 0.1132, 0.1019] in `sim.SEASON_SHARE` (behind a switch) is not enough: `data/sim_params.json` is a fit under today's table and must be refitted (`python scripts/sim_fit.py params`), then `data/range_params.json` (`research_ranges.py prep`, `params`), which is a live change to every card range, the odds, trades and the auto-sub range. The served settings (spread per position, `lineup_dnp_factor`, `corr_scale`; owner, 23 Dec "Switch on (Recommended)" and 24 Dec "Switch all five on (Recommended)": both files stay as on main) were tuned under today's table and would be re-tuned on the new fit. The same table moves `sim_fit.corr_fit`, which is unscored here (needs the win-odds Brier).
- **Read before deciding.** (a) The gain is 0.004 pinball points (0.19%); it is consistent (five of six seasons positive, 2021 z −1.33), not large. (b) Coverage moves away from 0.80: 0.8307 → 0.8405 as fitted and 0.8015 → 0.8107 under the served spread, so the spread would need re-deriving with it. (c) The plateau is 0.8–1.0 and under the served spread R lands on the edge 1.0: the data say "flatter than today", not "0.9" sharply. (d) The ramp, a diagnostic that cannot adopt, beats every d (+0.29%, z +6.43): what the fit wants is a smaller share for a young current season and flatter past seasons, which a one-parameter decay only half gives. (e) 2026 is scored through Week 12.
- **keepers, def_absences.** Nothing to wire. Keepers: rerun `side_fits.py keepers` where Sleeper is reachable (the registered rows and the league-draft subset), with d = 1.1 impossible, so an edge pick at 1.0 means "seasons equal" and stays a stands under the rule; the off-season refit is the natural place. def_absences: a served reader first (`qb_proj.ABS_EXP` above 0, or the QB card's factors graded), then that reader's loss.

### Other readers of the season table, not scored here

| reader | what it weights | the loss it would need |
|---|---|---|
| `kdef.py` (`season_share`, lines 164, 232) | kicker and defense rates by season | K and DEF MAE, rolling origin (`kdef_eval.py`), team-game SE |
| `features.py` (lines 183, 386) | season-weighted player and team rates that feed the rows | Base MAE on rows rebuilt from raw (a full check: it changes inputs) |
| `model.py` line 699 (wls weights) and 844 (points per touch) | the wls fits and points per touch | Base MAE on rebuilt rows, per position |
| `bid_value.py` (own copy, lines 571–604) | league bid history by season | winning-bid error on held-out seasons' claims (log FAAB), clustered by player |
| `fit_script_adj.py` line 138 | the game-script layer's rows | the layer's MAE gain, rolling origin |
| `def_components.py` (`DATA_POLICY`, own copy, line 628) | the DEF component model's training rows | DEF component MAE (`def_components_eval.py`): the loss this registration attached to def_absences |
| `matrix.py`, `calibrate.py` | the matrix fit (ramp) | out of scope: `reports/season_weighting.md` |
| `returns.py` line 477, `returns_fit.py` line 242 | the return curves' and role-after-return rows by season | the return fits' own tests: chance-of-playing Brier and week / later-week MAE (`returns_fit.py` verdicts), clustered by player |
| `waivers.py` line 478 | similar past pickups by season (closeness × season share) | error of the predicted pickup outcome on held-out seasons, clustered by player |
| evaluators (`kdef_eval`, `qb_context_eval`, `qb_proj_eval`, `def_components_eval`, `prospect_eval`, `research_prospect_profile`) | their own refits | each follows the fit it evaluates |

`protocol.SEASON_SHARE` (how seasons pool in scoring) is a different thing and was not touched.
