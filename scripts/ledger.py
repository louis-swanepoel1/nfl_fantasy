"""Prediction ledger: what the board actually published, frozen at kickoff.

Each scheduled build calls `update(board, ledger_dir)`. For the board's week,
every player's latest projection is recorded until his game kicks off; after
that his entry is frozen, so the ledger holds the last number we published
before the game, not a recomputation. Lineup, waiver targets and bids, K/DEF
advice and matchup odds are recorded the same way (frozen at the first lock).

Files: <ledger_dir>/<season>/week_<WW>.json. In CI the ledger lives on the
`ledger` branch of a separate PRIVATE repo (LEDGER_REPO, default louis-swanepoel1/nfl_fantasy_ledger;
owner, 29 Dec 2026: "Move the ledger private"), read and pushed with the LEDGER_TOKEN secret (see
.github/workflows/board.yml), so the factor tables stay off the public code repo. Without the secret a build
records nothing and the page says so (UNRECORDED_ENV, unrecorded_warning); it never falls back to the public repo.
A local run fetches it first (fetch_command), then reads ledger_ref():

    git fetch https://github.com/louis-swanepoel1/nfl_fantasy_ledger ledger:refs/remotes/ledger/ledger
    python scripts/grade_ledger.py              # --git-ref defaults to ledger_ref() (env LEDGER_REF, else ledger/ledger)

    python scripts/ledger.py update data/ledger_board.json ledger   (the full board; board.json is published without weights)

League-wide rows (Dec 2026, reports/ledger_wide.md): "players" stays the owner's board (its meaning is
unchanged); "league" holds every other rostered player on all the league's boards and the free agents any
board shows (data/ledger_wide.json, scripts/ledger_wide.py), each with roster ("fa" for a free agent). Every
entry keeps its first pre-kickoff version ("first") beside the last. "matchups" freezes every game's win
chance and median-game chance (first published, last before the first lock); "builds" lists each build's
time, so the grader knows whether a build ran between a player's last entry and his kickoff.

Live signals (research 29 Nov 2026): each build also records the live-only inputs that have no
dated history yet, so later seasons can test them point-in-time: FantasyPros expert ranks (weekly
and rest of season, every ranked player, with the scrape date and when we first saw that scrape)
and Sleeper trending adds (each fetch with its time). The build writes them to signals.json next
to the board; `update` records them in <ledger_dir>/<season>/signals_week_<WW>.json.

Sleeper's news state (research 1 Dec 2026, reports/research_2026_12_01.md): Sleeper's player
objects carry injury status, body part, notes, injury start date, practice participation, depth
chart and a news timestamp, kept nowhere for past weeks. Each build records, per player, every
change of those fields with the time we first saw it (`news`: {player id: [[first_seen,
*NEWS_FIELDS]]}), so the workload news they carry becomes testable point-in-time (`news_before`).

Written news (research 1 Dec 2026, reports/research_news_text.md): when the build passes
`news_text` (news_text.collect: Sleeper's player news feed, polled when a player's news timestamp
moves), each item's derived signals are recorded once, with the time we first saw it
(`news_text`: {player id: [[first_seen, published, key, [signals], url]]}); the text itself is
never stored. `news_text_polled` keeps each player's news timestamp at our last poll, so the next
build polls only players with new news (`news_text_polled_state`).
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import own_model as OM

# Where the ledger lives: the one place scripts read it from (a template copy sets LEDGER_REPO, and LEDGER_REF for
# a local ref of another name). The workflows set LEDGER_REPO once each (board.yml, train_blend.yml).
LEDGER_REPO = "louis-swanepoel1/nfl_fantasy_ledger"
LEDGER_BRANCH = "ledger"
LOCAL_REF = "ledger/ledger"            # refs/remotes/ledger/ledger, written by fetch_command()
UNRECORDED_ENV = "LEDGER_UNRECORDED"   # set by board.yml when the ledger can't be checked out (its reason)


def ledger_repo() -> str:
    """owner/name of the private ledger repo (env LEDGER_REPO, else LEDGER_REPO)."""
    return os.environ.get("LEDGER_REPO") or LEDGER_REPO


def ledger_ref() -> str:
    """The local git ref scripts read the ledger from by default (env LEDGER_REF, else LOCAL_REF)."""
    return os.environ.get("LEDGER_REF") or LOCAL_REF


def fetch_command() -> str:
    """The command a local run uses to fetch the ledger into LOCAL_REF (your own GitHub login reads it)."""
    return f"git fetch https://github.com/{ledger_repo()} {LEDGER_BRANCH}:refs/remotes/{LOCAL_REF}"


def missing_ref_message(ref: str) -> str:
    return f"no ledger at git ref {ref!r}: fetch it first ({fetch_command()}) or pass --git-ref / --ledger"


def unrecorded_warning(env=None) -> str | None:
    """The page warning when CI could not check the ledger out (missing LEDGER_TOKEN, repo unreachable), or None."""
    reason = (os.environ if env is None else env).get(UNRECORDED_ENV, "").strip()
    return f"Prediction ledger not recorded this build ({reason})" if reason else None


PLAYER_KEYS = ("name", "pos", "team", "opp", "kickoff_utc", "exp_pts", "healthy_pts", "p_play", "vol_pts",
               "range", "suggested", "slot", "adjustments",
               # Benchmarks published beside ours (scorecard, 1 Dec 2026: Sleeper's projection file is
               # edited after kickoff, so the number shown before the game is kept here), and the mean.
               "sleeper_pts", "own_pts", "mean_pts",
               # Where the chance comes from ("hurt": the hurt family, model.hurt_pending): the season guard's case
               # form reads it (season_guard.ledger_pairs, qb_hurt_this_week; 25 Dec 2026).
               "p_basis",
               # The "Why X pts" table (intercept + each factor's points = healthy_pts), frozen with the
               # number it explains: a later build may run another model (review, 30 Nov 2026).
               "matrix")
MATRIX_KEYS = ("intercept", "factors")   # what the board's player card reads from p["matrix"]


def _ts(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def path_for(ledger_dir: Path, season: int, week: int) -> Path:
    return Path(ledger_dir) / str(season) / f"week_{week:02d}.json"


# The first pre-kickoff version kept beside the last (each entry's "first"): the numbers, not the tables.
FIRST_KEYS = ("published_at", "exp_pts", "healthy_pts", "mean_pts", "own_pts", "p_play", "sleeper_pts", "range",
              "roster", "own_model", "bench_pts")
MATCHUP_KEYS = ("win_prob", "my_mean", "their_mean", "beat_median_prob", "their_beat_median_prob", "opponent",
                "opponent_roster_id", "my_lineup", "league_games")
MAX_BUILDS = 200     # build times kept a week (the grader's "last build before his kickoff")


ROS_KEYS = ("ros_weekly", "ros_if_plays", "ros_delivery")   # ros.weekly, ros.weekly_if_plays, ros.delivery


def ros_fields(ros) -> dict:
    """{ros_weekly, ros_if_plays, ros_delivery}, each {week (str): value} over the delivered weeks (ros.delivery's,
    scripts/delivery.deliver), from a board row's ros; {} when the card carries no delivery factors (an
    absence-priced card, a DEF, no later weeks). The season guard's rest-of-season totals read them
    (season_guard.ledger_ros_pairs); ledger only, never published (the full board's ros is already public)."""
    if not isinstance(ros, dict) or not isinstance(ros.get("delivery"), dict) or not ros["delivery"]:
        return {}
    from weekkeys import wk_get, wk_items
    weeks = [w for w, _ in wk_items(ros["delivery"])]
    if not weeks:
        return {}
    ip = ros.get("weekly_if_plays") if isinstance(ros.get("weekly_if_plays"), dict) else {}
    on = ros.get("weekly") if isinstance(ros.get("weekly"), dict) else {}
    return {"ros_weekly": {str(w): wk_get(on, w) for w in weeks},
            "ros_if_plays": {str(w): wk_get(ip, w) for w in weeks},
            "ros_delivery": {str(w): wk_get(ros["delivery"], w) for w in weeks}}


def first_of(entry: dict) -> dict:
    return {k: entry.get(k) for k in FIRST_KEYS if entry.get(k) is not None}


def _keep_first(entry: dict, prev: dict | None) -> None:
    """entry["first"]: the first version published before his kickoff (a new entry is its own first)."""
    if prev is None:
        entry["first"] = first_of(entry)
    elif prev.get("first"):
        entry["first"] = prev["first"]


def update_weights(rec: dict, wide: dict) -> None:
    """The wide doc's per-team weight tables (ledger_wide.board_weights; owner, 23 Dec 2026: "Flat now, log
    per-team") under "weights": {roster id: [[build, {"mode", "week_table", "plan_alt"}], ...]}, a copy kept only when
    it differs from the last one kept. Ledger only; never published."""
    at = wide.get("generated_at")
    for rid, e in sorted((wide.get("weights") or {}).items()):
        seen = rec.setdefault("weights", {}).setdefault(str(rid), [])
        if seen and seen[-1][0] == at:
            seen[-1][1] = e
        elif not seen or seen[-1][1] != e:
            seen.append([at, e])


def update(board: dict, ledger_dir: Path, now: datetime | None = None, wide: dict | None = None) -> dict:
    """Merge the board into the week's ledger; returns the ledger record. wide: the build's
    data/ledger_wide.json (ledger_wide.Collector.doc) for every other rostered player and the free agents
    the boards show, recorded under "league" (the owner's board players stay in "players")."""
    now = now or datetime.now(timezone.utc)
    path = path_for(ledger_dir, board["season"], board["week"])
    rec = json.loads(path.read_text()) if path.exists() else {
        "season": board["season"], "week": board["week"], "players": {}, "decisions": None, "updates": 0}
    owner_rid = (board.get("team") or {}).get("roster_id")
    if owner_rid is not None:
        rec["owner_roster_id"] = owner_rid
    if board.get("generated_at"):
        rec["builds"] = (rec.get("builds") or []) + [board["generated_at"]]
        rec["builds"] = sorted(set(rec["builds"]))[-MAX_BUILDS:]
    # Next week on this week's recipe (blend_live, data/next_week_switch.json): {pos: recipe} for the positions whose
    # next-week numbers it made in this build; absent while off (the full board only; published boards strip it).
    if board.get("next_week_recipe"):
        rec["next_week_recipe"] = dict(board["next_week_recipe"])
    elif "next_week_recipe" in rec and board.get("generated_at"):
        rec.pop("next_week_recipe")

    switch = ((board.get("model") or {}).get("matrix") or {}).get("own_switch") or {}
    for p in board.get("players", []):
        ko = _ts(p.get("kickoff_utc"))
        prev = rec["players"].get(p["id"])
        if prev and prev.get("frozen"):
            continue
        entry = {k: p.get(k) for k in PLAYER_KEYS}
        # How our number was fitted (own_model.fit_label: "mean_shift", "median", or the fallback), so
        # the grader can tell the fits apart; None on entries from before the fit was recorded.
        entry["own_fit"] = (p.get("matrix") or {}).get("fit")
        if entry["matrix"]:
            entry["matrix"] = {k: entry["matrix"].get(k) for k in MATRIX_KEYS}
            # no rank input's value or rank label in the frozen table (own_model.rank_safe), points kept
            entry["matrix"]["factors"] = OM.rank_safe(entry["matrix"].get("factors"))
        entry["own_model"] = switch.get(p.get("pos")) if switch else None
        # The play-chance pair (private; display.public_board strips matrix): the report's chance before play_calib
        # and the plays-hurt discount d (blend_live.frozen_entry reads it back after kickoff).
        for k in ("p_play_report", "plays_hurt", "p_play_served"):
            if (p.get("matrix") or {}).get(k) is not None:
                entry[k] = p["matrix"][k]
        # The matrix design's number where our own model serves the position (private, inside matrix on the board, so
        # display.public_board strips it): the 'off' number of the season guard's own_switch_pos (qb_own_model).
        if isinstance((p.get("matrix") or {}).get("bench"), (int, float)):
            entry["bench_pts"] = p["matrix"]["bench"]
        # The model blend (blend_live): "blend" and the recipe that made the number ("E4+s", "R3+s" ...).
        # Only the recipe's name: no member number or rank is kept here.
        recipe = (p.get("matrix") or {}).get("recipe")
        if recipe:
            entry["own_model"] = "blend"
            entry["recipe"] = recipe
            # The line lean (blend_model.lean_weight) and the blend's median before it, so a leaned number can
            # be graded apart (grade_ledger.lean_vs_raw); entries from before 6 Dec 2026 have neither.
            if (p.get("matrix") or {}).get("lean") is not None:
                entry["lean"] = p["matrix"]["lean"]
                entry["median_raw"] = p["matrix"].get("median_raw")
            if (p.get("matrix") or {}).get("trig") is not None:      # triggered recency's factor (blend_model)
                entry["trig"] = p["matrix"]["trig"]
            if (p.get("matrix") or {}).get("hi_line"):     # the high-line lift's g, applied after the lean
                entry["hi_line"] = p["matrix"]["hi_line"]
        # The rest-of-season guard's numbers (season_guard.ledger_ros_pairs, later_delivery): his published later
        # weeks, the same weeks if he plays and their delivery factors; only on a delivered card. Not in FIRST_KEYS.
        entry.update(ros_fields(p.get("ros")))
        entry["published_at"] = board.get("generated_at")
        if owner_rid is not None:
            entry["roster"] = owner_rid
        # Frozen once his game has started: later builds can't rewrite history.
        entry["frozen"] = bool(ko and ko <= now)
        if prev and entry["frozen"]:
            # The game started since the last build: keep what we published before kickoff.
            prev["frozen"] = True
            continue
        if not entry["frozen"]:
            _keep_first(entry, prev)
        rec["players"][p["id"]] = entry
    owner_ids = {p["id"] for p in board.get("players", [])}
    if wide and wide.get("season") == rec["season"] and wide.get("week") == rec["week"]:
        update_league(rec, wide, owner_ids, now)
        update_weights(rec, wide)
        # Sleeper's pre-kickoff line for every owner entry too: the wide row's (served, else the pregame cache's)
        for pid in owner_ids:
            e, row = rec["players"].get(pid), (wide.get("rows") or {}).get(pid)
            if e and row and not e.get("frozen") and e.get("sleeper_pts") is None and row.get("sleeper_pts") is not None \
                    and e.get("published_at") == wide.get("generated_at"):
                e["sleeper_pts"], e["sleeper_src"] = row["sleeper_pts"], row.get("sleeper_src", "served")
            if e and row and row.get("ros_wk") and not e.get("frozen") and e.get("published_at") == wide.get("generated_at"):
                e["ros_wk"] = row["ros_wk"]          # a K/DEF's priced weeks (ledger_wide "derive")
        update_derive(rec, wide)
        if rec.get("others"):   # the other boards' last word stands until their next run (update_others)
            _apply_others(rec, rec["others"], wide.get("generated_at"), now)
    _freeze_league(rec, now)
    first_lock = _ts(board.get("first_lock_utc"))
    locked = bool(first_lock and first_lock <= now)
    if rec.get("decisions") and locked and not rec["decisions"].get("frozen"):
        # First lock passed since the last build: keep the pre-lock decisions.
        rec["decisions"]["frozen"] = True
    elif not (rec.get("decisions") or {}).get("frozen"):
        wv = board.get("waivers") or {}
        rec["decisions"] = {
            "published_at": board.get("generated_at"),
            "frozen": locked,
            "lineup": board.get("lineup"),
            "late_swap": [{k: s.get(k) for k in ("player_id", "name", "text")} for s in board.get("late_swap", [])],
            "matchup": {k: v for k, v in (board.get("matchup") or {}).items()
                        if k in ("win_prob", "my_mean", "their_mean", "beat_median_prob", "opponent")},
            "waiver_targets": [{"player_id": t.get("player_id"), "name": t.get("name"), "pos": t.get("pos"),
                                "this_week": t.get("this_week"), "sleeper_pts": t.get("sleeper_pts"),
                                "gain": t.get("gain"),
                                "ros": t.get("ros"), "bid": (t.get("bid") or {}).get("suggested"),
                                "likely": (t.get("bid") or {}).get("likely"), "drop": (t.get("drop") or {}).get("name"),
                                **({"block": t["block"]} if t.get("block") else {})}
                               for t in (wv.get("targets") or [])[:10]],
            # Block moves (scripts/block_value.py): what a drop would hand this week's opponent, and the
            # pure block claims, in weighted lineup points (the full board only; the page shows marks).
            "drop_blocks": {d.get("player_id"): d["block"] for d in (wv.get("drop_candidates") or []) if d.get("block")},
            "blocks": [{k: b.get(k) for k in ("player_id", "name", "pos", "block", "block_net", "bid", "opp_team")}
                       | {"drop": (b.get("drop") or {}).get("name")} for b in (wv.get("blocks") or [])],
            "kdef_advice": {k: (wv.get(k) or {}).get("advice") for k in ("kicker", "defense")},
            "model": (board.get("model") or {}).get("matrix", {}) and
                     {"choice": ((board.get("model") or {}).get("matrix") or {}).get("choice")},
        }
    update_matchups(rec, board, locked)
    rec["updates"] = rec.get("updates", 0) + 1
    rec["last_build"] = board.get("generated_at")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1, sort_keys=True))
    return rec


