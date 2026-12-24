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

const COMMON = `
You work in the nfl_fantasy repo (CLAUDE.md is loaded). Rules for this job:
- Research tasks change nothing live; build tasks change only what the project brief names. Never turn a switch on unless the brief says the owner approved it; never push, never touch blend-train, never merge. Commit on your worktree's branch only (git add only the files you mean; never git add -A because .cache is a symlink). Commit trailer:
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01JLYG4YP2hKJTYWyZYUPUpY
- Machine: 4 CPUs shared with other jobs. export OPENBLAS_NUM_THREADS=1. numpy-free runtime test: PYTHONPATH=/tmp/claude-0/s/411218860976/scratchpad/nonp. Offline fitting may use numpy.
- After any local board build, revert data/trade_values_history.json and reports/challenger_log.json.
- Adoption: protocol.verdict with protocol.season_check (owner, 24 Dec: 2026 is one season, not the final call): 2-SE and small-win need two thirds of seasons won or tied; sound path pooled and targeted z >= -1; any single season (2026 included) blocks only below z -2. Report results pooled and season by season, 2026 as one season among them. Pre-register the one primary with protocol.Registry BEFORE scoring; report every variant. Nested walk-forward for anything tuned. Read reports/derivation_protocol.md.
- Judge on miss size (MAE vs actual fantasy points) AND pick-right on close pairs; lead with those.
- Read only the rules_detail.md sections named.
`

// args: {projects: [{key, worktree, branch, brief, round?, feedback?}]}
// feedback = the chief of staff's written review of the previous round (mistakes, gaps, what to redo).
const PROJECTS = (args && args.projects) || []
if (!PROJECTS.length) throw new Error('pass args.projects')
const fb = p => p.feedback ? `\nROUND ${p.round || 2}: CHIEF OF STAFF FEEDBACK on the previous round. Fix every point; re-plan only the work these points need; keep what was right; say in the report what changed and why:\n${p.feedback}\n` : ''

const PLAN_SCHEMA = {
  type: 'object',
  properties: {
    tasks: {
      type: 'array', maxItems: 3,
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          title: { type: 'string' },
          instructions: { type: 'string', description: 'complete, self-contained brief for a fresh worker: goal, files to read, commands, outputs, acceptance test, what not to touch, call budget' },
          kind: { type: 'string', enum: ['research', 'build'] },
        },
        required: ['id', 'title', 'instructions', 'kind'],
      },
    },
    registration: { type: 'string', description: 'the pre-registered primary, written before any scoring' },
  },
  required: ['tasks', 'registration'],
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
  },
  required: ['verdict', 'headline', 'owner_question', 'report', 'last_commit', 'open_issues'],
}

const results = await pipeline(
  PROJECTS,
  p => agent(`You are the PROJECT MANAGER for one research project. You do not run the heavy work yourself: read enough code and reports to split the project into at most 3 granular, sequential tasks, each a complete brief for a fresh worker who knows nothing else (worktree ${p.worktree}, branch ${p.branch}). Write the pre-registration (one primary) yourself and commit it to the registry in the worktree before returning, so workers score against it. Budget: about 25 tool calls.
${COMMON}
${p.brief}${fb(p)}`, { label: `PM plan: ${p.key}${p.round ? ' r' + p.round : ''}`, phase: 'Plan', schema: PLAN_SCHEMA, model: 'fable' }),
  async (plan, p) => {
    const done = []
    for (const t of plan.tasks) {
      const prior = done.map(d => `- ${d.id} (${d.status}): ${d.summary}`).join('\n') || '(none yet)'
      const r = await agent(`You are a WORKER on one granular task. Worktree: ${p.worktree} (cd there; branch ${p.branch}). Do exactly this task, test it, commit, and return.
${COMMON}
Pre-registered primary (do not change it): ${plan.registration}
${p.feedback ? 'Chief of staff feedback this round is addressed by your task; read it:\n' + p.feedback + '\n' : ''}Earlier tasks' results:
${prior}
YOUR TASK ${t.id}: ${t.title}
${t.instructions}`, { label: `${p.key}${p.round ? ' r' + p.round : ''}: ${t.id}`, phase: 'Work', schema: WORK_SCHEMA, model: t.kind === 'build' ? 'opus' : 'fable' })
      done.push(r || { id: t.id, status: 'failed', summary: 'worker returned nothing', commits: [] })
    }
    return { plan, done }
  },
  (w, p) => agent(`You are the PROJECT MANAGER reviewing your project's finished tasks. Worktree ${p.worktree}, branch ${p.branch}. Check each worker's claims against the files and numbers (re-run anything cheap that looks off; fix small gaps yourself), make sure the report exists, states the pre-registered primary's verdict from protocol.verdict, every variant, miss size and pick-right, and that any switch is OFF with tests passing (run the relevant tests with the numpy-free PYTHONPATH). Commit. Budget: about 30 tool calls.
${COMMON}
Project brief:
${p.brief}${fb(p)}
Pre-registration: ${w.plan.registration}
Worker results:
${w.done.map(d => `- ${d.id} (${d.status}): ${d.summary} commits ${d.commits.join(',')}`).join('\n')}`, { label: `PM review: ${p.key}${p.round ? ' r' + p.round : ''}`, phase: 'Review', schema: REVIEW_SCHEMA, model: 'fable' }),
)
return results