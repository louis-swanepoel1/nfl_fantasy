"""Written player news: phrase rules, a polite live collector, and point-in-time features.

Research 1 Dec 2026 (reports/research_news_text.md). What our model lacks is the expected
workload that written news carries ("lead back", "will split work", "limited snaps"). No free
source with dated history is usable:
  - ESPN's player feed (site.web.api.espn.com) carries RotoWire blurbs with timestamps, but only
    the ~25-45 latest per player (about a year), and ESPN's terms (Disney) bar robots/scrapers.
  - RotoWire, NBC Sports (Rotoworld), CBS and NFL.com keep only the latest items and their terms
    bar automated collection; Reddit's robots.txt disallows everything; the Wayback Machine is
    unreachable from here.
So this module collects news live from Sleeper's player news feed (the app's own endpoint,
outside /v1 like the projections and stats we already use: api.sleeper.app/players/nfl/{id}/news,
the 10 latest items per player, RotoWire/RotoBaller/FantasyPros blurbs), turns each item into a
few readable signals with phrase rules, and records the signals (never the text) in the ledger
with the time we first saw them, so they become testable rolling origin.

Stdlib only. Offline tests: tests/test_news_text.py.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, timezone

RULES_VERSION = 1
NEWS_URL = "https://api.sleeper.app/players/nfl/{pid}/news"
POSITIONS = ("QB", "RB", "WR", "TE")
MAX_POLLS = 200        # per build (~1 minute); the rest wait for the next build
PAUSE = 0.25           # seconds between calls (~4 a second, far under Sleeper's 1,000 a minute)
DEPTH_MAX = 4          # poll players listed this deep on the depth chart, or with a status

# ---------------------------------------------------------------------------------------------
# Phrase rules. Order matters: practice and in-game phrases are matched first and masked, so
# "limited participant" isn't also "limited role" and "questionable to return" isn't a status.
# Each rule: (signal, pattern). Patterns are case-insensitive and word-bounded.
_RULES_RAW: list[tuple[str, str]] = [
    # practice
    ("prac_full", r"full(?:y)? participa\w+|practiced fully|practic\w+ in full|full practice|"
                  r"without (?:any )?limitations"),
    ("prac_limited", r"limited participa\w+|limited (?:in|at|during) (?:\w+ )?practice|limited practice|"
                     r"limited (?:on )?(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday)"),
    ("prac_dnp", r"did not practice|didn't practice|did not participate|didn't participate|\bDNP\b|"
                 r"sat out (?:of )?(?:\w+ )?practice|missed (?:\w+ )?practice|absent from (?:\w+ )?practice|"
                 r"held out of (?:\w+ )?practice|not practicing"),
    # in-game injury (before the status words)
    ("hurt", r"questionable to return|doubtful to return|ruled out for the remainder|"
             r"(?:exited|left) (?:\w+'s )?(?:game|contest)|carted off|"
             r"(?:suffered|sustained|picked up|dealing with) an? (?:\w+ )?(?:injury|sprain|strain|tear|bruise)"),
    # availability
    ("out", r"ruled out|won't play|will not play|won't suit up|(?:not|n't) (?:in line|expected|going|slated|set) to play|"
            r"(?:is|was|been|be|remains) (?:listed as |officially )?out (?:for|against|on|this|in|week)|"
            r"\binactive\b|placed (?:\w+ )?on (?:injured reserve|IR|the reserve|the PUP|PUP|the non-football)|"
            r"season-ending|out for the (?:season|year)|out indefinitely|\bsidelined\b|"
            r"(?:will|expected to|set to|going to|slated to) miss"),
    ("doubtful", r"\bdoubtful\b"),
    ("questionable", r"\bquestionable\b|game-time decision"),
    ("return", r"\bactivated\b|designated (?:\w+ )?(?:for|to) return|returned to practice|"
               r"back at practice|back on the practice field|\bcleared\b|\breinstated\b|"
               r"(?:expected|set|slated|on track|poised|likely|in line|able) to (?:make his )?return(?! (?:kicks|punts|kickoffs))|"
               r"(?:will|could|should|may|might|can) return(?! (?:kicks|punts|kickoffs))|make his return|making his return|"
               r"(?:could|should|will|may) be back|back (?:in|around|for|by) (?:Week|Sunday|Monday|Thursday|the)|"
               r"(?:expected|set|slated|on track|in line) to play\b|\bwill play\b|good to go"),
    # role
    ("lead", r"lead (?:back|role|runner|rusher|ball-?carrier)|\bworkhorse\b|bell-?cow|"
             r"featured (?:back|role)|feature back|(?:heavy|substantial|full|bulk|large|big) workload|"
             r"bulk of the (?:work|carries|touches|snaps)|every-down|three-down|"
             r"majority of the (?:carries|snaps|work|touches|backfield)|lion's share"),
    ("start", r"(?:expected|set|slated|poised|in line|line|projected|likely|going|figures|due) to start|"
              r"will start|draws? the start|get the start|gets the start|earn(?:ed|s)? the start|"
              r"starting (?:role|job|nod|spot)|first-team|\bNo\. 1 (?:running back|back|receiver|wideout|tight end|option)|"
              r"atop the depth chart|top of the depth chart|\bRB1\b|\bWR1\b|\bTE1\b"),
    ("split", r"\bcommittee\b|\bsplit(?:s|ting)? (?:the )?(?:work|workload|carries|snaps|time|reps|touches|backfield|duties)|"
              r"time-?share|\bshare (?:the )?(?:backfield|carries|work|workload|snaps|duties)|"
              r"\brotation\b|change-of-pace|\b1B\b|complementary|\btandem\b|platoon"),
    ("limited", r"limited (?:snaps|role|workload|reps|snap count|usage|touches|work)|snap count|pitch count|"
                r"\beased\b|ease (?:him|\w+) (?:back )?in|minimal role|reduced role|small role|"
                r"few touches|snap (?:limit|restriction)|on a snap|managed workload"),
    ("promoted", r"\bpromoted\b|\belevated\b|take(?:s|n)? over|taking over|step(?:s|ped)? (?:in|into|up)|"
                 r"moves? up the depth chart|bigger role|expanded role|increased role|larger role|"
                 r"more (?:work|touches|carries|snaps|opportunities)"),
    ("demoted", r"\bdemoted\b|\bbenched\b|healthy scratch|lost (?:his|the) (?:starting|job|role|spot)|"
                r"phased out|\brelegated\b|(?:fall|falls|fallen|fell|slip|slips|slipped) (?:down|behind)|"
                r"out of the rotation|\bwaived\b|\breleased\b|\bcut\b(?! (?:back|into))"),
    # a post-game stat line (the box score already has it; kept so it can be told apart)
    ("recap", r"\b(?:carried|rushed|caught|brought in|hauled in|secured|recorded|tallied|turned|compiled|"
              r"mustered|logged|finished with|totaled|corralled|reeled in)\b[^.]{0,80}\b(?:yards?|targets?|carries|touches|catches)\b"),
]
RULES = [(s, re.compile(p, re.I)) for s, p in _RULES_RAW]
SIGNALS = tuple(dict.fromkeys(s for s, _ in _RULES_RAW)) + ("no_start", "no_return")
# A positive rule preceded by a negation becomes no_<signal> (start, lead -> no_start; return ->
# no_return) or is dropped (the rest).
_NEG = re.compile(r"\b(?:not|no longer|unlikely|isn't|wasn't|won't|never|doubt(?:s|ful)?|hardly)\b|n't\b", re.I)
_NEGATABLE = {"start": "no_start", "lead": "no_start", "return": "no_return", "promoted": None,
              "prac_full": None, "out": None, "split": None, "limited": None}
_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'])")
_CLAUSE = re.compile(r";\s+|,\s+|\s+(?:after|while|with|but|and|since|because|whereas|although|though|"
                     r"behind|ahead of|alongside|instead of|replacing|in place of)\s+")
_LEAD_CONJ = re.compile(r"^\s*(?:and|but|so|then|while|though|although|yet)\s+", re.I)
_PRONOUN = re.compile(r"^(?:he|his|him|he'll|he's|he'd)\b", re.I)

# Role and availability direction of each signal (the latest item that says something wins).
ROLE = {"lead": 1, "start": 1, "promoted": 1, "split": -1, "limited": -1, "demoted": -1, "no_start": -1}
AVAIL = {"out": -1.0, "doubtful": -1.0, "prac_dnp": -1.0, "no_return": -1.0, "questionable": -0.5,
         "prac_limited": -0.5, "hurt": -0.5, "return": 1.0, "prac_full": 1.0}


def _surname(name: str) -> str:
    parts = [p for p in re.split(r"\s+", (name or "").strip()) if p]
    while len(parts) > 1 and re.fullmatch(r"(?:Jr|Sr|II|III|IV|V)\.?", parts[-1], re.I):
        parts.pop()
    return parts[-1] if parts else ""


def _about(clause: str, surname: str, first: bool) -> bool:
    """Does this clause speak about the player? It names him, starts with he/his, or is the first
    clause of the text when no surname is known."""
    c = _LEAD_CONJ.sub("", clause.strip())
    if surname and re.search(r"\b" + re.escape(surname) + r"\b", c):
        return True
    if _PRONOUN.match(c):
        return True
    return first and not surname


def extract(text: str, name: str = "") -> set[str]:
    """Signals in a news text about the player `name` (full name; his surname picks the clauses
    about him). Rules run per clause, so a teammate's news in the same sentence ("after Love (ankle)
    was placed on injured reserve") isn't read as his."""
    surname = _surname(name)
    out: set[str] = set()
    first = True
    for sent in _SENT.split(text or ""):
        # A subject-less clause continues its sentence's subject ("..., and he'll handle").
        clauses = [c for c in _CLAUSE.split(sent) if c and c.strip()]
        about_sentence = False
        for i, cl in enumerate(clauses):
            ok = _about(cl, surname, first)
            if i == 0:
                about_sentence = ok
            elif not ok and about_sentence and not re.match(r"\s*[A-Z][a-z]+ [A-Z]", cl):
                # continuation without a new named subject: "Allgeier ..., and is slated to start"
                ok = bool(re.match(r"\s*(?:(?:and|but|so|then)\s+)?(?:is|was|will|should|could|would|has|had|figures|remains|"
                                   r"looks|appears|projects|expects|could|may|might|can)\b", cl))
            first = False
            if not ok:
                continue
            out |= _clause_signals(cl)
    return out