def update_league(rec: dict, wide: dict, owner_ids: set, now: datetime) -> None:
    """Record the wide rows (every other rostered player, the free agents the boards show) under "league".
    Point-in-time or nothing: a row whose game has kicked off, or that was made after it, is never written;
    the entry already held stays (its last pre-kickoff version), marked frozen."""
    book = rec.setdefault("league", {})
    pub = wide.get("generated_at")
    shown = wide.get("shown") or {}
    for pid, row in (wide.get("rows") or {}).items():
        if pid in owner_ids:
            continue                     # on the owner's board: recorded in "players"
        ko, made = _ts(row.get("kickoff_utc")), _ts(pub)
        prev = book.get(pid)
        if ko is None or ko <= now or (made and made >= ko):
            if prev:
                prev["frozen"] = True
            continue
        if prev and prev.get("frozen"):
            continue
        entry = dict(row, published_at=pub, frozen=False)
        if pid in shown:
            entry["shown"] = shown[pid]
        if "suggested" in entry:
            entry["suggested_at"] = pub
        elif prev and prev.get("suggested") is not None and prev.get("roster") == entry.get("roster"):
            # his team's board wasn't rebuilt this time (other teams: 04:10 and Wednesday): its last call stands
            entry.update(suggested=prev["suggested"], slot=prev.get("slot"),
                         suggested_at=prev.get("suggested_at") or prev.get("published_at"))
        _keep_first(entry, prev)
        book[pid] = entry


