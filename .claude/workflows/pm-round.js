export const meta = {
  name: 'pm-round',
  description: 'Projects run by project-manager agents: plan granular tasks, fresh workers, a fresh checker, PM review; args.projects, each may carry chief-of-staff feedback, owner decisions, or a saved plan/done to resume',
  whenToUse: 'Every project round, and every redo after the chief of staff reviews a PM report',
  phases: [
    { title: 'Plan', detail: 'PM agent per project splits it into up to 3 granular tasks' },
    { title: 'Work', detail: 'one fresh worker per task, in dependency order' },
    { title: 'Verify', detail: 'fresh checker per project: scorer from committed inputs, both gates, diff vs do-not-touch and switch states' },
    { title: 'Review', detail: 'PM checks results, closes or rebuts each checker gap, writes and commits the report' },
  ],
}

// RESUME, NOT RE-PLAN (owner, 26 Dec 2026: "Do all three (Recommended)"; reports/harness_review.md R3).
// A round stopped by a usage limit or a dead container is resumed, never re-planned:
//  1. Same container (the run's journal still exists): relaunch with the same script and the same args,
//     Workflow({scriptPath: '.claude/workflows/pm-round.js', args: <same args>, resumeFromRunId: '<runId>'}).
//     The unchanged prefix of agent() calls (the PM plan, finished workers) comes back from cache; the first
//     failed or unstarted call and everything after it run live. Change nothing in args, or the cache misses.
//  2. After a restart (journal gone): each PM plan and each worker result is committed on the project branch as
//     reports/runs/<key>/r<round>-plan.json and reports/runs/<key>/r<round>-<task>.json. Re-run with, per project,
//     plan = the parsed r<round>-plan.json and done = [the parsed r<round>-<task>.json files]. The PM plan step is
//     skipped; tasks whose record says status "done" are not re-run (a "partial" one re-runs from its checkpoint
//     commits, told what the last attempt reported). Scripts can't read files, so the chief of staff (or the
//     scheduled resume prompt: "resume run <runId>", else "resume <key> r<round> from reports/runs") reads them.

const COMMON = `
You work in the nfl_fantasy repo (CLAUDE.md is loaded). Rules for this job:
- Research tasks change nothing live; build tasks change only what the project brief names. A switch changes only when a decision in reports/owner_decisions.jsonl (or the brief) says so; otherwise leave it as it is on main. Never push, never touch blend-train, never merge. Commit on your worktree's branch only (git add only the files you mean; never git add -A because .cache is a symlink). Commit trailer:
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01JLYG4YP2hKJTYWyZYUPUpY
- Machine: 4 CPUs shared with other jobs. export OPENBLAS_NUM_THREADS=1. numpy-free runtime test: PYTHONPATH=/tmp/claude-0/s/411218860976/scratchpad/nonp. Offline fitting may use numpy.
- After any local board build, revert data/trade_values_history.json and reports/challenger_log.json.
- Adoption: protocol.verdict with protocol.season_check (owner, 24 Dec: 2026 is one season, not the final call): 2-SE and small-win need two thirds of seasons won or tied; sound path pooled and targeted z >= -1; any single season (2026 included) blocks only below z -2. Any arm that refits trees or boosted models registers 3 seeds (protocol.DEFAULT_SEEDS; Registry.register(..., refits=True)) and a season blocks only below z -2 on every seed (protocol.seed_merge, seed_spread beside each season's z); name the seed count in the acceptance test. Report results pooled and season by season, 2026 as one season among them. Pre-register the one primary with protocol.Registry BEFORE scoring; report every variant. Nested walk-forward for anything tuned. Read reports/derivation_protocol.md.
- Judge on miss size (MAE vs actual fantasy points) AND pick-right on close pairs; lead with those.
- Tests: run scripts/dev/pr_ready.py (gate with numpy and --no-numpy, docs_check --base origin/main, git merge-tree vs origin/main; --only tests.mod ... for a narrow branch); paste its three lines.
- Read only the rules_detail.md sections named.
- Topic rules live in .claude/rules/<topic>.md and are part of the rules (owner, 26 Dec 2026: "Split it, rules unchanged (Recommended)"); one loads when you open a file its paths match. Before changing anything, read the rules files the brief names and any whose paths match the files you will change.
- OWNER DECISIONS (owner, 26 Dec 2026: "Do all three (Recommended)"): before acting, read reports/owner_decisions.jsonl (one JSON line per owner answer: date, verbatim quote, decision, binds, supersedes). Read the worktree's copy and \`git show origin/main:reports/owner_decisions.jsonl\`; use every line either has. A later line overrides one it supersedes. These decisions bind over the brief and this prompt: where they conflict, follow the decision and say so in your report (quote the line).
`

