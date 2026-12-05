## Phase 2 job 3 (Champion parity and row universe)
- **Status:** in progress (5 Dec 2026). `scripts/fsg/champ.py` written; T6 on the cache passes for 2020-26 (max abs difference 0.0, key sets equal). Remaining: offline tests and fixtures, Week 1 counts on real facts.
- **Resume:** `cd /home/user/nfl_fantasy/.claude/worktrees/fj3 && git pull -q origin claude/foundation-p2-j3`; T6: `python3 scripts/fsg/champ.py parity 2020-2026 --out <scratch>/parity.jsonl` (per-season lines; finished seasons skipped on restart).
