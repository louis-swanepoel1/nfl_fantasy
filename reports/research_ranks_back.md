# Expert ranks back: what each removed use is worth today (phase 1, measure only; 7–8 Dec 2026)

Owner, 7 Dec 2026: "Include it then. Everywhere it helps. Like they were wrong on wr's, we can adjust for a specific
season and reduce their weight slightly. I believe you would find success in comparing with 2026 and 26" (read as
2025 and 2026). This reverses the 5 Dec removal (`reports/remove_expert_ranks.md`). Nothing is wired here.

Script: `scripts/research_ranks_back.py` (`rows`, `stale`, `base`, `base_mid`, `blend`, `source`, `tags`,
`tables`). Variants registered before scoring: `scripts/dev/ranksback/registry.json` (commit d2f6234); the second
wave (freshness gate, `A_all_noesh`) is listed there as post-registration.

## The plain answer

| Use | Restore? | Form | Evidence (served number unless said) |
|---|---|---|---|
| **Base (own_model) RB/WR/TE rank inputs** | **Yes** | The pre-5-Dec set (RB/WR weekly + ROS + preseason, TE weekly), **only when the weekly scrape is at most 3 days old**, else the rank-free Base | Base alone: RB +1.55% (z 5.7), WR +1.44% (z 7.1), TE +1.39% (z 5.5), 2-SE path at all three. Served (through the Base member and the line lean): TE +0.30% (z 3.5, 2026 +0.62%), WR +0.08% (z 3.7), RB +0.23% (z 1.7); sound path at all three |
| **`om_rb_esh`** | **Yes** (inside the Base set; already in the RB rank member) | as before | RB Base gate3 with it +1.55%, without +1.39%; served +0.23% vs +0.14% |
| **Blend rank member: RB and TE** | Keep as is | weekly only | Adding ROS and preseason to the member: RB +0.03% (z 0.7) over the member refitted here, TE −0.03% (z −1.0). No gain |
| **Blend rank member: WR** | **Yes, gated and season-weighted** | (c) season-varying weight + the 3-day gate; (b) the fallback | (c) gated +0.31% (z 3.1, 6/6); 2025 +0.01%, 2026 −0.07% (z −0.4). Sound path; 2-SE fails on size (under 0.5%) |
| **Keeper WR prospect: dynasty rank** | **Yes** | as before 5 Dec | Held out 2023–25: 4.11 vs 4.29 points above replacement (re-run today, both versions), better in every season |
| **Trade tags (buy low / sell high)** | **Yes** (display/decision tag) | FantasyPros ROS rank 6+ places from ours | Over his next 4 games, sell-high WR score 0.82 points a game less than the rest against our number (z ≈ −6.5); TE buy-low +1.36 (z ≈ 4.1) |
| **Bids** | Nothing to restore | — | Bids never read ranks (5 Dec removed only the `experts` text on waiver rows); they follow values, so they move with the Base and the blend |
| **`NEEDS`** | Restore, as the gate | rank inputs present **and** weekly scrape ≤ 3 days old | The midweek state is what forces it (below) |
| **Ledger rank scrapes** | Still recorded | — | `signals_week_12/13.json` hold the 2026-11-27 and 2026-12-04 scrapes; training and live read them through `ecr_hist.add_ledger` |

