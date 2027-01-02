"""Every league member's board (BACKLOG §0, owner 30 Nov 2026: "other users can use the app").

The site serves one board per roster: data/boards/{roster_id}.json, plus data/teams.json (the
team picker's index). data/board.json stays the owner's (config.json roster_id) for old links;
the ledger reads the full copy, data/ledger_board.json. Every published board goes through
display.public_board (no weights or factor contributions, owner 5 Dec 2026).

Owner first, always (owner, 30 Nov: "My profile must be prioritised ... I am the one paying and
the main user"):
- The owner's board is built and written, complete, before any other team's work starts.
- Other teams' boards are best effort, within a time budget (OTHER_TEAMS_BUDGET seconds, else
  FULL_BUDGET on every build, fast team-news builds included; owner, 29 Dec 2026: "Same look, same
  schedule (Recommended)"). A failure or timeout never fails the build: that team keeps its last good
  board (.cache/boards, kept between CI runs) and teams.json marks it stale with the reason (a fault,
  never the schedule).
- In CI they are a second publish (owner, 29 Dec 2026: "Two publishes (Recommended)"): board.yml's
  build step runs `build_board.py --owner-only` and deploys the owner's board exactly as before; then
  .github/workflows/others.yml runs `build_board.py --others-only` on that run's data cache and deploys
  the site a second time (scripts/others_gate.py: never over a newer owner board).

League-wide work (data, model fits, matrix values for every player, next week, league odds, the
trade universe's contention, kicker/defense models) is computed once on the shared Ctx during the
owner's board (model.shared) and reused; each other team adds only its own lineup, matchup, late
swaps, waivers plan and bids, trades, keepers, future, wrap part and suggestions.
"""
from __future__ import annotations

import dataclasses
import json
import os
import shutil
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import trade_tools  # noqa: E402
from display import public_board  # noqa: E402
from model import Ctx, Inputs, build_board  # noqa: E402
from sources import CACHE, iso  # noqa: E402

# Seconds for the 11 other boards on every build (one number; others.yml sets the same): CI measured the 11 at
# 92 s median, 134 s p90, 192 s max with 8 s of trade search each (reports/board_parity.md 2.2); the same 25 s
# search as the owner's adds at most 11 x 17 = 187 s, so 134 + 187 = 321 s at p90, with ~1.9x headroom.
FULL_BUDGET = 600.0
PER_TEAM_MAX = 180.0    # one team's board may not take longer than this
# Every team's wrap part (wrap_fn): on a cache without it, the wrap's matchups, lineups and reviews are rebuilt once
# (no experiments; board parity row 24, 30 Dec 2026), so it may take longer than one board. Kept in the cache after.
WRAP_MAX = 300.0
OTHER_TRADE_BUDGET = trade_tools.TIME_BUDGET   # the same trade search as the owner's (owner, 29 Dec 2026, parity point 4)
QUEUED = "queued: built after the owner's board"   # --owner-only's teams.json rows until the second publish
STORE = CACHE / "boards"   # last good board per roster (the Actions cache keeps .cache between runs)
_STORE = object()          # default store: STORE read at call time, so a test that patches STORE never writes the real one


def _store(store):
    return STORE if store is _STORE else store


def budget(fast: bool | None = None) -> float:  # noqa: ARG001  (`fast` kept for callers: every build is the same)
    """Seconds for the other teams' boards: OTHER_TEAMS_BUDGET if set, else FULL_BUDGET on every build type."""
    env = os.environ.get("OTHER_TEAMS_BUDGET")
    if env not in (None, ""):
        try:
            return max(float(env), 0.0)
        except ValueError:
            pass
    return FULL_BUDGET


def team_name(roster: dict, users: dict) -> str:
    u = users.get(roster.get("owner_id"), {})
    return (u.get("metadata") or {}).get("team_name") or u.get("display_name") or f"Roster {roster['roster_id']}"


def owner_name(roster: dict, users: dict) -> str | None:
    return users.get(roster.get("owner_id"), {}).get("display_name")


def rosters_of(inp: Inputs) -> list[dict]:
    return list(inp.rosters or (inp.waiver or {}).get("rosters") or [])


