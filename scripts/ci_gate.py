"""CI gate for team-news builds (standard library only; runs before the build job).

Inactives come out about 90 minutes before kickoff. A team-news build must start after
them and finish before kickoff. GitHub starts scheduled runs late (5-160 minutes in Nov
2026) and skips many, so each window has several crons, 15 minutes apart, and this gate
lets the first one that runs in time build and skips the rest:

- build only if some kickoff today has its inactives out (kickoff - 90 min, + 5 min slack)
  and is still LAST_START_MIN or more away (fast build ~4-7.5 min + deploy + margin);
- skip if a board build already started after the inactives of every such kickoff; a run
  counts only if its build job ran and succeeded or is still running (build_start), so a
  gate-stopped run, a run still waiting on its own gate or a failed build never closes a
  window;
- builds here take the fast path (FAST_BUILD=1: the weekly wrap comes from the cache).

The final-whistle build (owner, 16 Dec 2026: "wrap update needs to happen after the last game ended";
25 Dec 2026, after a mid-game score stayed on the page for hours: "It may not happen again"): once ANY
game is final (its kickoff + gameclock.GAME_LENGTH), the first gated cron within FINAL_WINDOW builds on
the fast path, unless a counted build (build_start rules) already started after the LATEST such final; a
build that started before it, mid-game, never closes it, and a later game's final re-opens it. The week's
last game is the special case that also rebuilds the Wrap's kept block from the final scores
(wrap_live.refresh_frozen runs in every build). Its crons follow each usual slot's final (Thursday,
Sunday early, late and night, Monday, late-season Saturday nights; board.yml "# final whistle"); any
other gated cron in the window (and every regular build) also closes it, if it saw the game final.

Confirmed final (owner, 25 Dec 2026, a game longer than 4 h: the 4 h 08 build saw it unfinished, closed the
window and nothing rebuilt when it ended; registry reports/registry/final_confirmed.jsonl): the window of a game
whose final window is open reads, at most once a run, Sleeper's schedule feed through gameclock's own parser
(gameclock.sleeper_status, stamp, confirmed_of; the nflverse result confirms too), game by game (final follow-up,
reports/registry/final_followup.jsonl, rule R2: a long game no longer holds back the others at its kickoff):
- every game at the kickoff not complete -> skip, "waiting: ... not confirmed final" (the window stays open);
- some game complete, or with no feed -> no counted build since its 4 h mark builds, even while another game at
  that kickoff is still on; a build since it that hasn't deployed yet (running, or started under DEPLOY_LAG ago)
  skips; else the deployed board's clock (board.json "clock": confirmed / unconfirmed / clock_final, built, week;
  one GET, only then) says what the build saw: final (confirmed, or by the clock) or moved past the week ->
  closed; unconfirmed or built before the 4 h mark -> skip while a game there is still not complete, else build,
  at most MAX_EXTRA extra builds per window; unreadable -> closed (today's rule).
Wait-out (rule R1, owner 25 Dec 2026: "It may not happen again"): from kickoff + WAIT_OUT (gameclock.GAME_LENGTH
+ CONFIRM_WAIT = 7 h, the instant gameclock.state rules the game final by the clock) "not complete" reads as no
feed, and the window, open FINAL_GRACE longer (to kickoff + 7 h 30), is decided on the 7 h mark: closed if the
deployed board saw the game final; else one build unless a counted build started since the 7 h mark (MAX_EXTRA
does not count the builds before it); such a build still deploying skips; unreadable -> closed. Each night slot
(and Sunday's) has a "# final whistle" cron at kickoff + 7 h 00-7 h 20 for it (board.yml).

The new-ranks build (owner, 19 Dec 2026: "When do the expert ranks normally get included? Time the build
for then"): DynastyProcess scrapes the FantasyPros ranks on Fridays and our builds first saw them between
Friday 11:16 and Saturday 08:22 UTC, while RB and WR use a weekly rank only when it is at most 3 days old.
Its crons (RANKS_CRONS: every 30 minutes Friday 09:20-15:50, Saturday 05:20-08:50) run decide_ranks only:
build when the file's latest scrape_date is newer than the latest scrape the prediction ledger recorded
(builds write it to the private ledger repo's signals_week_WW.json, key "ecr"; LEDGER_REPO and the LEDGER_TOKEN
secret from board.yml, never this public repo: without the token the ledger reads as unreadable and the gate skips) and no counted build that
started after the scrape landed is still running; after RANKS_MAX_TRIES finished builds since it landed
that didn't record it, stop for the day (a broken fetch never loops). That build is a FULL build
(fast=false: the fast path reuses the saved state) and outputs ranks=true, so the workflow drops the
cached ranks file (the build otherwise reuses a copy up to 12 hours old). Anything it can't read skips.

Regular crons (minute 10) and pushes don't run this gate. Kickoffs come from the nflverse
schedule, so Saturday, Christmas and Thanksgiving games need no special handling here.

    python scripts/ci_gate.py   # writes build=, fast= and ranks=true|false to $GITHUB_OUTPUT
    GATE_SCHEDULE='<cron>'      # the run's cron (board.yml passes github.event.schedule)
"""
from __future__ import annotations