def _put_change(seen: list, at, val) -> None:
    """Append [at, val] when val differs from the last one kept (a rewrite of the same build replaces it)."""
    if seen and seen[-1][0] == at:
        seen[-1][1] = val
    elif not seen or seen[-1][1] != val:
        seen.append([at, val])
        del seen[:-MAX_BUILDS]


def update_derive(rec: dict, wide: dict) -> None:
    """The wide doc's derivation tables (ledger_wide "derive"; reports/derivation_protocol.md section 6) under
    "derive": {"faab": [[build, {roster id: FAAB left}], ...], "teams": {roster id: [[build, board tables], ...]},
    "claims": [[build, the owner's plan's claims], ...]}, a copy kept only when it differs from the last one kept;
    "results": {player id: the waiver runs on him} as the latest build read them; round 2's league tables
    (DERIVE_CHANGES) the same way, block gains and trending adds per player (DERIVE_KEYED), and "points" {player
    id: Sleeper's final points} for the players _derive_refs names. Ledger only; never published."""
    d = wide.get("derive") or {}
    if not d:
        return
    at = wide.get("generated_at")
    book = rec.setdefault("derive", {})
    if d.get("faab"):
        _put_change(book.setdefault("faab", []), at, d["faab"])
    for rid, tab in sorted((d.get("teams") or {}).items()):
        if tab:
            _put_change(book.setdefault("teams", {}).setdefault(str(rid), []), at, tab)
    if d.get("claims"):
        _put_change(book.setdefault("claims", []), at, d["claims"])
    for pid, runs in sorted((d.get("results") or {}).items()):
        book.setdefault("results", {})[str(pid)] = runs     # read whole from Sleeper's transactions each build
    # Round 2 (reports/redo_r6_sweep.md section 9): league tables, a copy kept only when it changes
    for k in DERIVE_CHANGES:
        if d.get(k):
            _put_change(book.setdefault(k, []), at, d[k])
    # Block gains and trending adds move a little every build: kept per player, on change only
    for k in DERIVE_KEYED:
        if d.get(k) or book.get(k):
            _put_keyed(book.setdefault(k, {}), at, d.get(k) or {})
    # Realised points: only for players a reshape, a no-cover starter or a drop on any board names
    refs = _derive_refs(book)
    for pid, pts in sorted((d.get("points") or {}).items()):
        if str(pid) in refs:
            book.setdefault("points", {})[str(pid)] = pts