**The freshness gate is not optional.** Served on the rank a midweek build reads (last week's scrape), every
ungated form loses: Base with ranks RB −2.27% (z −5.9) and WR −1.87% (z −5.6) on its own, and RB −1.30% (z −6.4)
served; the WR member −0.79% (z −4.8) at full weight and −0.42% (z −3.3) shrunk. With the gate a midweek build
serves exactly today's number. TE is the exception, as for its member: the Base's TE ranks served midweek still gain
(+0.23%, z 1.8), so TE can stay ungated (+0.36% ungated vs +0.30% gated, final state).

**The 2025–26 fade is the signal, not the source.** Cadence, page size and scrape age are the same before and after
the archive ends (Aug 2025), and only WR fades; RB and TE, from the same files, do not.

## 1. What the removal took out, and how each comes back

From `git show d5d512b` (the removal) and today's main:

| Piece | Removed in | How to restore |
|---|---|---|
| `own_model` `_ECR_WK/_ECR_ROS/_ECR_PRE` in `FEATURES` (RB/WR all three, TE weekly) | `scripts/own_model.py` | Put the lists back in `FEATURES`; drop the `RANK_FIELDS` import assert (or narrow it to dynasty/other) |
| `add_ecr`, `ecr_source`, `set_ecr_source`, `add_backfield` (`om_rb_esh`) and their calls in `add_fields` / `ensure_fields` | `own_model.py` | Revert those hunks of d5d512b (`git show d5d512b -- scripts/own_model.py`); `ecr_hist.provider()` and `add_ledger` are unchanged and still live |
| `NEEDS`, `OwnModels.model(without_needs)`, `model_for`, `_train`'s NEEDS filter | `own_model.py` | Revert, **plus** the new gate: a row uses the rank model only when its weekly scrape is ≤ 3 days before the game date (`blend_model.add_ranks(max_age_days=3)` already computes this for the RB member) — TE without the age condition. The rank-free model is the median fit now (the old fallback was mean + shift) |
| `uses_median` NEEDS clause | `own_model.py` | Not restored: both models are the median fit (5 Dec: without ranks the median fit is level or better) |
| `FIELDS_VERSION` 12 → 13 (now 14, league points) | `own_model.py` | Bump to 15 when the rank fields return to the rows |
| `own_model_eval.walk` two-model split, `challengers` drop groups | `own_model_eval.py`, `challengers.py` | Revert (the research walk here re-implements it: `base_walk`) |
| Keeper WR `dyn_l`, `dyn_na`, `load_dynasty`, `dynasty_features`, `dynasty_ranks`, `DYN_*`; `keepers_fit` `pack_dynasty`, `dynasty_history`, `dynasty` command; `data/training/dyn_ranks.json.gz` | `keepers.py`, `keepers_fit.py`, data | Revert those hunks; restore the pack from git (`git show d5d512b^:data/training/dyn_ranks.json.gz`); refit `data/keepers_params.json`; extend the pack with season-end 2026 before the off-season |
| `features.live_signals` `experts` text (weekly/ROS/dynasty) | `features.py` | Revert the dynasty part at least (keepers read it live); the weekly/ROS text only if the page should show it |
| `model.build_board` `p["experts"]`, keeper `dynasty=` | `model.py` | Revert the keeper `dynasty=` line; `p["experts"]` only with a page decision |
| Trade tags `RANK_GAP`, `fp_rank`, `buy_low`/`sell_high`, search row `fp` | `trade_tools.py`, `trades.py` | Revert |
| Waiver row `experts` | `waivers.py` | Display only; no bid read it |
| Blend: WR has no rank member (dropped 6 Dec, `blendfix2_round.md` §3) | `blend_model.py` exports | New WR export with R3m and a weight rule (§3) — `blend_model.py` is held by another branch |

## 2. Protocol

- Rolling origin 2021–26 (2026 to Week 12): each week from rows before it. Identical graded rows (the blend's
  walk-forward rows: RB 7,717, WR 13,068, TE 7,801), d = |today's miss| − |variant's miss|, SE clustered by
  team-game, seasons pooled with equal weights. Every control scores exactly 0.
- **Today's main** = the served this-week recipes rebuilt from `blend-train`'s walk-forward series (`wf/<pos>.json.gz`,
  FIELDS_VERSION 14, league-points labels `fstore/lb_*`): WR (L2 + M1)/2; TE (Base + L2 + M1 + R3m)/4 (rank-free
  (Base + L2 + M1)/3 where no scrape); RB the context stack (R3, rank-free E3); a walk-forward median shift; the line
  lean (and TE's QB-change lean) as `blend_model.lean_weight_for` serves it.
- **Base walks** (`base_walk`): `own_model_eval.fit_np` (the median fit), weekly refit, on `augmented_rows`
  (FIELDS_VERSION 14). Our control walk equals the stored Base series to 1e-11 at WR and TE. RB's store keeps the Base
  on 87 rows only, so at RB the control walk is the Base member.
- **A Base change reaches the served number** through the Base member (TE ¼ or ⅓; RB the stack's champion weight,
  today's export weights by split — an approximation: the stack is refitted weekly in the walk) and through the line
  lean (all three). Shift recomputed for both sides.
- **Point-in-time ranks:** `ecr_hist.ECR.features` keyed by gsis (`dev/bakeoff/ranks/feats.source`, the blend
  training's reader, history pack + the ledger's scrapes): the latest scrape strictly before the game's date, within
  `MAX_AGE`. **Midweek state:** the scrape must be at least 3 days old (normally last week's), as
  `foundation_rankgate.md`'s midweek build.
- **Rank member R3m**: the RB/TE definition (LAD-ridge λ 3 on log weekly rank, hinges, not-on-page, RB esh), refitted
  weekly. Our refit reproduces the stored member (correlation 0.9986 RB and TE; mean |diff| 0.14 and 0.06).
- Adoption paths as CLAUDE.md: 2-SE (pooled z > 2, gain ≥ 0.5%, 4 of 6 won or tied, 2026 not worse); sound
  (pooled, 2026 and targeted z ≥ −1). The tables' last column shows both; the sound column there checks pooled and
  2026 only, the targeted rows are in the subset tables.

## 3. Base (own_model) with ranks

`A_wk` weekly (+ esh at RB); `A_all` the pre-5-Dec set (TE = weekly, so `A_all` = `A_wk` at TE); `gate3` = the rank
model only on rows whose weekly scrape is ≤ 3 days old, else today's Base; `_mid` = served on the midweek reading.

### Base alone (the fallback number for every RB/WR/TE row)

| Pos | Variant | Pooled | Won/tied | 2021 .. 2026 | 2025 | 2026 | 2-SE / sound |
|---|---|---|---|---|---|---|---|
| RB | A_all | +1.37% (z 4.6) | 6/6 | +2.10 +2.16 +1.01 +1.04 +0.83 +1.05 | +0.83% (z 1.7) | +1.05% (z 1.4) | pass / pass |
| RB | **A_all gate3** | **+1.55% (z 5.7)** | 6/6 | +2.26 +2.46 +1.36 +1.03 +0.72 +1.45 | +0.72% (z 1.6) | +1.45% (z 2.4) | pass / pass |
| RB | A_all_noesh gate3 | +1.39% (z 5.3) | 6/6 | +2.10 +1.99 +1.36 +0.73 +0.84 +1.29 | +0.84% | +1.29% | pass / pass |
| RB | A_all midweek | −1.14% (z −3.2) | 2/6 | | −1.15% | −1.60% | fail / fail |
| RB | A_wk midweek | −2.27% (z −5.9) | 0/6 | | −1.76% | −2.86% | fail / fail |
| WR | A_wk | +1.30% (z 6.2) | 6/6 | +1.39 +1.35 +1.73 +1.46 +1.34 +0.54 | +1.34% | +0.54% | pass / pass |
| WR | A_all | +1.43% (z 6.5) | 6/6 | +1.27 +1.36 +1.69 +1.68 +1.37 +1.22 | +1.37% (z 2.7) | +1.22% (z 2.0) | pass / pass |
| WR | **A_all gate3** | **+1.44% (z 7.1)** | 6/6 | +0.97 +1.35 +1.88 +1.84 +1.60 +1.02 | +1.60% (z 3.5) | +1.02% (z 1.8) | pass / pass |
| WR | A_all midweek | −0.90% (z −3.1) | 3/6 | | −1.81% | −0.42% | fail / fail |
| WR | A_wk midweek | −1.87% (z −5.6) | 0/6 | | −2.52% | −1.99% | fail / fail |
| TE | **A_wk (ungated)** | **+1.66% (z 6.1)** | 6/6 | +1.98 +0.51 +2.00 +1.76 +0.96 +2.69 | +0.96% (z 1.5) | +2.69% (z 3.5) | pass / pass |
| TE | A_wk gate3 | +1.39% (z 5.5) | 6/6 | +1.57 +0.32 +1.76 +1.74 +0.55 +2.31 | +0.55% | +2.31% | pass / pass |
| TE | A_wk midweek | +0.39% (z 1.1) | 5/6 | | −1.43% | +1.06% | fail / pass |

These match the 5 Dec cost table in size (RB −1.95%, WR −1.87%, TE −1.52% for removing them), now on league points
and the median fit. Weeks 2–4, new team and returners gain most (WR A_all: weeks 2–4 +2.95% z 5.5, new team +3.40%,
returners +2.90%; TE new team +7.6% z 4.4; RB backups +2.0% z 4.9).

### Served (the Base member and the lean carry it into the blend)

| Pos | Variant | Pooled | Won/tied | 2021 .. 2026 | 2025 | 2026 | Sound |
|---|---|---|---|---|---|---|---|
| RB | A_all (ungated) | −0.02% (z −0.1) | 6/6 | +0.32 +0.04 −0.23 −0.14 −0.05 −0.09 | −0.05% | −0.09% | pass (no gain) |
| RB | **A_all gate3** | **+0.23% (z 1.7)** | 6/6 | +0.58 +0.58 −0.03 +0.09 −0.02 +0.18 | −0.02% (z −0.1) | +0.18% (z 0.6) | pass |
| RB | A_all_noesh gate3 | +0.14% (z 1.1) | 6/6 | +0.51 +0.37 −0.06 −0.07 +0.03 +0.04 | +0.03% | +0.04% | pass |
| RB | A_all midweek (ungated) | −0.92% (z −5.0) | 0/6 | | −0.68% | −0.85% | fail |
| WR | A_all | +0.08% (z 3.5) | 6/6 | +0.15 +0.05 +0.13 +0.10 +0.07 −0.01 | +0.07% | −0.01% | pass |
| WR | **A_all gate3** | **+0.08% (z 3.7)** | 6/6 | +0.11 +0.02 +0.13 +0.09 +0.12 +0.01 | +0.12% (z 2.5) | +0.01% (z 0.2) | pass |
| WR | A_all midweek | +0.03% (z 1.0) | 5/6 | | −0.10% | +0.05% | pass |
| TE | **A_wk (ungated)** | **+0.36% (z 3.9)** | 6/6 | +0.64 −0.03 +0.32 +0.46 +0.03 +0.70 | +0.03% (z 0.2) | +0.70% (z 2.5) | pass |
| TE | A_wk gate3 | +0.30% (z 3.5) | 6/6 | +0.53 −0.07 +0.31 +0.44 −0.07 +0.62 | −0.07% | +0.62% | pass |
| TE | A_wk midweek | +0.23% (z 1.8) | 5/6 | | −0.52% (z −1.8) | +0.51% | pass |

Subsets, served, pooled % (z; 2026):

| Variant | Backups | Returners | New team | Weeks 2–4 | Starters | Teammate out |
|---|---|---|---|---|---|---|
| RB A_all gate3 | +0.39% (2.5; +0.1%) | +0.12% (0.2) | +0.68% (1.0) | +0.75% (2.1; +1.4%) | −0.16% (−0.4; −0.1%) | +0.28% (1.1) |
| WR A_all gate3 | +0.07% (2.7) | +0.17% (2.0) | +0.21% (1.7) | +0.19% (3.8) | +0.13% (2.7; +0.1%) | −0.01% (−0.3) |
| TE A_wk | +0.52% (3.8; +0.8%) | +0.89% (2.5; +1.4%) | +2.88% (4.4; +3.4%) | +0.55% (2.4; +0.9%) | +0.13% (0.7; +0.2%) | +0.04% (0.2) |

- **Why the served gain is small at WR:** WR's blend has no Base member; only the line lean (0 to ½ weight, at
  extreme totals) reaches it. The Base gain still matters for every fallback (the blend's guards), next week's and
  later weeks at RB/TE (`later`: (Base + L2 + M1)/3), QB-less paths, and the RB stack.
- **RB ungated is level** although its Base gains 1.4%: the stack's weights were fitted around a rank-free Base next to
  the rank member, and this test holds today's weights. A weekly stack refit with the ranked Base (training job) is the
  real measure; gated, it already gains +0.23%.
- **`om_rb_esh`** adds +0.16% (Base) and +0.09% (served) on top of the other ranks: keep it.

## 4. The blend's rank member

### RB and TE: add ROS and preseason to the member (R3x)?

| | RB | TE |
|---|---|---|
| R3x vs the member refitted here | +0.03% (z 0.7), 6/6, 2026 +0.06% | −0.03% (z −1.0), 2026 −0.04% |
| R3x vs today | +0.08% (z 1.9); returners +0.71% (z 3.6) | −0.12% (z −3.1) |

No. The weekly member stays as it is (RB fresh-only, TE always). Midweek reference: the RB member always-on loses
−1.13% (z −7.0), TE −0.49% (z −3.6) on the midweek reading in this harness — the RB gate stays; at TE the
rankgate report's own midweek state (its stack and shift) found a gain, so TE's rule is left to that report.

### WR: the owner's variants (registered before scoring)

All four against today's served WR number (no rank member), shifted and leaned as served:

| Variant | Pooled | Won/tied | 2021 .. 2026 | **2025** | **2026** | Starters | 2-SE / sound |
|---|---|---|---|---|---|---|---|
| (a) full weight, w = ⅓ | +0.16% (z 1.4) | 5/6 | +0.15 +0.65 +0.66 +0.20 −0.35 −0.35 | −0.35% (z −1.2) | −0.35% (z −0.9) | +0.20% (z 1.1) | fail / pass |
| (b) shrunk, w = ¼ | +0.23% (z 2.6) | 6/6 | +0.17 +0.59 +0.57 +0.24 −0.12 −0.08 | −0.12% (z −0.5) | −0.08% (z −0.3) | +0.20% (z 1.5) | fail / pass |
| (c) season-varying weight | +0.24% (z 2.5) | 6/6 | +0.08 +0.61 +0.63 +0.19 −0.07 +0.01 | −0.07% (z −0.4) | +0.01% (z 0.1) | +0.23% (z 1.6) | fail / pass |
| (d) drop a rank older than his last game | +0.25% (z 2.4) | 5/6 | +0.39 +0.66 +0.72 +0.35 −0.17 −0.42 | −0.17% (z −0.6) | −0.42% (z −1.2) | +0.14% (z 0.9) | fail / fail |

(a) loses 2025 at z −1.2 (5 of 6 won or tied).

(c)'s learned weight (each week from earlier weeks only): 2021 0.31, 2022 0.30, 2023 0.37, 2024 0.36, **2025 0.17,
2026 0.13** — the data halves the experts' WR weight from 2025, as the owner guessed.

**Midweek state** (the rank a build reads before Friday's scrape): (a) −0.79% (z −4.8), (b) −0.42% (z −3.3), 2025
−0.97%, 2026 −0.76%. Ungated, every form costs midweek far more than it gains on game day. So the same 3-day gate as
RB's member (post-registration; registered (d), a gate on "after his last game", fails 2026):

| Variant, gated (scrape ≤ 3 days old) | Pooled | Won/tied | 2021 .. 2026 | **2025** | **2026** | Backups | Returners | New team | Weeks 2–4 | Sound |
|---|---|---|---|---|---|---|---|---|---|---|
| (a) gate3 | +0.24% (z 2.3) | 5/6 | +0.43 +0.62 +0.71 +0.32 −0.12 −0.48 | −0.12% | −0.48% (z −1.3) | +0.15% | +1.83% (z 3.9) | +1.58% | +0.38% | fail |
| (b) gate3 | +0.28% (z 3.5) | 6/6 | +0.38 +0.56 +0.60 +0.32 +0.04 −0.20 | +0.04% (z 0.2) | −0.20% (z −0.7) | +0.24% (z 2.3) | +1.48% (z 4.2) | +1.31% (z 3.1) | +0.42% (z 2.3) | pass |
| **(c) gate3** | **+0.31% (z 3.1)** | 6/6 | +0.32 +0.60 +0.73 +0.28 +0.01 −0.07 | **+0.01% (z 0.0)** | **−0.07% (z −0.4)** | +0.24% (z 1.8) | +1.78% (z 4.1) | +1.76% (z 3.1) | +0.42% (z 1.7) | pass |
| Base A_all gate3 + (c) gate3 | +0.35% (z 3.3) | 6/6 | +0.39 +0.58 +0.82 +0.32 +0.09 −0.08 | +0.09% | −0.08% | | | | | pass |

Gated, the midweek number is today's number exactly. WR starters (top 24): (c) gate3 +0.21% (z 1.4; 2026 −0.4%).

**Verdict at WR:** restore the rank member with **(c) the season-varying weight behind the 3-day gate**. It passes the
sound path, wins or ties every season, is level in 2025 (+0.01%) and 2026 (−0.07%), and gains most where the ranks
always helped (returners +1.8%, new team +1.8%, weeks 2–4). It fails the 2-SE path on size only (+0.31% < 0.5%).
(b) is the simpler fallback if the season term is unwanted (2026 −0.20%, z −0.7). (d) fails the sound path (2026 z −1.2), and (a) fails it once gated (2026 z −1.3). Adding ROS and
preseason to the WR member (R3x) adds +0.03% at ¼ weight: no.

## 5. Is the 2025–26 WR fade the source change?

The rank history comes from DynastyProcess's archive to Aug 2025 and from the git history of its
`db_fpecr_latest.csv` after. Measured by season (`run_source2`):

| Season | Weekly scrapes (weekday) | WR page (median players) | Median scrape age at game | Scrape ≤ 3 days old | Rows with a weekly scrape |
|---|---|---|---|---|---|
| 2021 | 19 (17 Fri) | 164 | 2 days | 86% | 100% |
| 2022 | 16 (Fri) | 175 | 2 | 86% | 99.6% |
| 2023 | 16 (Fri) | 170 | 2 | 86% | 99.7% |
| 2024 | 17 (16 Fri) | 162 | 2 | 87% | 99.7% |
| 2025 | 16 (Fri) | 167 | 2 | 86% | 99.6% |
| 2026 | 12 so far (Fri) | 171 | 2 | 90% | 100% |

Same cadence, size and freshness either side of the switch. The signal, Spearman correlation of weekly rank with
points (graded rows), and the rank member's leftover in the served number:

| Season | WR rank | WR blend | RB rank | TE rank | WR leftover (pts a log-rank, given the served number) |
|---|---|---|---|---|---|
| 2021 | 0.611 | 0.636 | 0.656 | 0.624 | −1.54 |
| 2022 | 0.626 | 0.640 | 0.674 | 0.550 | −1.74 |
| 2023 | 0.637 | 0.652 | 0.721 | 0.644 | −1.83 |
| 2024 | 0.629 | 0.656 | 0.697 | 0.646 | −1.23 |
| 2025 | **0.563** | 0.631 | 0.673 | 0.643 | −0.73 |
| 2026 | **0.528** | 0.600 | 0.649 | 0.619 | −1.08 |

- **Only WR fades,** and RB and TE come from the same files and the same switch. A source artefact would hit every
  position; it didn't. The experts' WR ranks were simply weaker in 2025–26 (0.56 and 0.53 against 0.61–0.64),
  while our WR blend held up better (0.63, 0.60).
- The information is still there: the served number still under-uses the rank (leftover −0.7 to −1.1 points a
  log-rank in 2025–26), so a smaller weight, not none, is right — which is what (c) learns.
- One check not possible here: the same scrape date from both sources (no overlap week exists in the pack).

## 6. Trade tags: buy low / sell high

FantasyPros' ROS rank 6+ places better (buy low) or worse (sell high) than our rank by the served number, players in
each week's top 3 × starters; outcome = mean (actual − our number) over his next 4 games:

| Pos | Buy low (n) | Neither | Sell high (n) | Buy − neither | Sell − neither |
|---|---|---|---|---|---|
| RB | +2.12 (158) | +1.93 | +1.56 (831) | +0.20 (z ≈ 0.7) | −0.37 (z ≈ −2.2) |
| WR | +2.30 (502) | +2.03 | +1.21 (2,405) | +0.27 (z ≈ 1.3) | **−0.82 (z ≈ −6.5)** |
| TE | +2.88 (94) | +1.53 | +0.97 (877) | **+1.36 (z ≈ 4.1)** | **−0.56 (z ≈ −4.4)** |

(All levels are positive: the number is a median and the rows need 4 more games. The contrasts are what count; SEs
treat the groups as independent.) The tags point the right way at every position: restore them. Re-check after the
ranks return to the values, since part of this gap is what §3–4 put back.

## 7. Keeper WR prospect: dynasty rank

Re-run today (`keepers_fit.py prospect` at d5d512b^ and at main, same cache): WR above-replacement error **4.11 with
the dynasty rank vs 4.29 without** (carryover 5.46), every held-out season better (5 Dec table: 2023 3.46 vs 3.77,
2024 4.12 vs 4.14, 2025 4.70 vs 4.91). Restore. RB and TE never used it.

## 8. Wiring plan for the build phase (ranked)

1. **Base ranks** (`own_model.py`): revert d5d512b's own_model hunks (FEATURES, `add_ecr`, `add_backfield`,
   `ecr_source`, `NEEDS`, `model_for`, `_train`) with two changes: (i) the NEEDS model is used only when the row's
   weekly scrape is ≤ 3 days before the game date at RB and WR (TE: any usable scrape), else the rank-free median
   model; (ii) both models are median fits. `FIELDS_VERSION` 14 → 15. `RANK_FIELDS` assert replaced by a check that
   only `NEEDS` inputs are ranks. Expected: Base RB +1.6%, WR +1.4%, TE +1.7%; served TE +0.36%, RB +0.2%, WR +0.08%.
   - **Stores to rebuild:** the bake-off champion walk (`.cache/bakeoff/champ.json.gz`, `champ_fields_ok` refuses the
     old one), the matrices, the walk-forward files and all three exports (the RB stack weights and every recipe's
     shift were fitted on a rank-free Base), pushed to `blend-train` after the code merges (CLAUDE.md's
     FIELDS_VERSION rule); cached median fits (`.cache/own_median_*`) and player-effect residuals (repack) key on
     inputs/version and refit themselves; `reports/own_model.json` refresh. First build after merge must be full.
   - Fast builds: the gate reads the same scrape date as the full build (`rankdrift_round.md` rule).
2. **WR rank member** (needs `blend_model.py`, held by another branch — do after it merges): R3m in WR's export
   (`train_blend` already fits it for RB/TE; `add_ranks` reads ranks at any position), recipe
   (1 − w) × (L2 + M1)/2 + w × R3m + shift with w = clip(a + b·[season ≥ 2025], 0, 0.5) refitted weekly by the
   training job, ranked rule = scrape ≤ 3 days (RB's `max_age_days=3`), rank-free recipe otherwise; parity check;
   a full check after 4 graded weeks (2025/2026 and starters called out). Fallback form (b): w = ¼ fixed.
3. **Keeper dynasty rank:** revert d5d512b's keepers/keepers_fit hunks and the dynasty part of
   `features.live_signals` and `model.build_board` (`dynasty=`); restore `data/training/dyn_ranks.json.gz`; refit
   `data/keepers_params.json`; `keepers.py` reads the live dynasty file (scrape ≤ 45 days old).
4. **Trade tags:** revert `trade_tools` (`RANK_GAP`, `fp_rank`, `buy_low`/`sell_high`, search `fp`) and the
   `trades.py` call; needs the `experts` ROS text back in `live_signals`. Page: the tag text names FantasyPros' rank
   ("we rank him WR18, FantasyPros WR9") — owner to confirm the page may show it (5 Dec rule said no page number).
5. **Not restored:** ROS/preseason in the RB/TE member (R3x), the WR member's ROS/preseason, any ungated use.

**Tests** (offline, numpy hidden where CI runs):
- `tests/test_own_model.py`: replace `NoExpertRanks` with `RankGate`: a row with a scrape 4+ days old (RB/WR) or no
  scrape runs on the rank-free model, identical to it (poisoned ranks change nothing there); a fresh row's number
  moves with its rank; TE ignores the age; the gate reads the scrape date strictly before the game date, and a scrape
  on game day is never used; `FIELDS_VERSION` 15. Deliberately removing the age check must fail a test.
- Blend (with the WR export): the WR ranked recipe only on fresh rows; season-term weight read from the export; a
  midweek-state row scores exactly the rank-free number.
- `tests/test_keepers.py`: the WR prospect reads `dyn_l`/`dyn_na`; an unknown rank reads `fill`.
- `tests/test_challengers.py`: drop the "no challenger names a rank" check (or limit it to un-gated forms).
- `tests/test_page.py`: experts' text reaches only the trade tags (and keepers' basis text), nowhere a projection is.

**CLAUDE.md lines that must change** (current text, 5–7 Dec):
- Line 26: "**Expert ranks: one use only** (owner, 5 Dec 2026, late: "Ranks at TE and RB" … Nowhere else: not WR, QB,
  K, DEF, keepers, bids, trade tags or any page number; no ROS, preseason or dynasty rank. `own_model.py` itself
  stays rank-free (`own_model.RANK_FIELDS` is checked against its inputs; `own_model.NEEDS` is empty), so the
  fallback never needs a scrape. The ledger still records the scrapes (`signals_week_*.json`)." → the uses of §8
  (owner, 7 Dec), each with its gate.
- Line 36: "Dropped: the weekly rank as a quarter-weight WR member (the registered form fails 2026, z −1.1; every form
  loses in 2025 and 2026), so ranks stay at RB and TE; …" → the WR member with the season weight and gate.
- Line 17: "WR adds the off-season context (vacated targets, drafted rookies, team change); no dynasty or expert rank
  (owner, 5 Dec 2026)." → dynasty rank restored.
- Line 47: "one model per position since the ranks left (5 Dec 2026)" → two models (rank / rank-free) by the gate.
- Line 107: "FantasyPros weekly ranks feed only the blend's RB and TE rank member" → the Base, the WR member, keepers
  (dynasty) and trade tags.
- Line 109: "expert ranks only as the blend's RB/TE member, dated by scrape" → "dated by scrape; used only when fresh
  (≤ 3 days) except TE".
- Line 40 (blend fallback, "under 30% rank coverage (ranks off only)"): extend to WR.

## 9. Limits

- RB served effects hold today's stack weights (the walk refits them weekly); the training job's refit is the real
  RB number. The Base gain at RB is solid either way (+1.55%).
- Later weeks / next week (the `later` recipe) were not scored; the Base gain carries there at RB/TE through
  (Base + L2 + M1)/3, but next week's rows read a scrape a week old, so the gate makes them rank-free in practice.
- The R2 form (rank columns inside L2/M1) needs LightGBM and the feature store; not run (no venv here).
- (c) is a structural-break term chosen after the owner's hint; in 2027 it keeps learning from 2025 on. Watch it on
  graded weeks.
