# Replaced wording, branch claude/keeper-adp (1 Jan 2027)

Owner, 29 Dec 2026 (chat): "For our keepers, I want them compared to the pro's adp projection. I.e. bryant adp according to
experts is 56 so keeping him for a 7th could be worth it as an example"; option cards 29 Dec: "Show it, and test it
(Recommended)", "Redraft PPR ADP (Recommended)", "Experts' rank as a round, judge on 2027 (Recommended)". Every keeper row now
shows the experts' price as a round beside its cost (`adp.attach`, printed by the page as built). The lines below are the
text before the change; the new wording is in CLAUDE.md (League › Keepers, Expert ranks are a Base input again),
`.claude/rules/keepers.md` (League) and `.claude/rules/page.md` (Keepers (More)). The new keeper sub-bullet replaced nothing.

## CLAUDE.md

- **Expert ranks are a Base input again** (owner, 7 Dec 2026: "Include it then. Everywhere it helps"; `reports/research_ranks_back.md`, `ranks_back_build.md`, `ranks_back_review.md`). `own_model.py` reads the FantasyPros weekly, rest-of-season and preseason rank within position at RB and WR (plus `om_rb_esh`), and the weekly rank at TE, from the latest scrape dated strictly before the game's date. **RB and WR count them only when that weekly scrape is at most 3 days old** (`RANK_FRESH_DAYS`, `RANK_GATED_POS`, `rank_fresh`/`uses_ranks`; scrapes are Fridays, so Saturday to Monday games); otherwise, and for any row without a scrape (`NEEDS`), the rank-free model of the same build serves, so a midweek number is unchanged. TE has no age limit. Served gain, rolling origin 2021–26, every season won or tied: RB +0.48% (z 4.3, stack refitted), WR +0.08% (z 3.7), TE +0.36% (z 3.9). The blend's own RB and TE rank member stays; its champion member and the feature store stay rank-free. Also restored: the keeper WR dynasty rank (League, above) and the Draft board's expert order (Page). Ranks are shown nowhere else and never as a number outside the Draft board. No ranks at QB, K, DEF. The ledger records the scrapes (`signals_week_*.json`). Watch: TE 2025 −0.52% (z −1.8); weeks +2 to +5 step a little between Thursday and Friday builds.

## .claude/rules/page.md

- **Keepers (More)** (`#keepers`; owner, 4 Dec 2026: "listing keepers like waivers"): verdict hero first (who to keep with rounds, or keep nobody), my candidates ranked one line each (round, `p_worth`, `option`; tap for why), then **Gamble on**, always built: open when fewer than 2 are possible keepers (a needs-a-pick one counts), else folded as "Long shots (N)" (`keepers.gamble_list`: mine and free agents keeping at round 7+, not K/DEF, by option, ≤ 8, a long-shot list), then every team's keepers, keepers to spare and trade-back folded. Keepers stay off other tabs except a one-line mark on Waivers rows; Trades keeps keeper trade value and Get a pick (linking here).