def team_inputs(inp: Inputs, roster: dict, users: dict, base_warnings: list, wrap: dict | None) -> Inputs:
    """Another team's inputs: the same league-wide data (shared by reference), its own roster."""
    players = roster.get("players") or []
    reserve = roster.get("reserve") or []
    return dataclasses.replace(
        inp, roster_id=roster["roster_id"], roster_name=team_name(roster, users),
        roster_players=list(dict.fromkeys(players + reserve)), starters=list(roster.get("starters") or []),
        reserve=list(reserve), warnings=list(base_warnings), wrap=wrap, primary=False, all_teams=True,
        trade_budget=OTHER_TRADE_BUDGET,
        # its own pre-kickoff win chance (board parity row 6; build_board.live_wrap_inputs)
        pregame_matchup=(getattr(inp, "pregame_matchups", None) or {}).get(roster["roster_id"]))


def pregame_dir(store: Path | None = _STORE) -> Path:
    """Beside .cache/boards: the kept pre-kickoff win chances (wrap_live.keep_pregame, read_pregame)."""
    return _store(store).parent / "pregame_matchups"


class _Timeout(BaseException):   # not Exception: build_board's own section guards must not swallow it
    pass


def _alarm(seconds: float):
    """A hard limit on one team's board (main thread, Unix); a no-op elsewhere."""
    if seconds <= 0 or not hasattr(signal, "setitimer"):
        return None
    try:
        def on_alarm(signum, frame):  # noqa: ARG001
            raise _Timeout()
        old = signal.signal(signal.SIGALRM, on_alarm)
        signal.setitimer(signal.ITIMER_REAL, seconds)
        return old
    except ValueError:      # not the main thread
        return None


def _clear(old) -> None:
    if old is None:
        return
    signal.setitimer(signal.ITIMER_REAL, 0)
    signal.signal(signal.SIGALRM, old)


def write_board(board: dict, rid: int, out_dir: Path, store: Path | None) -> None:
    """data/boards/{rid}.json (compact), and the last-good copy in the store."""
    out_dir.mkdir(parents=True, exist_ok=True)
    text = json.dumps(public_board(board), separators=(",", ":"))   # no weights; team codes as shown
    (out_dir / f"{rid}.json").write_text(text)
    if store is not None:
        try:
            store.mkdir(parents=True, exist_ok=True)
            (store / f"{rid}.json").write_text(text)
        except OSError:
            pass


def last_good(rid: int, out_dir: Path, store: Path | None) -> str | None:
    """Keep a team's last good board: copy it from the store if the site dir lacks it. Returns
    when it was built, or None if there is none."""
    path = out_dir / f"{rid}.json"
    src = store / f"{rid}.json" if store is not None else None
    if not path.exists() and src is not None and src.exists():
        out_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, path)
    if not path.exists():
        return None
    try:
        board = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    # A board kept from before a publishing rule (e.g. one written with its factor tables before
    # 5 Dec 2026) is published only through public_board, like a fresh one (idempotent).
    clean = public_board(board)
    if clean != board:
        try:
            path.write_text(json.dumps(clean, separators=(",", ":")))
        except OSError:
            # Never deploy the uncleaned board: drop it, so the team shows the "no board" message.
            try:
                path.unlink()
            except OSError:
                pass
            return None
    return board.get("generated_at") if isinstance(board, dict) else None