import csv
import io
import json
import os
import sys
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gameclock import GAME_LENGTH  # noqa: E402  (the one game clock: a game is final this long after kickoff)
import gameclock  # noqa: E402  (confirmed final: CONFIRM_WAIT, the Sleeper feed's parser)
from sources import nflverse_team  # noqa: E402  (one team code: LAR/LA, WSH/WAS, JAC/JAX)

INACTIVES_MIN = 90       # inactives published this long before kickoff
SLACK_MIN = 5            # ... give or take a few minutes
LAST_START_MIN = 13      # fast build 4-7.5 min (measured) + deploy ~0.5 + 5 margin
MIN_WINDOW_CRONS = 3     # window crons each kickoff needs between inactives and the last start
BUILD_JOB = "build"      # job names in board.yml (the jobs API's "name"): keep them in step
DEPLOY_JOB = "deploy"
RECENT = timedelta(hours=4)
WAIT_OUT = GAME_LENGTH + gameclock.CONFIRM_WAIT   # kickoff to the end of the wait: gameclock.state's clock final
FINAL_GRACE = timedelta(minutes=30)   # the window stays open this long past WAIT_OUT, for the build that shows it
FINAL_WINDOW = gameclock.CONFIRM_WAIT + FINAL_GRACE   # the final-whistle build: from a game's 4 h mark for this long
DEPLOY_LAG = timedelta(minutes=25)  # a counted build that started this recently may not be on the site yet
MAX_EXTRA = 1            # final-whistle builds beyond the first per window when builds saw it unconfirmed
SITE_BOARD = "https://louis-swanepoel1.github.io/nfl_fantasy/data/board.json"   # what the deployed build saw
SLEEPER_FEED = "https://api.sleeper.app" + gameclock.SLEEPER_SCHEDULE            # per-game status (one GET)
NEAR = GAME_LENGTH + FINAL_WINDOW + timedelta(hours=1)   # kickoffs main() passes: any whose final window may be open

# The new-ranks build: these crons (board.yml, written exactly the same) run decide_ranks only.
RANKS_CRONS = ("20,50 9-15 * 9-12,1 5", "20,50 5-8 * 9-12,1 6")
ECR_URL = "https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_fpecr_latest.csv"
ECR_REPO, ECR_PATH = "dynastyprocess/data", "files/db_fpecr_latest.csv"
LEDGER_REF = "ledger"
RANKS_MAX_TRIES = 2      # finished builds since the scrape landed that didn't record it: then stop
RANKS_RECENT = timedelta(hours=30)


def open_slots(kickoffs: list[datetime], now: datetime) -> list[datetime]:
    """Kickoffs whose inactives are out and that a build starting now still beats."""
    return sorted({k for k in kickoffs
                   if k - timedelta(minutes=INACTIVES_MIN - SLACK_MIN) <= now <= k - timedelta(minutes=LAST_START_MIN)})