# The league tables logged on change (ledger_wide "derive", round 2): this week's opponents, Sleeper's starters, the
# league's adds, the drop floor, the good stashes' usage check
DERIVE_CHANGES = ("opp", "starters", "adds", "floor", "stash")
# ... and those kept per player, {player id: [[build, value], ...]}, a copy only when his value changes (None once
# when he leaves the table): block gains of every board's drops ({roster id: gain}, 1 decimal) and trending adds of
# shown free agents (1 significant figure), so a week's growth stays modest (tests/test_ledger_wide.py)
DERIVE_KEYED = ("gains", "trend")


def _put_keyed(book: dict, at, table: dict, put=None) -> None:
    for k in sorted(set(table) | set(book)):
        v, seen = table.get(k), book.get(k)
        if v is None and (not seen or seen[-1][1] is None):
            continue
        (put or _put_change)(book.setdefault(str(k), []), at, v)


def _put_completed(seen: list, at, val) -> None:
    """_put_change for a build completed later (update_others): a rewrite of build `at` that brings the value back to the
    copy kept before it drops the rewrite, so the book reads as one build of all 12 boards would have kept it."""
    if seen and seen[-1][0] == at and len(seen) > 1 and seen[-2][1] == val:
        seen.pop()
    else:
        _put_change(seen, at, val)


def _derive_refs(book: dict) -> set[str]:
    """Every player id the book's reshapes, no-cover starters and drops name (whose realised points are kept)."""
    out = set()
    for copies in (book.get("teams") or {}).values():
        for _, tab in copies:
            for rnd in (tab or {}).get("reshape") or []:
                for row in rnd:
                    out.update(str(x) for x in list(row[0]) + list(row[1]))
            out.update(str(x) for x in (tab or {}).get("no_cover") or [])
            out.update(str(x) for x in (tab or {}).get("drops") or [])
    return out


def _freeze_league(rec: dict, now: datetime) -> None:
    """Every wide entry whose game has kicked off is frozen (no later build writes it again)."""
    for e in (rec.get("league") or {}).values():
        ko = _ts(e.get("kickoff_utc"))
        if ko and ko <= now:
            e["frozen"] = True