def build_others(inp: Inputs, ctx: Ctx, out_dir: Path, owner_id: int, base_warnings: list,
                 seconds: float, store: Path | None = _STORE, build=build_board, clock=time.monotonic,
                 per_team: float = PER_TEAM_MAX, log=print, on_board=None) -> dict[int, dict]:
    """Every other team's board, best effort within `seconds` (the owner's is already written).
    Returns {roster_id: status} for teams.json. Never raises. on_board(rid, board): called with each
    full board once it is written (the wide ledger's free agents); its failure is logged, never the team's."""
    t0 = clock()
    store = _store(store)
    status: dict[int, dict] = {}
    try:
        users = {u["user_id"]: u for u in (inp.users or (inp.waiver or {}).get("users") or [])}
        others = [r for r in rosters_of(inp) if r["roster_id"] != owner_id]
    except Exception as e:  # noqa: BLE001
        log(f"other teams skipped: {type(e).__name__}: {e}")
        return status
    league_wrap = None
    if seconds > 0 and others and inp.wrap_fn is not None:
        old = _alarm(min(max(per_team, WRAP_MAX), seconds))
        try:
            league_wrap = inp.wrap_fn()
        except (Exception, _Timeout) as e:  # noqa: BLE001  (others then get the league part of the wrap)
            log(f"wrap for other teams unavailable: {type(e).__name__}: {e}")
        finally:
            _clear(old)
    for r in others:
        rid = r["roster_id"]
        left = seconds - (clock() - t0)
        if left <= 0:
            status[rid] = {"built": False, "reason": "skipped: time budget" if seconds > 0 else "skipped: owner-only build"}
            continue
        t1 = clock()
        old = _alarm(min(per_team, left))
        try:
            import wrap as W
            w = W.for_roster(league_wrap if league_wrap is not None else inp.wrap, rid, owner_id) \
                if (league_wrap or inp.wrap) else None
            # Shared work that tells the shared Ctx's inputs (line_estimate's later-week lines, once a build, deduped
            # against that list) tells this team too (board parity row 13): a fresh list for the build, then its lines.
            shared_in = getattr(ctx, "inp", None)
            saved = getattr(shared_in, "warnings", None)
            if isinstance(saved, list):
                shared_in.warnings = []
            try:
                board = build(team_inputs(inp, r, users, base_warnings, w), ctx)
            finally:
                told = shared_in.warnings if isinstance(saved, list) else []
                if isinstance(saved, list):
                    shared_in.warnings = saved
            if isinstance(board, dict) and isinstance(board.get("warnings"), list):
                board["warnings"].extend(x for x in told if x not in board["warnings"])
            # Every board is rebuilt on every build: one cron list, the owner's due time (build_due).
            if isinstance(board, dict):
                import build_due
                build_due.stamp(board, getattr(inp, "schedule", None) or [],
                                warnings=board.get("warnings") if isinstance(board.get("warnings"), list) else None)
            _clear(old)
            old = None
            write_board(board, rid, out_dir, store)
            status[rid] = {"built": True, "seconds": round(clock() - t1, 1)}
            if on_board is not None:
                try:
                    on_board(rid, board)
                except Exception as e:  # noqa: BLE001 - the ledger's part never fails a board
                    log(f"ledger rows for roster {rid} skipped ({type(e).__name__}: {e})")
        except (Exception, _Timeout) as e:  # noqa: BLE001 - another team's board never fails the build
            status[rid] = {"built": False, "reason": f"{'timed out' if isinstance(e, _Timeout) else 'failed'}: "
                                                     f"{type(e).__name__}"}
            log(f"board for roster {rid} not built ({type(e).__name__}: {e})")
        finally:
            _clear(old)
    return status


def record_of(roster: dict) -> dict:
    """The picker's record from Sleeper's roster settings (wins, losses, ties: regular season,
    median games included), so it holds in the playoff weeks too; {} without them."""
    st = roster.get("settings") or {}
    if st.get("wins") is None or st.get("losses") is None:
        return {}
    w, l, t = int(st.get("wins") or 0), int(st.get("losses") or 0), int(st.get("ties") or 0)
    return {"wins": w, "losses": l, "ties": t, "record": f"{w}–{l}" + (f"–{t}" if t else "")}


def teams_index(inp: Inputs, owner_id: int, status: dict[int, dict], out_dir: Path,
                store: Path | None = _STORE, now: datetime | None = None) -> dict:
    """data/teams.json: the picker's list. A team without a fresh board keeps its last good one
    ("stale": true, with when it was built); one with none at all has "board": false."""
    store = _store(store)
    users = {u["user_id"]: u for u in (inp.users or (inp.waiver or {}).get("users") or [])}
    teams = []
    for r in sorted(rosters_of(inp), key=lambda r: r["roster_id"]):
        rid = r["roster_id"]
        st = status.get(rid) or {}
        row = {"roster_id": rid, "team": team_name(r, users), "owner": owner_name(r, users), **record_of(r)}
        if rid == owner_id or st.get("built"):
            row.update(board=True, stale=False)
        else:
            built = last_good(rid, out_dir, store)
            row.update(board=built is not None, stale=True, built_at=built, reason=st.get("reason"))
        teams.append(row)
    if not teams:   # no league rosters (a replay): the owner alone
        teams = [{"roster_id": owner_id, "team": inp.roster_name, "owner": None, "board": True, "stale": False}]
    return {"league": (inp.league or {}).get("name"), "season": inp.season, "week": inp.week,
            "owner_roster_id": owner_id, "generated_at": iso(now or datetime.now(timezone.utc)), "teams": teams}
