# UI review and redesign (Week 12, 2026)

The owner said the Waivers page needed far too much scrolling, and asked for the bench to sit beside the suggested lineup so he could compare them without scrolling. He also asked for our projection to be the main number on every player, with Sleeper's shown smaller. This note covers three things: what the guidance says, what the old page did on each tab, and what changed. Screenshots are in `reports/ui/` and were taken on iPhone 13 emulation at 390×844 with deviceScaleFactor 2 and the live Week 12 board. `before_<tab>.png` and `after_<tab>.png` show the first screen as the phone shows it. `*_long.png` show the first 3,000px with the tab bar unpinned.

## What the research says
- **Few columns, details on demand.** NN/g's mobile-tables guidance says only about two wordy columns fit a phone, though number-heavy tables can carry more. Group extra attributes into accordions so people choose what they see. Hoober (UXmatters) adds that people struggle to follow more than about six columns on any screen. Sources: [NN/g, Mobile tables](https://www.nngroup.com/articles/mobile-tables/), [NN/g video, big tables on small screens](https://www.nngroup.com/videos/big-tables-small-screens/), [UXmatters, Designing mobile tables](https://www.uxmatters.com/mt/archives/2020/07/designing-mobile-tables.php).
- **Accordions help on mobile but cost a tap.** On small screens, people often stop scrolling before the end of a long page. Accordions give a page-level overview, but each open costs effort, so the decision itself must stay visible. Sources: [NN/g, Accordions for complex content](https://www.nngroup.com/articles/accordions-complex-content/), [NN/g, Accordions on mobile](https://www.nngroup.com/videos/accordions-on-mobile/), [UXmatters, Progressive disclosure](https://www.uxmatters.com/mt/archives/2020/05/designing-for-progressive-disclosure.php).
- **Scanning.** NN/g's eye-tracking finds that people scan headings and the start of lines, in an F or "layer-cake" pattern, on mobile too. Every card therefore leads with a heading and a one-line summary. Sources: [F-pattern](https://www.nngroup.com/articles/f-shaped-pattern-reading-web-content/), [text scanning patterns](https://nngroup.com/articles/text-scanning-patterns-eyetracking/).
- **Navigation.**
  - Keep top-level sections visible, not behind a hamburger. Use 3 to 5 destinations, at the bottom on iOS ([NN/g, mobile navigation patterns](https://www.nngroup.com/articles/mobile-navigation-patterns/), [Smashing, bottom navigation](https://smashingmagazine.com/2016/11/the-golden-rules-of-mobile-navigation-design)).
  - Hoober's observations of 1,300+ people found 49% hold the phone one-handed, which makes the bottom of the screen easy to reach ([UXmatters](https://www.uxmatters.com/mt/archives/2013/02/how-do-users-really-hold-mobile-devices.php)).
- **Touch targets and contrast.**
  - Touch targets: WCAG 2.2 SC 2.5.8 (AA) requires 24×24 CSS px. Apple HIG asks for 44pt and Material for 48dp, so this page aims for 44px or more ([W3C 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum)).
  - Contrast: text needs 4.5:1 and UI parts 3:1 ([WCAG 1.4.3](https://w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [1.4.11](https://www.w3.org/WAI/WCAG21/Understanding/non-text-contrast)).
- **Fantasy apps.** Third-party Sleeper companions such as Dynasty Nerds and Fantasy Manager put a start/sit verdict with a projected edge on top, and keep the breakdown one tap away on a player card ([Dynasty Nerds](https://www.dynastynerds.com/app/customized-weekly-player-projections-dynasty-nerds-app/)). Sleeper's own redesign notes say player cards needed rework ([Sleeper blog](https://blog.sleeper.app/upcoming-redesign/)). Evidence on ESPN's or Sleeper's lineup screens specifically was thin.

Note: nngroup.com is blocked from this session's network, so the NN/g points come from search excerpts and not from full reads.

## The old page, tab by tab (live Week 12 board)
| Tab | Page height | What the owner needs first | What was buried |
|---|---|---|---|
| This week | 7,720px | Who to start, and how close the bench is | The bench sat only in a footnote ("Bench vs your Sleeper lineup: …"). Comparing a bench player with a starter meant scrolling to the Roster cards, about 3,000px below the lineup. Each card was 300–500px of stats, flags and factor tables. |
| Byes | 1,013px | Which weeks clash, and playoff opponents | Fine. The grid needed a sideways scroll at 375px. |
| Waivers | 6,784px | What to claim, what to drop, what to bid | The tab opened with timing and four stat tiles. Drop candidates came before targets. Each target took about 450px (stats, trending, experts, bid essay), so target 3 sat near 1,700px and K/DEF advice near 5,000px. |
| Wrap | 6,923px | Result, what went wrong, lessons | Every lesson, the scorecard, challengers and experiments were all expanded. The model diagnostics were about two-thirds of the tab. |
| League | 2,921px | My playoff, bye and title odds | My row was one of 12 in a five-column table, and the keepers table was full height. |

## What changed (index.html, no build step, no libraries)
- **Global.**
  - Bottom tab bar on phones, with an icon and label per tab and 58px targets. It becomes a sticky top segmented control at 720px and wider.
  - System font stack. Type scale 12/13/15/17/22. Spacing scale 4/8/12/16/24.
  - CSS colour tokens for light and dark (`prefers-color-scheme`). Text colours pass 4.5:1 on both surfaces.
  - Changing tab scrolls back to the top. `#waivers`-style deep links work.
  - Each tab renders inside its own try/catch, so one broken section can't blank the page. It says which section failed.
- **Every projection.**
  - The big number is **ours** (`exp_pts`). `Slp x` (Sleeper's projection, `players[].sleeper_pts`) sits small underneath.
  - The player detail adds our own no-Sleeper model (`own_pts`) and an accuracy line for the position: "WR this season: ours 5.22 pts error vs Sleeper 5.33 (2.1% better)". Where the live design is Sleeper's projection as is, the line says so instead: "QB: we use Sleeper's number; our own QB model is 4.1% less accurate so far". This uses `board.accuracy`.
  - The legend under the compare view lists every rostered position. A full accuracy table (ours, Sleeper, own) sits in "How players are ranked".
  - The factor table is relabelled "Why 13.6 pts (our projection)" and stays collapsed.
- **This week (7,720 → 1,956px).** Order: matchup card (one line per team), then **Lineup vs bench**, then Late swap, then How players are ranked (collapsed).
  - **Lineup vs bench** is one compact list: starters, then bench, then IR. Each row shows the slot, the player and game, a floor–ceiling bar (p10–p90, median ticked, one shared scale), ours and Sleeper's.
  - On bench rows, a dashed line marks the weakest starter he could replace.
  - **Close call** (amber edge and chip) flags a bench player within 10% of that starter, for example "−0.1 vs L. McConkey (FLEX)". The starter he threatens is marked too.
  - Chips show Start/Sit differences from Sleeper, injury status, chance to play under 95%, and high or medium flags.
  - Tapping a row opens the old roster card in place: stats, range labels, adjustments, QB, team state, every flag, experts, factor table and news link.
  - QB rows add a **vs DEF** block when `qb_matchup` exists: our QB model vs Sleeper, dropbacks, sacks and rush yards, the opponent factors as green/amber chips, defenders out, and notes.
  - The Roster section is gone because its content now lives in those rows.
- **Waivers (6,784 → 1,640px).**
  - The tab leads with **Your moves**.
    - With `waivers.plan`: FAAB now, total bid and money left. Then numbered steps showing add/drop, bid, likely and contested prices, gains, why, and "if" conditions. Fallbacks get an outlined number and a "Fallback for #2" chip. Below that, "What you end up with" outcomes and how claims are processed.
    - Without a plan: the best target, any K/DEF stream or switch, FAAB and priority.
  - Then **Targets** as compact rows (name, team, availability, "for <drop>", gain a week, bid). Each row expands to the full stats, bye and playoff opponents, notes, injury-replacement warning and bid detail.
  - Collapsed folds, each with a one-line summary: Pushed down by returns (`returns_demoted`, which the old page never showed), Kicker ("Hold J. Bates"), Defense ("Stream WAS"), Drop candidates, League FAAB, Waiver schedule.
- **Byes.** Clash count in the card header. The grid fits 375px without truncation. Playoff columns are shaded and a clash week is red in the header.
- **Wrap (6,923 → 3,934px).**
  - Result and tiles first, then Scenarios.
  - Your players: actual vs projected per row. Misses of 3+ points are open with their lesson, the rest are one tap.
  - Biggest misses, Accuracy, Scorecard, Challengers and Model suggestions are folds with summaries ("10 weeks graded · 3 warnings"). A fold opens on its own when it has a warning, promotion or recommendation.
- **League (2,921 → 1,144px).** Tiles for my playoff, bye and title odds and projected wins, plus my rank. The full standings table, all keepers and every team's keepers are one tap away.

## Tests
- `tests/smoke.mjs`:
  - Expects "Lineup vs bench" and "Late swap" on This week, and a Waivers tab that leads with "Your moves".
  - Checks that the tab's decision (`#compare`, `#plan`) starts on the first screen, and that every tab-bar button is at least 44×44px.
  - Re-checks sideways scroll with every collapsed section opened.
  - Accepts `text` expectations.
- `tests/test_page.py`:
  - `test_plan_board`: plan, QB matchup, accuracy, `sleeper_pts`/`own_pts` and a constructed close call.
  - `test_sparse_board`: optional fields stripped from players, waivers and the board.
  - The compare-row bar count in `test_matchup_board` is updated.
- The fixture screenshots `after_fixture_waivers_plan.png` and `after_fixture_week_qb.png` (dark) show the plan and QB block, which the live board doesn't carry yet.

## Open items for the backend
- `waivers.targets[].sleeper_pts` and `kicker/defense.stream[].sleeper_pts`: rendered as `Slp x` when present.
- The plan's `add` entries could carry `news_url`, so each step can link the news.
- `players[].qb_matchup`, `players[].sleeper_pts`, `players[].own_pts`, `board.accuracy` and `waivers.plan` are all ready on the page. The live board has none of them yet.
