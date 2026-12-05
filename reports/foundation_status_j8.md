## Phase 2 job 8 (Availability, news and room structure)
- **Status:** in progress (5 Dec 2026). Files: `scripts/fsg/avail.py` (group `avail`), `tests/test_fs_avail.py`.
- **Done:** the group (8 families, see the module docstring); tests: T1/T2 on a synthetic league, own-week roster
  unreachable, mid-week line never final, status table is status.py's, hand values (back from two missed games, a
  teammate out with 25% of the targets, a depth demotion), prefixes, no duplicate or empty columns. 14 tests OK.
- **Remaining:** numpy-hidden run with the other fs suites; the deliberate break; the real 2025 run; final numbers.
- **Resume:** `cd /home/user/nfl_fantasy/.claude/worktrees/fj8 && git pull -q origin claude/foundation-p2-j8 &&
  python3 -m unittest tests.test_fs_avail -v`.
