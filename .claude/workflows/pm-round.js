export const meta = {
  name: 'pm-round',
  description: 'Projects run by project-manager agents: plan granular tasks, fresh workers, PM review; args.projects, each may carry chief-of-staff feedback for a redo round',
  whenToUse: 'Every project round, and every redo after the chief of staff reviews a PM report',
  phases: [
    { title: 'Plan', detail: 'PM agent per project splits it into up to 3 granular tasks' },
    { title: 'Work', detail: 'one fresh worker per task, in dependency order' },
    { title: 'Review', detail: 'PM checks results, writes and commits the report' },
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
- Adoption: protocol.verdict with protocol.season_check (owner, 24 Dec: 2026 is one season, not the final call): 2-SE and small-win need two thirds of seasons won or tied; sound path pooled and targeted z >= -1; any single season (2026 included) blocks only below z -2. Report results pooled and season by season, 2026 as one season among them. Pre-register the one primary with protocol.Registry BEFORE scoring; report every variant. Nested walk-forward for anything tuned. Read reports/derivation_protocol.md.
- Judge on miss size (MAE vs actual fantasy points) AND pick-right on close pairs; lead with those.
- Read only the rules_detail.md sections named.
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

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string', enum: ['passes', 'fails', 'inconclusive'] },
    headline: { type: 'string', description: 'two plain sentences for the owner: result in miss size and pick-right, and what it would change' },
    owner_question: { type: 'string', description: 'the one decision for the owner, or empty if none' },
    report: { type: 'string' },
    last_commit: { type: 'string' },
    open_issues: { type: 'string' },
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
  required: ['verdict', 'headline', 'owner_question', 'report', 'last_commit', 'open_issues', 'switch_states'],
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
  (w, p) => run(p.key, `You are the PROJECT MANAGER reviewing your project's finished tasks. Worktree ${p.worktree}, branch ${p.branch}. Check each worker's claims against the files and numbers (re-run anything cheap that looks off; fix small gaps yourself), make sure the report exists, states the pre-registered primary's verdict from protocol.verdict, every variant, miss size and pick-right, and that every switch the project touched stands as reports/owner_decisions.jsonl (or the brief) sets it, else as on main, with tests passing (run the relevant tests with the numpy-free PYTHONPATH); list them in switch_states. Commit. Budget: about 30 tool calls.
${COMMON}${dec(p)}
Project brief:
${p.brief}${fb(p)}
Pre-registration: ${w.plan.registration}
Owner decisions the plan relies on: ${(w.plan.binding_decisions || []).join(' | ') || '(none named)'}
Steps that ran on Opus because Fable was limited (name them in your report): ${(onOpus[p.key] || []).join('; ') || 'none'}
Worker results:
${w.done.map(d => `- ${d.id} (${d.status}): ${d.summary} commits ${(d.commits || []).join(',')}`).join('\n')}`, { label: `PM review: ${p.key}${tag(p)}`, phase: 'Review', schema: REVIEW_SCHEMA, model: 'fable' }),
)
return results.map((r, i) => r && { ...r, ran_on_opus: onOpus[PROJECTS[i].key] || [] })