def _clause_signals(cl: str) -> set[str]:
    out: set[str] = set()
    masked = cl
    for sig, rx in RULES:
        for m in rx.finditer(masked):
            before = masked[max(0, m.start() - 30):m.start()]
            if sig in _NEGATABLE and _NEG.search(before):
                alt = _NEGATABLE[sig]
                if alt:
                    out.add(alt)
            else:
                out.add(sig)
            # mask the span so later rules don't read the same words twice
            masked = masked[:m.start()] + " " * (m.end() - m.start()) + masked[m.end():]
    return out


def _title_text(title: str, name: str) -> str:
    """RotoWire titles are "Name - phrase"; give the phrase the player's name as subject."""
    t = (title or "").strip()
    if " - " in t:
        head, tail = t.split(" - ", 1)
        if _surname(name) and _surname(name) in head:
            return f"{_surname(name)} {tail}"
    return t


def parse_item(item: dict, name: str = "") -> dict | None:
    """One Sleeper news item -> {"key", "published" (ISO UTC), "source", "signals" [sorted], "url"}.
    The text is read and dropped: only the derived signals are kept."""
    try:
        ms = float(item.get("published"))
    except (TypeError, ValueError):
        return None
    meta = item.get("metadata") or {}
    pub = datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sigs = extract(_title_text(meta.get("title") or "", name), name) | extract(meta.get("description") or "", name)
    src = item.get("source") or ""
    key = f"{src}:{item.get('source_key') or meta.get('topic_id') or pub}"
    return {"key": key, "published": pub, "source": src, "signals": sorted(sigs), "url": meta.get("url")}


