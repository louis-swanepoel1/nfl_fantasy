# Rank drift round: full and fast builds disagreed on the expert ranks (review finding S6)

6 Dec 2026, branch `claude/blend-lines`. Commits: 70cb477 (dev check), 37341c6 (fix and tests), and this report.

## Cause

The rows were not the cause. `add_ranks` received identical rows on both paths, with the same `kickoff_utc`,
game date, season, team and Sleeper id. On the full build's own rows, in a scratch cache, the full path and the
fast path still disagreed on 101 of 108 RB rows and 45 of 104 TE rows. What differed was **the time the ranks were
read as of**, set against **when the live rank file counted as first seen**:

1. A build's `now` is taken when it starts. The live rank file (`db_fpecr_latest.csv`) is fetched during the
   build. `ecr_hist.provider` dated the file's scrapes by the file's modification time, which is its **latest**
   fetch. The cache refetches it every 12 hours, the same scrape included.
2. `ECR.available(at=now)` therefore said no: the full build started at 21:19:27, fetched the file at 21:19:35,
   and couldn't see the Friday (4 Dec) scrape it had just fetched. It fell back to the 27 Nov scrape. For RB
   that scrape is 9 days old, more than the 3-day gate, so every back took the rank-free recipe; TE kept the
   ranked recipe on week-old ranks.
3. The fast build half an hour later (`now` 21:50, after the fetch) saw the 4 Dec scrape: 101 backs took the
   ranked recipe, and TE took the new ranks.
4. Nothing tied a game that had kicked off to its pre-kickoff ranks, so the drift reached players whose games had
   started (`pv`, the sims, Ctx.live_values). The page itself was safe, because it shows the ledger's entry.

Builds with the prediction ledger (CI: `LEDGER_DIR`) mostly hid this. The ledger records each scrape's first
sighting (4 Dec 14:29 UTC), and the earliest sighting wins, so CI full builds after Friday afternoon could see
the scrape. Builds without the ledger, like the review's local live check, could not. Neither could the first CI
build to fetch a new scrape, or any build where a scrape first seen after a kickoff then moved that game's rows.

## Which path was right tonight

**The fast build was right: the 4 Dec scrape is 2 days before Sunday's games, so the backs take the ranked
recipe.** The full build had wrongly dropped the rank member. That full build was the review's local one, run with
no ledger. CI's full builds, which have the ledger, had the 4 Dec scrape: the old code with the ledger checked out
gives the ranked recipe on 101 of 108 backs on both paths. The 7 backs left on the rank-free recipe are the
Thursday game's (KC at LA). Their latest scrape before 3 Dec is 29 Nov, 4 days old, so they are rank-free by the
rule on every path.

## Fix (general; no player-specific code)

| Where | Rule |
|---|---|
| `ecr_hist.live_seen`, `provider` | The live file's scrape counts as first seen at the **earlier** of the file's fetch and the start of the day after its date. The day-after rule is the one the history already uses for a scrape with no recorded sighting. A refetch can no longer make an old scrape look new. `ECR.live_fetched` exposes the fetch time. |
| `blend_live.rank_time` | A **live** build reads the ranks as of the later of its own time and the live file's fetch, because a build holds every file it fetched. A replay (`live` False) keeps its own time. Used on both the full and the fast path. |
| `blend_model.rank_at`, `add_ranks` | A row's ranks are read as of **no later than its kickoff**. A game under way or over keeps its pre-kickoff ranks, so its recipe and number stay put on every later build. A row without a kickoff is unchanged. |
| `blend_live.frozen_entry`, `apply(published=)`, `_merge_kind`; `model.blend_values` passes `inp.published` | **Ledger first** for `pregame_values`, as `model.use_published` does for the page. The ledger's entry published before kickoff stands. If the blend published it, its healthy number, mean, recipe, lean and pre-lean median are used. If own_model published it, own_model's pre-kickoff entry stays unblended. With no such entry (a local build, or a first sighting after kickoff), the re-run uses pre-kickoff inputs: statuses left out, as before, and ranks as of kickoff. |

