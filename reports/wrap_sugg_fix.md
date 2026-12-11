# Wrap suggestions: page and smoke test disagreed (11 Dec 2026)

**Symptom.** Every CI build on main from 2026-12-11 08:00 UTC failed the browser smoke test on the live board
(`tests/test_page.py` `test_live_board_if_built`): "light/wrap: Suggestions shows 1 items, expected 3" and
"1 of 3 suggestions show with no "more" control" (same in dark), so nothing deployed. The CI runs kept no
artifacts; the condition was rebuilt from the code.

**Cause.** The test was wrong. With Week 14 under way the board carries `wrap.live`, and the page
(`index.html` `renderSuggestions`, `WRAP_PAST`) drops the Wrap's lines about the finished earlier week
(`wrap_bench`, `wrap_lesson`): they are last week's, not this one's (rule kept in `tests/smoke_timing.mjs`
and `tests/test_week_timing_page.py`). The smoke test's count (`tests/smoke.mjs`, the Suggestions check,
`.map(shownSugg)`) mirrored only the expiry rule, not this one, so it expected all three Wrap items while the
page rightly showed one. Expiry (`expires_utc`) was not involved: these items never expire.

**Fix.** `tests/smoke.mjs` gets `viewSugg(view, items)`: the page's whole per-view rule (the live-week
`WRAP_PAST` filter, then `shownSugg`), and the Suggestions check reads it. Page and builder unchanged.

**Test.** `tests/test_page.py` `test_wrap_live_drops_last_weeks_suggestions`: the live-Wrap fixture with three
Wrap suggestions, two of them last week's (`wrap_bench`, `wrap_lesson`). It fails on the old smoke.mjs and
passes now; it also requires the page to show only the third item, so dropping the page's filter fails it.