def decide(kickoffs: list[datetime], now: datetime, run_starts: list[datetime]) -> tuple[bool, str]:
    """(build?, reason). run_starts: start times of other board runs that succeeded or are
    still going."""
    slots = open_slots(kickoffs, now)
    if not slots:
        return False, "no team-news window open (inactives not out, or too close to kickoff)"
    need = max(k - timedelta(minutes=INACTIVES_MIN) for k in slots)
    done = [t for t in run_starts if t >= need]
    if done:
        return False, f"a build started at {min(done):%H:%M} UTC, after the inactives for {slots[-1]:%H:%M} UTC"
    return True, "team-news build for kickoff " + ", ".join(f"{k:%H:%M}" for k in slots) + " UTC"


def decide_final(kickoffs: list[datetime], now: datetime, run_starts: list[datetime],
                 last_kickoffs: list[datetime] = (), *, status: dict | None = None, seen=None,
                 running: list[datetime] = ()) -> tuple[bool, str]:
    """(build?, reason) for the final-whistle build: some game is final (kickoff + GAME_LENGTH)
    within FINAL_WINDOW, and no counted build has started since the latest such final. kickoffs:
    every kickoff near now; last_kickoffs: the weeks' last ones (also counted; named in the reason,
    since that build refreshes the Wrap's final scores).
    Confirmed final (all keywords None/empty: exactly the rule above): status {kickoff: per-game values, or
    one value for every game there: True (a feed confirms it over) | False (not complete) | None (no feed)}; seen {kickoff: True |
    False | None} or a callable kickoff -> that, what the deployed build saw (called only when needed);
    running: starts of counted builds still running. See final_windows."""
    lasts = set(last_kickoffs)
    finals = sorted((k + GAME_LENGTH, k in lasts) for k in set(kickoffs) | lasts
                    if k + GAME_LENGTH <= now <= k + GAME_LENGTH + FINAL_WINDOW)
    if not finals:
        return False, "no game went final in the last few hours"
    if status is None and seen is None:
        fin, last = finals[-1]          # the latest final (sorted: a last game's flag sorts after a tie)
        what = "the week's last game" if last else "a game"
        done = [t for t in run_starts if t >= fin]
        if done:
            return False, f"a build started at {min(done):%H:%M} UTC, after {what} went final at {fin:%H:%M} UTC"
        return True, f"final-whistle build: {what} went final at {fin:%H:%M} UTC"
    rows = final_windows(kickoffs, now, run_starts, last_kickoffs, status=status, seen=seen, running=running)
    builds = [why for _, verdict, why in rows if verdict == "build"]
    if builds:
        return True, builds[-1]
    return False, "; ".join(why for _, _, why in rows)


def _per_game(st) -> tuple:
    """One kickoff's feed values, game by game: feed_status's tuple, or one value standing for every game."""
    return tuple(st) if isinstance(st, (list, tuple)) else (st,)


