# Review: a newly signed kicker is his team's kicker (15 Dec 2026)

Independent review of `claude/new-kicker` (e01a1d4, 1e0a0dd; report `reports/new_kicker_fix.md`).

## Verdict

**Adopt after the fix commit below.** The rule is general, point-in-time safe and deterministic. Two
blocking findings (a team's game counted twice at the incumbent's rate) are fixed with tests. The
build report's diagnosis of the KC case is wrong (see 3): the fix is right in general but does not
change Tucker's number this week.

## 1. Rule correctness

- **Blocking, fixed: depth-chart first beside a kicking fill-in.** `team_kickers` counts every recent
  kicker plus every depth-chart first. A starter back from a reserve list (depth 1, no recent kick)
  while the fill-in who kicked the last games is still on the roster (or a stale Sleeper depth chart)
  gave both kickers a row at the incumbent's rate (0.965 each) in `matrix.week_rows`: the team's game
  counted about twice. Fix: `kdef.newcomers` flags as newly signed only a counted kicker whose team has
  no counted kicker who kicked for it recently; the other keeps the learned "displaced" rate (0.14),
  as any kicker who didn't kick his team's latest game. The pool (`waivers.kdef_pool`) still admits
  both, which is harmless (each is valued at his own chance). Test: `Newcomers.test_depth_first_beside_a_kicking_fill_in_is_not`; making `newcomers` ignore the team's kicking candidate fails it.
- **Blocking, fixed: a kicker who moved or was released kept his old team's row.** `week_rows` keeps a
  row for every kicker with a stat line in the last 3 weeks on that line's team. A kicker Sleeper now
  lists elsewhere or as a free agent, who had kicked his old team's latest game, read "incumbent" there
  (0.965) while the old team's new signing also counted (newcomer, 0.965). Fix: live, `kdef.gone_from`
  (Sleeper's team differs, via `sources.nflverse_team`, or none) makes his old-team row 0, beside the
  ruled-out rule; if he counts for his new team, `team_kickers` gives him that row as before. Unknown to
  Sleeper reads no evidence. Test: `MatrixRows.test_a_kicker_listed_elsewhere_or_released_is_gone`
  (incl. LAR/LA) plus the source check. Live today: no kicker is listed away from his last team.
- A healthy kicking starter's backup never counts (unless Sleeper lists him depth 1; then the item above
  keeps him displaced). Ties: depth first, latest kick for the team, Sleeper id; `sorted` over the dict:
  order-free. Status reads `status.player_out_now` (Sleeper's two fields) for candidates and
  `status.is_out_now` on the merged report for the row's chance: both `scripts/status.py`.
- Live check on today's Sleeper players and 2026 stats (Week 15): 32 teams, no newcomer, no moved kicker.
  LA counts McManus and Karty (Karty has stat lines with no kicks, weeks 8–14: `kick_weeks` reads any K
  stat line as a kick). Pre-existing (the old pool rule admitted him too) and his row reads "displaced";
  **open, minor**: `kick_weeks` could require a try (FG or PAT) so a kickoff-only line isn't a kick.

## 2. Ruled out → chance 0

- Live K rows only (`live and ...`); history, replays and training rows (`live=False`) are unchanged, and
  so is `KickerModel`'s learned rate. DEF rows (always 1.0) and other positions are untouched.
- What it moves: a kicker Out/IR/etc. on the merged report now reads 0 instead of `p_active` (0.965 if he
  kicked the latest game, 0.14 if not). Lineup, odds, auto-subs and the K card all read `p_play`, so an
  Out kicker is no longer started or counted; a starter K ruled out now shows as out, which matches the
  one status rule ("ruled out: chance 0"). KC this week: Butker 0.14 → 0.
- Hurt-pending: kickers are not in the hurt family (`matrix.hurt_this_week` serves SKILL and QB only), so
  `model.hurt_pending` never held for a K before or after. Consequence: a kicker Sleeper marks Out after
  his game, before the report rules, now reads 0 (before: ~0.97). Consistent with "a status always
  counts"; kickers are rarely listed. Not a finding.
- Doubtful kickers keep `p_active` (Doubtful is not ruled out), as before.

## 3. Newcomer valuation (KC case)

- **The build report's cause is wrong for KC.** nflverse's 2026 weekly stats (last modified 15 Dec 05:32
  UTC) have Tucker kicking for KC in Weeks 13 and 14 (3 and 2 FG); `ctx.cur.rows` holds both weeks and
  `kicker_status` reads him "incumbent". So on `origin/main` he already was in the K pool and had a matrix
  row at 0.965. The fix doesn't change his number; it only moves Butker's 0.14 to 0 (KC no longer counted
  1.14 times). The owner's Bates-over-Tucker answer is the K model's valuation, not a missing row.
- Tucker's 7.51 healthy (Base model) vs `km.project` 8.6: the served K model reads `om_k_ppa` (team
  distance mix, his make skill over the curve shrunk, half his own 50+ share) and `om_k_imp2`. Nothing in
  it penalises a newcomer: the team mix is the team's, a season with no kicks (his 2025) adds nothing
  rather than zeros, and the skill shrinks toward the league curve with less evidence. A long-leg kicker
  (Bates) gains on the 50+ share under distance-weighted scoring. No systematic reason found; no hand
  tuning. A test of a newcomer term would need the adoption rules (few cases a season).

## 4. Tests and gate

- `tests/test_new_kicker.py`: 13 tests (4 added by this review), OK; listed in `board.yml`'s
  `OFFLINE_TESTS`.
- Breaking checks: the pool rule (build report) and `kdef.newcomers` (this review) each fail a test when
  reverted. The matrix wiring is still a source check (as the other `week_rows` tests), not a behavioural
  test: **open, minor**.
- Offline gate with numpy hidden (`scripts/dev/gate.py --no-numpy`, 109 modules): 3130 tests OK (79 skipped).
