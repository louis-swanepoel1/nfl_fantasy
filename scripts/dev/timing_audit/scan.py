"""Week-timing audit (reports/week_timing_audit.md): find text that speaks of a player whose game has
kicked off as if it were still to come.

    python3 scripts/dev/timing_audit/scan.py BOARD.json RENDERED.json [--clock ISO]

BOARD is the board the page drew; RENDERED is render_views.mjs's output for it (each view's text). Every
name the board knows (my roster, the opponent's starters in wrap.live, waiver rows, K/DEF rows and the
DEF card's opposing QB, the trade engine's league-wide player list) is given a kickoff: his own, else his
NFL team's this week. A line is reported when it names a player whose kickoff is at or before the clock
(the page's clock; default the build time) and carries a word of advice about this week's game. Also
scans board.suggestions (build text). Prints "view | name | state | line". Standard library only.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import gameclock as GC  # noqa: E402

ADVICE = re.compile(r"\b(start|sit|bench (?!\d)|watch|questionable|doubtful|in doubt|check news|auto-?sub|late swap|swap|"
                    r"stream|this week|this wk|kicks off|close call|to play|free now|add now|FA now|Wk \d|"
                    r"sacks .* vs |vs [A-Z]{2,3}\b|@[A-Z]{2,3}\b|his game|before his|lock|threat|helps)", re.I)
GAME_HOURS = GC.GAME_LENGTH.total_seconds() / 3600    # the one clock's "final" (scripts/gameclock.py)


def ts(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def kickoffs(b: dict) -> dict:
    """name -> (kickoff, who) for every player the board names."""
    team_ko, out = {}, {}

    def put(name, team, ko, who):
        ko = ts(ko)
        if team and ko:
            team_ko.setdefault(team, ko)
        if name:
            out.setdefault(name, [team, ko, who])

    for p in b.get("players") or []:
        put(p.get("name"), p.get("team"), p.get("kickoff_utc"), "mine")
    live = ((b.get("wrap") or {}).get("live") or {})
    for p in live.get("opponent_players") or []:
        put(p.get("name"), p.get("team"), p.get("kickoff_utc"), "opponent")
    W = b.get("waivers") or {}

    def rows(x):
        if isinstance(x, dict):
            if ("name" in x and ("availability" in x or "player_id" in x)):
                yield x
            for v in x.values():
                yield from rows(v)
        elif isinstance(x, list):
            for v in x:
                yield from rows(v)
    for r in rows(W):
        a = r.get("availability") or {}
        put(r.get("name"), r.get("team"), a.get("kickoff_utc") or r.get("kickoff_utc"), "free agent")
        q = ((r.get("def_card") or {}).get("opp_qb") or {}).get("name")
        if q:
            put(q, r.get("opp"), a.get("kickoff_utc"), "DEF card's opposing QB")
    eng = ((b.get("trades") or {}).get("engine") or {})
    owner = {pid: rid for rid, r in (eng.get("rosters") or {}).items() for pid in r.get("pl") or []}
    opp_rid = str((b.get("matchup") or {}).get("opponent_roster_id"))
    for pid, p in (eng.get("players") or {}).items():
        who = "opponent" if owner.get(pid) == opp_rid else "other team" if pid in owner else "free agent"
        put(p.get("n"), p.get("t"), None, who)
    for k, v in out.items():
        if v[1] is None and v[0] in team_ko:
            v[1] = team_ko[v[0]]
    return out


def scan(b: dict, rendered: dict, clock: datetime | None = None) -> list[tuple]:
    clock = clock or ts(rendered.get("clock")) or ts(b.get("generated_at"))
    ko = kickoffs(b)
    played = {n: v for n, v in ko.items() if v[1] and v[1] <= clock}
    last = {}
    for n in played:
        ln = n.split()[-1].rstrip(".")
        if ln in ("Jr", "Sr", "II", "III") and len(n.split()) > 2:
            ln = n.split()[-2]
        last.setdefault(ln, []).append(n)
    tokens = {ln: ns[0] for ln, ns in last.items() if len(ns) == 1 and len(ln) >= 4}
    hits = []
    texts = list((rendered.get("views") or {}).items())
    for view, items in (b.get("suggestions") or {}).items():
        texts.append((f"suggestions.{view}", "\n".join(f"{x.get('text')} — {x.get('why')}" for x in items or [])))
    for view, text in texts:
        for line in (text or "").split("\n"):
            if not ADVICE.search(line):
                continue
            for n, v in played.items():
                if n in line or any(t in line for t, full in tokens.items() if full == n and re.search(rf"\b{re.escape(t)}\b", line)):
                    state = "final" if (clock - v[1]).total_seconds() >= GAME_HOURS * 3600 else "live"
                    hits.append((view, n, v[2], state, line[:220]))
                    break
    return hits


def main(argv):
    b, r = json.load(open(argv[0])), json.load(open(argv[1]))
    clock = ts(argv[argv.index("--clock") + 1]) if "--clock" in argv else None
    hits = scan(b, r, clock)
    seen = set()
    for h in hits:
        if h in seen:
            continue
        seen.add(h)
        print(" | ".join(h))
    print(f"{len(seen)} lines")


if __name__ == "__main__":
    main(sys.argv[1:])