def final_windows(kickoffs, now, run_starts, last_kickoffs=(), *, status=None, seen=None, running=()):
    """[(kickoff, verdict, reason)] per open final window, latest last. verdict: "build"; "waiting" (the feed
    says a game is not complete: open, no build); "pending" (a counted build isn't deployed yet: open); "closed"
    (a build saw it final, what it saw is unreadable, or the wait-out build ran); "cap" (MAX_EXTRA extra builds
    spent on it). status {kickoff: per-game values (feed_status) or one value for all}. The registered rules
    (final_confirmed.jsonl; final_followup.jsonl R1, R2): only a build that saw the game final closes its window
    before the 7 h mark; status is per game; from the 7 h mark "not complete" is no feed and one more build
    shows the clock's final."""
    lasts = set(last_kickoffs)
    look = seen.get if isinstance(seen, dict) else seen
    status = status or {}
    out = []
    for k in sorted(set(kickoffs) | lasts):
        fin = k + GAME_LENGTH
        if not fin <= now <= fin + FINAL_WINDOW:
            continue
        what = "the week's last game" if k in lasts else "a game"
        waited = now >= k + WAIT_OUT
        raw = _per_game(status.get(k))
        vals = tuple(None if waited and v is False else v for v in raw)
        on, n = sum(v is False for v in vals), len(vals)
        done = sorted(t for t in run_starts if t >= fin)
        if on == n:
            out.append((k, "waiting", f"waiting: {what} at {k:%H:%M} UTC not confirmed final"))
            continue
        note = (" (the wait ran out: the clock)" if waited and False in raw else
                f" ({on} of {n} still on)" if on else "" if all(vals) else " (no feed for it: the clock)")
        if not done:
            out.append((k, "build", f"final-whistle build: {what} went final at {fin:%H:%M} UTC{note}"))
            continue
        late = [t for t in done if t >= k + WAIT_OUT] if waited else done     # MAX_EXTRA ignores builds before 7 h
        pending = [t for t in late if t in set(running) or now - t < DEPLOY_LAG]
        if pending:
            out.append((k, "pending", f"a build started at {pending[-1]:%H:%M} UTC, after {what} went final at "
                                      f"{fin:%H:%M} UTC, isn't on the site yet"))
            continue
        if waited and late:
            out.append((k, "closed", f"the build at {late[0]:%H:%M} UTC started after the wait for {what} at "
                                     f"{k:%H:%M} UTC ran out"))
            continue
        saw = look(k) if look else None
        if saw is None:
            out.append((k, "closed", f"a build started at {done[0]:%H:%M} UTC, after {what} went final at {fin:%H:%M} UTC"
                                     f"{'' if look is None else ' (what it saw is unreadable)'}"))
        elif saw:
            out.append((k, "closed", f"the build at {done[-1]:%H:%M} UTC saw {what} at {k:%H:%M} UTC final"))
        elif on:
            out.append((k, "waiting", f"waiting: {on} of {n} games at {k:%H:%M} UTC not confirmed final; the build at "
                                      f"{done[-1]:%H:%M} UTC saw the rest"))
        elif not waited and len(done) > MAX_EXTRA:
            out.append((k, "cap", f"{len(done)} builds since {what} at {k:%H:%M} UTC went final; leaving it to the clock"))
        else:
            out.append((k, "build", f"final-whistle build: the build at {done[-1]:%H:%M} UTC saw {what} at "
                                    f"{k:%H:%M} UTC unconfirmed{note}"))
    return out


def window_games(games: list[dict], kickoff, now: datetime) -> dict[datetime, list[dict]]:
    """{kickoff: its games} for kickoffs whose final window is open now (no feed call otherwise)."""
    out: dict[datetime, list[dict]] = {}
    for g in games:
        try:
            k = kickoff(g)
        except Exception:  # noqa: BLE001
            continue
        if k and k + GAME_LENGTH <= now <= k + GAME_LENGTH + FINAL_WINDOW:
            out.setdefault(k, []).append(g)
    return out


def _all(vals: list) -> bool | None:
    """False if any is False, True if all are True, else None (no feed for one of them)."""
    return False if any(v is False for v in vals) else True if vals and all(v is True for v in vals) else None


def feed_status(open_games: dict[datetime, list[dict]], fetch=None) -> dict[datetime, tuple]:
    """{kickoff: (confirmed per game, in open_games' order)} from Sleeper's schedule feed (one GET a season)
    and the nflverse result, read through gameclock (sleeper_status, stamp, confirmed_of). Never raises: no
    feed -> None for the game."""
    fetch = fetch or (lambda url: json.loads(_get(url, "application/json")))
    games = [g for gs in open_games.values() for g in gs]
    seasons = sorted({str(g.get("season")) for g in games})
    status: dict | None = {}
    try:
        for s in seasons:
            status.update(gameclock.sleeper_status(fetch(SLEEPER_FEED.format(season=s))))
    except Exception as e:  # noqa: BLE001
        print(f"Sleeper schedule feed unavailable ({type(e).__name__}); the clock decides those games")
        status = None
    out = {}
    for k, gs in open_games.items():
        vals = []
        for g in gs:
            try:
                gameclock.stamp([g], g.get("season"), status)
                vals.append(gameclock.confirmed_of(g))
            except Exception:  # noqa: BLE001
                vals.append(None)
        out[k] = tuple(vals)
    return out


