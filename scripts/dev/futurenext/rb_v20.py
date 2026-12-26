"""RB week +1 values on own_model FIELDS_VERSION 20 for test A of reports/future_next_week.md (offline; numpy,
LightGBM). Scores nothing; it only makes the values score_a.py reads.

The stored frame values (.cache/futuremodel/fm_RB_*.json) were made on a version-19 tree. Version 20 (the RB share
split by games, reports/rb_split_on.md) changed two RB matrix columns only, `vol` and `vacated` (checked column by
column between the two matrix stores: 1,811 store columns and 60 champion columns, nothing else differs), plus the
champion's own number. Both are champion ("legacy") columns, and review.regame takes every champion column of a
next-week row from week w0's MATRIX row. So a version-20 week +1 frame needs no new row build:

    code + matrices   V20_TREE: the scratch arm H+RB of reports/rb_split_on.md (code 438a9a21, FIELDS_VERSION 20,
                      its own .cache/blend/mat), the arm the shipped exports were fitted in
    next-week rows    the version-19 tree's .cache/champcheck/later/next_<s>_<w>.json.gz: store columns and week
                      +1's game, both version-free; their champion columns are overwritten by regame
    kept columns      `gap0` of the existing .cache/futuremodel/rows/fut_<s>_<w>.json.gz (week w0's store values of
                      the three kept columns), as the frame used; the week +2..+5 rows in those files are NOT read
                      (their champion columns are version 19), so only h = 1, the neutral game and his own row are
                      made here
    own_model's own   the version-19 caches (for the control's 0.30 share in weeks +2..+5, identical on both sides
                      of test A; a stated stand-in: own_model's own RB numbers were not re-made on version 20)

It runs scripts/dev/futuremodel/frame.py's `score` unchanged, with its paths pointed as above.
Output: .cache/futurenext/v20/fm_RB_<season>.json (same keys as the frame's; `old` is the VERSION-19 number, kept
only to show how far version 20 moved it; score_a.py reads N / neu / L_* for the version-20 control).

    python scripts/dev/futurenext/rb_v20.py 2021,2022
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
V19 = Path(os.environ.get("V19_TREE", "/home/user/nfl_fantasy/.claude/worktrees/basecheap"))
V20 = Path(os.environ.get("V20_TREE", "/tmp/claude-0/s/411218860976/scratchpad/splitrebuild/arms/HRB"))
os.environ["BLEND_TREE"] = str(V20)
sys.path.insert(0, str(HERE.parents[1] / "futuremodel"))
import frame as FR  # noqa: E402


def main():
    import own_model
    assert own_model.FIELDS_VERSION == 20, own_model.FIELDS_VERSION
    FR.OLD = V19 / ".cache" / "blend_recheck"
    FR.NEXT = V19 / ".cache" / "champcheck" / "later"
    FR.ROWS = ROOT / ".cache" / "futuremodel" / "rows"
    FR.OUT = ROOT / ".cache" / "futurenext" / "v20"
    gz = FR._gz

    def gz_no_future(path):                 # the week +2..+5 rows are version 19: never scored here
        d = gz(path)
        if isinstance(d, dict) and "gap0" in d and "h" in d:
            d["h"] = {}
        return d
    FR._gz = gz_no_future
    tree, FR.TREE = FR.TREE, V19            # own_values() reads TREE's caches
    own = FR.own_values()
    FR.TREE = tree
    FR.own_values = lambda: own
    FR.score("RB", tuple(int(x) for x in sys.argv[1].split(",")))


if __name__ == "__main__":
    main()