// args: {projects: [{key, worktree, branch, brief, round?, feedback?, decisions?, plan?, done?}]}
// plan, done = optional resume inputs (see RESUME above): a saved PLAN_SCHEMA object and WORK_SCHEMA results.
// feedback = the chief of staff's written review of the previous round (mistakes, gaps, what to redo).
// decisions = optional: the lines of reports/owner_decisions.jsonl that touch this project, pasted verbatim
// (the agents read the whole file anyway; pasting puts the ones that matter in front of them).
const PROJECTS = (args && args.projects) || []
if (!PROJECTS.length) throw new Error('pass args.projects')
const dec = p => p.decisions ? `\nOWNER DECISIONS IN FORCE for this project (verbatim from reports/owner_decisions.jsonl; these override anything older you read, the brief included):\n${p.decisions}\n` : ''
const rnd = p => p.round || 1
const tag = p => p.round ? ' r' + p.round : ''
const tid = id => String(id).replace(/[^A-Za-z0-9_-]/g, '-')
const runFile = (p, name) => `reports/runs/${p.key}/r${rnd(p)}-${name}.json`
const fb = p => p.feedback ? `\nROUND ${p.round || 2}: CHIEF OF STAFF FEEDBACK on the previous round. Fix every point; re-plan only the work these points need; keep what was right; say in the report what changed and why:\n${p.feedback}\n` : ''

const PLAN_SCHEMA = {
  type: 'object',
  properties: {
    tasks: {
      type: 'array', maxItems: 3,
      items: {
        type: 'object',
        properties: {
          id: { type: 'string', description: 'short, letters, digits, - or _ (it names the run record file)' },
          title: { type: 'string' },
          instructions: { type: 'string', description: 'complete, self-contained brief for a fresh worker: goal, files to read, commands, outputs, acceptance test, what not to touch, call budget' },
          kind: { type: 'string', enum: ['research', 'build'] },
        },
        required: ['id', 'title', 'instructions', 'kind'],
      },
    },
    registration: { type: 'string', description: 'the pre-registered primary, written before any scoring' },
    binding_decisions: { type: 'array', items: { type: 'string' }, description: 'verbatim quotes from reports/owner_decisions.jsonl (with their dates) that this plan relies on; empty if none applies' },
  },
  required: ['tasks', 'registration', 'binding_decisions'],
}

const WORK_SCHEMA = {
  type: 'object',
  properties: {
    id: { type: 'string' },
    status: { type: 'string', enum: ['done', 'partial', 'failed'] },
    summary: { type: 'string', description: 'numbers first: what was measured, results, files written, commits' },
    commits: { type: 'array', items: { type: 'string' } },
  },
  required: ['id', 'status', 'summary', 'commits'],
}