The range needs no blend-side freeze. The blend changes only `healthy`, `mean`, `value`, `neutral` and `recipe`
(plus the lean fields, the KEEP whitelist). For a kicked-off player, the page's range already comes from the
ledger (`use_published`).

## Live check (Week 13, saved state; `scripts/dev/rankdrift_check.py`)

The check runs the full build's own this-week rows, with own_model's numbers from the copy, three ways in a
scratch cache, with the real rank provider. Full is at 21:19:27 and fast at 21:50, with the 20 teams kicked off
by 21:19 locked. Pre is one replay 5 minutes before each locked kickoff time.

| Code | Ledger | Rows differing > 0.01, full vs fast (RB / WR / TE) | Max diff | Kicked-off rows moved from pre-kickoff (RB / WR / TE) |
|---|---|---|---|---|
| before | none | 101 / 0 / 45 of 108 / 182 / 104 | 3.12 | 70 / 0 / 31 of 77 / 133 / 75 |
| before | CI's ledger | 0 / 0 / 0 | 0 | 0 / 0 / 0 |
| **after** | none | **0 / 0 / 0** | 0 | **0 / 0 / 0** |
| **after** | CI's ledger | **0 / 0 / 0** | 0 | **0 / 0 / 0** |

After the fix, recipes are the same on both paths: RB R3+s 101 and E3+s 7 (the Thursday game), WR E4+s 182, TE
R3+s 104. No rows differ, so no input changes remain to explain. Blend step time on these rows: full 1.2–1.5 s
and fast 1.1–1.5 s before and after, which is within run-to-run noise. The fast path's row rebuild and memory are
untouched; the only new work is one time comparison per row. The real `.cache` copies were not written, and
`data/trade_values_history.json` was not touched (no board build was run).

## Tests

All tests are in `tests/test_blend_rankdrift.py`, which is added to `OFFLINE_TESTS`. The 10 tests run in 0.1 s.

- **Same inputs, same number:** a full path, then a fast path from its copy, on the same synthetic rows and ranks,
  must give identical recipes and healthy, mean, value and neutral numbers per row. One case uses a plain weekend.
  The other mirrors tonight: the build starts at 20:00:00 and the scrape is fetched at 20:00:08.
- **Frozen at kickoff:** a scrape first seen after a Sunday kickoff leaves that game's players' `pv` and `mv`
  identical to a pre-kickoff build, on both paths. A Monday-night back does pick it up.
- **Ledger first:** a blend-published entry stands (healthy, mean, recipe, lean, pre-lean median, value), an
  own_model-published entry leaves own_model's number, and an entry published after kickoff is ignored. The
  board passes `inp.published` to the blend.
- **Live file's sighting:** `live_seen`, and the provider end to end with a refetched file.

I broke each rule on purpose and the suite failed every time: `rank_time` (2 tests), `rank_at` (1), `live_seen`
(2), `frozen_entry` (2), and the `published` pass in `model.blend_values` (1). `python3 scripts/dev/gate.py
--no-numpy`: 2,322 tests, OK (54 skipped). The blend suites (`test_blend_model`, `test_blend_live`,
`test_blend_lean`, `test_rank_ledger`) pass. Two `test_bakeoff_ranks` tests need scipy; they are outside the gate
and unrelated.

## Not done / notes

- The live file's first sighting is still not persisted across refetches on the scrape's own day. Before
  midnight after its date, a local build without the ledger dates that scrape by its latest fetch. Through
  `rank_time`, this affects only rows whose kickoff falls between the first and the latest fetch that day. CI's
  ledger records the true first sighting.
- Tonight's ledger entries for the 18:00 games were published by own_model (16:54 UTC, before the blend went live),
  so on CI those players' `pv` now stays own_model's pre-kickoff number, as the page already shows.