OTHERS_CARRY = ("shown", "plan_n", "ros_wk")   # what the other boards add to an entry the owner's step wrote


def _others_contrib(doc: dict, owner_ids: set) -> dict:
    """The others' doc as rec["others"]: per player what update_others adds to an entry the owner's step wrote (shown
    marks, plan count, a K/DEF's priced weeks), the boards counted and when they were made."""
    rows, shown = doc.get("rows") or {}, doc.get("shown") or {}
    out = {}
    for pid, row in rows.items():
        if pid in owner_ids:
            continue
        c = {"shown": list(shown.get(pid) or []), "plan_n": row.get("plan_n") or 0, "ros_wk": row.get("ros_wk")}
        c = {k: v for k, v in c.items() if v}
        if c:
            out[pid] = c
    return {"published_at": doc.get("generated_at"), "boards": int(doc.get("boards") or 0), "rows": out}


def _pre_kickoff(e: dict, now: datetime, made: datetime | None) -> bool:
    ko = _ts(e.get("kickoff_utc"))
    return bool(ko and ko > now and not (made and made >= ko) and not e.get("frozen"))


def _apply_others(rec: dict, others: dict, build, now: datetime) -> None:
    """Add the other boards' word (others: rec["others"]) to every league entry the owner's build `build` wrote, as one
    build of all 12 boards would have: their shown marks after the owner's (a union, the owner's first and unchanged),
    plan counts and boards summed, a K/DEF's priced weeks. Point-in-time: only entries still before kickoff, and made
    before it. What it added is kept in rec["others_added"], so a later merge on the same build takes it off first and
    never counts twice. Owner's board players ("players") are never touched."""
    book = rec.get("league") or {}
    made = _ts(others.get("published_at"))
    done = rec.get("others_added") or {}
    if done.get("build") == build:          # a second merge on the same owner build: undo the first
        for pid, a in (done.get("rows") or {}).items():
            e = book.get(pid)
            if not e or e.get("published_at") != build or not _pre_kickoff(e, now, None):
                continue
            if a.get("shown"):
                e["shown"] = [m for m in e.get("shown") or [] if m not in a["shown"]]
                if not e["shown"]:
                    e.pop("shown")
            for k in ("plan_n", "plan_boards"):
                if a.get(k) and isinstance(e.get(k), int):
                    e[k] -= a[k]
            if a.get("ros_wk"):
                e.pop("ros_wk", None)
    added = {}
    boards, rows = int(others.get("boards") or 0), others.get("rows") or {}
    for pid, e in book.items():
        if e.get("published_at") != build or not _pre_kickoff(e, now, made):
            continue
        c, a = rows.get(pid) or {}, {}
        if e.get("roster") == LW_FA:
            new = [m for m in c.get("shown") or [] if m not in (e.get("shown") or [])]
            if new:
                e["shown"] = (e.get("shown") or []) + new
                a["shown"] = new
            if c.get("plan_n") and isinstance(e.get("plan_n"), int):
                e["plan_n"] += c["plan_n"]
                a["plan_n"] = c["plan_n"]
            if boards and isinstance(e.get("plan_boards"), int):
                e["plan_boards"] += boards
                a["plan_boards"] = boards
        if c.get("ros_wk") and not e.get("ros_wk"):
            e["ros_wk"] = c["ros_wk"]
            a["ros_wk"] = True
        if a:
            added[pid] = a
    rec["others_added"] = {"build": build, "rows": added}


def _owner_boards(rec: dict, build) -> int:
    """The boards the owner's build counted in a free agent's plan_boards (1 on an owner-only build), before any
    merge's additions."""
    done = rec.get("others_added") or {}
    for pid, e in (rec.get("league") or {}).items():
        if e.get("published_at") == build and e.get("roster") == LW_FA and isinstance(e.get("plan_boards"), int):
            extra = ((done.get("rows") or {}).get(pid) or {}).get("plan_boards", 0) if done.get("build") == build else 0
            return e["plan_boards"] - extra
    return 1


