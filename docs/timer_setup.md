# On-time builds: setting up the timer

Owner, 29 Dec 2026: "Start builds on time ourselves (Recommended)". GitHub starts most scheduled builds hours late
(33 of the last 35 regular builds over an hour late, median 5 h 13 min). A free outside timer, cron-job.org, asks
GitHub to start each regular build at its time. GitHub's own late run for that build then builds nothing. If the
timer stops, GitHub's late runs build as before, so the site never depends on it.

You need one cron-job.org account, one GitHub token and seven timer jobs (five builds, two training runs). About
20 minutes, once.

The token is a password. Type it into cron-job.org only: never into the repo, a file, an issue or a chat (Claude
included). The repo is public.

## 1. Make the GitHub token

1. On github.com, tap your picture > **Settings** > **Developer settings** > **Personal access tokens** >
   **Fine-grained tokens** > **Generate new token**.
2. **Token name:** `cron-job.org builds`.
3. **Resource owner:** louis-swanepoel1 (the repo's owner).
4. **Expiration:** 1 year (or the longest offered). Put a reminder in your calendar a week before it ends. GitHub
   also emails before expiry. When it expires the timer's calls fail with 401 and GitHub's own late builds carry on.
5. **Repository access:** **Only select repositories** > pick **nfl_fantasy** only.
6. **Permissions** > **Repository permissions** > **Actions:** **Read and write**. Nothing else. (GitHub adds
   **Metadata: Read-only** by itself; leave it.)
7. **Generate token**, then copy it. GitHub shows it once. Keep the page open for step 3.

## 2. Make the cron-job.org account

1. Sign up at cron-job.org (free) and confirm the email.
2. **Settings:** time zone can stay as it is: each job below sets its own time zone to UTC.

## 3. Make the seven jobs

For each row of the table below: **Cronjobs** > **Create cronjob**.

1. **Title:** the row's name, e.g. `Board 04:10`.
2. **URL:** the row's URL (board or training):
   - board: `https://api.github.com/repos/louis-swanepoel1/nfl_fantasy/actions/workflows/board.yml/dispatches`
   - training: `https://api.github.com/repos/louis-swanepoel1/nfl_fantasy/actions/workflows/train_blend.yml/dispatches`
3. **Execution schedule:** **Custom**. Set **Time zone: UTC** (so you never change anything when clocks
   change), then the minute, hour, days of the week and months from the table's UTC column.
4. **Advanced** tab:
   - **Request method:** POST.
   - **Headers** (four, name then value):
     - `Accept` : `application/vnd.github+json`
     - `Authorization` : `Bearer <token>` (the word Bearer, a space, then the token you copied)
     - `X-GitHub-Api-Version` : `2022-11-28`
     - `Content-Type` : `application/json`
   - **Request body:** the row's body, exactly, spaces included.
5. **Notifications:** turn on "notify me when an execution fails".
6. **Save**, then **Test run**: it should say **204**.

A test run starts a real run: it builds, or skips if that time's build already ran. Either is fine: the
check never lets two builds stand for the same time.

## The table

SAST is UTC + 2 (no daylight time). The UTC column is what you type in.

| Name | URL | UTC (type this) | SAST (when it runs for you) | Request body |
|---|---|---|---|---|
| Board 04:10 | board | 04:10, every day | 06:10, every day | `{"ref":"main","inputs":{"slot":"10 4 * * *"}}` |
| Board 16:10 | board | 16:10, Mon Tue Thu Fri Sat | 18:10, Mon Tue Thu Fri Sat | `{"ref":"main","inputs":{"slot":"10 16 * * 1,2,4,5,6"}}` |
| Board Wed 16:10 | board | 16:10, Wed | 18:10, Wed | `{"ref":"main","inputs":{"slot":"10 16 * * 3"}}` |
| Board 01:10 | board | 01:10, Sun Thu Sat | 03:10, Sun Thu Sat | `{"ref":"main","inputs":{"slot":"10 1 * * 0,4,6"}}` |
| Board 22:10 | board | 22:10, Thu Fri Sat | 00:10, Fri Sat Sun (the next day) | `{"ref":"main","inputs":{"slot":"10 22 * * 4,5,6"}}` |
| Training Tue | training | 13:17, Tue, Sep-Dec | 15:17, Tue, Sep-Dec | `{"ref":"main","inputs":{"slot":"17 13 * 9-12 2"}}` |
| Training Wed (catch-up, optional) | training | 13:17, Wed, Sep-Dec | 15:17, Wed, Sep-Dec | `{"ref":"main","inputs":{"slot":"17 13 * 9-12 3"}}` |

Notes:

- The two 16:10 rows are separate on purpose: Wednesday's also rebuilds every other team's board.
- Training runs September to December only: set the months to Sep, Oct, Nov, Dec. Outside them GitHub's own
  schedule doesn't run it either.
- The Wednesday training is a catch-up for a Tuesday that had nothing to fit yet; it stops in about a minute when
  there's nothing new. It's optional but cheap.

## 4. Check it worked

After the next timed run (e.g. Board 16:10 at 18:10 SAST):

1. cron-job.org > the job > **History**: the run shows **204**.
2. GitHub > the repo > **Actions** > **Build board and deploy Pages**: a run with event **workflow_dispatch** at
   about 18:10 SAST. Open it: it has a job step named **Slot 10 16 * * 1,2,4,5,6** and the build ran.
3. Hours later GitHub's own late run for the same time appears (event **schedule**): its build job is **skipped**.
   That is the check working: one build per time, on time.
4. The page's header says "Updated" within a few minutes of 18:10 SAST.

Training: the same, under **Actions** > **Train the model blend (weekly)**, step **Slot 17 13 * 9-12 2**.

## When it fails

| cron-job.org shows | Meaning | Fix |
|---|---|---|
| 401 | Token expired, wrong or not "Bearer <token>" | Make a new token (step 1), paste it into each job's Authorization header |
| 403 | Token lacks Actions: Read and write | Edit the token's permissions on GitHub |
| 404 | Wrong URL, or the token doesn't cover nfl_fantasy | Check the URL against the table; check the token's repository access |
| 422 | The body is malformed (an input name other than `slot`, broken JSON, or `ref` not `main`) | Copy the body again from the table |
| 204, but the GitHub run fails at the Slot step | The slot text isn't one of the times above | Copy the body again; the run's log names the valid slots |

Whatever fails, GitHub's own late builds keep running, so the site is at worst as late as before.

If the build times ever change in `board.yml`, this table changes with them: an old slot is refused (the run
fails at its Slot step) until the job's body is updated.
