# Review: WR long-view penalty (gap-wr, K3)

Independent review of `claude/gap-wr` at 0df4733 (commits 046a416, c53784d, 0df4733) against origin/main 31c027f.
7 Dec 2026. Scratch: `scripts/dev/wrwhy/review/colguard_longview.py`.

**Verdict: code is sound and ready to merge, with one ordering rule for the `blend-train` push.** No blocker in the code.
The ordering rule matters: if the three WR files reach `blend-train` before this branch is on main, Tuesday's job
trains wrong without saying so (case c). The gain is level, not a measured improvement. It passes the sound path, and
the write-up should say "level" plainly.

## 1. Training safety (Tuesday 8 Dec 13:17 UTC, graded week 13, fit as of W14)

Each case was run on a scratch copy of the `blend-train` store at e4fbcd8. The "pushed" store has the three files
swapped in (`wf/WR.json.gz` c922caab…, `models/blend_WR/L2.json` e9fc6149…, `export.json` 5d775525…). Main's code is
`git archive origin/main`. Every case ran `train_weekly.py preflight STORE --season 2026 --week 13`.

| Case | Code | Store | Preflight | WR | RB / TE |
|---|---|---|---|---|---|
| (a) merged and pushed | branch | pushed | todo=true, WR/RB/TE add [13] | trains on K3 correctly | train |
| (b) merged, not pushed | branch | e4fbcd8 | **refused** (SystemExit naming WR's file and the penalty, with the rebuild fix) | stops loudly | **don't train**: `ready()` stops the whole job (train_weekly.py:393) |
| (c) pushed, not merged | main | pushed | todo=true | **trains wrong, silently** | train |
| control | main | e4fbcd8 | todo=true | as today | train |

- **(a) is exact.** Branch `extend` on a copy of the K3 file reproduced week 2026|12 with `force`: L2 and M1 max
  difference 0, and the week was tagged with the K3 penalty. The K3 export refitted as of 2026 W13 from `wf_k3`
  matches the shipped L2, M1, champ and export.json byte for byte. The RB and TE file tags have no `l2_penalty`, read
  as UNTAGGED, which equals their current penalties. Their new weeks carry the full tag. Verify passes, and the
  overlay keeps main's export on a tie.
- **(b) is loud.** The refusal names the file, the old and new penalties, and `rebuild_wf.py`. Because `ready()`
  loops over all positions, RB and TE skip the week too. Wednesday's 13:17 catch-up recovers once the files are
  pushed. On the live side, the branch's old WR export (W13) ties with main's new one, so main's is kept. The new
  `check_export_penalty` would refuse it anyway.
- **(c) is the hazard.** Main's code reads only `extra` from the tag, so it accepts the K3 file. I ran main's
  `extend` on a copy for 2026|12. It wrote L2 numbers with the old penalty, up to 0.80 points off the K3 series, into
  a file still tagged K3. It tagged the week `{"extra"}` only. M1 was unchanged. Main's `wf_input_problem` returns
  None for the mixed file. Tuesday would then push a W14 WR export fitted with the old penalty, whose mean shift was
  computed on a mixed K3/old series. Board builds would overlay it as newer, because main's `check_export` has no
  penalty check. The branch's code refuses the mixed file later ("1 week(s) were fitted with other L2 penalties …:
  2026|12"), so the mix surfaces only after the merge. Main's code can't be fixed after the fact, so the order is the
  fix.

**Rule for the push:** merge to main first, then push the three files before Tue 13:17 UTC. If they miss that, push
before Wednesday's 13:17 catch-up. If the merge slips, do not push. M1.json, champ.json and every RB/TE file stay as
they are (checked: byte-identical to the store).

## 2. The evaluation

I re-ran `full_check.py` and it reproduces the report exactly:

- **Control and rows:** the control rebuild vs main has max served difference 0.00e+00 on 0 rows, and scores exactly
  0. M1, K3 vs control: max difference 0. The rows are identical, 13,068 in all, 3,050 of them disagreement rows.
- **Method:** the series is rebuilt by `rebuild_wf.py` through `extend`, week by week; it isn't a block refit. It is
  served through `final_eval.served`, and the base re-serve is asserted equal to `final_WR.npy`. SEs are clustered by
  team-game (`score.compare` uses `M.cluster`, which is season-week-game).
- **Untagged = old penalties, proven:**
  - `L2_PENALTY_UNTAGGED` equals main's `train_blend.L2_PENALTY` literally.
  - A TE export refitted as of 2026 W13 with the branch's code (`blendfix2/export2.py`, bt TE file) matches the
    shipped `L2.json`, `M1.json` and `champ.json` byte for byte.
  - `export.json` differs only in `registry_hash`: the feature store's code hash, a log note only (blend_live.py:677).
    It isn't touched by this branch; the shipped TE and RB exports predate the current registry.
- **Verdict:** sound path passes. Pooled +0.03% (z 1.1), 2026 +0.10% (z 1.6), disagreement rows −0.01% (z −0.1),
  disagreement starters −0.01% (z −0.1). 2-SE fails. The 6/6 is the project's tie rule (season z ≥ −1); the raw
  season numbers are 4 positive, plus 2023 at −0.00 and 2024 at −0.01.
- **Honest size: level.**
  - The change is a regularisation setting, picked from eight quick-check candidates and confirmed on the same
    history.
  - The quick check's +0.04% shrank to +0.03% when rebuilt.
  - Top 12 is −0.02%. The case pair flips by 0.07 points, which is noise and not evidence.

## 3. Live

- **Rank drift:** `rankdrift_check.py --season 2026 --week 13` gave RB 108, WR 182 and TE 104 rows with 0 differ,
  max_diff 0. Recipes are WR E4+s, RB E3+s/R3+s and TE R3+s. Kicked-off moved 0, and there were no warnings.
- **Column guard:** the refit export drops `p_age`, `p_den_snap_offense_snaps_l1_n` and `vol` and adds
  `p_ep_tgt_share_c`, `p_fantasy_points_ppr_c` and `p_fantasy_points_ppr_ps`.
  - The replay forced all six long-view columns plus the three dropped ones into the guard, over 74 weeks of 2022–26
    (`scripts/dev/wrwhy/review/colguard_longview.py`, mat2_WR).
  - Clean trips: 0 for every column, with all 74 weeks judged. A ×10 copy tripped 74/74, and so did an all-missing
    copy.
  - These are dense columns, not `DERIVED_X` event columns, so the blendrb replay doesn't apply to them as written.
- **Exports:**
  - WR: M1.json and champ.json are byte-identical to main's. export.json differs only in `member_files.L2`, the
    recipes' `shift`, `guards` and `registry_hash`.
  - RB and TE: data/models is untouched.

## 4. Tests

- **Gate:** `python3 scripts/dev/gate.py --no-numpy`: 2,412 tests OK (66 skipped).
- **No player-specific code.**
- **Mutation runs** (scratch copy; `test_blend_derived`, `test_train_workflow`, `test_blend_extra_train`, plus
  `test_fs_live` for the survivors):

| Mutation | Result |
|---|---|
| WR long-view multiplier 0.01 → 0.1 | fails (3) |
| no file-level penalty check in `wf_input_problem` | fails |
| no week-level penalty check | fails |
| untagged default = current penalties | fails |
| `extend` writes `{"extra"}` only | fails |
| `export_penalty_problem` never refuses | fails |
| `check_export_penalty` dropped from `verify` (train_weekly.py:498) | **survives** |
| `check_export_penalty` dropped from `check_export`/overlay (train_weekly.py:628) | **survives** |
| `fit_l2` stops recording `params.penalty` (train_blend.py:411) | **survives** (verify would then refuse loudly, so not silent) |
| `rebuild_wf.py` writes the old tag | survives (dev tool; the file would then be refused loudly) |

## Findings

**Blockers:** none in the code. The push order in §1 must be followed; case (c) is silent.

**Should-fix:**
1. **Overlay test** (train_weekly.py:628): `overlay` should keep main's export when the branch's export is newer but
   its L2 penalty differs. Build one with `_real_export` and a `{"qd_x": 0.01}` WR penalty. Today the call can be
   removed with no test failing, and this is the check that protects the board in a case (b)/(c) aftermath.
2. **Verify test** (train_weekly.py:498): `step("verify")` refuses an export whose L2 has other penalties. This
   mutation also survives.
3. **Report wording** (reports/research_mcconkey_douglas.md:246, :326, and the proposed CLAUDE.md line):
   - State the result as level ("+0.03%, z 1.1: no measurable gain, not harmful; adopted on the sound path").
   - Don't present the 0.07-point pair flip as support.
   - Add the push-order rule from §1 to the "For blend-train" list at :318.

**Nits:**
- `fit_l2` has no test that it records `params.penalty` (train_blend.py:411).
- `ready()` stops RB and TE on a WR-only mismatch (train_weekly.py:393). That is by design, but the report could say
  so, because case (b) costs RB and TE a week if the push is late.
- `registry_hash` differs between the WR export and the TE/RB exports. It is a log note only.