def update_others(doc: dict, ledger_dir: Path, now: datetime | None = None) -> dict | None:
    """Fold the second build's doc (data/ledger_wide_others.json: build_board.others_only, what the other 11 boards add;
    owner, 30 Dec 2026: "Record them in the second build (Recommended)") into the week's record the owner's step wrote,
    as one build of all 12 boards would have recorded it (ledger_wide.Collector with every board, one `update`). The
    owner's records come first: no record yet -> nothing written, a warning. Never touches "players", the signals or
    an owner-keyed entry (the owner's derive teams row and weights). Entries the owner's latest build wrote gain the
    other boards' marks, plan counts, start/sit calls and K/DEF priced weeks (_apply_others); free agents only the
    other boards show are new entries (update_league: kicked off, or made after kickoff, never written; frozen stays
    frozen; published_at = the others' generated_at); their derive tables and weights are filed under the owner's
    latest build, which they complete. Returns the record, or None when nothing was written."""
    now = now or datetime.now(timezone.utc)
    season, week = doc.get("season"), doc.get("week")
    rec = load(ledger_dir, season, week) if season is not None and week is not None else None
    if rec is None:
        print(f"::warning::others' ledger rows not recorded: no ledger record for {season} week {week} yet "
              "(the owner's step records first)")
        return None
    owner_ids = set(rec.get("players") or {})
    owner_rid = rec.get("owner_roster_id", doc.get("owner_roster_id"))
    build = rec.get("last_build")
    pub = doc.get("generated_at")
    book = rec.setdefault("league", {})
    contrib = _others_contrib(doc, owner_ids)
    # start/sit calls and slots of the other teams' own players, on the entries the owner's build wrote
    for pid, row in (doc.get("rows") or {}).items():
        e = book.get(pid)
        if pid in owner_ids or not e or e.get("published_at") != build or not _pre_kickoff(e, now, _ts(pub)):
            continue
        if row.get("suggested") is not None and row.get("roster") == e.get("roster"):
            e.update(suggested=row["suggested"], slot=row.get("slot"), suggested_at=pub)
    owner_boards = _owner_boards(rec, build)
    _apply_others(rec, contrib, build, now)
    # players the owner's build didn't write (free agents only the other boards show): new entries
    fresh = {pid: (dict(row, plan_boards=(row.get("plan_boards") or 0) + owner_boards) if row.get("roster") == LW_FA
                   else row)
             for pid, row in (doc.get("rows") or {}).items()
             if pid not in owner_ids and (pid not in book or book[pid].get("published_at") != build)}
    if fresh:
        update_league(rec, {"generated_at": pub, "rows": fresh, "shown": doc.get("shown") or {}}, owner_ids, now)
    # derive and weights: the other teams' rows, filed under the owner's build they complete
    d = doc.get("derive") or {}
    dbook = rec.setdefault("derive", {}) if d else rec.get("derive")
    if d:
        mine = (dbook.get("faab") or [[None, {}]])[-1][1]
        faab = dict(sorted({**(d.get("faab") or {}), **mine}.items()))
        if faab and faab != mine:
            _put_completed(dbook.setdefault("faab", []), build, faab)
        for rid, tab in sorted((d.get("teams") or {}).items()):
            if tab and str(rid) != str(owner_rid):
                _put_change(dbook.setdefault("teams", {}).setdefault(str(rid), []), build, tab)
        for k in DERIVE_KEYED:
            have = {pid: seen[-1][1] for pid, seen in (dbook.get(k) or {}).items() if seen and seen[-1][1] is not None}
            table = {**(d.get(k) or {}), **have}
            if table != have:
                _put_keyed(dbook.setdefault(k, {}), build, table, put=_put_completed)
        refs = _derive_refs(dbook)
        for pid, pts in sorted((d.get("points") or {}).items()):
            if str(pid) in refs:
                dbook.setdefault("points", {})[str(pid)] = pts
    update_weights(rec, {"generated_at": build, "weights": {rid: e for rid, e in (doc.get("weights") or {}).items()
                                                             if str(rid) != str(owner_rid)}})
    _freeze_league(rec, now)
    rec["others"] = contrib
    rec["others"]["build"] = build
    path = path_for(ledger_dir, season, week)
    path.write_text(json.dumps(rec, indent=1, sort_keys=True))
    return rec


def update_matchups(rec: dict, board: dict, locked: bool) -> None:
    """Every game's pre-kickoff win chance and median-game chance (board.matchup.league_games: all the week's
    regular-season matchups, from one simulation; none in playoff weeks, sim.playoff_week): the first published version and
    the last before the week's first lock. Frozen once that lock passes."""
    m = rec.get("matchups")
    if locked:
        if m:
            m["frozen"] = True       # first seen after the lock: nothing recorded (point-in-time or nothing)
        return
    if (m or {}).get("frozen"):
        return
    mb = board.get("matchup") or {}
    if not mb.get("league_games") and mb.get("win_prob") is None:
        return
    snap = {"published_at": board.get("generated_at"), **{k: mb[k] for k in MATCHUP_KEYS if k in mb}}
    rec["matchups"] = {"first": (m or {}).get("first") or snap, "last": snap, "frozen": False}


SIGNALS_FILE = "signals.json"
WIDE_FILE = "ledger_wide.json"     # ledger_wide.LEDGER_WIDE (the build writes it beside the board)
LW_FA = "fa"                        # ledger_wide.FA: a free agent's roster
# Sleeper player fields recorded on change (research 1 Dec 2026)
NEWS_FIELDS = ("injury_status", "injury_body_part", "injury_notes", "injury_start_date", "practice_participation",
               "practice_description", "depth_chart_position", "depth_chart_order", "news_updated", "team")
MAX_TRENDING = 80     # trending snapshots kept a week (44 builds a week)


def signals_path(ledger_dir: Path, season: int, week: int) -> Path:
    return Path(ledger_dir) / str(season) / f"signals_week_{week:02d}.json"