# ---------------------------------------------------------------------------------------------
# Live collector

def due(news_state: dict, players: dict, polled: dict, cap: int = MAX_POLLS) -> list[str]:
    """Players to poll this build: QB/RB/WR/TE on a team, listed in the top DEPTH_MAX of the depth
    chart or with an injury status, whose Sleeper news timestamp (`news_updated`, refreshed each
    build from the projection files) moved since our last poll, newest first, at most `cap`.
    news_state: {pid: [values in ledger.NEWS_FIELDS order]} (features.live_news)."""
    from ledger import NEWS_FIELDS
    i_upd = NEWS_FIELDS.index("news_updated")
    i_dco = NEWS_FIELDS.index("depth_chart_order")
    i_st = NEWS_FIELDS.index("injury_status")
    out = []
    for pid, vals in (news_state or {}).items():
        p = (players or {}).get(pid) or {}
        if p.get("position") not in POSITIONS:
            continue
        dco = vals[i_dco]
        if not (vals[i_st] or (isinstance(dco, (int, float)) and dco <= DEPTH_MAX)):
            continue
        upd = vals[i_upd]
        if not upd or polled.get(pid) == upd:
            continue
        out.append((upd, pid))
    out.sort(reverse=True)
    return [pid for _, pid in out[:cap]]


def _default_fetch(url: str):
    import json
    from sources import _get
    body, _ = _get(url, tries=2)
    return json.loads(body)


