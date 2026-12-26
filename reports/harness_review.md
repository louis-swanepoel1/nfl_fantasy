# Agent harness review (26 Dec 2026)

Owner, 26 Dec 2026: "Ensure our agent harnessing is optimal for what we're doing. Do best practice research and investigate if we need improvement. Remember to check good sources. Random posts on redit will only create slop".

Research only: nothing in the code or the workflow was changed. Sources are official lab and tool-maker writing and peer-reviewed papers; the list is at the end, with the hosts this session could not open.

## 1. Verdict

**The harness is fit for purpose.** Its structure (one small job per fresh agent, written briefs, worktrees, pre-registration, independent review of decision logic, checkpoint commits, a three-round cap) is what the sources recommend. The failures in the record come from three gaps, not from the structure:
1. Workers can't see the latest decisions.
2. The workflow's only review is the PM checking its own plan.
3. A stopped round is restarted from scratch instead of resumed.

| Rank | Change | Benefit | Effort |
|---|---|---|---|
| 1 | Owner decisions and harness state where every agent reads them (a binding-decisions field in each brief, and the chief of staff's branch landed on `main` daily) | Removes the "answer not in the repo" class of mistake | S |
| 2 | A verify stage in `pm-round.js`: a fresh agent re-runs the primary from committed inputs, runs both gates and checks the don't-touch list, before the PM review | Catches what self-review misses before it reaches the chief of staff | S |
| 3 | Resume, don't re-plan, after a usage limit: `resumeFromRunId`, plus each worker's result committed so a new container can skip finished tasks | Saves a re-plan and repeated work at every limit stop | S |

Also worth doing: 4. three seeds by default for any retrained arm (S); 5. a PR-ready check and per-branch archive files to end the `rules_detail.md` conflicts (S); 6. a slimmer CLAUDE.md through path-scoped rules files (M, needs the owner's OK because it moves his rulebook).

## 2. Recommendations

### R1. Owner decisions and harness state where every agent reads them (S)
- **Today:** the chief of staff's log, the PM rule and the workflow exist only on `claude/derive-constants`. That branch is 92 commits ahead of `origin/main`, nearly all of them "Backlog: ..." subjects.
  - On `origin/main`, `BACKLOG.md` is 1,144 lines against 1,333 on that branch.
  - `main`'s CLAUDE.md has no project-manager rule; the branch's has one at line 215.
  - `.claude/workflows/pm-round.js` and `projects/*.json` are not on `main`.
- **Why it matters:** worktrees are cut from `origin/main` (this one included), so a PM or worker reads a BACKLOG without the owner's latest answers.
- **What guards decisions today:** `pm-round.js` COMMON says only "Never turn a switch on unless the brief says the owner approved it". An answer that isn't copied into the brief therefore reads as "off". This is the mechanism behind the reported case of a PM leaving a switch off that the owner had turned on. I found the mechanism, not that incident's own text.
- **Contradictions agents are reading today:** CLAUDE.md "Save tokens" still says "Agents use the session's model, no per-agent override (owner, 1 Dec)". But `BACKLOG.md` (8 Dec) moved chores to a cheaper model, and `pm-round.js` pins `model: 'fable'` and `'opus'`.
- **Sources:**
  - Anthropic, *Effective harnesses for long-running agents*: each new session gets its bearings from a progress file and the git log before working. Structured JSON is used for state because "models are less likely to inappropriately change or overwrite" it than Markdown.
  - Anthropic, *How we built our multi-agent research system*: each subagent needs "a clear objective, an output format, guidance on which tools and sources to use, and explicit task boundaries". Vague briefs led to misread tasks.
  - Claude Code memory docs: "if two instructions contradict each other, Claude may pick one arbitrarily". Review the files periodically "to remove outdated or conflicting instructions".
  - MAST (Cemri et al., NeurIPS 2025; abstract only): specification and system-design issues are one of the three failure families.
- **Change:**
  1. Add `reports/owner_decisions.jsonl`, append-only, one line per answer: `{date_sast, words (verbatim), binds: [switch or constant names], supersedes}`. The chief of staff appends to it when the owner answers, in the same commit as the BACKLOG note.
  2. `pm-round.js` gains `p.decisions`: the lines that touch the project, which the chief of staff pastes from that file. It goes into every PM, worker and review prompt under "OWNER DECISIONS IN FORCE (verbatim; these override anything older you read)".
  3. PLAN_SCHEMA gains `binding_decisions` (the PM echoes which ones apply). REVIEW_SCHEMA gains `switch_states` (each named switch: on/off, and the decision line that set it).
  4. The daily PR always carries the chief of staff's branch (BACKLOG, CLAUDE.md, `.claude/workflows/`), so `main` is never more than a day behind.
  5. Fix the model-override line in CLAUDE.md to what is practised: "PM and research on Fable, builds on Opus, chores cheaper (owner, 8 Dec)".
- **How we'd know:** count the chief of staff's feedback items of the type "brief or decision missed" per PM round. Today: later-r1-flat and qb-in-doubt round 1 (24 Dec), key-share round 1 ("both my brief"), season-rule ("my brief wrongly put a season count"). Target: none in the next 10 rounds.
- **Cost:** about 200 tokens per prompt; no Actions minutes.

### R2. A verify stage in `pm-round.js` before the PM review (S)
- **Today:** the Review phase is the same PM agent reviewing work it planned (`agent('You are the PROJECT MANAGER reviewing your project's finished tasks...')`). The independent review that CLAUDE.md requires for decision logic and model jobs happens outside the workflow, by the chief of staff or a separately started reviewer.
- **Evidence that independent checks find real problems here:**
  - Play-chance pair review (23 Dec): "two blocking bugs (discount applied twice to kicked-off players; the 0.70 slight-miss cut reaching QBs/K...)".
  - Both first PM projects (24 Dec) were sent back after passing their PM review: an unregistered option, no full gate, wrong trailers, and the page's 0.95 fallback ignoring the switch.
  - PR 144 failed two numpy-only test groups in CI after local work.
  - The chief of staff reported a fix as deployed when it wasn't (BACKLOG, 26 Dec, "I had misreported it as deployed"): the claim had no check behind it.
- **Sources:**
  - Huang et al., *Large Language Models Cannot Self-Correct Reasoning Yet* (ICLR 2024; abstract only): without external feedback, models "struggle to self-correct ... at times, their performance even degrades". Direction: external feedback such as tools.
  - Zheng et al., *Judging LLM-as-a-Judge* (NeurIPS 2023; abstract and secondary summary only): LLM judges show self-enhancement bias, favouring their own outputs.
  - Claude Code best practices: give the agent "something it can run that comes back pass or fail". Use "a reviewer that hasn't seen how the code was written". Ask for *evidence*: "the command it ran and its output". Tell reviewers to report "gaps that affect correctness and skip style", because "a reviewer that's asked to find problems will always find *something*".
  - Anthropic, *Building effective agents*: evaluator-optimizer fits "when we have clear evaluation criteria". Agents should get "ground truth from the environment at each step".
  - MAST: task verification (premature termination, no or incorrect verification) is one of the three failure families.
- **Change:** add a `Verify` phase between Work and the PM review, one fresh agent per project. Its prompt gets the brief, the registration, the decisions (R1) and the worker summaries, and nothing of the PM's reasoning. Its tasks:
  1. Re-run the registered scorer from committed inputs and confirm the headline numbers (miss size, pick-right, z by season) to the stated precision.
  2. Run `python3 scripts/dev/gate.py` and `python3 scripts/dev/gate.py --no-numpy` (the tool already runs both CI lists) and return both "Ran N" lines.
  3. `git diff --stat origin/main...` against the brief's don't-touch list and the switch states.
  4. Report only correctness-affecting gaps, as `{claim, reproduced: yes/no, evidence}`.

  The PM review then receives those verdicts and must close or rebut each one. A `fails` from verify can't be reported as `passes`. Page-only projects keep the chief of staff's review (owner, 2 Dec); verify still runs the gates.
- **How we'd know:** the share of PM reports the chief of staff sends back, and the blocking findings found after a PM "passes" (PR CI failures, later review bugs). Expect both to fall within two weeks.
- **Cost:** one agent of about 30–40 calls per project round, on the same model. It should repay itself by avoiding even one redo round (a PM plan, up to 3 workers and a PM review). No Actions minutes; it prevents CI re-runs like PR 144's.

### R3. Resume, don't re-plan, after a usage limit (S)
- **Today:**
  - The 26 Dec checkpoint: "Restart is scheduled for 13:02 SAST ... as a new PM round with resume feedback". A new PM re-reads the code and re-plans work it had already planned.
  - Limit stops so far: 8 Dec, 23 Dec (twice), 26 Dec.
  - The 23 Dec container replacement lost a running rebuild.
  - The Fable limit stopped three PM jobs at once (26 Dec, "WR carry-over switch-on, later-median's review and future-next-week mid-run"), because `pm-round.js` pins every PM and research worker to Fable.
- **Sources:**
  - Anthropic, *How we built our multi-agent research system*: "Restarting long-running agents from scratch is costly". Build systems that "resume from where the agent was when the errors occurred", with "regular checkpoints".
  - The Workflow tool's own reference (in-session): relaunching with `resumeFromRunId` returns "the longest unchanged prefix of agent() calls" from cache; the first failed or never-started call runs live; results are recorded in the run's `journal.jsonl`. The journal is in the session directory, so it doesn't survive a container replacement.
  - *Effective harnesses for long-running agents*: progress notes plus git commits let a fresh session pick up mid-task.
- **Change:**
  1. **Same container:** relaunch the same script and args with `resumeFromRunId`. The plan and the finished workers come back from cache, and only the stopped worker restarts (on top of its checkpoint commits).
  2. **New container:** each worker's last step writes its WORK_SCHEMA result to `reports/runs/<key>/r<round>-<task>.json` and commits it. The chief of staff passes `completed` (those files) in `args.projects[i]`. The script then skips the plan if `p.plan` is given and skips completed tasks. Scripts can't read files, so it goes through args.
  3. The scheduled-resume prompt says "resume run <runId>" rather than "new round".
  4. **Owner question (don't decide it for him):** when Fable is limited and Opus isn't, may research workers continue on Opus, or should they wait for the reset?
- **How we'd know:** at the next limit stop, the resumed round's PM plan costs 0 calls (cached), and no task is re-done.
- **Cost:** one small JSON commit per worker; less total work.

### R4. Three seeds by default for anything retrained (S)
- **Today:** seeds are added after a surprise.
  - `reports/one_season_blocks.md`: "15 no longer block when re-read (4 re-walked: retraining noise ...)".
  - Season guard: "a reseed alone reads 2025 z +2.35, so mostly noise" (RB split; the blocking −2.10 was "an older build, one seed").
- **Source:** Bouthillier et al., *Accounting for Variance in Machine Learning Benchmarks* (MLSys 2021; abstract only): variation from data sampling, initialisation and hyperparameter choice noticeably moves results. Comparisons should account for it by randomising more sources of variation.
- **Change:** `protocol.Registry` entries for any arm that refits trees or boosted models carry `seeds` (default 3). A season counts as blocking only if its z is below −2 on every seed, and the report shows the seed spread beside each season's z. The brief template's acceptance test names the seed count.
- **How we'd know:** no more "re-walked: retraining noise" reversals; fewer owner questions that are reopened.
- **Cost:** 3× CPU for tree refits on the local machine (4 shared CPUs: schedule these alone); no Actions minutes, no change to the weekly training job.

### R5. A PR-ready check and per-branch archive files (S)
- **Today:**
  - COMMON tells workers to test with numpy hidden only. PR 144 then failed the numpy job (a test read the shipped 2020 switch; two `rescore` modules collided).
  - In two weeks on `main`, 99 commits touched `reports/rules_detail.md` and 140 touched CLAUDE.md. In 26 merges (rules_detail) and 42 (CLAUDE.md) both sides had changed the file. Conflicts are recorded on PRs 104/105 and 144; the rule "replaced lines archived verbatim" makes every rule change append to the same section.
- **Source:** Claude Code best practices: the most useful line in CLAUDE.md is the command that runs the check; ask for the output as evidence. Small, separate changes are standard code-review practice (Google's engineering-practices guide; host blocked here, so not cited for any specific wording).
- **Change:**
  1. `scripts/dev/pr_ready.py` runs `gate.py` in both modes, `docs_check.py` and `git merge-tree` against `origin/main`, and prints three lines. The chief of staff pastes them in the PR body; COMMON's test line becomes "run `scripts/dev/gate.py` and `--no-numpy`; paste both Ran lines".
  2. Replaced CLAUDE.md wording goes to a new file per branch, `reports/archive/<yyyy-mm-dd>-<branch>.md` (new files never conflict). `rules_detail.md` Part 2 keeps one line pointing to the folder; its current text stays, only new archive entries move.
- **How we'd know:** no PR fails the numpy job after local work; archive conflicts drop to near zero.
- **Cost:** about 5 minutes of local CPU per PR; it saves a 3-minute numpy job re-run per failure plus the rebuild.

### R6. A slimmer CLAUDE.md through path-scoped rules (M; plan to the owner first)
- **Today:** CLAUDE.md is 224 lines but 116,860 bytes (about 29,000 tokens), and every agent and workflow worker loads it.
- **Sources:**
  - Claude Code memory docs: "target under 200 lines per CLAUDE.md file. Longer files consume more context and reduce adherence". Move instructions for part of the codebase into `.claude/rules/` files with `paths:`, "which load only when Claude works with matching files".
  - Sub-agents docs: subagents load the full CLAUDE.md hierarchy.
  - *Effective context engineering*: aim for the "smallest possible set of high-signal tokens".
- **Change:** keep League, objective, adoption and working agreement in CLAUDE.md. Move Page (about a third of the bytes) into `.claude/rules/page.md` (`paths: index.html, scripts/display.py, scripts/suggestions.py, tests/smoke.mjs, ...`), and Waivers/Keepers detail into rules files scoped to their scripts. The wording stays the owner's, verbatim: it moves, it isn't rewritten. Check with `docs_check.py` that nothing is lost.
- **How we'd know:** tokens per worker call (the session usage view) on comparable jobs, and the count of "missed a CLAUDE.md rule" findings in reviews.
- **Cost:** one M job plus a chief-of-staff review. With prompt caching most of the 29k is cache reads, so the gain is mainly attention and adherence, plus some usage headroom. That's why this ranks below R1–R3.

## 3. What we already do well (keep)
- **One small job per fresh agent, phases as new agents, call budgets** (CLAUDE.md "Small jobs, fresh agents", "Where the tokens go"). Backed by: *Effective context engineering* (context rot; subagents return condensed 1,000–2,000-token results); the multi-agent research post (token use explains about 80% of performance variance, and explicit effort rules stopped over-investment).
- **Written briefs with goal, files, acceptance test and don't-touch list.** Backed by: the multi-agent research post (objective, output format, tools, boundaries) and the Claude Code sub-agents docs ("include what they need in the task you hand them").
- **Worktree per agent; agents commit, never push; checkpoint commits after each step.** Backed by: *Effective harnesses for long-running agents* (commit after each change so work can be recovered and reverted).
- **Independent reviewer for decision logic and model changes; page-only changes reviewed by the chief of staff.** Backed by: Huang et al., Zheng et al., Claude Code best practices (a reviewer that hasn't seen the code).
- **Deterministic checks over judgment:** offline gate, numpy job, browser smoke test, mutation runs, `scripts/dev/gate.py`. Backed by: Claude Code best practices (pass/fail checks; CI and tests as the "deterministic" layer).
- **Pre-registration, rolling origin, every variant reported.** This is standard experimental hygiene and the same reason Bouthillier et al. give for accounting for variance before calling a win.
- **Stopping condition: at most 3 PM rounds, then the owner decides; structured output schemas in the workflow.** Backed by: *Building effective agents* ("stopping conditions (such as a maximum number of iterations)", "pause for human feedback at checkpoints").
- **Two agents at most for small jobs, one for big.** Backed by: the multi-agent research post (most coding tasks have fewer truly parallel parts; multi-agent costs about 15× the tokens of chat).

## 4. What not to do
- **No more layers or a wider fan-out** (PMs of PMs, more than 3 workers a project, parallel coding agents on shared files). *Building effective agents*: add complexity "only when it demonstrably improves outcomes". The multi-agent research post: domains with shared context and many dependencies are a poor fit; coding has fewer parallel parts.
- **No panels of reviewers per finding, and don't fix every minor finding.** Claude Code best practices: a reviewer asked to find problems always finds something, and fixing everything adds layers and tests for impossible cases. Our "fix round closes blocking findings only" rule is right; keep it.
- **Don't let an LLM review replace a re-run.** A number in a report is verified by re-running the script (R2), not by another agent reading it (Huang et al.; Zheng et al.).
- **Don't fix ignored rules with emphasis or more CLAUDE.md lines.** Claude Code best practices: if Claude keeps missing a line, adding IMPORTANT "probably won't fix it"; the file is too long, or the rule belongs in a hook. Keep enforced hooks few ("If you ever find yourself at forty of them, most are probably preferences").
- **Don't fork whole conversations into workers.** Fresh, briefed agents keep context small (sub-agents docs; *Effective context engineering*).

## Sources
Read in full or in the relevant sections:
- Anthropic, *Building effective agents*: https://www.anthropic.com/engineering/building-effective-agents (simplest first; orchestrator-workers and evaluator-optimizer; ground truth; stopping conditions).
- Anthropic, *How we built our multi-agent research system*: https://www.anthropic.com/engineering/multi-agent-research-system (brief contents, effort scaling, about 15× tokens, resume from failure, checkpoints, when multi-agent fits badly).
- Anthropic, *Effective harnesses for long-running agents*: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents (progress file, git log, JSON state, test before new work).
- Anthropic, *Effective context engineering for AI agents*: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (context rot, smallest high-signal set, note-taking, condensed subagent returns).
- Claude Code docs, *Best practices*: https://code.claude.com/docs/en/best-practices (short CLAUDE.md, pass/fail checks, evidence, fresh reviewer, "skip style", hooks for rules that can't have exceptions).
- Claude Code docs, *Memory*: https://code.claude.com/docs/en/memory (under 200 lines; contradictions; `.claude/rules/` with `paths:`).
- Claude Code docs, *Subagents*: https://code.claude.com/docs/en/sub-agents (fresh context plus the CLAUDE.md hierarchy; read-only reviewers; model order).
- Workflow tool reference (in-session `workflow-authoring` skill): `resumeFromRunId`, journal, model and effort per agent.

Abstract or search snippet only; the full text was not opened because the host is blocked in this session:
- Cemri, Pan et al., *Why Do Multi-Agent LLM Systems Fail?* (NeurIPS 2025), https://arxiv.org/abs/2503.13657: 14 failure modes in 3 families (system design/specification, inter-agent misalignment, task verification).
- Huang et al., *Large Language Models Cannot Self-Correct Reasoning Yet* (ICLR 2024), https://arxiv.org/abs/2310.01798.
- Zheng et al., *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena* (NeurIPS 2023), https://arxiv.org/abs/2306.05685.
- Bouthillier et al., *Accounting for Variance in Machine Learning Benchmarks* (MLSys 2021), https://proceedings.mlsys.org/paper_files/paper/2021/hash/0184b0cd3cfb185989f858a1d9f5c1eb-Abstract.html.

Blocked and not used for any claim: OpenAI, *A practical guide to building agents* (cdn.openai.com); Google engineering practices (google.github.io); DeepMind publications (deepmind.google); arxiv.org and neurips.cc full texts. These hosts have to be allowed in the session's network settings before they can be read.