def update_signals(sig: dict, ledger_dir: Path, now: datetime | None = None) -> dict:
    """Record one build's live signals. sig: {"season", "week", "experts_date", "experts_fetched_at",
    "ecr": {player id: {"pos", "wk", "ros"}}, "trending": {player id: adds}, "trending_fetched_at"}.
    A scrape is stored once, with the first time we saw it (`first_seen`): a rank is usable for a
    game only if its scrape date is before the game's date and first_seen is before kickoff."""
    now = now or datetime.now(timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    path = signals_path(ledger_dir, sig["season"], sig["week"])
    rec = json.loads(path.read_text()) if path.exists() else {
        "season": sig["season"], "week": sig["week"], "ecr": {}, "trending": [], "updates": 0}
    d = sig.get("experts_date")
    if d and sig.get("ecr") and d not in rec["ecr"]:
        rec["ecr"][d] = {"first_seen": stamp, "fetched_at": sig.get("experts_fetched_at"),
                         "ranks": {pid: [v.get("pos"), v.get("wk"), v.get("ros")] for pid, v in sig["ecr"].items()}}
    tr = sig.get("trending")
    if tr:
        at = sig.get("trending_fetched_at") or stamp
        if not rec["trending"] or rec["trending"][-1]["fetched_at"] != at:
            rec["trending"].append({"fetched_at": at, "adds": tr})
            rec["trending"] = rec["trending"][-MAX_TRENDING:]
    news = sig.get("news")
    if news:
        at = sig.get("news_fetched_at") or stamp
        book = rec.setdefault("news", {})
        for pid, vals in news.items():
            vals = list(vals)[:len(NEWS_FIELDS)]
            seen = book.setdefault(pid, [])
            if not seen or seen[-1][1:] != vals:
                seen.append([at] + vals)
    nt = sig.get("news_text")
    if nt:
        at = nt.get("fetched_at") or stamp
        book = rec.setdefault("news_text", {})
        for pid, items in (nt.get("items") or {}).items():
            seen = book.setdefault(pid, [])
            keys = {e[2] for e in seen}
            for it in items:
                if it.get("key") in keys:
                    continue   # first sighting wins: a later poll never re-dates an item
                seen.append([at, it.get("published"), it.get("key"), list(it.get("signals") or ()), it.get("url")])
                keys.add(it.get("key"))
            seen.sort(key=lambda e: (e[1] or "", e[2] or ""))
        rec.setdefault("news_text_polled", {}).update(nt.get("polled") or {})
        rec["news_text_rules"] = nt.get("rules")
    cl = sig.get("callers")
    if cl and cl.get("rows"):
        # The play-caller list (caller_changes.record), a dated copy (owner, 14 Dec 2026: "Alert + dated record";
        # reports/caller_changes_build.md). A copy is kept when its rows differ from the last one kept; an
        # unchanged fetch only moves `last_fetched_at`. `first_seen` is when a build first carried these rows.
        book = rec.setdefault("callers", [])
        at = cl.get("fetched_at") or stamp
        if book and book[-1].get("rows") == cl["rows"]:
            book[-1]["last_fetched_at"] = max(book[-1].get("last_fetched_at") or "", at)
        else:
            book.append({"first_seen": stamp, "fetched_at": at, "last_fetched_at": at,
                         "source_updated_at": cl.get("source_updated_at"), "season": cl.get("season"),
                         "cols": cl.get("cols"), "rows": cl["rows"]})
    ap = sig.get("adp")
    if ap and ap.get("fetched_at"):
        # The experts' keeper price (scripts/adp.py, adp.signal): each day's read of next season's consensus PPR ADP,
        # kept point in time for the registered keeper test (reports/registry/keeper_ecr_2027_20270101.jsonl). A copy
        # is kept when its state or rows differ from the last one kept; an unchanged read only moves
        # `last_fetched_at`. FantasyPros' numbers stay in this private ledger, never on a public board.
        book = rec.setdefault("adp", [])
        at = ap["fetched_at"]
        last = book[-1] if book else None
        if last and last.get("state") == ap.get("state") and last.get("rows") == ap.get("rows") \
                and last.get("as_of") == ap.get("as_of"):
            last["last_fetched_at"] = max(last.get("last_fetched_at") or "", at)
        else:
            book.append({"first_seen": stamp, "fetched_at": at, "last_fetched_at": at,
                         **{k: ap.get(k) for k in ("season", "state", "as_of", "sources", "n_rows", "rows")}})
    ln = sig.get("lines")
    if ln:
        # The book's look-ahead line for every game still to come, as each build read it (ledger_wide.lookahead_lines;
        # reports/redo_r2_bars_rungs.md section 2: one season of it replaces the rated line for PIVOT_GAIN).
        # {"week|home team": [[build, home spread, total], ...]}, a line kept when it moves.
        at = sig.get("lines_at") or stamp
        book = rec.setdefault("lines", {})
        for key, v in sorted(ln.items()):
            seen = book.setdefault(key, [])
            if not seen or seen[-1][1:] != list(v):
                seen.append([at] + list(v))
    wx = sig.get("wx")
    if wx and (wx.get("games") or wx.get("missing")):
        # The kickoff-hour forecast each build served, per game (game_wx.served_forecasts; owner, 19 Dec 2026, the
        # rain input's switch-on; reports/rain_switch_build.md): [fetched, rain_mm, wind, temp_f], a line kept when
        # the forecast differs from the last one kept, and only when fetched before kickoff, so forecast against
        # as-played rain can be judged by lead time. `wx_missing`: a build that had no forecast for a game to come.
        book = rec.setdefault("wx", {})
        for gid, v in sorted((wx.get("games") or {}).items()):
            if not v.get("fetched") or not v.get("kickoff") or v["fetched"] >= v["kickoff"]:
                continue
            e = book.setdefault(gid, {"kickoff": v["kickoff"], "seen": []})
            line = [v["fetched"], v.get("rain_mm"), v.get("wind"), v.get("temp_f")]
            if not e["seen"] or (e["seen"][-1][1:] != line[1:] and e["seen"][-1][0] < line[0]):
                e["seen"].append(line)
        for gid in wx.get("missing") or ():
            miss = rec.setdefault("wx_missing", {}).setdefault(gid, [])
            if (wx.get("at") or stamp) not in miss:
                miss.append(wx.get("at") or stamp)
    rec["updates"] = rec.get("updates", 0) + 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, separators=(",", ":"), sort_keys=True))
    return rec


def wx_forecast_before(rec: dict | None, game_id: str, kickoff: str | None = None) -> list | None:
    """The last forecast line the signals hold for a game, fetched before its kickoff: [fetched, rain_mm, wind,
    temp_f], or None. Point-in-time: a line dated at or after kickoff is never returned."""
    e = ((rec or {}).get("wx") or {}).get(game_id)
    if not e:
        return None
    ko = kickoff or e.get("kickoff") or ""
    ok = [ln for ln in e.get("seen") or () if ln and ln[0] < ko]
    return ok[-1] if ok else None


def news_text_polled_state(ledger_dir: Path | None, season: int, week: int) -> dict:
    """{player id: Sleeper news timestamp at our last poll}, from this week's and last week's
    signals files (the collector polls a player again only when his timestamp moves)."""
    out: dict = {}
    if not ledger_dir:
        return out
    for w in (week - 1, week):
        rec = load_signals(Path(ledger_dir), season, w) if w >= 1 else None
        out.update((rec or {}).get("news_text_polled") or {})
    return out


def news_text_entries(ledger_dir: Path, season: int, week: int, pid: str) -> list:
    """A player's recorded news items from this week's and last week's signals files (a week's
    window starts at his previous kickoff, so last week's file can hold part of it)."""
    out, keys = [], set()
    for w in (week - 1, week):
        rec = load_signals(Path(ledger_dir), season, w) if w >= 1 else None
        for e in ((rec or {}).get("news_text") or {}).get(pid) or []:
            if e[2] not in keys:
                out.append(e)
                keys.add(e[2])
    return sorted(out, key=lambda e: (e[1] or "", e[2] or ""))


