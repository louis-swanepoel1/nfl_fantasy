# Foundation rebuild: brief (written 5 Dec 2026, starts on the owner's go)

The owner, 5 Dec 2026: "Our model must be great. We must use data and not exclude a thing based on a test or little evidence. It only means we need the weighting or allocation of certain dimensions/metrics to be better." Later the same day: "With the rebuild starting later, I believe we should also review what model we are using. We spoke about actuarial and data science models and possibly others too. Let's incorporate a review/new selection. We want to build the best one."

Owner's choices (option cards, 5 Dec):
- **Best accuracy wins.** Any model type may become the live model. Trees and blends are exported as data and run on the standard library. The page shows no weights either way.
- **Families in the bake-off:** actuarial, hierarchical/Bayesian, machine learning, ensembles/stacking (all four).
- **Defensive scheme inputs** go in the feature store (BACKLOG §3, "Owner, 5 Dec 2026 (early hours)").
- **WR player effect (pe30)** is weighed here, not switched on by itself.
- **Checkpoints:** "Remember checkpoints since limits will be hit today and going forward."

## Goal
One model per position (QB, RB, WR, TE; K and DEF in a later phase) that minimises error on the fantasy points actually scored (MAE, median at QB/RB/WR/TE). It is built on every dated metric we have, with weights learned rather than inputs dropped by hand, and judged as a whole against the current champion (`scripts/own_model.py`) and Sleeper's projection.

## What is already known (don't redo, re-test on the new inputs)
- `reports/research_model_types.md` (3 Dec): on today's inputs, every heavier type lost as the main model; a plain blend gained +0.44%; role information is worth far more than model type. That was on our hand-picked inputs. The question now is whether it holds on the full feature store.
- `reports/research_model_structure.md`, `reports/research_median_fit.md`: fitting the median directly gains about +0.3%.
- `reports/remove_expert_ranks.md`: expert ranks are out for good (owner). No phase may use them, directly or as a target.

## Phases (each a fresh agent; one checkpoint per step)
1. **Inventory and design** (Fable). List every metric we hold or can get free and dated (`data/`, `.cache/`, nflverse incl. participation coverage types, PFR, ffopportunity, schedules/lines, injuries, rosters, snaps, play-by-play rates, coordinators). For each: source, first season, the date it is known, and the leak risk. Design the feature store schema and the bake-off protocol. Deliverable: `reports/foundation_design.md`. No code beyond probes.
2. **Feature store** (Opus build + Opus review). `scripts/features_store.py`: one row per player-week, every metric point-in-time, with tests that a deliberately leaked feature fails.
3. **Model bake-off** (Fable). On identical rows, rolling origin 2021–26, paired SEs clustered by team-game, every variant named before it runs and every result reported:
   - *Actuarial:* GLM with Tweedie or frequency × severity (opportunities × points per opportunity, TDs separate), Bühlmann credibility for player levels, quantile regression for the median.
   - *Hierarchical / Bayesian:* partial pooling by player, team, position and coordinator; a state-space (Kalman) level for form, so hot and cold spells last only as long as the data shows.
   - *Machine learning:* boosted trees (median loss), forests, small neural nets.
   - *Regularised linear:* ridge / elastic net on the full store (today's skeleton on the new inputs).
   - *Ensembles:* stacking or a learned blend of the best of each family, with weights fitted on inner folds only.
   - Tuning on inner splits of training rows only, never on test rows.
   Deliverable: `reports/foundation_bakeoff.md`, the winner per position and the evidence.
4. **Champion check** (Opus). The winner rebuilt end to end against the champion: the adoption paths in CLAUDE.md, event subsets, the player-season view and a live replay. The owner decides adoption.
5. **Wire in** (Opus build + review). Export the winner so it runs on the standard library; the ledger keeps its explanation privately; the page is unchanged.

## Checkpoints (every phase, every agent)
- Work on a branch `claude/foundation-pN` in its own worktree. Commit after every step, and push the branch after every commit (no PR, so no CI runs).
- Keep `reports/foundation_status.md` current: what is done, the last commit, the next step and the exact command to resume. A new agent must be able to continue from that file alone if the session or the usage limit ends mid-phase.
- Long runs write partial results to disk as they go (per position, per season) and skip work already on disk when restarted.
- Pauses come between phases. The owner says "pause" to stop; finished work is kept.
