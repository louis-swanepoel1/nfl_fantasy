# Return timelines and roles after a return

**Question (from the user):** Zonovan Knight topped the waiver list (rest of season 12.1 a week) because his recent role was inflated: Jeremiyah Love (IR, ankle) is out. "Work in the return of the first choice in that position if the player on waivers is not."

**Answer:** `scripts/returns.py` now estimates when each absent first choice comes back and what share the fill-in keeps afterwards. Waivers rank on that adjusted rest-of-season value. On untouched 2026 weeks the adjusted value is 23% more accurate for fill-ins (z = 4.2) and 42% more accurate for absent players (z = 8.9). Knight's rest-of-season value drops from 9.9 to 6.4 a week, which takes him off the target list. The list now names the reason.

Fitted by `scripts/returns_fit.py`. Parameters are in `data/returns_params.json`, the numbers behind this report in `reports/returns.json`, and tests in `tests/test_returns.py`.

## Method

**1. Absence state (point-in-time).** Going into week W, a player is *absent* when he missed his team's latest game(s), played for the team earlier in the season, and there is a sign of injury:
- an injury listing (not "coach's decision" or "personal") in a missed week or in his last game's week, or
- his last game was a low-snap game he left hurt (rule 4), or
- live only: Sleeper lists him IR, Out, Doubtful or Questionable with an injury body part.

The state is made of:
- **status:** the latest report's status, or **IR** when he is missing games while off the weekly report. The report lists only the active roster, so reserve-list players drop off it.
- **games missed** so far, or games served off the report for IR.
- **position** and **body part** (knee, ankle, foot, hamstring, soft tissue, concussion, upper body, trunk, illness).

Only reports for weeks before W and games before W are read. A test checks that later reports and later games don't change the state.