def board_saw(clock, games: list[dict], fin: datetime) -> bool | None:
    """What the deployed build saw of these games (one kickoff): True final (board.clock confirmed or
    clock_final, or the board already moved past their week), False unconfirmed or built before their 4 h
    mark, None unreadable or not listed (an older board: today's rule)."""
    try:
        built = datetime.fromisoformat(str(clock["built"]).replace("Z", "+00:00"))
        week = int(clock["week"])
        if all(week > int(g["week"]) for g in games):
            return True
        if built < fin:
            return False
        # The deployed board shows page codes ("LAR"), the schedule nflverse's ("LA"): both read as nflverse's.
        lists = {k: {nflverse_team(t) for t in clock.get(k) or ()} for k in ("confirmed", "unconfirmed", "clock_final")}
        if not any(k in clock for k in lists):
            return None
        vals = []
        for g in games:
            teams = {nflverse_team(g["home_team"]), nflverse_team(g["away_team"])}
            vals.append(False if teams & lists["unconfirmed"] else
                        True if teams <= lists["confirmed"] | lists["clock_final"] else None)
        return _all(vals)
    except Exception:  # noqa: BLE001
        return None


def site_seen(open_games: dict[datetime, list[dict]], fetch=None):
    """A callable kickoff -> board_saw(...) reading the deployed board's clock once, on first use. Never raises."""
    fetch = fetch or (lambda url: json.loads(_get(url, "application/json")))
    memo: dict = {}

    def look(k):
        if "clock" not in memo:
            try:
                memo["clock"] = fetch(SITE_BOARD).get("clock")
            except Exception as e:  # noqa: BLE001
                print(f"deployed board unreadable ({type(e).__name__}); a build since the final closes it")
                memo["clock"] = None
        return board_saw(memo["clock"], open_games.get(k, []), k + GAME_LENGTH) if memo["clock"] else None
    return look


def decide_any(kickoffs: list[datetime], last_kickoffs: list[datetime], now: datetime,
               run_starts: list[datetime], **confirm) -> tuple[bool, str]:
    """The gate: a team-news build (decide) first, else the final-whistle build (decide_final) for
    any game near now, the weeks' last games included. confirm: decide_final's status / seen / running."""
    build, why = decide(kickoffs, now, run_starts)
    if build:
        return build, why
    fb, fwhy = decide_final(kickoffs, now, run_starts, last_kickoffs, **confirm)
    return (True, fwhy) if fb else (False, f"{why}; {fwhy}")


def gate_kickoffs(games: list[dict], kickoff, now: datetime) -> tuple[list[datetime], list[datetime]]:
    """(every kickoff near now, the weeks' last kickoffs near now) from the schedule: near enough
    for a team-news window (before kickoff) or a final-whistle window (up to NEAR after it)."""
    kos = [k for k in (kickoff(g) for g in games) if -NEAR < k - now < timedelta(hours=6)]
    lasts = [k for k in week_last_kickoffs(games, kickoff) if abs(k - now) < timedelta(days=2)]
    return kos, lasts


def decide_ranks(latest: str | None, used: str | None, landed: datetime | None,
                 builds: list[tuple[datetime, bool]]) -> tuple[bool, str]:
    """(build?, reason) for the new-ranks build. latest: the DynastyProcess file's newest weekly
    scrape_date (None: unreadable); used: the newest scrape the ledger recorded (None: unreadable);
    landed: when the file last changed (None: the scrape date's midnight UTC); builds: (start, still
    running) of the recent counted builds (build_start rules)."""
    if not latest:
        return False, "ranks file unavailable; the regular builds pick the ranks up"
    if not used:
        return False, f"ledger's recorded scrape unavailable (ranks scrape {latest}); not building"
    if latest <= used:
        return False, f"ranks scrape {latest} already built (ledger has {used})"
    since = landed or datetime.fromisoformat(latest).replace(tzinfo=timezone.utc)
    after = [(t, running) for t, running in builds if t >= since]
    going = [t for t, running in after if running]
    if going:
        return False, f"a build started at {min(going):%H:%M} UTC, after ranks scrape {latest} landed, is still running"
    done = [t for t, running in after if not running]
    if len(done) >= RANKS_MAX_TRIES:
        return False, (f"{len(done)} builds since ranks scrape {latest} landed ({since:%a %H:%M} UTC) didn't record it; "
                       "leaving it to the regular builds")
    return True, f"new-ranks build: scrape {latest} (ledger has {used}), landed {since:%a %H:%M} UTC"


