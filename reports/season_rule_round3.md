# Season rule, round 3: the owner's decisions applied (24 Dec 2026)

Registered before any command ran: `reports/registry/season_rule_r3_20261224.jsonl`, idea `season_rule_r3`, primary `owner_decisions_applied`, four diagnostics. No new rule was scored; the rule is round 2's. Independent review: all four parts of the primary hold, no blocking finding, nothing patched.

**Miss size and pick-right.** For the QB hurt rows: not saved (the points records hold 860 rows, WR 414, RB 258, TE 188, QB 0), so that verdict rests on calibration alone. For the QB switch: miss size is saved (below); pick-right on close pairs is not in those records.

## What changed, against the four points

1. **QB stays on our own model, by a written owner override.** Miss size against the live design, 2021-26, 2,953 rows: 7.9053 to 7.8971, +0.10% (z 0.17), wins or ties 4 of 6. By season z: +1.10, +2.43, -2.04, -1.09, +1.02, -0.79. Under the season rule QB fails for one reason, 2023 clearly worse (z -2.04, under -2). The owner's standing rule (30 Nov 2026: "Everything should use our own model. Always."; where ours trails, improve ours, never fall back) keeps it on: `data/own_switch.json` `owner_overrides.QB` says so with these numbers, and the note now says QB fails while RB, WR, TE, K and DEF pass (recomputed in review: RB +0.59% z 1.26, WR +2.85% z 8.46, TE +2.73% z 5.59, K +0.06% z 0.20, DEF +0.21% z 1.11). All six positions are on; no switch moved. The switch test now recomputes each verdict from the saved rows, so an old stored "passes" cannot hide a failing position.
2. **QB no longer reads the hurt-family chance this week** (owner, 24 Dec: "Follow the rule"). `returns_fit.py hurt-served` rewrote only `hurt_served` in `data/returns_params.json`.

   | QB hurt rows | n | Brier today | Brier family | pooled z | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | served |
   |---|---|---|---|---|---|---|---|---|---|---|---|
   | before (file at 5df20995) | 90 | 0.2667 | 0.2158 | 1.37 | not saved | not saved | not saved | not saved | not saved | -0.24 | yes |
   | after | 90 | 0.2667 | 0.2158 | 1.37 | 0.82 | 0.50 | 1.26 | 1.88 | -2.57 | -0.24 | no |

   The Brier gain is 0.0508, but 2025 is clearly worse (z -2.57). RB (n 294, z 9.14), WR (473, z 10.46) and TE (212, z 6.84) stay served, as do all ten injury groups and every injury (n 1,069, z 15.39). Later weeks stay concussion only.
   **What a hurt QB reads now:** his left-over Out or Doubtful counts as listed. On the test league, Out with a knee: 0 for his next game, then today's Out curve (24%, 50%, 66% back over the following games), each later week at a starter's level (4.79 points at 24%); he is not "in doubt"; his receivers read the fill-in. Nothing raises and no empty value reaches a sum.
3. **Rule tag.** `protocol.RULE` reads `season-equal-r2-2026-12-24`. Every line recorded earlier keeps `season-equal-2026-12-24` (147 lines in three registry files); the registry diff since round 2 has additions only. The earlier sections of `reports/season_rule_rescore.md` and its `.json`, and `season_rule_replay.json`, were written under the old tag and are left as written.
4. **Checks on the final head:** see "Gate" below.

## Every registered variant