const VERIFY_SCHEMA = {
  type: 'object',
  properties: {
    gaps: {
      type: 'array', description: 'only gaps that affect correctness (unreproduced or wrong number, failing test, touched do-not-touch file, switch with no decision behind it, missing report or registration); no style',
      items: {
        type: 'object',
        properties: {
          gap: { type: 'string' },
          evidence: { type: 'string', description: 'the command run and the decisive part of its output' },
        },
        required: ['gap', 'evidence'],
      },
    },
    scorer: { type: 'string', description: 'scorer command re-run from committed inputs and its headline numbers vs the claims, or "no registered scorer"' },
    gate_no_numpy: { type: 'string', description: 'the "Ran N tests" line and OK/FAILED of the numpy-hidden gate' },
    gate_numpy: { type: 'string', description: 'which CI numpy-list suites were run with numpy, the "Ran N tests" line and OK/FAILED' },
    dont_touch: { type: 'string', description: 'files changed vs origin/main that the brief or the rules forbid, or "none"' },
    switch_states: {
      type: 'array',
      items: {
        type: 'object',
        properties: { name: { type: 'string' }, branch: { type: 'string' }, main: { type: 'string' }, decision: { type: 'string', description: 'verbatim owner_decisions.jsonl quote with date, the brief line, or "none"' } },
        required: ['name', 'branch', 'main', 'decision'],
      },
    },
  },
  required: ['gaps', 'scorer', 'gate_no_numpy', 'gate_numpy', 'dont_touch', 'switch_states'],
}

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string', enum: ['passes', 'fails', 'inconclusive'] },
    headline: { type: 'string', description: 'two plain sentences for the owner: result in miss size and pick-right, and what it would change' },
    owner_question: { type: 'string', description: 'the one decision for the owner, or empty if none' },
    report: { type: 'string' },
    last_commit: { type: 'string' },
    open_issues: { type: 'string' },
    gaps_answered: {
      type: 'array', description: "one entry per fresh-checker gap",
      items: {
        type: 'object',
        properties: {
          gap: { type: 'string' },
          answer: { type: 'string', enum: ['closed', 'rebutted', 'open'] },
          evidence: { type: 'string', description: 'closed: the fix commit and the re-run output; rebutted: the command and output that show the gap is not real' },
        },
        required: ['gap', 'answer', 'evidence'],
      },
    },
    switch_states: {
      type: 'array', description: 'every switch the project touched, as it stands at last_commit',
      items: {
        type: 'object',
        properties: {
          name: { type: 'string', description: 'module.CONSTANT or data file key' },
          value: { type: 'string', description: 'its value at last_commit (and on main, if different)' },
          decision: { type: 'string', description: 'the verbatim owner_decisions.jsonl quote (with date) that sets it, or "unchanged from main"' },
        },
        required: ['name', 'value', 'decision'],
      },
    },
  },
  required: ['verdict', 'headline', 'owner_question', 'report', 'last_commit', 'open_issues', 'gaps_answered', 'switch_states'],
}

// Fable fallback (owner, 26 Dec 2026, on the Fable limit: "Carry on on Opus (Recommended)"). A 'fable' call that
// returns null (terminal API error, e.g. the usage limit) or throws is retried once, same prompt, on 'opus'.
// onOpus[key] lists the steps that ran on Opus; it goes into the PM review prompt and the returned result.
// Deterministic, so a resumeFromRunId replay rebuilds the same list from the cached calls.
const onOpus = {}
async function run(key, prompt, opts) {
  if (opts.model !== 'fable') return agent(prompt, opts)
  let r = null, why = 'no result (usage limit or terminal API error)'
  try { r = await agent(prompt, opts) } catch (e) { why = 'error: ' + String((e && e.message) || e).slice(0, 200) }
  if (r) return r
  const step = opts.label || 'step'
  log(`${step}: Fable failed (${why}); retrying once on Opus`)
  const r2 = await agent(`${prompt}
NOTE: this step runs on Opus because its Fable call failed (${why}); the owner allowed this (26 Dec 2026: "Carry on on Opus (Recommended)"). Say so in your report.`, { ...opts, model: 'opus', label: `${step} (Opus fallback)` })
  ;(onOpus[key] = onOpus[key] || []).push(r2 ? step : `${step} (Opus fallback also failed)`)
  return r2
}