def news_before(rec: dict | None, pid: str, kickoff_utc: str) -> dict | None:
    """Sleeper's news fields for a player as we last saw them before kickoff ({field: value}), or None."""
    ko = _ts(kickoff_utc)
    best = None
    for e in ((rec or {}).get("news") or {}).get(pid) or []:
        if _ts(e[0]) < ko:
            best = e
    return dict(zip(NEWS_FIELDS, best[1:])) if best else None


def ecr_before(rec: dict | None, kickoff_utc: str) -> dict:
    """{player id: [pos, weekly ecr, ros ecr]} from the latest recorded scrape usable for a game
    kicking off at kickoff_utc: scraped on an earlier date (ET; the UTC date is never earlier)
    and first seen by a build before kickoff."""
    ko = _ts(kickoff_utc)
    best = None
    for d, s in sorted(((rec or {}).get("ecr") or {}).items()):
        if d < kickoff_utc[:10] and _ts(s["first_seen"]) < ko:
            best = s
    return dict(best["ranks"]) if best else {}


def load_signals(ledger_dir: Path, season: int, week: int) -> dict | None:
    path = signals_path(ledger_dir, season, week)
    return json.loads(path.read_text()) if path.exists() else None


def load(ledger_dir: Path, season: int, week: int) -> dict | None:
    path = path_for(ledger_dir, season, week)
    return json.loads(path.read_text()) if path.exists() else None


def pregame(entry: dict | None) -> dict | None:
    """The entry if the board published it before the player's kickoff, else None. An entry first
    recorded by a build after kickoff (frozen on sight) holds post-kickoff numbers, so it's no use
    as "what we showed before the game"."""
    if not entry:
        return None
    pub, ko = _ts(entry.get("published_at")), _ts(entry.get("kickoff_utc"))
    return entry if (pub and ko and pub < ko) else None


def pregame_entries(ledger_dir, season: int, week: int) -> dict[str, dict]:
    """{player id: entry published before his kickoff} for one week, or {} without a ledger. The owner's
    board's entries and the wide ones ("league"); where both exist, the later pre-kickoff one."""
    if not ledger_dir or not Path(ledger_dir).is_dir():
        return {}
    rec = load(Path(ledger_dir), season, week) or {}
    out = {pid: e for pid, e in (rec.get("league") or {}).items() if pregame(e)}
    for pid, e in (rec.get("players") or {}).items():
        if pregame(e) and (pid not in out or (e.get("published_at") or "") >= (out[pid].get("published_at") or "")):
            out[pid] = e
    return out


def published(ledger_dir: Path, season: int, week: int) -> dict[str, float]:
    """{player id: projection published before his kickoff} for grading."""
    rec = load(ledger_dir, season, week) or {}
    return {pid: e["exp_pts"] for pid, e in (rec.get("players") or {}).items() if e.get("exp_pts") is not None}


def main_others(doc_path: Path, ledger_dir: Path) -> None:
    """`ledger.py update-others <ledger_wide_others.json> <ledger_dir>`: never fails the second publish (exit 0)."""
    try:
        doc = json.loads(Path(doc_path).read_text())
    except (OSError, ValueError) as e:
        print(f"::warning::others' ledger rows unreadable ({type(e).__name__}): nothing recorded")
        return
    rec = update_others(doc, Path(ledger_dir))
    if rec is not None:
        lg = rec.get("league") or {}
        print(f"ledger {rec['season']} week {rec['week']}: others' boards ({doc.get('boards')}) folded in; "
              f"{len(lg)} league-wide, {sum(1 for e in lg.values() if e.get('roster') == LW_FA)} free agents")


def main() -> None:
    if len(sys.argv) == 4 and sys.argv[1] == "update-others":
        return main_others(Path(sys.argv[2]), Path(sys.argv[3]))
    if len(sys.argv) != 4 or sys.argv[1] != "update":
        raise SystemExit("usage: python scripts/ledger.py update <board.json> <ledger_dir>\n"
                         "       python scripts/ledger.py update-others <ledger_wide_others.json> <ledger_dir>")
    board = json.loads(Path(sys.argv[2]).read_text())
    wide = None
    wide_path = Path(sys.argv[2]).parent / WIDE_FILE
    if wide_path.exists():
        try:
            wide = json.loads(wide_path.read_text())
        except (OSError, ValueError) as e:
            print(f"wide ledger rows unreadable ({type(e).__name__}): owner's board only")
    rec = update(board, Path(sys.argv[3]), wide=wide)
    sig_path = Path(sys.argv[2]).parent / SIGNALS_FILE
    if sig_path.exists():
        sig = json.loads(sig_path.read_text())
        if sig.get("season") == rec["season"] and sig.get("week") == rec["week"]:
            srec = update_signals(sig, Path(sys.argv[3]))
            print(f"signals: {len(srec['ecr'])} ECR scrapes, {len(srec['trending'])} trending snapshots, "
                  f"news for {len(srec.get('news') or {})} players, "
                  f"written news for {len(srec.get('news_text') or {})}, "
                  f"{len(srec.get('callers') or [])} play-caller list copies, "
                  f"{len(srec.get('adp') or [])} experts' keeper price copies")
    frozen = sum(1 for e in rec["players"].values() if e.get("frozen"))
    lg = rec.get("league") or {}
    size = path_for(Path(sys.argv[3]), rec["season"], rec["week"]).stat().st_size
    print(f"ledger {rec['season']} week {rec['week']}: {len(rec['players'])} players, {frozen} frozen; "
          f"{len(lg)} more league-wide ({sum(1 for e in lg.values() if e.get('frozen'))} frozen); "
          f"{size / 1e6:.2f} MB; update #{rec['updates']}")


if __name__ == "__main__":
    main()