| Variant | Kind | Result |
|---|---|---|
| `owner_decisions_applied` | primary | **Pass**: (a) only QB's served flag moved; (b) QB off for 2023 alone, on by override, six positions on; (c) registry additions only; (d) gate and docs_check pass. |
| `hurt_served_refit_diff` | diagnostic | One flip: QB served yes to no. No other verdict moved. Row counts differ by one from the older file in six rows (every injury 1,068 to 1,069, ankle, RB, WR, TE, later ankle). `--later-by-rule` would serve concussion and trunk (trunk later weeks z 1.23, worst season -1.50); not written. |
| `qb_hurt_points_and_pairs` | diagnostic | Not saved: 0 QB rows in the points records. No fit was run to get them. |
| `own_model_json_regen` | diagnostic | Run (238 s), not committed. On today's code and cache QB is off for two reasons (3 of 6 wins or ties, and 2023 z -2.04; pooled +0.05%, z 0.08, 2026 z -1.13), which is not the registered "2023 alone", so the saved file was kept. No position's verdict flipped. |
| `live_effect_count` | diagnostic | None reachable: no saved board in the worktree or the main checkout. |

## Review (independent, same day)

- **Table re-derived from its own numbers:** all 14 this-week rows and all 10 later-weeks rows give the verdict the file stores. Everything outside `hurt_served` is equal to round 2's file.
- **Rules broken on purpose, 11 ways, all caught by the offline tests:** the season check dropped from the hurt verdict; the cut moved from -2 to -3; a kicker served; the position ignored; three ways of weakening the switch test's override check; the QB override removed; QB put back in the served table; the tag reverted.
- **Docs:** CLAUDE.md changed in two lines only; both replaced lines are in `reports/rules_detail.md` word for word. `BACKLOG.md` untouched.

### Left for the owner or chief of staff (not blocking, not patched)

1. **A QB concussed in the game just played has two readings of the same game.** While that week's games are still on, his next game reads the family's chance (38% on the test league), because concussions follow the family in later weeks. Once that game becomes "this week" he reads 0 until the report rules. A kicker has always had this seam; QB joins it now. Closing it means choosing one reading for a position that is served later but not this week, which is a pricing decision, so it was not patched.
2. **`reports/own_model.json` is behind today's code.** A fresh run still fails QB, but for two reasons, and DEF drops from 6 to 5 seasons won or tied. The override text quotes the saved file. Refresh the file and the text together when the owner wants it.
3. **The RB, WR, TE and K override texts are out of date** (those positions pass now). The note says so; the texts were left as history.
4. **`rescore.py` would stamp the new tag on the whole of `season_rule_rescore.md` if rerun,** and would drop the pointer to this file. It was not rerun.

## What this did not do

No push, no merge, no switch turned on or off, no board built, no fit run beyond the two commands above. `blend-train` and `BACKLOG.md` untouched.

## Gate

`python3 scripts/dev/gate.py --no-numpy` on da3d305e (the head before the commit that adds this file and the primary's registry line; that commit changes reports only): 152 modules, 3,834 tests, 0 failures, 0 errors, 89 skipped, 498 s (8 min 21 s wall), finished 16:12 SAST. `python3 scripts/dev/docs_check.py`: missing lines and tokens 0. Run again on 5f91f6dd, the commit that adds this file (finished 16:22 SAST): 152 modules, 3,834 tests, 0 failures, 0 errors, 89 skipped, 539 s; docs_check missing 0.

## Project manager's check (24 Dec 2026, after 5f91f6dd; this section is the only change since that gate run)

- Recomputed with `own_model.switch_verdict` from the saved rows of `reports/own_model.json`: QB fails for the single reason "2023 clearly worse (z -2.04, below -2)", pooled +0.10% (7.9053 to 7.8971, z 0.17, n 2,953), 4 of 6; RB, WR, TE, K and DEF pass with the numbers above.
- `data/returns_params.json` against 5df20995: only `hurt_served` differs; the one served flag that moved is QB this week (yes to no); the two rule strings now state the season rule; `later.body` is concussion only.
- Registry diff since 5df20995: no removed line. `protocol.RULE` is `season-equal-r2-2026-12-24`. All six own-model switches on; `data/blend_switch.json` and `BACKLOG.md` untouched.
- The seven touched suites (own_model, protocol, season_rescore, hurt_last_game, hurt_this_week, returns, cards_absence) with numpy hidden: 360 tests OK, 11 skipped. docs_check: missing 0. The full gate was not run a third time: this section changes a report only.