def collect(news_state: dict, players: dict, polled: dict | None = None, fetch=None,
            cap: int = MAX_POLLS, pause: float = PAUSE, now: datetime | None = None) -> dict:
    """Poll Sleeper's news feed for the players whose news moved (`due`) and return
    {"items": {pid: [parsed items]}, "polled": {pid: news_updated}, "fetched_at", "rules": version,
    "errors": n}. `fetch(url) -> list` is injectable for tests. A failed call is skipped (that
    player is polled again next build)."""
    from ledger import NEWS_FIELDS
    i_upd = NEWS_FIELDS.index("news_updated")
    fetch = fetch or _default_fetch
    polled = dict(polled or {})
    now = now or datetime.now(timezone.utc)
    items: dict[str, list] = {}
    errors = 0
    for k, pid in enumerate(due(news_state, players, polled, cap)):
        if k and pause:
            time.sleep(pause)
        try:
            raw = fetch(NEWS_URL.format(pid=pid)) or []
        except Exception:  # noqa: BLE001
            errors += 1
            continue
        name = ((players or {}).get(pid) or {}).get("full_name") or ""
        got = [x for x in (parse_item(it, name) for it in raw if isinstance(it, dict)) if x]
        if got:
            items[pid] = got
        polled[pid] = news_state[pid][i_upd]
    return {"items": items, "polled": polled, "rules": RULES_VERSION, "errors": errors,
            "fetched_at": now.strftime("%Y-%m-%dT%H:%M:%SZ")}


def live(news_state: dict, players: dict, ledger_dir=None, season: int | None = None,
         week: int | None = None, **kw) -> dict:
    """The build hook: poll the players whose news moved since the ledger's last poll.
    Wire it in features.live_signals after `news` (out["news_text"] = news_text.live(out["news"],
    players, os.environ.get("LEDGER_DIR"), season, week)) and add "news_text" to
    build_board.write_signals' keys; ledger.update_signals records it."""
    from ledger import news_text_polled_state
    polled = news_text_polled_state(ledger_dir, season, week) if (ledger_dir and season and week) else {}
    return collect(news_state, players, polled, **kw)


# ---------------------------------------------------------------------------------------------
# Point-in-time features from the ledger record

def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def features(entries: list, kickoff_utc: str, since_utc: str | None = None) -> dict:
    """Features for one player-game from his recorded items (ledger rows
    [first_seen, published, key, signals, url]): only items published after `since_utc` (his
    previous game's kickoff; default kickoff - 7 days) and both published and first seen by a
    build before kickoff.
      nt_n: items in the window; nt_<signal>: 1 if any item says it;
      nt_role: the latest role direction (+1 lead/start/promoted, -1 split/limited/demoted/no_start);
      nt_avail: the latest availability direction (-1 out/doubtful/DNP, -0.5 Q/limited/hurt,
      +1 return/full practice); 0 when nothing says so."""
    ko = _ts(kickoff_utc)
    since = _ts(since_utc) if since_utc else ko - timedelta(days=7)
    use = sorted((e for e in entries or [] if since <= _ts(e[1]) < ko and _ts(e[0]) < ko), key=lambda e: e[1])
    out = {"nt_n": len(use), "nt_role": 0, "nt_avail": 0.0}
    for s in SIGNALS:
        out["nt_" + s] = 0
    for e in use:
        sigs = set(e[3] or ())
        for s in sigs:
            if "nt_" + s in out:
                out["nt_" + s] = 1
        r = [ROLE[s] for s in sigs if s in ROLE]
        if r:
            out["nt_role"] = 1 if sum(r) > 0 else -1 if sum(r) < 0 else out["nt_role"]
        a = [AVAIL[s] for s in sigs if s in AVAIL]
        if a:
            out["nt_avail"] = min(a)   # the most cautious reading of the latest item
    return out


def latest_line(entries: list, now_utc: str) -> dict | None:
    """The newest recorded item seen by now, for the page: {"published", "source", "signals",
    "url"} (no text; the page links to the source)."""
    now = _ts(now_utc)
    seen = [e for e in entries or [] if _ts(e[0]) <= now]
    if not seen:
        return None
    e = max(seen, key=lambda e: e[1])
    return {"published": e[1], "source": e[2].split(":", 1)[0], "signals": list(e[3] or ()), "url": e[4]}


# Words for the page and the report
LABELS = {
    "lead": "lead back / workhorse", "start": "expected to start", "split": "split / committee",
    "limited": "limited snaps", "promoted": "promoted / bigger role", "demoted": "demoted / waived",
    "no_start": "not expected to start", "out": "ruled out", "doubtful": "doubtful",
    "questionable": "questionable", "return": "returning / cleared", "no_return": "not returning yet",
    "prac_full": "full practice", "prac_limited": "limited practice", "prac_dnp": "missed practice",
    "hurt": "hurt in game", "recap": "game recap",
}
