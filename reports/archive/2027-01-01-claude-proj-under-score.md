# Replaced wording, branch claude/proj-under-score (1 Jan 2027)

Owner, 1 Jan 2027: "when looking at "this week", when I select a player, I want his projection to come up small under
what he actually received". An opened played row now shows "Proj 8.7" small under the score (`projCell`, hidden on a
closed row); the "Projected 8.7 before kickoff" line in the opened row is gone. The line below is the text before the
change; the new wording is in `.claude/rules/page.md` (Page › This week › After kickoff).

## .claude/rules/page.md

  - **After kickoff:** only his score; nothing else mentions him (`suggestions.played`). **"Final" only when the build saw the game final** (owner, 25 Dec 2026: "It may not happen again"; one helper, `scoreState` in `index.html`): over by the page clock but not final at build, the build's score reads "As of HH:MM" (build time), never "Final". (d: Page › After kickoff)
