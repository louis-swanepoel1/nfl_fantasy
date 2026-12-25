"""RB first game: the registered shift on the served RB number for the promoted back's first game without a key back,
behind a switch that is OFF. `ON` names what is switched on (empty: every number is returned exactly as served, the
control). A switch changes only on the owner's word. Standard library, import-free.

What it is: on this week's served (Blend) RB number of a team's top-1 back present (by prior carry share, the
team's last four games), in the FIRST game a back holding 40%+ of the team's carries is ruled out (he played the
team's previous game; ruled out or gone, never a teammate only in doubt: spikes.key_mate_out's rule),
    served' = max(served + SHIFT, 0).
Every other row, next week, later weeks and rest of season are untouched (the effect is one game).

Evidence: reports/research_rb_first_game.md (verdict and the "Wired, switch OFF" section), every number
reports/research_rb_first_game.json (variants.net_median_k20, verdicts); registry reports/registry/rb_first_game.jsonl
(idea rb_first_game_shift, primary net_median_k20, registered before any shift was estimated; binding definitions in
scripts/dev/rbfirst/reg.py). SHIFT = d for 2027 by the registered recipe on all of 2021-26: n/(n+20) x [median(actual
- served on the targeted rows) - median(actual - served on no-sign top-1 RB rows)], n 97, K 20 fixed. Adopted on the
sound path only (protocol.verdict: all RB rows MAE gain +0.00133 a row, z +1.04, +0.03% of the error; targeted rows
+0.111, z +1.07, n 97; close-pair pick-right +0.07 points, z +1.20; 6 of 6 seasons won or tied; no season below
z -2). 2-SE and small-win both fail: the gain is inside noise.

Live definition (model.rb_first_inputs): the research's event came from the pack's before-kickoff classes; the
live rule reads the one status rule (ruled out, Doubtful, gone) and "played the team's previous game" from the stat
lines. The pack and the matrix's a_mate_out_new_csh agree on 58 of 97 rows, so round 2 scored the recipe on the rows
the live rule itself picks, point in time, 2021-26 (idea rb_first_game_live, primary live_net_median_k20, registered
before any row was built; reports/research_rb_first_game_live.json; the report's "Round 2: the live rule"): 91 rows,
87 of them among the pack's 97. All RB rows MAE gain +0.00032 a row (z +0.22, +0.007% of the error); targeted rows
+0.035 (z +0.28); close-pair pick-right +0.06 points (z +1.06). By the reading fixed before the result (pooled z
under 1): THE LIVE RULE HAS NO MEASURABLE GAIN. The switch stays OFF; the wiring stays.

Switching on is a post-model shift on the served number (no FIELDS_VERSION bump, no blend-train rebuild). The
first-game term as a Blend input would change Blend inputs: owner's approval and a training rebuild.
"""

ON = frozenset()

SHIFT = 1.5888            # d for 2027, the registered recipe on all of 2021-26 (variants.net_median_k20.d_2027)
KEY_SHARE = 0.40          # = spikes.KEY_SHARE["RB"] = blend_model.TRIG_KEY_CSH (a test pins all three)
MARK = "rb_first"         # the values entry's record of the shift (the ledger's; never a page field)


def is_on() -> bool:
    return "RB_FIRST_GAME" in ON


def applies(pos, top1_present, out_share_new) -> bool:
    """A targeted row: an RB, his team's top-1 back present by prior carry share, and a back with KEY_SHARE+ of the
    team's carries ruled out who played the team's previous game (out_share_new: that share, else 0 or None)."""
    return pos == "RB" and bool(top1_present) and out_share_new is not None and out_share_new >= KEY_SHARE


def shift(served, pos, top1_present, out_share_new):
    """The served number, shifted on a targeted row when the switch is on; else the served object exactly."""
    if not is_on() or not applies(pos, top1_present, out_share_new):
        return served
    return max(served + SHIFT, 0.0)
