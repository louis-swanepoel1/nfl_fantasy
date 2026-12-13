# Free-agent check: the free agents Sleeper projects highest

Owner, 13 Dec 2026 (scope: top 5 at FLEX only): "When looking at players who are available and sorting by projected for the week, those
players are normally a good waiver (Sampson this week. Woody Marks also jumped as soon as Montgomery went to
IR). Maybe we can use that to trigger something for our waiver page and see if we also suggest them or not
and why."

## What it is
A benchmark check, not an input. Sleeper's projection never feeds our numbers. The check reads the projection
the build already holds (`ctx.matrix_values[pid]["sleeper"]`, no new network call), takes the five unrostered
FLEX-eligible players (positions read from the league's `roster_positions` through `lineup.py`'s slot rules;
QB, K and DEF are left out, owner 13 Dec: general waivers already pick them up) with the highest one for the coming week, and says for each whether our Waivers page lists him.

## Where
- `scripts/fa_check.py`: `build` -> `board.waivers.fa_check = [{name, pos, team, ours_listed, reason}]`.
  Called in `model.build_board` right after `waivers.build`, in its own try/except (a failure adds
  "Free-agent check unavailable" to the page's warnings). Empty without Sleeper projections or a waivers block.
- "On our list" means he is in `targets`, `second_look` or `spikes`.
- Reason, the first that applies: can't play for me this week (bye, kicked off, no claim lands before his game:
  `waivers.helps_this_week`); no gain over the player I'd drop (our rest-of-season value against my weakest
  non-IR player at his position); we have him lower (Sleeper at least 1 point above our number); his
  position's starter on his team is only Questionable (the backup case); no projection of ours; else "adds too
  little to your lineup".
- Page: a folded "Free agents Sleeper projects highest at FLEX this week" list in How this works, after the accuracy
  benchmark. Name, position, team, then "on your list" or the reason. No Sleeper number on a row.

## Tests
- `tests/test_fa_check.py` (in the offline list in `board.yml`): listed reads "on your list", each reason in its
  case and in order, top five, no number in a row, missing data gives an empty list, a broken rule fails.
- `tests/test_page.py`: the list shows in How this works only; an empty list draws nothing; breaks that must fail
  the smoke test: the list on another view, missing from How this works, a number on a row.
- `tests/smoke.mjs`: the list exists once, inside `#about`, with every board row, rows under 140 characters and
  without points. The existing ban on Sleeper numbers outside How this works still holds.

## Limits
A bye or a late claim is judged by the same helpers as the K/DEF streams. "No gain over my drop" uses a
position-level floor, not the simulated lineup gain the Waivers rows use, so a free agent the full simulation
would reject for a subtler reason reads "adds too little to your lineup".