**2. Return curve.** The curve is P(back by the team's j-th next game), for j = 0 to 8. It is learned from 4,832 absence states (2020 to 2026 Week 11; 2026 outcomes count only once they are known). Cells nest: status, then status × games missed, then + position, then + body part. Each level is shrunk toward the level above with 80 pseudo-rows, and the curve is kept monotone.

Seasons are weighted per the data policy (current 50%, last 20%, and so on). An equal-weights variant was 0.6% better on 2025 but 1.7% worse on 2026, so the policy weights stay.

A confirmed IR (Sleeper's live status) gets the 4-game minimum stay. Missing games while off the report is not proof of IR: 10% of those players are back the next game, so no floor applies there. Byes are skipped when the curve is mapped to calendar weeks.

**3. First choice.** An absent teammate at the same position is the first choice when both hold:
- his pre-injury role (last four healthy games before the absence) is a lead role: carry share ≥ 30% for RBs, target share ≥ 15% for WRs and ≥ 12% for TEs;
- that role is at least the fill-in's share in the games they played together.

The fill-in's role counts as inflated when his share during the absence is up by 10 points (RB carries) or 5 points (WR/TE targets).

**4. Share after the return.** `after = with + λ × (during − with)`. Here *with* is his share in games he played next to the first choice, and *during* is his share while the first choice was out. λ is fitted on 604 returns from 2020 to 2026:

| Position | λ | Events |
|---|---|---|
| RB carries | 0.15 | 153 |
| RB targets | 0.06 | 153 |
| WR targets | 0.19 | 312 |
| TE targets | 0.14 | 41 |

So a fill-in keeps only 6–19% of his gain. With no shared games, `after = during × ratio`, using the fitted ratio per position. Returning first choices played at 87–95% of their pre-injury share in their first four games back (measured, not modelled).

**5. Rest of season.**
- **Fill-in:** each later week's share = share now × (1 − P(back by that week) × (1 − after/during)). Then the usual volume model and matrix scaling apply, and playoff weeks count 1.5×.
- **Absent player:** each week's value × P(back by that week).

On 2025 the multiplicative form beat `(1 − P) × now + P × after`: fill-in gain 17.6% against 14.2%.

## Return-timeline calibration (walk-forward, Brier score; lower is better)

| Model | 2025 (select) | 2026 Weeks 2–11 (confirm) |
|---|---|---|
| Never back (what the board assumed) | 0.688 | 0.765 |
| Status only | 0.151 | 0.112 |
| **Model** | **0.150** | **0.108** |

Paired against status only:
- 2025: +0.0013 ± 0.0010 (z = 1.3)
- 2026: **+0.0043 ± 0.0017 (z = 2.5)**

Log loss on 2026 is 0.345 against 0.355. Shrinkage and depth were chosen on 2025.

Reliability on 2025 (predicted against observed, 5,242 labels):

| Predicted | Observed |
|---|---|
| 0.08 | 0.05 |
| 0.26 | 0.26 |
| 0.45 | 0.43 |
| 0.65 | 0.61 |
| 0.85 | 0.82 |
| 0.95 | 0.92 |

On 2026 the observed rates run slightly above the predictions (0.45 → 0.55), so returns have been a bit faster this season.

## Rest-of-season accuracy

**How it was measured:**
- **Target:** mean points over the next 3–6 team games. Sleeper-scored points are used where available. A missed game counts as zero.
- **Pool:** waiver-relevant RB/WR/TE: two or more healthy games, a healthy game in the last three (or absent), and at least 4 projected points.
- **Method:** each week is walk-forward. Errors are paired and clustered by team-game; the team-season SE is shown as a robustness check.

| Season | Rows | MAE before → after | Gain ± SE (team-game) | SE (team-season) | % of error |
|---|---|---|---|---|---|
| **2025 (select), fill-ins** | 170 | 4.41 → 3.63 | 0.77 ± 0.20 | 0.23 | 17.6% |
| 2025, absent players | 441 | 5.08 → 3.20 | 1.88 ± 0.14 | 0.27 | 37.0% |
| 2025, all pool rows | 3,192 | 4.18 → 3.88 | 0.30 ± 0.03 | 0.05 | 7.2% |
| **2026 Weeks 2–9 (confirm), fill-ins** | 63 | 5.01 → 3.88 | **1.14 ± 0.27 (z = 4.2)** | 0.25 | **22.7%** |
| 2026, absent players | 175 | 5.14 → 2.99 | **2.14 ± 0.24 (z = 8.9)** | 0.39 | **41.8%** |
| 2026, all pool rows | 1,719 | 4.29 → 4.03 | 0.26 ± 0.03 | 0.06 | 6.1% |

Both clear the bar (more than 2 SE and at least 0.5% of error) in both seasons, on either clustering.

**This week's projection** isn't hurt: fill-ins gain +0.30 ± 0.20 on 2026 and +0.34 ± 0.10 on 2025.

**Bias** for 2026 fill-ins goes from +4.0 to +1.6, so the adjusted value still over-projects a little. On 2025 it slightly under-projects (−0.65).

**Caveats:**
- The large "absent player, this week" gain (+4.2) is against the bare volume model. The live board already applies the matrix's chance of playing to this week for listed players, so on the board the gain is in later weeks.
- Weeks 10–11 of 2026 lack three weeks of results and are excluded.
- No waiver-decision backtest (points gained by picks) was run. Accuracy only.

## Case studies

**Knight, Love and Allgeier (ARI 2026, live board for Week 12, built 2026-11-24)**
- **History:** Love (first choice, pre-injury carry share 63%) missed Weeks 6–7 (ankle). Knight's carry share went from 9% to 36%. Love returned in Week 8 and Knight fell to 11%, then Love went on IR after Week 8.
- **Return curve:** Love is confirmed IR with 3 games served. He is 0% back for Week 12 (minimum stay), then 45% by Week 13, 57% by Week 15 and 76% by Week 17.
- **Knight:** carry share 39% now, ~14% after Love returns. Rest of season **9.92 → 6.4** a week, below the drop (Flournoy 8.21), so he is off the target list. The board shows him under `waivers.returns_demoted` with the note: "Role inflated: Jeremiyah Love (IR, ankle) ~45% back by Week 14, 57% by Week 15, 76% by Week 17; Knight's carry share falls from 39% to ~14% when he returns".
- **Allgeier:** carry share 58% → ~29%; volume rest of season 5.5 → 4.5.
- Conner and Benson haven't played in 2026, so they are not counted as first choices. Last season's role isn't used for players absent all season.
- In 2025 the same logic flagged Knight behind Trey Benson. In Weeks 13–15 the old value said 11.0–11.7, the adjusted value 5.7–6.3, and he scored −0.1 to 4.6.

**Rico Dowdle and Chuba Hubbard (CAR 2025, Week 7).** Hubbard (Out, soft tissue, 2 games missed) was 83% likely back by Week 9; he returned in Week 7.
- Dowdle's next six weeks: old projection 22.3 a week, adjusted 12.9, actual 14.6.
- The adjustment was right on direction and most of the size. Dowdle kept more of the job than the average fill-in (the λ tail).

**Rachaad White and Bucky Irving (TB 2025, Week 8).** Irving (Out, foot, 3 missed) was 63% likely back by Week 10; he returned in Week 13.
- White: old projection 15.2, adjusted 9.2, actual 7.4.
- Irving came back later than expected, but White lost volume anyway, so the adjusted value was still much closer.

**Kimani Vidal and Omarion Hampton (LAC 2025, Week 8): a miss.** Hampton (off the report, 2 missed) was 47% likely back by Week 10; he returned in Week 14.
- Vidal: old projection 12.2, adjusted 7.8, actual 14.5.
- This is the error the model makes when a long IR stint isn't yet visible in the data. Live boards see Sleeper's IR status, which helps here.

## Wiring (`scripts/waivers.py`)
- **Inputs:** `returns_context` loads the parameters and Sleeper's live statuses. It returns None without parameters, and the waivers view is then unchanged (tested).
- **Free agents:** each target's rest of season goes through `returns_adjust`. The note is added to the target, and `ros_before_returns` keeps the old value. The drop pairing, gain and bid all use the adjusted value.
- **My players:** rostered RB/WR/TE get the same adjustment. That covers fill-ins on my roster and my own absent players (each week × P(back)). It adds a `returns` flag and shows in drop reasons.
- **Stashes:** an injured free agent (IR/Out) can appear as a target when he is absent with a usable pre-injury role and at least 30% likely back by Week 15, with a "Stash" note. None qualified this week.
- **`returns_demoted`:** players who would have been targets without the adjustment, with the reason, so a missing name is explained.

## Not done / hooks for `model.py`
- `model.build_board` sets each player's `ros` before waivers runs. Waivers now overwrites `p["ros"]` for adjusted players, so the main board shows the adjusted value too.
- A cleaner hook would call `returns.Returns(ctx, params, live).adjust(prof, k)` inside `Ctx.skill_ros`, or right after the matrix scaling in `build_board`, so the roster board does this without relying on waivers.
- The matrix's `p_play` for players off the nflverse report is 1.0 in history rows (no listing = "healthy"). `returns.absence` could supply 0 for those weeks. That's left for the matrix owner.
