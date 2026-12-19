# RB close calls: why our picks trail Sleeper's there, and the refit that was tried (19 Dec 2026)

Owner, 19 Dec 2026: "We want to be correct as frequently as possible." On the option card: **"RB close-call refit
(Recommended), Also check routes run"**. Routes run wait on nflverse: there is no 2026 participation file yet
(2025's file came on 10 Feb 2026), so they are not in this job.

Code: `scripts/research_rb_close_calls.py` (`where | cause | register | score | ceiling`). Registry:
`reports/registry/research_rb_close_calls.jsonl` (registered and committed in f793dba, before scoring).

**Verdict: no refit of the numbers we hold makes us pick right more often. Nothing is wired, no switch exists or
changed, no training run is needed.** The gap to Sleeper on RB close calls is information Sleeper's line holds
and ours does not, and it sits in one place: backs on teams implied 24+ who also have a key teammate out or a hot
streak.

## Results (registered forms; rolling origin 2021-26, identical rows, paired)

Form: served + w × (Base − served), w refit each week on the rows before it. The miss is judged by
`protocol.verdict` (clustered by team-game); pick-right on the same pairs before → after (both backs in our top 48
with a Sleeper line, our two numbers within 3 points; pair differences clustered by week).

| Variant | Miss, pooled | Won or tied | 2026 | Targeted rows (top 48 moved 0.25+) | Starters (top 24) | Close calls right, before → after (z) | After, v Sleeper's 57.2% | Starter close calls | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| **rb_mix_startable (primary)**: rows served 6+, w by lowest miss | −0.02% (z −0.4) | 5/6 | +0.10% (z 0.8) | −0.07% (z −0.3, n 1,552) | 0.00% (z 0.0) | 56.34% → 56.17% (**z −1.4**) | −1.0 (z −1.9) | 54.13% → 54.29% (z 0.8) | **Not wired**: the miss is level (sound path) but pick-right falls past the −1 bar |
| rb_mix_all: every row, starters weighted up | −0.08% (z −1.0) | 5/6 | +0.10% (z 0.8) | +0.03% (z 0.1) | −0.01% (z −0.1) | 56.34% → 56.14% (z −1.4) | −1.0 (z −1.9) | 54.13% → 54.25% (z 0.5) | fail |
| rb_mix_pairs: rows served 6+, w by most earlier close calls right | +0.03% (z 0.8) | 6/6 | +0.11% (z 1.0) | +0.15% (z 0.7, n 806) | +0.08% (z 1.2) | 56.34% → 56.26% (z −0.9) | −0.9 (z −1.7) | 54.13% → 54.26% (z 0.7) | fail (no path on the miss; picks level) |
| rb_mix_cell: only 24+ with a mate out or hot | −0.01% (z −0.7) | 5/6 | z −1.0 | −0.38% (z −0.7, n 117) | −0.02% (z −0.7) | 56.34% → 56.31% (z −1.1) | −0.8 (z −1.7) | 54.13% → 54.11% (z −0.3) | fail |

- In 2026 alone the primary lifts close calls 56.17% → 56.57% (z 1.6), and all four forms were level or better on
  starter pairs; over six seasons none clears z 1. The fitted w is large (0.40-0.45 by 2026) and still buys
  nothing out of sample: the two numbers are equally good and equally uninformed where it matters.
- Tagged close calls (24+ with hot or mate out) after the primary: 56.66% → 56.25% (z −1.9). The refit makes the
  trailing cell worse, not better.
- The primary's "sound path" on the miss is a level result (−0.02%), not a recommendation.

## Step 1: where the picks trail (today's served RB number, reproduced)

4,588 rosterable RB rows with a Sleeper line, 107,354 pairs, 40,381 close. Ours / Sleeper (difference, z):

| Season | Close calls | All pairs | Starter pairs (top 24) | Starter close calls |
|---|---|---|---|---|
| 2021-26 | 56.3% / 57.2% (−0.8, z −1.6) | 67.3% / 67.6% (−0.2, z −0.9) | 59.5% / 59.6% (z −0.2) | 54.2% / 54.8% (z −0.8) |
| 2021 | 56.9% / 57.0% | 67.0% / 66.8% | 59.2% / 58.2% | 54.1% / 53.3% |
| 2022 | 56.3% / 56.7% | 66.1% / 66.3% | 59.6% / 60.6% | 55.6% / 56.6% |
| 2023 | 56.0% / 56.9% | 67.4% / 67.6% | 55.6% / 56.6% | 52.4% / 54.0% |
| 2024 | 56.2% / 57.7% (z −1.0) | 69.3% / 69.8% | 58.5% / 58.3% | 53.1% / 53.3% |
| 2025 | 56.5% / 59.0% (z −2.1) | 67.0% / 67.8% (z −1.7) | 61.3% / 61.4% | 55.2% / 56.7% |
| 2026 | 56.2% / 55.3% (+0.9, z 0.5) | 67.1% / 66.7% | 64.6% / 64.4% | 55.6% / 55.1% |

The deficit is 2024-25; 2026 is ahead on every measure. Among starters we are level in every view.

**Which tag trails once overlaps are removed** (each close pair in exactly one cell, by the tags either back carries):

| Cell | Close pairs | Ours / Sleeper (difference, z) |
|---|---|---|
| none of the three | 6,702 | 55.8% / 54.4% (+1.4, z +1.5) |
| mate out only | 6,999 | 56.4% / 56.3% (0.0) |
| hot only | 2,105 | 55.6% / 55.8% (−0.2) |
| hot + mate out | 2,094 | 57.4% / 57.8% (−0.4) |
| implied 24+ only | 8,749 | 56.2% / 56.6% (−0.5, z −0.5) |
| implied 24+ + mate out | 7,229 | 57.0% / 59.2% (**−2.1, z −2.3**) |
| implied 24+ + hot | 3,349 | 56.2% / 58.2% (−2.0, z −1.2) |
| implied 24+ + hot + mate out | 3,154 | 56.3% / 61.1% (**−4.8, z −3.8**) |

No tag trails alone. A hot back or a mate out on an ordinary offence is level; a 24+ offence with nothing else
going on is level. **The gap is the combination: a good offence plus a change in who gets the work** (13,732 close
pairs, a third of the total).

## Step 2: the cause

**It is not a layer, a weight or the line's shape.** The same close pairs, called by each number in turn:

| Number calling the pair | Close calls right | v Sleeper (z) | Tagged close pairs | Miss, rosterable rows |
|---|---|---|---|---|
| stack before the shift | 56.17% | −0.99 (−2.0) | 56.22% | 5.731 |
| + median shift | 56.15% | −1.01 | 56.21% | 5.733 |
| + line lean to the Base model | 56.21% | −0.95 | 56.28% | 5.731 |
| + high-line lift | 56.21% | −0.95 | 56.28% | 5.731 |
| + triggered recency = served | **56.34%** | −0.82 (−1.6) | 56.45% | 5.732 |
| Base model alone | 55.83% | −1.34 (−2.4) | 55.88% | 5.734 |
| context stack, rank-free | 55.96% | −1.20 | 56.00% | 5.748 |
| simple blend (Base, linear, trees) | 55.17% | −1.99 (−3.6) | 55.17% | 5.775 |
| any single member (linear, trees, hierarchical, credibility) | 53.7-54.2% | −3.0 to −3.5 | 53.5-54.1% | 5.86-5.92 |
| Sleeper's line | 57.16% | | 57.71% | 5.811 |

- The served number is already the best caller we have; the line lean and the high-line lift move no pick (+0.06,
  0.00), triggered recency adds +0.13. The stack beats every member by 2 points or more.
- A logit on close pairs (who scores more, given our gap) gives **no weight** to the implied total (z 0.4), to
  implied over 24 (z −0.4), to the hot streak (z −0.9), to lead back (z 0.0) or to snap share; a small one to Base
  minus served (z 2.8, the registered form, which then failed out of sample) and to last-4 expected points (z 1.8,
  already served by triggered recency). Sleeper minus served: z 9.4.
- **The ceiling of re-weighting** (diagnostic; a pair logit on every fact we hold, fitted on earlier seasons, calling
  2022-26's close pairs): 55.51% against the served number's 56.24% (−0.74, z −2.5). Add Sleeper's line to the same
  logit: 57.44% (+1.20, z 2.5). So nothing we hold, however weighted, closes the gap; Sleeper's line does.
- **Where Sleeper knows more** (rosterable rows, our miss v Sleeper's):

| Rows | n | Our miss | Sleeper's | Our edge (z) | Above our number |
|---|---|---|---|---|---|
| implied under 24 | 2,884 | 5.54 | 5.72 | +3.0% (4.3) | 49.7% |
| implied 24+, no mate out, not hot | 1,054 | 5.82 | 5.83 | +0.2% (0.2) | 49.9% |
| implied 24+ with a mate out or hot | 650 | 6.44 | 6.20 | **−3.8% (−2.5)** | 50.2% |
| ... lead back | 359 | 7.37 | 7.18 | −2.6% (−1.5) | 54.6% |
| ... not the lead | 291 | 5.29 | 5.00 | −5.8% (−2.1) | 44.7% |
| implied 24+, a receiver out (no 40%+ back out) | 325 | 6.38 | 5.97 | −6.9% (−3.3) | 48.9% |
| implied 24+, a 40%+ carry back out | 200 | 6.13 | 6.12 | −0.1% | 55.5% |
| under 24 with a mate out or hot | 1,151 | 5.64 | 5.68 | +0.7% (0.6) | 52.3% |

Our numbers are centred in every cell (50% above), so this is not a lift or a shrink that is missing: Sleeper's
line differs from ours by more here (1.97 points on average against 1.54) and is right about it. Those are role
calls made from news (who takes the red-zone and passing-down work this week), the accuracy hunt's item 2.

## Leads (read after scoring; ten cells were read, so a lone z of 2 to 3 is partly chance; none is a result)

- **The backup in a good offence.** Non-lead backs at 25+ with a mate out or hot score above our number 42.7% of
  the time (n 206, z −2.1; 47.1% before the high-line lift). By season 38%, 44%, 47%, 52%, 56%, 48%: it has faded
  and is not stable. Lead backs in the same spot run 53.2% above. A form for next time: the high-line lift for the
  lead back only. It belongs in the red-zone job, where the lead back's goal-line work is the same question.
- **A receiver out on a 24+ team** (n 325): Sleeper's miss is 6.9% smaller (z −3.3; 2026 −13.3%, z −2.1), and our
  non-lead backs there run 42.4% above. Our RB number takes more from a receiver's absence than the backs get.
- Dated news on who gets the work (written news signals, kickoff-time actives) is the input that would close this;
  it waits on a season of dated signals (end of 2027 rule).

## Not registered, and why

- A one-sided line lean on RB high totals: the lean moves no pick (+0.06) and the logit weight on the line is zero.
- A hot-streak term for lead backs on 24+ teams: hot and lead both carry zero weight given our number.
- Re-fitting the stack inside the training job with starter rows weighted up: the served form of it (rb_mix_all,
  rb_mix_startable) is level on the miss and lowers pick-right, so a training run was not worth its minutes.

## How it was measured

- **Rows:** the RB mate-out job's frame (`research_rb_mate_out.py frame`): `origin/blend-train` walk-forward series,
  `FIELDS_VERSION` 17, served as a live build serves them (rank member behind the 3-day gate, weekly median shift,
  line lean, high-line lift, triggered recency), rolling origin 2021-26; copied to `.cache/rbclose/frame.pkl`. It
  reproduces the accuracy hunt's RB line exactly (56.3% v 57.2%, z −1.6; 67.3% v 67.6%).
- **Tags** (the gap hunt's): team implied 24+; hot = last 3 games 4+ points over his season; key teammate out = the
  Base model's flag (20%+ of targets or 40%+ of carries).
- **Pairs:** same week, both in our top 48 with a Sleeper line; a scored tie counts half; equal numbers left out.
- Not rebuilt from raw; no store, export, switch, page or data file changed. Sleeper's line is a benchmark only.

## Reproduce

```
cp <rbmate worktree>/.cache/rbmate/frame.pkl .cache/rbclose/frame.pkl     # or research_rb_mate_out.py frame
python3 scripts/research_rb_close_calls.py where | cause | register | score | ceiling
```