const results = await pipeline(
  PROJECTS,
  async p => {
    if (p.plan) { log(`${p.key}${tag(p)}: resuming from the saved plan; PM plan skipped`); return p.plan }
    const plan = await run(p.key, `You are the PROJECT MANAGER for one research project. You do not run the heavy work yourself: read enough code and reports to split the project into at most 3 granular, sequential tasks, each a complete brief for a fresh worker who knows nothing else (worktree ${p.worktree}, branch ${p.branch}). Write the pre-registration (one primary) yourself and commit it to the registry in the worktree before returning, so workers score against it. Budget: about 25 tool calls.
In binding_decisions, quote every owner decision the plan relies on; copy the ones each task needs into that task's instructions.
Last step: write the exact object you return (tasks, registration, binding_decisions) as JSON to ${runFile(p, 'plan')} in the worktree and commit it ("Run record: ${p.key} r${rnd(p)} plan"), so a restarted round can resume from it.
${COMMON}${dec(p)}
${p.brief}${fb(p)}`, { label: `PM plan: ${p.key}${tag(p)}`, phase: 'Plan', schema: PLAN_SCHEMA, model: 'fable' })
    if (!plan) throw new Error(`${p.key}: PM plan returned nothing`)
    return plan
  },
  async (plan, p) => {
    const given = new Map((p.done || []).filter(Boolean).map(d => [tid(d.id), d]))
    const done = []
    for (const t of plan.tasks) {
      const saved = given.get(tid(t.id))
      if (saved && saved.status === 'done') { log(`${p.key}${tag(p)}: ${t.id} already done; not re-run`); done.push(saved); continue }
      const prior = done.map(d => `- ${d.id} (${d.status}): ${d.summary}`).join('\n') || '(none yet)'
      const r = await run(p.key, `You are a WORKER on one granular task. Worktree: ${p.worktree} (cd there; branch ${p.branch}). Do exactly this task, test it, commit, and return.
${COMMON}${dec(p)}
Pre-registered primary (do not change it): ${plan.registration}
Owner decisions the plan relies on: ${(plan.binding_decisions || []).join(' | ') || '(none named)'}
${p.feedback ? 'Chief of staff feedback this round is addressed by your task; read it:\n' + p.feedback + '\n' : ''}Earlier tasks' results:
${prior}
YOUR TASK ${t.id}: ${t.title}
${t.instructions}
${saved ? `A previous attempt at this task stopped (${saved.status}) and reported: ${saved.summary} (commits ${(saved.commits || []).join(',')}). Continue from its checkpoint commits; don't redo finished steps.\n` : ''}Last step: write the exact object you return (id, status, summary, commits = your work commits) as JSON to ${runFile(p, tid(t.id))} in the worktree and commit it ("Run record: ${p.key} r${rnd(p)} ${tid(t.id)}"), so a restarted round can skip finished work.`, { label: `${p.key}${tag(p)}: ${t.id}`, phase: 'Work', schema: WORK_SCHEMA, model: t.kind === 'build' ? 'opus' : 'fable' })
      done.push(r || { id: t.id, status: 'failed', summary: 'worker returned nothing', commits: [] })
    }
    return { plan, done }
  },
  // Fresh checker (reports/harness_review.md R2): sees the brief, the decisions, the registration and the branch,
  // never the PM's reasoning or task plans. Worker summaries go in only as claims to test, not as evidence.
  async (w, p) => {
    const v = await agent(`You are a fresh CHECKER for one project. You did not plan or build it and you get none of the project manager's reasoning: only the brief, the owner decisions, the registered primary, the workers' claims (claims to test, never evidence) and the branch. Worktree ${p.worktree} (cd there; branch ${p.branch}). Change and commit nothing; if a command leaves tracked files changed, git checkout them. Budget: about 35 tool calls.
${COMMON}${dec(p)}
Checks, each with the command you ran and its output as evidence:
1. Registered scorer: if the registration or the brief names a scorer, re-run it from committed inputs only (no scratchpad files or uncommitted caches) and compare the headline numbers (miss size, pick-right, z pooled and by season) with the claims to their stated precision. If the project has none, say "no registered scorer".
2. PR-ready check: python3 scripts/dev/pr_ready.py (gate with numpy and numpy hidden, docs_check --base origin/main, git merge-tree vs origin/main); paste its three lines. For a narrow branch add --only <modules>: the test modules the branch touches or that cover the files it changes, among CI's numpy list (.github/workflows/board.yml OFFLINE_TESTS + TRAIN_TESTS); the full run if scripts/ changed widely.
3. numpy-hidden runtime: PYTHONPATH=/tmp/claude-0/s/411218860976/scratchpad/nonp python3 scripts/dev/gate.py --no-numpy (the numpy-free PYTHONPATH as well as the gate's own hiding), its Ran line.
4. git diff --stat origin/main...HEAD against the brief's do-not-touch list and the rules above (no blend-train, no .cache, no data/trade_values_history.json or reports/challenger_log.json from a local build).
5. Switch states: every switch the diff touches, its value on the branch and on origin/main, and the owner_decisions.jsonl line (or brief line) that sets it. A switch changed with no decision behind it, or left contrary to a decision, is a gap.
Return only gaps that affect correctness; skip style. An empty gaps list is a fine answer when everything reproduces.
Project brief:
${p.brief}${fb(p)}
Pre-registration: ${w.plan.registration}
Workers' claims (to test):
${w.done.map(d => `- ${d.id} (${d.status}): ${d.summary} commits ${(d.commits || []).join(',')}`).join('\n')}`, { label: `Verify: ${p.key}${tag(p)}`, phase: 'Verify', schema: VERIFY_SCHEMA, model: 'opus' })
    return { ...w, verify: v || { gaps: [{ gap: 'the fresh checker returned nothing: run both gates and re-run the scorer yourself', evidence: 'checker agent returned null' }], scorer: 'not run', gate_no_numpy: 'not run', gate_numpy: 'not run', dont_touch: 'not checked', switch_states: [] } }
  },
  (w, p) => run(p.key, `You are the PROJECT MANAGER reviewing your project's finished tasks. Worktree ${p.worktree}, branch ${p.branch}. Check each worker's claims against the files and numbers (re-run anything cheap that looks off; fix small gaps yourself), make sure the report exists, states the pre-registered primary's verdict from protocol.verdict, every variant, miss size and pick-right, and that every switch the project touched stands as reports/owner_decisions.jsonl (or the brief) sets it, else as on main, with tests passing (run the relevant tests with the numpy-free PYTHONPATH); list them in switch_states. Commit. Budget: about 30 tool calls.
${COMMON}${dec(p)}
Project brief:
${p.brief}${fb(p)}
Pre-registration: ${w.plan.registration}
Owner decisions the plan relies on: ${(w.plan.binding_decisions || []).join(' | ') || '(none named)'}
Steps that ran on Opus because Fable was limited (name them in your report): ${(onOpus[p.key] || []).join('; ') || 'none'}
Worker results:
${w.done.map(d => `- ${d.id} (${d.status}): ${d.summary} commits ${(d.commits || []).join(',')}`).join('\n')}
FRESH CHECKER (an agent that saw none of your reasoning) found these gaps. Close or rebut each one in gaps_answered: closed = fixed, with the fix commit and the re-run output; rebutted = the command and output that show it is not real. While any gap is open, or the checker's gate or scorer failed and you have not fixed it, the verdict cannot be 'passes'. Say in the report how each was answered.
${w.verify.gaps.length ? w.verify.gaps.map((g, i) => `${i + 1}. ${g.gap} [evidence: ${g.evidence}]`).join('\n') : '(no gaps)'}
Checker's runs: scorer: ${w.verify.scorer} | gate --no-numpy: ${w.verify.gate_no_numpy} | numpy suites: ${w.verify.gate_numpy} | do-not-touch: ${w.verify.dont_touch}
Checker's switch states: ${w.verify.switch_states.map(x => `${x.name} branch=${x.branch} main=${x.main} (${x.decision})`).join('; ') || 'none touched'}`, { label: `PM review: ${p.key}${tag(p)}`, phase: 'Review', schema: REVIEW_SCHEMA, model: 'fable' }),
)
return results.map((r, i) => {
  const key = PROJECTS[i].key
  if (!r) return { key, verdict: 'inconclusive', stopped: 'the round stopped before the PM review (see the run log); resume it (RESUME at the top)', ran_on_opus: onOpus[key] || [] }
  return { key, ...r, ran_on_opus: onOpus[key] || [] }
})