def latest_scrape(text: str) -> str | None:
    """The newest weekly or redraft scrape_date in the DynastyProcess ranks file (the pages the
    build reads, features.live_signals)."""
    best = None
    for r in csv.DictReader(io.StringIO(text)):
        kind = (r.get("page_type") or "").split("-")[0]
        d = (r.get("scrape_date") or "")[:10]
        if kind in ("weekly", "redraft") and len(d) == 10 and (best is None or d > best):
            best = d
    return best


def ledger_scrape(read) -> str | None:
    """The newest scrape the ledger recorded, from the latest season's last two signals files.
    read(path) -> parsed JSON of the ledger branch at path (a directory gives its listing)."""
    seasons = sorted((e["name"] for e in read("") if e.get("type") == "dir" and e.get("name", "").isdigit()), key=int)
    if not seasons:
        return None
    files = sorted((e["name"] for e in read(seasons[-1]) if re.fullmatch(r"signals_week_\d+\.json", e.get("name", ""))),
                   key=lambda n: int(re.sub(r"\D", "", n)))
    dates = [d for name in files[-2:] for d in (read(f"{seasons[-1]}/{name}").get("ecr") or {})]
    return max(dates) if dates else None


def week_last_kickoffs(games: list[dict], kickoff) -> list[datetime]:
    """Each (season, week)'s last kickoff, from the schedule (no week is hard-coded)."""
    last: dict[tuple, datetime] = {}
    for g in games:
        k, ko = (str(g.get("season")), int(g["week"])), kickoff(g)
        last[k] = max(last.get(k, ko), ko)
    return sorted(last.values())


