"""Prediction ledger: what the board actually published, frozen at kickoff.

Each scheduled build calls `update(board, ledger_dir)`. For the board's week,
every player's latest projection is recorded until his game kicks off; after
that his entry is frozen, so the ledger holds the last number we published
before the game, not a recomputation. Lineup, waiver targets and bids, K/DEF
advice and matchup odds are recorded the same way (frozen at the first lock).

Files: <ledger_dir>/<season>/week_<WW>.json. In CI the ledger lives on the
`ledger` branch (see .github/workflows/board.yml), so it survives deploys
without adding commits to main.

    python scripts/ledger.py update data/ledger_board.json ledger   (the full board; board.json is published without weights)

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
import sys
from datetime import datetime, timezone
from pathlib import Path

import own_model as OM

PLAYER_KEYS = ("name", "pos", "team", "opp", "kickoff_utc", "exp_pts", "healthy_pts", "p_play", "vol_pts",
               "range", "suggested", "slot", "adjustments",
               # Benchmarks published beside ours (scorecard, 1 Dec 2026: Sleeper's projection file is
               # edited after kickoff, so the number shown before the game is kept here), and the mean.
               "sleeper_pts", "own_pts", "mean_pts",
               # The "Why X pts" table (intercept + each factor's points = healthy_pts), frozen with the
               # number it explains: a later build may run another model (review, 30 Nov 2026).
               "matrix")
MATRIX_KEYS = ("intercept", "factors")   # what the board's player card reads from p["matrix"]


def _ts(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def path_for(ledger_dir: Path, season: int, week: int) -> Path:
    return Path(ledger_dir) / str(season) / f"week_{week:02d}.json"


def update(board: dict, ledger_dir: Path, now: datetime | None = None) -> dict:
    """Merge the board into the week's ledger; returns the ledger record."""
    now = now or datetime.now(timezone.utc)
    path = path_for(ledger_dir, board["season"], board["week"])
    rec = json.loads(path.read_text()) if path.exists() else {
        "season": board["season"], "week": board["week"], "players": {}, "decisions": None, "updates": 0}
    # Which model published each position's number (data/own_switch.json as this build saw it).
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
        entry["published_at"] = board.get("generated_at")
        # Frozen once his game has started: later builds can't rewrite history.
        entry["frozen"] = bool(ko and ko <= now)
        if prev and entry["frozen"]:
            # The game started since the last build: keep what we published before kickoff.
            prev["frozen"] = True
            continue
        rec["players"][p["id"]] = entry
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
                                "likely": (t.get("bid") or {}).get("likely"), "drop": (t.get("drop") or {}).get("name")}
                               for t in (wv.get("targets") or [])[:10]],
            "kdef_advice": {k: (wv.get(k) or {}).get("advice") for k in ("kicker", "defense")},
            "model": (board.get("model") or {}).get("matrix", {}) and
                     {"choice": ((board.get("model") or {}).get("matrix") or {}).get("choice")},
        }
    rec["updates"] = rec.get("updates", 0) + 1
    rec["last_build"] = board.get("generated_at")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1, sort_keys=True))
    return rec


SIGNALS_FILE = "signals.json"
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
    rec["updates"] = rec.get("updates", 0) + 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, separators=(",", ":"), sort_keys=True))
    return rec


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
    """{player id: entry published before his kickoff} for one week, or {} without a ledger."""
    if not ledger_dir or not Path(ledger_dir).is_dir():
        return {}
    rec = load(Path(ledger_dir), season, week) or {}
    return {pid: e for pid, e in (rec.get("players") or {}).items() if pregame(e)}


def published(ledger_dir: Path, season: int, week: int) -> dict[str, float]:
    """{player id: projection published before his kickoff} for grading."""
    rec = load(ledger_dir, season, week) or {}
    return {pid: e["exp_pts"] for pid, e in (rec.get("players") or {}).items() if e.get("exp_pts") is not None}


def main() -> None:
    if len(sys.argv) != 4 or sys.argv[1] != "update":
        raise SystemExit("usage: python scripts/ledger.py update <board.json> <ledger_dir>")
    board = json.loads(Path(sys.argv[2]).read_text())
    rec = update(board, Path(sys.argv[3]))
    sig_path = Path(sys.argv[2]).parent / SIGNALS_FILE
    if sig_path.exists():
        sig = json.loads(sig_path.read_text())
        if sig.get("season") == rec["season"] and sig.get("week") == rec["week"]:
            srec = update_signals(sig, Path(sys.argv[3]))
            print(f"signals: {len(srec['ecr'])} ECR scrapes, {len(srec['trending'])} trending snapshots, "
                  f"news for {len(srec.get('news') or {})} players, "
                  f"written news for {len(srec.get('news_text') or {})}")
    frozen = sum(1 for e in rec["players"].values() if e.get("frozen"))
    print(f"ledger {rec['season']} week {rec['week']}: {len(rec['players'])} players, {frozen} frozen, "
          f"update #{rec['updates']}")


if __name__ == "__main__":
    main()
