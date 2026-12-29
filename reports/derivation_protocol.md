# Derivation protocol: how a constant is derived (owner, 23 Dec 2026)

> Owner: "on all jobs where "no change was needed" for a metric - re-do the research. Our thumb sucking value
> can't be what we use. It must be derived from data. I think the test groups are too massive and should be done
> better. You need to write the scope better."

Every brief for a constant names this file. A job that only shows "today's value is within noise" has not derived
anything.

## 1. The derived value
- **The value is read from data, never from today's setting.** Report three readings:
  - the nested walk-forward pick (each season scored at the value chosen on the seasons before it; the value 2021–25
    picks is the one proposed for 2026);
  - the pooled optimum with a bootstrap interval (resample team-games or team-seasons);
  - on a flat curve, the plateau centre: the median of all grid values within 1 SE of the best.
- Today's value is only the control (it scores exactly 0). Say where it sits in the interval, but never call it the
  derived value because it is inside the noise.

## 2. Smaller, sharper test groups
- **Segment before pooling.** Test each constant within its natural cells:
  - position;
  - horizon (this week, next week, later);
  - week bands (1–6, 7–12, 13–17);
  - starters (top 24 at the position, or the board's lineup) against the rest;
  - the event the constant is about (QB change, bye cover, contested claim and so on).
- **Keep a separate value only where the cells differ.** A cell gets its own value only if its optimum differs from
  the pooled one by more than 2 SE of the difference (state the interaction test). Otherwise use one pooled value and
  say so.
- **Minimum cell size, stated up front:** about 300 player-weeks, or about 30 team-seasons for league-level
  decisions. A smaller cell borrows the pooled value and is named as thin.

## 3. Grids
- At least 7 points; extend past either edge until the curve falls, then refine around the optimum at half the step.
- A grid edge is never the answer: extend it.

## 4. Objectives
- **Use the quantity the constant decides:**
  - model inputs: served MAE (plus Base MAE where only Base reads it);
  - lineup and close-call constants: pick-right (`protocol.pick_right`: close pairs from the control's numbers,
    every arm on the same pairs) and win points;
  - waiver, bid and drop constants: realised net points or the owner's goals (`config.json` goals, through
    league_sim/stakes), counting every cost (FAAB at its measured point value, the drop's later value, the roster
    spot);
  - odds: Brier score and log loss.
- **Report both accuracy measures where both apply:** MAE and pick-right.

## 5. Adoption
- **The derived value replaces today's when it passes the sound path:** pooled and targeted-row z both ≥ −1 and
  the season check (`protocol.season_guard`, rule `season-guard-r3-2026-12-25`, owner 25 Dec 2026): no season, 2026
  included, clearly worse (z < −2), or exactly one, which is remembered by a season guard, not a veto (adopted with a
  `data/season_guard.json` entry naming that season and its z); two or more block, and so does the latest complete
  season when a cause is measured. The same bar as any sound-path change; no season count on this path. Earlier
  wording: `reports/rules_detail.md`, "Replaced 25 Dec 2026: the season check". It is wired behind a switch, OFF, with an offline test (numpy
  hidden) in `OFFLINE_TESTS`. The chief of staff batches the switch-ons for the owner.
- **Anything that changes Blend inputs** says so, because it needs a `FIELDS_VERSION` bump and a `blend-train`
  rebuild, which the owner approves.

## 6. "Not derivable"
- Allowed only when the data cannot replay the decision. Then name the logging or data that would make it
  derivable, and propose that logging as a job.

## 7. Hygiene
- Pre-register with `protocol.Registry` before any score. The control scores 0; report every variant run.
- A derivation that refits trees or boosted models registers 3 seeds (`Registry.register(..., refits=True)`, `protocol.DEFAULT_SEEDS`), merges them with `protocol.seed_merge` and reports the spread beside each season's z; a season blocks only below z −2 on every seed (owner, 27 Dec 2026: "Build both (Recommended)").
- Every new pick-right figure uses `protocol.pick_right`: close pairs set once from the control's numbers, every arm scored on that identical set (owner, 29 Dec 2026: "One version + re-check (Recommended)"); a figure from per-arm close sets is not evidence.
- Research jobs don't edit `BACKLOG.md` or `reports/constants_inventory.md`; the chief of staff integrates. Commit
  after every step; never push.