def _api(path: str) -> dict:
    req = urllib.request.Request(f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
                                 headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def _get(url: str, accept: str = "application/vnd.github+json", token: str | None = None) -> bytes:
    headers = {"Accept": accept}
    token = token or os.environ.get("GITHUB_TOKEN")
    if url.startswith("https://api.github.com/") and token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read()


def _ledger_read(path: str):
    """The private ledger repo's file or directory listing at path (contents API; raw for files, any size).
    LEDGER_REPO and LEDGER_TOKEN come from board.yml; either missing raises (ranks_gate skips), never a read of
    this public repo (GITHUB_REPOSITORY)."""
    repo, token = os.environ.get("LEDGER_REPO"), os.environ.get("LEDGER_TOKEN")
    if not repo or not token:
        raise RuntimeError("LEDGER_REPO or the LEDGER_TOKEN secret is not set")
    url = f"https://api.github.com/repos/{repo}/contents/{path}?ref={LEDGER_REF}"
    accept = "application/vnd.github+json" if not path.endswith(".json") else "application/vnd.github.raw+json"
    return json.loads(_get(url, accept, token=token))


def ranks_landed() -> datetime | None:
    """When the DynastyProcess ranks file last changed (its latest commit), or None."""
    commits = json.loads(_get(f"https://api.github.com/repos/{ECR_REPO}/commits?path={ECR_PATH}&per_page=1"))
    return _when(commits[0]["commit"]["committer"]["date"]) if commits else None


def _when(x: str | None) -> datetime | None:
    return datetime.fromisoformat(x.replace("Z", "+00:00")) if x else None


def build_start(jobs: list[dict]) -> datetime | None:
    """When this run's board build started, if it counts as a build: its build job ran and
    succeeded or is still running, and its deploy didn't fail. A run still queued or waiting
    on its own gate, a gate-stopped run (build job skipped) and a failed build don't count."""
    by = {j.get("name"): j for j in jobs}
    b = by.get(BUILD_JOB)
    if not b:
        return None
    if not (b.get("conclusion") == "success" or (b.get("status") == "in_progress" and not b.get("conclusion"))):
        return None
    d = by.get(DEPLOY_JOB)
    if d and d.get("conclusion") in ("failure", "cancelled", "timed_out"):
        return None
    return _when(b.get("started_at"))


def build_running(jobs: list[dict]) -> bool:
    """A counted build whose build job hasn't finished yet."""
    b = {j.get("name"): j for j in jobs}.get(BUILD_JOB) or {}
    return b.get("status") == "in_progress" and not b.get("conclusion")


def recent_builds(now: datetime, recent: timedelta = RECENT) -> list[tuple[datetime, bool]]:
    """(start, still running) of the builds that count (build_start) among this workflow's
    recent runs on main; pull requests and this run are left out."""
    me = os.environ.get("GITHUB_RUN_ID")
    runs = _api("actions/workflows/board.yml/runs?branch=main&per_page=20").get("workflow_runs", [])
    out = []
    for r in runs:
        if str(r.get("id")) == me or r.get("event") == "pull_request":
            continue
        t0 = _when(r.get("run_started_at")) or _when(r.get("created_at"))
        if not t0 or now - t0 >= recent:
            continue
        jobs = _api(f"actions/runs/{r['id']}/jobs?filter=latest&per_page=100").get("jobs", [])
        t = build_start(jobs)
        if t and now - t < recent:
            out.append((t, build_running(jobs)))
    return out


def recent_runs(now: datetime) -> list[datetime]:
    """Start times of the builds that count (build_start) among this workflow's recent runs
    on main; pull requests and this run are left out."""
    return [t for t, _ in recent_builds(now)]


def ranks_gate(now: datetime) -> tuple[bool, str]:
    """The new-ranks build's decision from live reads; anything unreadable skips (the regular
    schedule never depends on it)."""
    try:
        latest = latest_scrape(_get(ECR_URL, "text/csv").decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        print(f"ranks file unavailable ({type(e).__name__}: {e})")
        latest = None
    if not latest:
        return decide_ranks(None, None, None, [])
    try:
        used = ledger_scrape(_ledger_read)
    except Exception as e:  # noqa: BLE001
        print(f"ledger unavailable ({type(e).__name__}: {e})")
        used = None
    if not used or latest <= used:
        return decide_ranks(latest, used, None, [])
    try:
        landed = ranks_landed()
    except Exception as e:  # noqa: BLE001
        print(f"ranks file's commit time unavailable ({type(e).__name__}); counting from the scrape date")
        landed = None
    try:
        builds = recent_builds(now, RANKS_RECENT)
    except Exception as e:  # noqa: BLE001
        return False, f"run list unavailable ({type(e).__name__}); not building for the ranks"
    return decide_ranks(latest, used, landed, builds)


def _write(build: bool, fast: bool, ranks: bool = False) -> None:
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as fh:
            fh.write(f"build={'true' if build else 'false'}\nfast={'true' if fast else 'false'}\n"
                     f"ranks={'true' if ranks else 'false'}\n")


def main() -> None:
    now = datetime.now(timezone.utc)
    if os.environ.get("GATE_SCHEDULE", "") in RANKS_CRONS:
        build, why = ranks_gate(now)
        print(("BUILD: " if build else "SKIP: ") + why)
        _write(build, fast=False, ranks=build)
        return
    from sources import Fetcher, kickoff_utc
    games = Fetcher().schedule_all()
    kos, lasts = gate_kickoffs(games, kickoff_utc, now)
    try:
        builds = recent_builds(now)
    except Exception as e:  # noqa: BLE001  (can't see other runs: build rather than miss the window)
        print(f"run list unavailable ({type(e).__name__}); building")
        builds = []
    runs, running = [t for t, _ in builds], [t for t, r in builds if r]
    confirm = {}
    open_games = window_games(games, kickoff_utc, now)
    if open_games:      # a final window is open: the feed (one GET), the deployed board only if needed
        confirm = {"status": feed_status(open_games), "seen": site_seen(open_games), "running": running}
    build, why = decide_any(kos, lasts, now, runs, **confirm)
    print(("BUILD: " if build else "SKIP: ") + why)
    _write(build, fast=True)


if __name__ == "__main__":
    main()
