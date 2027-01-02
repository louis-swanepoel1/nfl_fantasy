"""Suggestions: up to three short calls per view, from the board alone
(standard library only; no new modelling, every number is already on the board).

    suggestions.suggestions(board) -> {"week": [...], "coming": [...], "waivers": [...],
                                       "trades": [...], "league": [...], "keepers": [...],
                                       "wrap": [...]}

Each item: {"text": short imperative (12 words at most), "why": one sentence with
the number behind it, "priority": 1 (act now) / 2 (worth doing) / 3 (good to know),
"kind": what the rule is}, plus "players" (the ids it is about) on This week's and the
Waivers items, so the page can drop one whose player kicks off after the build. A waiver
item names its own deadline instead ("kickoff_utc": the add's kickoff, or for a stream the
earlier of his and my slot's; null when it never goes stale) and what it says after it
("after_kickoff": {text, why}; none: it is hidden), since only the add's kickoff ends a
this-week claim (waiver_item). Most important first.
Every item also carries "expires_utc": when it stops being true (null: it does not expire this
week). A this-week lineup item expires at the earliest kickoff among the players it names (the
kickoff that locks it); a waiver claim or stream at its add's (or slot's) kickoff; the trade
deadline item at its deadline; the next-waiver-run item at that run; the matchup item when the
week's last game is final. Later-week items (a keeper stash, a claim for later weeks, a trade) are
null: a named player's kickoff doesn't end them (week timing audit D4). The matchup item also
carries "matchup_state": projected / live / decided / settled / over (week_matchup). The clock is
gameclock's; `now` is passed in (default the board's clock.built, else generated_at).
A tab whose section is missing gets an empty list, and one failing rule never stops
the others.

Played players get no advice: once a player's game has kicked off (board players[]
`locked`, `game_state` live/final, or a kickoff at or before the build), no lineup
change, close call, late swap or "check news" item names him. Injuries only matter for
games still to come.

Hook (end of model.build_board, just before `return board`, after the Trades block):
    try:
        import suggestions
        board["suggestions"] = suggestions.suggestions(board)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"Suggestions unavailable ({type(e).__name__}: {e})")
"""
from __future__ import annotations

from datetime import datetime, timedelta
from itertools import combinations
from zoneinfo import ZoneInfo

import bid_value as BV    # LABELS: the importance words the waiver chip uses
import delivery as DL
import gameclock as GC
import lineup as LU
import status as AV
from stakes import whole_pct
from model import SAY_MAX as WHY_MAX      # one cap for a card, a flag, a suggestion's text and its why
from model import _Named, _odds, _say, chance_recalibrated, healthy_words, _sentences, _tidy, say_cap, say_fit, to_play
from weekkeys import wk_get, wk_items

TABS = ("week", "coming", "waivers", "trades", "league", "keepers", "wrap")
MAX_ITEMS = 3
MAX_WORDS = 12
CLOSE = 0.9                      # a bench player within 10% of the starter he'd replace (the page's close call)
SKILL = ("RB", "WR", "TE")
SUFFIX = {"Jr.", "Jr", "Sr.", "Sr", "II", "III", "IV", "V"}
SAST = ZoneInfo("Africa/Johannesburg")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
# Words that belong to the surname after them ("Amon-Ra St. Brown", "Kyle Van Noy"), unless they are
# the first word, which is a first name ("Van Jefferson").
PARTICLES = frozenset(("st", "st.", "van", "von", "vander", "der", "den", "de", "del", "della", "la", "le", "da", "di", "du"))
_SUFFIX = frozenset(s.rstrip(".").lower() for s in SUFFIX)


def _suffix(word: str) -> bool:
    return word.rstrip(".,").lower() in _SUFFIX


def last_name(name: str | None) -> str:
    """The last name, whatever its shape: "Travis Etienne Jr." -> "Etienne", "Marvin Harrison III" ->
    "Harrison", "Amon-Ra St. Brown" -> "St. Brown", "Kyle Van Noy" -> "Van Noy", "Van Jefferson" ->
    "Jefferson"; a team's nickname ("Tampa Bay Buccaneers" -> "Buccaneers"). The one rule for it:
    short and short_names (and through them model._names and qb_changes) all read this."""
    parts = [p for p in str(name or "?").split() if not _suffix(p)]
    if not parts:
        return str(name or "?")
    i = len(parts) - 1
    while i > 1 and parts[i - 1].lower() in PARTICLES:
        i -= 1
    return " ".join(parts[i:])


_ROSTER = None      # the board's short names while suggestions() writes its lines (short_names)


def short(name: str | None) -> str:
    """A player's name in a suggestion: the last name (last_name), or the first and last when two
    players on the board being written share it ("Start Malik Washington; bench Parker Washington").
    suggestions() sets the board's names; a rule called on its own gets last names."""
    return (_ROSTER or last_name)(name)


def short_names(names):
    """Short names for the words about one roster or one team: nm = short_names(names); nm(name) is
    the last name, or the first and last name when two of these players share it. "Auto-sub Washington
    for Washington" (review, 2 Dec 2026) is "Auto-sub Malik Washington for Parker Washington". The
    longer form drops full stops ("AJ Brown"), so a name never reads as the end of a sentence. The one
    place for it: the rule-5 card (model._auto_subs, _late_swaps), its suggestion and the QB-change
    rows (qb_changes.rows) all call this."""
    def full(name):
        return " ".join(p.replace(".", "") for p in str(name).split() if not _suffix(p))
    key = lambda name: last_name(full(name))  # noqa: E731  ("St. Brown" and "St Brown" are one surname)
    shared: dict[str, int] = {}
    for n in {full(n) for n in names if n}:
        shared[key(n)] = shared.get(key(n), 0) + 1
    return lambda name: full(name) if name and shared.get(key(name), 0) > 1 else last_name(name)


def _capped(*sentences: str) -> str:
    """Sentences joined within WHY_MAX characters and closed with a full stop (model.say_cap, the
    one cap helper: the last "; " clauses give way, then the last sentence)."""
    return say_cap(*sentences, stop=True)


def _listed(odd: str, base: str) -> str:
    """The why for a starter whose listing the status table doesn't know: the listing as written and
    "check news" with the plan, still two sentences within WHY_MAX (review, 2 Dec 2026: it was a
    third sentence, 150 characters). A one-sentence plan follows the listing; with a two-sentence
    plan the listing joins the first, and the last numbers give way."""
    odd = odd[:24].rstrip()
    first, *rest = _sentences(base) or [""]      # a full stop inside a name ("St. Brown") ends nothing
    if rest:
        return _capped(f"{first} (listed '{odd}': check news)", *rest)
    return _capped(f"Listed '{odd}', not a status we know: check news", first)


def poss(name: str) -> str:
    """Possessive: Pickens' / Brown's."""
    return f"{name}'" if name.endswith("s") else f"{name}'s"


def sast(iso: str | None) -> str | None:
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(SAST).strftime("%a %d %b %H:%M")
    except ValueError:
        return None


def pct(x) -> str:
    if x is None:
        return "–"
    if 0.995 <= x < 1:
        return ">99%"
    if 0 < x < 0.005:
        return "<1%"
    return f"{whole_pct(x)}%"


def item(text: str, why: str, priority: int, kind: str, players=None, **extra) -> dict:
    """One suggestion. Every rule's words pass here, so the cap is a rule: the line is at most
    MAX_WORDS words and never ends on a joining word or a comma (review, 2 Dec 2026: "bench
    Gordon, Watson and"); the why is at most two sentences and WHY_MAX characters (model.say_cap)."""
    words = text.split()
    if len(words) > MAX_WORDS:
        text = _tidy(" ".join(words[:MAX_WORDS]))
    if len(text) > WHY_MAX:
        text = say_cap(text, stop=False)
    why = why.strip()
    if why and why[-1] not in ".!?":
        why += "."
    why = say_cap(why)
    out = {"text": text, "why": why, "priority": int(min(3, max(1, priority))), "kind": kind, "expires_utc": None}
    ids = [str(i) for i in (players or []) if i is not None]
    if ids:
        out["players"] = ids
    out.update(extra)
    return out


def _ts(iso) -> datetime | None:
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


_NOW: datetime | None = None      # set by suggestions(board, now); never the wall clock


def _now(b: dict | None) -> datetime | None:
    """The clock for this run: the `now` passed to suggestions(), else the board's own build time."""
    if _NOW is not None:
        return _NOW
    b = b or {}
    return _ts((b.get("clock") or {}).get("built")) or _ts(b.get("generated_at"))


def played(p: dict | None, b: dict | None = None) -> bool:
    """His game has kicked off (live or final): nothing about this week can change for him."""
    if not p:
        return False
    if p.get("locked") or p.get("game_state") in ("live", "final"):
        return True
    ko, built = _ts(p.get("kickoff_utc")), _ts((b or {}).get("generated_at"))
    return bool(ko and built and ko <= built)


def top(items: list[dict]) -> list[dict]:
    """Most important first (priority, then the order the rules ran), at most MAX_ITEMS."""
    seen, out = set(), []
    for x in sorted((x for x in items if x), key=lambda x: x["priority"]):
        if x["text"] in seen:
            continue
        seen.add(x["text"])
        out.append(x)
    return out[:MAX_ITEMS]


def _iso(t: datetime | None) -> str | None:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ") if t else None


def expiry(x: dict, b: dict) -> str | None:
    """When this suggestion stops being true, by what it is about (never by a player it merely names):
    a this-week lineup item at the earliest kickoff among its players; a waiver claim or stream at its
    own kickoff; the waiver run, the trade deadline; the matchup at the week's end; anything about later
    weeks or next season never (week timing audit D4)."""
    kind = x.get("kind")
    if kind in ("lineup", "late_swap", "close_call", "risk"):
        P = {p.get("id"): p for p in b.get("players") or []}
        kos = [k for k in (_ts((P.get(i) or {}).get("kickoff_utc")) for i in x.get("players") or []) if k]
        return _iso(min(kos)) if kos else None
    if x.get("kickoff_utc"):
        return x["kickoff_utc"]
    if kind == "timing":
        return (b.get("waivers") or {}).get("timing", {}).get("next_run_utc")
    if kind == "deadline":
        T = b.get("trades") or {}
        return T.get("accept_by_utc") or T.get("deadline_utc")
    return x.get("expires_utc")


def _run(rules, board) -> list[dict]:
    out = []
    for r in rules:
        try:
            got = r(board)
        except Exception:  # noqa: BLE001 - one broken rule must not hide the others
            continue
        out += [g for g in (got if isinstance(got, list) else [got]) if g]
    for x in out:
        x["expires_utc"] = expiry(x, board)
    return top(out)


def num(x) -> float | None:
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def week_pts(p: dict) -> float | None:
    """A starter's this-week number as his slot will score: with an auto-sub behind him, his slot's
    worth (scripts/model.slot_value, players[].slot_value); else his own projection."""
    sv = num((p.get("slot_value") or {}).get("pts"))
    return sv if sv is not None else num(p.get("exp_pts"))


def week_label(p: dict, gone=frozenset()) -> str:
    """"Smith 11.0 with Etienne as his auto-sub", or "Smith 8.7". An auto-sub whose game has kicked off
    (`gone`, _gone) isn't named: after kickoff nothing but his score mentions him (CLAUDE.md, After kickoff)."""
    sv = p.get("slot_value") or {}
    tail = (f" with {short(sv['sub_name'])} as his auto-sub"
            if sv.get("sub_name") and num(sv.get("pts")) is not None and sv.get("sub_id") not in gone else "")
    return f"{short(p['name'])} {week_pts(p) or 0:.1f}{tail}"


def hurt_pending(p: dict) -> bool:
    """Hurt in the game just played and not ruled on yet (scripts/model.hurt_pending, the one rule;
    the card carries p_basis and p_play): in doubt, whatever his left-over status says."""
    from model import hurt_pending as rule
    return rule(p)


def cover_lost(p: dict, w: dict, starters: list, P: dict, started: set, gone=frozenset()) -> float:
    """What the rest of the lineup loses, in points, when bench player p starts in w's place.
    Where p is another starter's auto-sub (players[].slot_value, scripts/model.attach_slot_values),
    that starter's slot keeps only the next best sub he could have (slot_value.subs_ok): w himself
    once he is benched, or a bench player who is nobody's sub; with nobody, the whole cover goes.
    0 when p covers nobody. starters: [(slot, player)] still to play. The page's lineup rows use
    the same rule (index.html, coverLost)."""
    e = num(p.get("exp_pts")) or 0.0
    taken = {(s.get("slot_value") or {}).get("sub_id") for _, s in starters}
    lost = 0.0
    for _, q in starters:
        sv = q.get("slot_value") or {}
        if sv.get("sub_id") != p.get("id") or q.get("id") == w.get("id") or num(sv.get("pts")) is None or e <= 0:
            continue
        full = max(0.0, num(sv["pts"]) - (num(q.get("exp_pts")) or 0.0))      # what p's cover adds to that slot
        nxt = [x for x in sv.get("subs_ok") or []
               if x == w.get("id") or (x not in started and x not in taken and x not in gone)]
        alt = max((num((P.get(x) or {}).get("exp_pts")) or 0.0 for x in nxt), default=0.0)
        lost += full * max(0.0, 1.0 - alt / e)
    return lost


# ---------------------------------------------------------------------------
# This week
# ---------------------------------------------------------------------------
def _week_parts(b: dict):
    players = b.get("players") or []
    P = {p.get("id"): p for p in players}
    lineup = [(l.get("slot"), P.get(l.get("player_id"))) for l in b.get("lineup") or []]
    started = {p["id"] for _, p in lineup if p}
    current = {p["id"] for p in players if p.get("slot") not in ("BN", "IR", None)}
    return players, P, lineup, started, current


def _gone(b: dict) -> set:
    """Ids of players whose game has kicked off."""
    return {p.get("id") for p in b.get("players") or [] if played(p, b)}


def _and(xs: list[str]) -> str:
    return "" if not xs else xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _more(xs: list[str], keep: int = 2) -> str:
    """A list that names its first players and counts the rest: "Gordon, Watson and 2 more"."""
    return _and(xs) if len(xs) <= keep + 1 else ", ".join(xs[:keep]) + f" and {len(xs) - keep} more"


def lineup_line(start_at: list[str], start: list[str], bench: list[str]) -> str:
    """The one lineup line, whole within MAX_WORDS: "Start Strange at TE and Etienne at FLEX; bench
    Warren and McConkey". With too many players the slots give way first, then each list names two
    and counts the rest; the line is never a list cut short."""
    def line(s: str, b: str) -> str:
        return f"Start {s}; bench {b}" if s and b else f"Start {s}" if s else f"Bench {b}"
    forms = [line(_and(start_at), _and(bench)), line(_and(start), _and(bench)), line(_more(start), _more(bench))]
    return next((f for f in forms if len(f.split()) <= MAX_WORDS), forms[-1])


def league_slots(b: dict) -> list[str]:
    """The lineup slots this league really has (the board's lineup, else Sleeper's roster_positions).
    Who can take whose place is asked of these slots (lineup.share_slot), so a QB and a WR share
    SUPER_FLEX only in a league that has one."""
    slots = [l.get("slot") for l in b.get("lineup") or [] if l.get("slot")]
    return slots or LU.starting_slots((b.get("league") or {}).get("roster_positions"))


def slots_filled(slots: list[str], positions: list[str]) -> int:
    """How many of these lineup slots players at these positions can fill at once, by the one
    lineup rule (lineup.pick fills as many slots as the players allow, so a flex reshuffle counts:
    a bench RB covers a WR slot when a WR in a flex can move over)."""
    return sum(1 for i in LU.pick(slots, positions, [1.0] * len(positions)) if i >= 0)


def covers(seats: list[tuple], out_id, pos: str | None) -> bool:
    """Is the lineup whole again with a bench player at `pos` in for the starter `out_id`?

    seats: [(slot, player)] as the lineup stands. The others are seated by the one lineup rule, not
    by the slot they sit in now, so any legal reshuffle counts. A starter whose position can't sit
    in his slot by our table (Sleeper seats a player at any position he's eligible for; the board
    knows one) may keep that slot or move by the position we know; either way he never makes the
    lineup look short, which used to read as "nobody can cover". Exact for any number of them
    (tests/test_switch_board.py checks it against every seating)."""
    stay = [(sl, q) for sl, q in seats if q.get("id") != out_id]
    every = [sl for sl, _ in seats]
    odd = [k for k, (sl, q) in enumerate(stay) if not LU.can_start(q.get("pos"), sl)]
    # One who can start nowhere in this lineup by the position we know can only keep his slot.
    fixed = [k for k in odd if not LU.slots_for(stay[k][1].get("pos"), every)]
    free = [k for k in odd if k not in fixed]
    # Usually nobody is mis-seated; then this is one fill. Otherwise every choice of who keeps his
    # slot is tried, most kept first (each is one fill; a lineup has a handful of slots).
    for n in range(len(free), -1, -1):
        for held in combinations(free, n):
            held = set(held) | set(fixed)
            slots = list(every)
            for k in held:
                slots.remove(stay[k][0])              # he keeps his slot
            rest = [q.get("pos") for k, (_, q) in enumerate(stay) if k not in held]
            if slots_filled(slots, rest + [pos]) == len(slots):
                return True
    return False


def week_lineup(b: dict) -> list[dict]:
    """Lineup changes from what's set in Sleeper, as one direct line: who to start (at which slot)
    and who to bench (owner, 28 Nov: 'Start Etienne over Warren' paired a RB with a TE and read
    as a riddle)."""
    players, P, lineup, started, current = _week_parts(b)
    if not lineup:
        return []
    gone = _gone(b)
    slot_of = {p["id"]: sl for sl, p in lineup if p}
    ins = [P[i] for i in started - current if i in P and i not in gone]
    outs = [P[i] for i in current - started if i in P and i not in gone]
    if not ins and not outs:
        return []
    # Best first; players level on projection (several at 0.0) in the board's order, so two builds
    # of the same board name the same players in the same order (the sets above have none).
    listed = {p.get("id"): k for k, p in enumerate(players)}
    ins.sort(key=lambda p: (-(week_pts(p) or 0), listed[p["id"]]))
    outs.sort(key=lambda p: (-(week_pts(p) or 0), listed[p["id"]]))
    start = [f"{short(p['name'])} at {slot_of.get(p['id'], p.get('pos'))}" for p in ins]
    bench = [short(q["name"]) for q in outs]
    text = lineup_line(start, [short(p["name"]) for p in ins], bench)
    # A starter with an auto-sub: his slot's worth, said so. A player hurt in the game just played
    # whose report hasn't ruled is in doubt, not out: his number comes with his chance, and the line
    # never calls him out beside a card that gives him one (review, 2 Dec 2026).
    pts = lambda p: week_label(p, gone) + (f" ({to_play(p['p_play'])})" if hurt_pending(p) else "")  # noqa: E731
    is_out = lambda q: (AV.expected_out((q.get("injury") or {}).get("status"))  # noqa: E731
                        and not hurt_pending(q))
    hurt = [short(q["name"]) for q in outs if is_out(q)]
    are = lambda xs: "is" if len(xs) == 1 else "are"  # noqa: E731
    a, z = ", ".join(pts(p) for p in ins), ", ".join(pts(q) for q in outs)
    leads = [f"Projected: {a} vs {z}", f"Projected: {a}"] if a and z else [f"Projected: {a or z}"]
    # Each starter in takes one benched player's place: same position first, then a shared flex.
    left, close = list(outs), []
    real = league_slots(b)                       # a flex the league doesn't have pairs nobody
    # His own auto-sub is never his close call: the Auto-subs card already pairs them, and the sub
    # comes in by himself if he sits (the same rule as week_close_calls).
    sub_of = {x.get("player_id"): (x.get("sub") or {}).get("player_id")
              for x in b.get("late_swap") or [] if x.get("kind") == "auto_sub"}
    for p in ins:
        q = next((x for x in left if x.get("pos") == p.get("pos")), None) or \
            next((x for x in left if LU.share_slot(x.get("pos"), p.get("pos"), real)), None)
        if q is None:
            continue
        left.remove(q)
        a_, b_ = week_pts(p), week_pts(q)
        # Not close when he is out: "Smith is out. Close: Etienne over Smith" contradicted itself.
        if a_ and b_ and a_ > 0 and b_ >= CLOSE * a_ and not is_out(q) and sub_of.get(p["id"]) != q["id"]:
            close.append(f"{short(p['name'])} over {short(q['name'])}")
    # The numbers, then who is out and what is close (model._say: the last clauses give way; the
    # benched players' numbers only when the comparison alone is over the cap). Never how or where
    # to set it.
    why = _say(leads[0] if len(leads[0]) < WHY_MAX else leads[-1],
               _Named(f"{_and(hurt)} {are(hurt)} out") if hurt else None,
               _Named(f"{_and(close)} {are(close)} close") if close else None,
               "check news before the lock" if close else None)
    return [item(text, why, 1, "lineup", [p["id"] for p in ins + outs])]


def _swap_why(s: dict, bk: dict, q: dict, nm) -> str:
    """A manual late swap's why when its entry carries no card text (a board from an older build):
    the card's shape from the two rows, "If Smith sits, swap in Etienne at FLEX. Smith 72% to play,
    14.0 healthy." (model._odds: one wording). The numbers are left out when his row has none."""
    who, pp, val = nm(s.get("name")), num(q.get("p_play")), num(q.get("healthy_pts")) or num(q.get("exp_pts"))
    has = val or (pp is not None and 0.005 <= pp < 0.995)
    return _say(f"If {who} sits, swap in {nm(bk['name'])} at {bk.get('slot') or 'his spot'}",
                _odds({"name": s.get("name"), "p_play": pp, "healthy_pts": val}, nm) if has else None)


def week_late_swap(b: dict) -> list[dict]:
    out = []
    nm = short_names(p.get("name") for p in b.get("players") or [])   # two Washingtons: say which
    P = {p.get("id"): p for p in b.get("players") or []}
    for s in b.get("late_swap") or []:
        if not s.get("in_suggested_lineup", True):
            continue
        bk = s.get("backup") or {}
        sub = s.get("sub") or {}
        # Once he (or the backup, or his auto-sub) has kicked off, the swap or the auto-sub can't be set.
        if played(P.get(s.get("player_id")) or {"kickoff_utc": s.get("kickoff_utc")}, b) or \
                (bk.get("player_id") and played(P.get(bk["player_id"]), b)) or \
                (sub.get("player_id") and played(P.get(sub["player_id"]) or {"kickoff_utc": sub.get("kickoff_utc")}, b)):
            continue
        if s.get("kind") == "auto_sub" and sub.get("name"):
            # Sleeper's AutoSubs (scripts/model._auto_subs). The action, then the card's own two
            # sentences: seasoned managers, no explaining how it works (owner, 1 Dec 2026).
            # One fact, one place (owner, 2 Dec 2026): when the card's first sentence is the plain
            # decision ("Auto-sub Etienne for Smith by Sun 20:00") it is the title, and the why
            # is only its numbers; a card that opens with a slot move keeps the short title.
            title, why = f"Auto-sub {nm(sub['name'])} for {nm(s.get('name'))}", s.get("text") or ""
            parts = _sentences(why)
            if len(parts) == 2 and parts[0].startswith("Auto-sub ") and len(parts[0].split()) <= MAX_WORDS:
                title, why = parts
            elif len(parts) == 1 and parts[0].startswith("Auto-sub ") and len(parts[0].split()) <= MAX_WORDS:
                # The card is the recommendation alone (owner, 5 Dec 2026: no numbers): the why says whom it covers.
                title, why = parts[0].rstrip("."), f"{nm(s.get('name'))} is in doubt."
            out.append(item(title, why, 1, "late_swap", [s.get("player_id"), sub.get("player_id")]))
            continue
        # The planner also covers a listing the status table doesn't know (in doubt, check news):
        # he is not called Questionable, and the why gives the listing as written.
        st = ((P.get(s.get("player_id")) or {}).get("injury") or {}).get("status")
        odd = st if isinstance(st, str) and st.strip() and not AV.known(st) else None
        # So does a player hurt in the game just played (hurt_pending): listed Out, in doubt.
        # And a starter in doubt on his chance alone, with no listing (status.in_doubt: under in_doubt_p(pos),
        # 95%; a QB 83%).
        vague = odd or hurt_pending(P.get(s.get("player_id")) or {}) or not AV.is_questionable(st)
        who = f"{nm(s.get('name'))} in doubt" if vague else f"Questionable {nm(s.get('name'))}"
        if bk.get("name") and s.get("apply", True):   # named only when the swap is adopted (model._swap_plan)
            text = f"{who}: {nm(bk['name'])} is your late swap"
            # The card's own words (model._late_swaps), as for an auto-sub: the action, then his
            # chance and value. Never a line of kickoff times (review, 2 Dec 2026).
            why = s.get("text") or _swap_why(s, bk, P.get(s.get("player_id")) or {}, nm)
        else:
            # The title says why in the card's own words (model: entry "no_cover", e.g. "no bench
            # player fits his slot"), never one reason in the title and another in the why.
            text = f"{who}: {s.get('no_cover') or 'no later backup on your bench'}"
            why = s.get("text") or "Decide before the first lock"
        if odd:   # the cap holds here too (review, 2 Dec 2026: 150 characters and three sentences)
            why = _listed(odd.strip(), why)
        out.append(item(text, why, 1, "late_swap", [s.get("player_id"), bk.get("player_id")]))
    return out


def week_close_calls(b: dict) -> list[dict]:
    """A bench player within 10% of the weakest starter he could replace (the page's rule)."""
    players, P, lineup, started, current = _week_parts(b)
    gone = _gone(b)
    # Each starter at his slot's worth: a bench player must beat what the slot scores with its
    # auto-sub behind it, not the starter's bare number (week_pts).
    starters = [(sl, p) for sl, p in lineup if p and week_pts(p) is not None and p["id"] not in gone]
    changed = started ^ current      # covered by the lineup line (week_lineup)
    # A starter and the bench player set as his auto-sub are already one piece of advice (the
    # Auto-subs card and its suggestion): "start Smith, Etienne is next, check news" beside
    # "set Etienne as Smith's auto-sub" says the same thing twice, and the news check it asks
    # for can come after the pair has locked.
    subbed = {(s.get("player_id"), (s.get("sub") or {}).get("player_id"))
              for s in b.get("late_swap") or [] if s.get("kind") == "auto_sub"}
    def free(p):    # a bench player who could take a starter's place this week
        e = num(p.get("exp_pts"))
        return not (p.get("id") in started or p.get("id") in gone or p.get("slot") == "IR" or p.get("on_ir")
                    or e is None or e <= 0)

    out = []
    for p in players:
        e = num(p.get("exp_pts"))
        if not free(p):
            continue
        pool = [(sl, s) for sl, s in starters if LU.can_start(p.get("pos"), sl)]
        if not pool:
            continue
        sl, w = min(pool, key=lambda x: week_pts(x[1]))
        if w["id"] in changed or p.get("id") in changed or (w["id"], p.get("id")) in subbed:
            continue
        # A bench player who is another starter's auto-sub takes that cover with him if he starts:
        # his number counts net of what that slot would lose (cover_lost), and the text says so.
        we, c = week_pts(w), cover_lost(p, w, starters, P, started, gone)
        en = e - c
        if we and we > 0 and en >= CLOSE * we:
            later = None
            if p.get("kickoff_utc") and w.get("kickoff_utc") and p["kickoff_utc"] != w["kickoff_utc"]:
                later = p if p["kickoff_utc"] > w["kickoff_utc"] else w
            out.append((we - en, item(
                LU.close_call_line(sl, short(w['name']), short(p['name']),
                                   sum(1 for x in players if free(x) and LU.can_start(x.get("pos"), sl))),
                f"{week_label(w, gone)} vs {short(p['name'])} {e:.1f} projected"
                + (f", {en:.1f} after the auto-sub cover he'd take away" if c >= 0.05 else "")
                + f" ({(en / we - 1) * 100:+.0f}%)"
                + (f"; {short(later['name'])} plays later ({sast(later['kickoff_utc'])}), so check news before then"
                   if later else "; check news before the lock"), 2, "close_call", [w["id"], p["id"]])))
    out.sort(key=lambda x: x[0])
    return [x[1] for x in out[:1]]


def _doubt(p: dict) -> bool:
    """The board's players[].in_doubt (status.in_doubt, model.stamp_in_doubt): one rule for the
    asterisk, the auto-subs and this suggestion. A board without the flag asks the same rule."""
    if "in_doubt" in p:
        return bool(p["in_doubt"])
    from model import player_in_doubt
    return player_in_doubt(p)


def week_risks(b: dict) -> list[dict]:
    """Starters with a high flag, or in doubt (status.in_doubt), not already an auto-sub or a late swap."""
    players, P, lineup, started, current = _week_parts(b)
    swapped = {s.get("player_id") for s in b.get("late_swap") or []}
    gone = _gone(b)
    out = []
    for sl, p in lineup:
        if not p or p["id"] in swapped or p["id"] in gone:
            continue
        pp = num(p.get("p_play"))
        st = (p.get("injury") or {}).get("status")
        high = [f for f in p.get("flags") or [] if f.get("level") == "high" and f.get("code") not in ("injury", "bye")]
        if high:
            f = high[0]
            out.append(item(f"Watch {short(p['name'])}: {str(f.get('code', 'risk')).replace('_', ' ')}",
                            f.get("text") or "Flagged high on the board", 2, "risk", [p["id"]]))
        elif _doubt(p) and not AV.slight_doubt(st, pp, (p.get("p_basis") == "hurt" and (pp or 0) > 0),
                                               chance_recalibrated(p), p.get("pos")):
            # Listed, or 10%+ to miss: an unlisted 92% starter keeps only the star (review, 5 Dec 2026).
            out.append(item(f"Check news on {short(p['name'])} before his lock",
                            (f"{to_play(pp)}{f' ({st})' if st else ''}; " if pp is not None else f"{st or 'In doubt'}; ") +
                            healthy_words(num(p.get('healthy_pts')) or 0), 2, "risk", [p["id"]]))
    return out[:1]


def _path(b: dict) -> str | None:
    """The playoff path (league_sim.path_text): how many of my remaining win points get me in.
    Owner, 30 Nov: per-week "must-win, 58% with a win" lines made every week look must-win."""
    L = b.get("league_odds") or {}
    if not L.get("path"):
        return None
    try:
        import league_sim
        return league_sim.path_text(L["path"], L.get("median_game", True))
    except Exception:  # noqa: BLE001
        return None


def _week_over_at(b: dict) -> datetime | None:
    """When the week's last game is final (gameclock), from board.clock; None without it. A game the build
    saw past the clock and not complete (clock.unconfirmed) may stay on until the confirmation wait ends."""
    kos = [_ts(v) for v in ((b.get("clock") or {}).get("kickoffs") or {}).values()]
    last = GC.last_kickoff([k for k in kos if k])
    if not last:
        return None
    return last + GC.GAME_LENGTH + (GC.CONFIRM_WAIT if GC.open_teams(b.get("clock")) else timedelta(0))


def settled(b: dict, now: datetime | None = None) -> bool:
    """Every Sleeper starter on both sides is done (owner, 21 Dec 2026: "It is won. All my players and my
    opponent's players have played"): each has a game that is final by the one week clock (gameclock), or no
    game this week. A starter with no game (a bye, no team) and an empty spot are done only once no game of
    the week is still to kick off, since a player whose game is to come could still take that spot. Needs
    matchup.my_starters (Sleeper's lineup as set, sim.matchup_block); older boards are never settled."""
    m = b.get("matchup") or {}
    if not isinstance(m.get("my_starters"), list) or not isinstance(m.get("opponent_starters"), list):
        return False
    kmap = {t: _ts(v) for t, v in ((b.get("clock") or {}).get("kickoffs") or {}).items()}
    kos = [k for k in kmap.values() if k]
    if not now or not kos:
        return False
    open_spot = (m.get("my_empty") or 0) + (m.get("opponent_empty") or 0) > 0
    still_on = GC.open_teams(b.get("clock"))   # past the clock, the feed says not complete
    for r in m["my_starters"] + m["opponent_starters"]:
        ko = kmap.get((r or {}).get("team"))
        if ko is None:
            open_spot = True
        elif not GC.game_over(ko, now, still_on.get((r or {}).get("team"))):
            return False
    return not (open_spot and any(now < k for k in kos))


def matchup_result(b: dict) -> str | None:
    """'won' / 'lost' / 'tied' from Sleeper's points on the board (matchup.my_points, their_points); None
    without them. Read only once the matchup is settled or over."""
    m = b.get("matchup") or {}
    a, t = num(m.get("my_points")), num(m.get("their_points"))
    if a is None or t is None:
        return None
    return "won" if a > t else "lost" if a < t else "tied"


def matchup_state(b: dict, now: datetime | None = None) -> str:
    """projected / live / decided / settled / over (week timing audit D3).
    over: every game of the week is final (board.clock). settled: every starter on both sides is done
    (settled()): the result is a fact. decided: games are under way and the odds are 98%+ either way
    (league_odds's line). live: one of my starters' games has kicked off. projected: nothing has played."""
    now = now or _now(b)
    m = b.get("matchup") or {}
    kmap_ = {t: _ts(v) for t, v in ((b.get("clock") or {}).get("kickoffs") or {}).items()}
    kmap_ = {t: k for t, k in kmap_.items() if k}
    if now and kmap_ and GC.week_over(kmap_, now, GC.open_teams(b.get("clock"))):
        return "over"
    if settled(b, now):
        return "settled"
    P = {p.get("id"): p for p in b.get("players") or []}
    mine = [P[l.get("player_id")] for l in b.get("lineup") or [] if l.get("player_id") in P]
    started = any(p.get("locked") or p.get("game_state") in ("live", "final")
                  or (now and GC.kicked_off(_ts(p.get("kickoff_utc")), now)) for p in mine)
    # The opponent's side counts too: "live" starts at the first kickoff on either side.
    kmap = (b.get("clock") or {}).get("kickoffs") or {}
    started = started or any(now and GC.kicked_off(_ts(kmap.get(r.get("team"))), now)
                             for r in (m.get("opponent_starters") or []) + (m.get("my_starters") or []))
    if not started:
        return "projected"
    wp = num(m.get("win_prob"))
    return "decided" if wp is not None and (wp >= 0.98 or wp <= 0.02) else "live"


# ---------------------------------------------------------------------------
# The outcome line (owner, 21 Dec 2026): once the matchup is settled or over, one dry line on the result
# against what the game was for. Templates per outcome, picked by a stable hash of team, week and outcome.
# Each claim is one the bracket supports (scripts/bracket.py: board.bracket.now); unsure, the result alone.
# Never names a member.
# ---------------------------------------------------------------------------
def _ord(n: int) -> str:
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


OUTCOME_LINES = {
    "reg_won": ["Win banked. Nobody can take this one back.",
                "One more in the win column. The standings noticed.",
                "That's a W. File it under things that went right."],
    "reg_lost": ["Loss logged. It counts once, then it's history.",
                 "This one goes down as a loss. The schedule doesn't wait.",
                 "A loss in the books. Shake it off."],
    "reg_tied": ["A tie: half a win, half a loss, and nobody's happy.",
                 "Dead level at the end. A rare one for the books."],
    "reg_won_above": ["Two wins this week: the game and the median. Clean sweep.",
                      "Beat your opponent and the median. The full set."],
    "reg_won_below": ["Won the game, lost the median. A split, but the better half.",
                      "The game is yours; the median isn't. One win from two."],
    "reg_lost_above": ["Lost the game but beat the median, so the week still pays a win.",
                       "The median saves the week: a loss and a win."],
    "reg_lost_below": ["Lost the game and the median. Two losses from one week.",
                       "No win from the game or the median this week."],
    "title_won": ["Through to the next round. The title is still on the table.",
                  "Survive and advance: still alive for the title.",
                  "Another round won. The trophy is a step closer."],
    "title_lost": ["The title run ends here. The trophy goes elsewhere this year.",
                   "Out of the title race this season."],
    "final_won": ["Champion. Nothing left to win this season.",
                  "Title won. Frame this lineup."],
    "final_lost": ["Runner-up: one game short of the title.",
                   "Second place. The title game got away."],
    "tb_won": ["In this bracket a win means last place can't be yours.",
               "A win here takes you out of the race for last for good.",
               "Safe: winners here leave the race for last place."],
    "tb_lost": ["You stay in the race for last place.",
                "The toilet bowl keeps you: still in the last-place race.",
                "In this bracket the loser goes on. You go on."],
    "tbf_won": ["Last place belongs to someone else this season.",
                "Escaped. Last place won't be yours this season."],
    "tbf_lost": ["Last place this season.",
                 "Last place, settled. Next season's draft can't come soon enough."],
    # A toilet-bowl place game (p 3 or 5): both teams left the last-place path, so last place is out of
    # reach whatever the score (bracket.py: only the p=1 game decides last).
    "tbp_won": ["Last place was never in play here; this one only sets the order above it.",
                "Out of the last-place race already. This game just sorts the places above it."],
    "tbp_lost": ["Last place was never in play here; this one only sets the order above it.",
                 "Out of the last-place race already. This game just sorts the places above it."],
    "bracket_tied": ["Level on points: the bracket's tiebreak decides who goes on."],
}


def _pick(key: str, b: dict, outcome: str) -> str:
    import hashlib
    opts = OUTCOME_LINES[key]
    team = (b.get("team") or {}).get("roster_id") or (b.get("team") or {}).get("name") or ""
    h = hashlib.sha1(f"{team}|{b.get('season')}|{b.get('week')}|{outcome}|{key}".encode()).digest()
    return opts[h[0] % len(opts)]


def _median_above(b: dict) -> bool | None:
    """Above the league median, when it is known: the whole NFL week is final and the live Wrap's median
    block (wrap_live.median_block) is for this week with its finals in. None otherwise or with no median game."""
    L = (b.get("wrap") or {}).get("live") or {}
    med = L.get("median") or {}
    if L.get("week") != b.get("week") or not med or L.get("final_in") is False or L.get("over") is False:
        return None
    return bool(med["above"]) if isinstance(med.get("above"), bool) else None


def outcome_line(b: dict, state: str | None = None) -> str | None:
    """The line for a settled or over matchup; None before then or without a result."""
    state = state or matchup_state(b)
    res = matchup_result(b)
    if state not in ("settled", "over") or res is None:
        return None
    now = (b.get("bracket") or {}).get("now")
    if not now:
        # A playoff week without the bracket: regular-season words would be false, and the result alone repeats the hero.
        pws = num((b.get("league_odds") or {}).get("playoff_week_start"))
        if pws is not None and (num(b.get("week")) or 0) >= pws:
            return None
        if res != "tied" and state == "over" and (b.get("league_odds") or {}).get("median_game", True):
            above = _median_above(b)
            if above is not None:
                return _pick(f"reg_{res}_{'above' if above else 'below'}", b, res)
        return _pick(f"reg_{res}", b, res)
    if now.get("state") != "game":
        return None
    if res == "tied":
        return _pick("bracket_tied", b, res)
    stakes, place, br = now.get("stakes"), now.get("place"), now.get("bracket")
    if br == "winners" and stakes == "title":
        return _pick(("final_" if place == 1 else "title_") + res, b, res)
    if br == "winners" and stakes == "place" and isinstance(place, int):
        # The hero already says Won/Lost and names the game: only the place (no repetition).
        return f"{_ord(place)} place is yours." if res == "won" else f"You finish {_ord(place + 1)}."
    if br == "losers" and stakes == "last":
        return _pick(("tbf_" if place == 1 else "tb_") + res, b, res)
    if br == "losers" and stakes == "place":
        return _pick("tbp_" + res, b, res)
    return None      # an unknown game: the hero's result alone, never a line that repeats it


def week_matchup(b: dict) -> list[dict]:
    m = b.get("matchup") or {}
    wp = num(m.get("win_prob"))
    if wp is None:
        return []
    opp = m.get("opponent") or "your opponent"
    now = _now(b)
    state = matchup_state(b, now)
    expires = _iso(_week_over_at(b))
    wk = b.get("week")
    P = {p.get("id"): p for p in b.get("players") or []}
    mine = [P[l.get("player_id")] for l in b.get("lineup") or [] if l.get("player_id") in P]
    scored = sum(num(p.get("actual_pts")) or 0.0 for p in mine if p.get("actual_pts") is not None)
    res = matchup_result(b)
    if state == "settled":
        return []      # the hero states the result and the outcome line
    if state == "over":
        text = (f"{res.capitalize()} Week {wk} vs {opp}" if res else f"Week {wk} vs {opp} is over")
        return [item(text, f"Your starters scored {scored:.1f}; the final score is in Sleeper", 3, "matchup",
                     expires_utc=expires, matchup_state=state)]
    if state == "decided":
        # The hero right above says "As good as won/lost" with the odds (board.matchup.matchup_state):
        # a suggestion saying it again is a repeat (review L5, culture).
        return []
    # Projected or live, the hero's ring already states the win chance (and "Live" / "Favoured");
    # a line under it repeats the number, and once read 36% beside the ring's 37% (18 Dec 2026).
    return []


# ---------------------------------------------------------------------------
# Byes and playoffs
# ---------------------------------------------------------------------------
def byes_clashes(b: dict) -> list[dict]:
    by = b.get("byes") or {}
    out = []
    for c in by.get("clashes") or []:
        names = [short(n) for n in c.get("players") or []]
        out.append(item(f"Plan Week {c.get('week')}: {' and '.join(names[:3])} share a bye",
                        f"{len(names)} starters out the same week; line up cover before then on waivers", 1, "bye_clash"))
    return out


def byes_single(b: dict) -> list[dict]:
    """A single starter's bye in the next three weeks, with the bench player who covers it.

    A bench player covers only if the lineup is whole again with him in it (covers: the other
    starters and he, seated by the one lineup rule on the league's real slots). So a QB never covers
    a WR, and a TE doesn't cover a WR slot unless a flex reshuffle really frees one. He must also
    project above 0 that week and not sit in the IR slot: neither is a cover."""
    by = b.get("byes") or {}
    week = b.get("week")
    if not by.get("rows") or week is None:
        return []
    clash_weeks = {c.get("week") for c in by.get("clashes") or []}
    P = {p.get("id"): p for p in b.get("players") or []}
    starters = {l.get("player_id") for l in b.get("lineup") or []}
    filled = [(l.get("slot"), P[l["player_id"]]) for l in b.get("lineup") or []
              if l.get("slot") and l.get("player_id") in P]
    out = []
    for r in by["rows"]:
        if not r.get("starter") or r.get("pos") in ("K", "DEF"):
            continue
        for c in r.get("cells") or []:
            w = c.get("week")
            if not c.get("bye") or w in clash_weeks or w is None or not (week < w <= week + 3):
                continue
            pos = r.get("pos")
            # The lineup he leaves. If he isn't in the board's lineup (Sleeper starts him, we would
            # bench him), only a slot of his own position is in question.
            if r.get("player_id") in starters:
                seats = filled
            else:
                seats = [(pos, {"id": r.get("player_id"), "pos": pos})]
            cover = []
            for p in P.values():
                if p.get("id") in starters or p.get("id") == r.get("player_id") or p.get("slot") == "IR" or p.get("on_ir"):
                    continue
                if not covers(seats, r.get("player_id"), p.get("pos")):
                    continue                     # no slot he's eligible for, even after a reshuffle
                v = num(wk_get(DL.if_plays(p.get("ros")), w))   # int or str week keys; if he plays
                if v is not None and v > 0:      # a fill-in projected 0.0 covers nothing
                    cover.append((v, p))
            cover.sort(key=lambda x: -x[0])
            why = (f"{short(cover[0][1]['name'])} projects {cover[0][0]:.1f} that week as the fill-in"
                   if cover else "No bench player can fill his spot that week: look on waivers")
            out.append(item(f"Week {w}: cover {poss(short(r.get('name')))} bye", why, 2 if cover else 1, "bye"))
    return out[:1]


def byes_playoffs(b: dict) -> list[dict]:
    """Starters whose Weeks 15-17 projections run furthest above / below their
    other remaining weeks (players[].ros.weekly)."""
    if not (b.get("byes") or {}).get("rows"):
        return []
    starters = {l.get("player_id") for l in b.get("lineup") or []}
    rows = []
    for p in b.get("players") or []:
        if p.get("id") not in starters:
            continue
        if (p.get("ros") or {}).get("absence_rule"):
            continue   # his weeks rise as he returns (waivers.priced_ros), not with his schedule
        wk = wk_items(DL.if_plays(p.get("ros")))     # int weeks; if he plays (delivery falls with the horizon)
        po = [num(v) for w, v in wk if w in (15, 16, 17) and v is not None]
        reg = [num(v) for w, v in wk if w < 15 and v is not None]
        if len(po) >= 2 and reg and sum(reg) > 0:
            rows.append((sum(po) / len(po) / (sum(reg) / len(reg)) - 1, p, sum(po) / len(po), sum(reg) / len(reg)))
    if len(rows) < 2:
        return []
    rows.sort(key=lambda x: -x[0])
    (g, gp, gv, gr), (bd, bp, bv, br) = rows[0], rows[-1]
    out = []
    if g >= 0.05:
        out.append(item(f"Playoff schedule favours {short(gp['name'])} ({g * 100:+.0f}%)",
                        f"{gv:.1f} a game projected in Weeks 15–17 vs {gr:.1f} before them", 3, "playoffs"))
    if bd <= -0.05:
        out.append(item(f"Playoff schedule hurts {short(bp['name'])} ({bd * 100:+.0f}%)",
                        f"{bv:.1f} a game projected in Weeks 15–17 vs {br:.1f} before them; "
                        f"look for a playoff replacement", 2 if bd <= -0.1 else 3, "playoffs"))
    return out


# ---------------------------------------------------------------------------
# Waivers
# ---------------------------------------------------------------------------
def _kickoffs(b: dict) -> dict:
    """Each player's kickoff this week, by id: my roster (players[]) and every waiver row the board
    holds (targets, spikes, K/DEF stream and switch lists: availability.kickoff_utc; plan step adds)."""
    w = b.get("waivers") or {}
    plan = w.get("plan") if isinstance(w.get("plan"), dict) else {}
    out = {}
    rows = list(w.get("targets") or []) + list(w.get("spikes") or []) + [
        c for k in ("kicker", "defense") for lst in ("stream", "pivot") for c in (w.get(k) or {}).get(lst) or []]
    for r in rows:
        ko = (r.get("availability") or {}).get("kickoff_utc")
        if r.get("player_id") is not None and ko:
            out[str(r["player_id"])] = ko
    for s in (plan.get("steps") or []) + (plan.get("not_needed") or []):
        a = s.get("add") or {}
        if a.get("id") is not None and a.get("kickoff_utc"):
            out[str(a["id"])] = a["kickoff_utc"]
    for p in b.get("players") or []:
        if p.get("id") is not None and p.get("kickoff_utc"):
            out[str(p["id"])] = p["kickoff_utc"]
    return out


def _slot_kickoff(b: dict, pos: str):
    """When my lineup's slot at this position locks: its starter's kickoff (rule 8: a K/DEF stream only
    while my slot isn't locked). None when the slot is empty or its starter is on bye."""
    P = {p.get("id"): p for p in b.get("players") or []}
    for l in b.get("lineup") or []:
        if l.get("slot") == pos:
            return (P.get(l.get("player_id")) or {}).get("kickoff_utc")
    return None


def week_only(s: dict) -> bool:
    """A move valued on this week alone (a K/DEF stream and its fallbacks): no rest-of-season gain."""
    g = num(s.get("gain_ros"))
    return bool(s.get("this_week_only")) or g is None or g <= 0.05


def deadline(b: dict, add_id, pos=None, this_week_only=False):
    """When a move that helps this week stops making sense: the add's kickoff (a claim can't land
    before it, waivers.helps_this_week); for a this-week-only K/DEF move, also my slot's lock."""
    kos = [_kickoffs(b).get(str(add_id))] if add_id is not None else []
    if this_week_only and pos in ("K", "DEF"):
        kos.append(_slot_kickoff(b, pos))
    kos = [k for k in kos if _ts(k)]
    return min(kos, key=_ts) if kos else None


def waiver_item(b: dict, text: str, why: str, priority: int, kind: str, players, kickoff, after=None):
    """A waiver suggestion that goes stale at `kickoff` (the add's, or the slot's: deadline): before it,
    the item with its deadline and what it says after (after: (text, why), none = hidden), so a board
    read after the kickoff never says "Add now" or "Stream" (index.html renderSuggestions). Built after
    the kickoff (the board's generated_at), the build applies the same rule (suggestions.played)."""
    ko, built = _ts(kickoff), _ts(b.get("generated_at"))
    if ko and built and ko <= built:
        return item(after[0], after[1], priority, kind, players, kickoff_utc=None) if after else None
    extra = {"kickoff_utc": kickoff}
    if kickoff and after:
        a = item(after[0], after[1], priority, kind)
        extra["after_kickoff"] = {"text": a["text"], "why": a["why"]}
    return item(text, why, priority, kind, players, **extra)


def gain_words(gain_week, gain_ros, final: bool = False, from_txt: str = "", later_only: bool = False) -> list[str]:
    """A claim's gain in words: "+2.1 this week", "+0.8 a week rest of season" (or from a later week). In the
    season's last week (waivers.final_week; owner, 1 Jan 2027: "no more weeks after this one") only this week."""
    out = []
    if num(gain_week) is not None and not later_only:
        out.append(f"{gain_week:+.1f} this week")
    if num(gain_ros) is not None and not final:
        out.append(f"{gain_ros:+.1f} a week {from_txt or 'rest of season'}")
    return out


def claim_words(verb: str, to: str | None, drop: str | None) -> str:
    """"Claim Turpin for $1 to start over Waddle; drop Price": the action, its reason (waivers.add_reason's
    "to"), then the drop. Without a reason the old ", drop Price"."""
    if to and drop and to.endswith(f" over {drop}"):     # a K/DEF switch replaces the one it drops: "to replace Bengals"
        return f"{verb} to replace {drop}"
    if to:
        return f"{verb} {to}" + (f"; drop {drop}" if drop else "")
    return f"{verb}, drop {drop}" if drop else verb


def waivers_plan(b: dict) -> list[dict]:
    w = b.get("waivers") or {}
    final = bool(w.get("final_week"))
    plan = w.get("plan") if isinstance(w.get("plan"), dict) else None
    if plan is None:
        return []
    steps = sorted((s for s in plan.get("steps") or [] if s.get("fallback_of") is None),
                   key=lambda s: s.get("order") or 0)
    m = b.get("matchup") or {}
    if plan.get("decided") == "no_stakes" and not steps:
        why = (plan.get("decided_why") or "this week decides none of your goals")
        return [item("No moves needed this week", why[0].upper() + why[1:]
                     + ("" if final else "; no pickup adds enough for the weeks you still play"), 2, "waivers_none")]
    if plan.get("decided") and not steps:
        won = plan["decided"] == "won"
        res = matchup_result(b) if matchup_state(b) in ("settled", "over") else None
        if res:
            # Settled: the result is a fact, not a chance (owner, 21 Dec 2026).
            return [item("No pickup can change this week" if res != "won" else "No moves needed this week",
                         f"Week {b.get('week')} is {res}" + ("" if final else "; no pickup adds enough for later weeks"),
                         2, "waivers_none")]
        why = (f"{whole_pct(m.get('win_prob'))}% to win"
               + (f" and {whole_pct(m['beat_median_prob'])}% to top the median" if m.get("beat_median_prob") is not None else "")
               + (": no pickup changes this week's result" if final else
                  ": no pickup changes this week's result, and none adds enough for later weeks"))
        return [item("No moves needed this week" if won else "No pickup can save this week", why, 2, "waivers_none")]
    if not steps:
        # Only the positions that hold are named, and "nothing worth claiming" is never said beside
        # a K/DEF stream or switch the page advises (waivers_kdef): then it is about QB/RB/WR/TE alone.
        best = plan.get("best_unclaimed") or {}
        # One entry a position (a card can hold for two reasons: a refused stream and a refused switch,
        # both "Keep Chiefs: ..."), so each label and each kept name is said once: "K and DEF hold:
        # Little, Chiefs", never "K and DEF and DEF hold: Little, Chiefs, Chiefs" (Week 16 of 2026).
        hold = []
        for k, lab in (("kicker", "K"), ("defense", "DEF")):
            kept = [short(a["text"].split(":")[0].replace("Keep ", "")) for a in (w.get(k) or {}).get("advice") or []
                    if a.get("kind") == "hold" and str(a.get("text") or "").startswith("Keep ")]
            if kept:
                hold.append((lab, kept[0]))
        g = num(best.get("gain"))
        why = (f"Best is {short(best.get('name'))}, {g:+.1f}{' this' if final else ' a'} week over "
               f"{short(best.get('drop'))}, but {best.get('short_of') or 'not worth a claim'}" if g is not None and g > 0 else
               "No free agent adds 0.5+ points to your lineup this week" if final else
               "No free agent adds 0.5+ points a week to your lineup")
        if hold:
            why += (f". {' and '.join(lab for lab, _ in hold)} hold{'s' if len(hold) == 1 else ''}: "
                    f"{', '.join(n for _, n in hold)}")
        title = "No QB, RB, WR or TE worth claiming" if waivers_kdef(b) else "Nothing worth claiming this week"
        return [item(title, why, 3, "waivers_none")]
    out = []
    # Go for it rows whose band carries a bid (waivers.go_for_it_rows): their claim leads with "Go for it".
    go_for_it = {str(g.get("player_id")): g for g in w.get("go_for_it") or [] if g.get("bid")}
    # A gamble (waivers.add_reason: no reason) is never a claim suggestion (owner, 1 Jan 2027).
    for s in [s_ for s_ in steps if (s_.get("add_reason") or {}).get("kind") != "gamble"][:2]:
        add = (s.get("add") or {}).get("name")
        to = (s.get("add_reason") or {}).get("to")
        drop = (s.get("drop") or {}).get("name")
        # A player whose recent points lean on kick and punt returns says so in the line (ret_note.py;
        # owner, 13 Dec 2026: "it should be stated concisely that it's for/with return yards").
        an = short(add) + (" (return yards)" if (s.get("add") or {}).get("ret_note") else "")
        ids = [(s.get("add") or {}).get("id"), (s.get("drop") or {}).get("id")]
        imp = s.get("importance") or {}
        now = s.get("kind") == "now"
        st = s.get("stakes") or {}
        one = week_only(s)
        # A claim that can't land before his game this week (waivers.helps_this_week: ros_from_week is next
        # week) is valued on later weeks alone, like a switch: his kickoff ends nothing, so no deadline, and
        # the words say from which week (owner, 7 Dec 2026: "that's tonight so I won't be able to get him").
        later_only = from_later_week(b, s) and not one
        ko = None if later_only else deadline(b, ids[0], (s.get("add") or {}).get("pos"), one)
        from_txt = from_week_text(b, s) if later_only else ""
        if st.get("when") == "after_drop_plays":
            # Weighted by this week's stakes (scripts/stakes.py): wait for the run after the drop's game.
            # A claim for a later run: his kickoff this week doesn't change it (no deadline).
            run = (st.get("run_sast") or "next week's").split(" ")
            day = " ".join(run[:3]) if len(run) >= 3 else st.get("run_sast")
            out.append(item(f"Claim {an} in {day}'s run, drop {short(drop)} then",
                            f"Dropping {short(drop)} now costs {abs(st['pts_now']):.1f} pts this week "
                            f"({100 * st['win_now']:+.1f}% to win); {short(add)} wouldn't start until later. "
                            f"About {round(100 * (st.get('p_taken') or 0))}% he's claimed first, under the "
                            f"{round(100 * st['breakeven_risk'])}% that would make claiming now better.",
                            1, "claim_later", ids, kickoff_utc=None))
            continue
        if st.get("verdict") == "not worth it":
            out.append(item(f"Skip {short(add)}: keep {short(drop)}" + ("" if st.get("no_game_now") else " this week"),
                            st.get("text") or "", 2, "claim_skip", ids, kickoff_utc=None))
            continue
        stash = s.get("stash")
        if stash:
            # A stand-out stash (waivers.stash_next; owner, 23 Dec 2026): he doesn't start for me this week, so
            # no deadline and no this-week numbers; the week he starts, why, and his gain that week.
            text = f"Stash {an} for Week {stash['week']}: {stash['reason']}, {stash['gain']:+.1f}"
            tail = f", drop {short(drop)}." if drop else "."
            why = ("Free add now" if now else f"Bid ${s.get('bid') or 0:g}") + tail
            # A free add lasts only until his kickoff this week (game day, after the run): then he is a claim at
            # the next run, so the "free" words go stale there; a claim keeps no deadline.
            ko_free = deadline(b, ids[0], (s.get("add") or {}).get("pos")) if now else None
            out.append(waiver_item(b, text, why, 1, "claim", ids, ko_free,
                                   (text, "Claim at the next run" + tail) if ko_free else None))
            continue
        if now and later_only and not on_bye(b, s):
            # A free agent valued from a later week who isn't on bye: his game has kicked off (helps_this_week),
            # so he is a claim at the next run, never "Add now".
            verb = f"Claim {an} at the next run"
        elif now:
            verb = f"Add {an} now"
        elif str(ids[0]) in go_for_it and (s.get("bid") or 0) > 0:
            # Go for it (scripts/go_for_it.py): the claim leads with it, the bid being this league's price to win.
            verb = f"Go for it on {an}: bid ${s.get('bid', 0):g}"
        else:
            verb = f"Claim {an} for ${s.get('bid', 0):g}"
        text = claim_words(verb, to, drop and short(drop))
        # Once his game has kicked off he can't play for me this week: a this-week-only move goes, and
        # a move valued on later weeks is a claim at the next run, said without this week's numbers.
        later = None
        if not one and not later_only and not final:
            # A reason that is this week's (starts now, covers a starter in doubt, blocks this week's opponent) is
            # gone with his kickoff: the later claim says only the action and the drop.
            later_to = None if (s.get("add_reason") or {}).get("kind") in ("start_now", "auto_sub", "block") else to
            later_text = claim_words(verb if not now else f"Claim {an} at the next run", later_to, drop and short(drop))
            later_why = (f"His game has kicked off, so he helps from next week: {s['gain_ros']:+.1f} a week"
                         f"{f' over {short(drop)}' if drop else ''} rest of season")
            if not now and num(s.get("likely")) is not None:
                later_why += f", likely winning bid ${s['likely']:g}"
            later = (later_text, later_why)
        # No "Bench: he wouldn't start" branch: a claim always has a reason (waivers.add_reason), which leads the
        # text, so the class label is said only when there is none (a library board without reasons).
        bits = []
        if imp.get("class") and not to:
            bits.append(BV.LABELS.get(imp["class"]) or imp["class"].capitalize())
        bits += gain_words(s.get("gain_week"), s.get("gain_ros"), final, from_txt, later_only)
        gb = go_for_it.get(str(ids[0])) if text.startswith("Go for it") else None
        if gb:
            # His reason and the measured rate; the market's "likely" bid would be a second price beside it.
            bits = [gb.get("why") or ""] + [x for x in bits if not x.startswith("likely")]
            out.append(waiver_item(b, text, ", ".join(x for x in bits if x) + ". " + (gb.get("rate") or ""),
                                   1, "claim", ids, ko, later))
            continue
        if not now and num(s.get("likely")) is not None:
            bits.append(f"likely winning bid ${s['likely']:g}")
        out.append(waiver_item(b, text, ", ".join(bits) or (s.get("why") or ""), 1, "claim", ids, ko, later))
    return [x for x in out if x]


def from_later_week(b: dict, s: dict) -> bool:
    """A plan step valued from a later week than the board's (waivers: ros_from_week, set when the claim
    can't land before his game this week, or he has no game this week)."""
    fw, bw = num(s.get("from_week")), num(b.get("week"))
    return fw is not None and bw is not None and fw > bw


def _add_row(b: dict, s: dict) -> dict:
    """The waivers row of a plan step's add: a QB/RB/WR/TE target, or a K/DEF stream or switch candidate."""
    w = b.get("waivers") or {}
    add_id = (s.get("add") or {}).get("id")
    rows = list(w.get("targets") or [])
    for key in ("defense", "kicker"):
        k = w.get(key) or {}
        rows += list(k.get("pivot") or []) + list(k.get("stream") or [])
    return next((r for r in rows if r.get("player_id") == add_id), {})


def on_bye(b: dict, s: dict) -> bool:
    """The step's add is on bye in the board's week."""
    bw = num(b.get("week"))
    return bw is not None and num(_add_row(b, s).get("bye")) == bw


def from_week_text(b: dict, s: dict) -> str:
    """"from Week 14 (the claim lands after his Week 13 game)" (or "he is on bye in Week 13"; "their" for a DEF;
    for a K/DEF, "your DEF's Week 13 game has kicked off" once my slot is locked, waivers kdef_block): where a
    claim's rest-of-season gain starts and why, so this week's game is never read as part of it."""
    wk, fw = int(num(b.get("week"))), int(num(s.get("from_week")))
    pos = (s.get("add") or {}).get("pos")
    team = pos == "DEF"          # a defense is "they"
    slot_ko, built = (_ts(_slot_kickoff(b, pos)), _ts(b.get("generated_at"))) if pos in ("K", "DEF") else (None, None)
    if on_bye(b, s):
        why = f"{'they are' if team else 'he is'} on bye in Week {wk}"
    elif slot_ko and built and slot_ko <= built:
        why = f"your {pos}'s Week {wk} game has kicked off"
    else:
        why = f"the claim lands after {'their' if team else 'his'} Week {wk} game"
    return f"from Week {fw} ({why})"


def waivers_timing(b: dict) -> list[dict]:
    t = (b.get("waivers") or {}).get("timing") or {}
    nxt = t.get("next_run_sast") or sast(t.get("next_run_utc"))
    if not nxt:
        return []
    if t.get("daily"):
        why = ("Daily runs at 07:00 Pacific; on a player's game day he's a free add after that day's run "
               "until his kickoff")
    else:
        why = (f"Main run {t.get('next_main_run_sast') or '?'} SAST; dropped players wait "
               f"{t.get('clear_days', 1)} day on waivers")
    return [item(f"Next waiver run: {nxt} SAST", why, 3, "timing")]


def waivers_kdef(b: dict) -> list[dict]:
    """A K/DEF stream or switch the claim plan doesn't already cover."""
    w = b.get("waivers") or {}
    plan = w.get("plan") if isinstance(w.get("plan"), dict) else {}
    # Never a move the plan already holds, weighed and turned down (plan.refused: worth under $1 to
    # the lineup) or dropped as unable to move this week's result (plan.not_needed, stakes.prune_plan).
    planned = ({(s.get("add") or {}).get("id") for s in (plan.get("steps") or []) + (plan.get("not_needed") or [])}
               | set(plan.get("refused") or []))
    out = []
    for key, lab in (("defense", "DEF"), ("kicker", "K")):
        for a in (w.get(key) or {}).get("advice") or []:
            # Never a stream with nobody to drop: a stream is suggested only with the drop the plan
            # named for it (waivers.kdef_advice_from_plan), never a move that can't be made.
            if a.get("kind") == "stream" and not a.get("drop"):
                continue
            if a.get("kind") in ("stream", "pivot") and a.get("player_id") not in planned:
                cand = next((c for c in (w.get(key) or {}).get(a["kind"] if a["kind"] == "stream" else "pivot") or []
                             if c.get("player_id") == a.get("player_id")), {})
                verb = "Stream" if a["kind"] == "stream" else "Switch to"
                mine = ((w.get(key) or {}).get("mine") or {}).get("id")
                # The ids it is about: the add, the drop the plan named for it (a name on the advice) and mine.
                drop = next((p.get("id") for p in b.get("players") or [] if a.get("drop") and p.get("name") == a["drop"]), None)
                ids = list(dict.fromkeys(i for i in (a.get("player_id"), drop, mine) if i is not None))
                text = f"{verb} {short(cand.get('name') or a.get('player_id'))} at {lab}"
                if a["kind"] == "stream":
                    # This week only: gone once he or my slot has kicked off (rule 8).
                    x = waiver_item(b, text, a.get("text") or "", 2, f"{lab.lower()}_stream", ids,
                                    deadline(b, a.get("player_id"), lab, True))
                else:
                    # Valued on the rest of the season: his kickoff doesn't end it.
                    x = item(text, a.get("text") or "", 2, f"{lab.lower()}_pivot", ids, kickoff_utc=None)
                if x:
                    out.append(x)
    return out[:1]


def waivers_stash(b: dict) -> list[dict]:
    """A keeper stash (waivers.keeper_stash) only when waivers.price_stashes marked the top row: he
    clearly beats my bench drop on keeper value and costs nothing in this season's playoff odds."""
    ks = (b.get("waivers") or {}).get("keeper_stash") or {}
    x = next((r for r in ks.get("rows") or [] if r.get("suggest")), None)
    if not x:
        return []
    d = x.get("drop") or {}
    # Never beside a plan step that adds him or drops the same player: advice never contradicts itself.
    plan = (b.get("waivers") or {}).get("plan")
    for s in (plan.get("steps") or []) if isinstance(plan, dict) else []:
        if (s.get("add") or {}).get("id") == x.get("id") or (d.get("id") and (s.get("drop") or {}).get("id") == d["id"]):
            return []
    text = f"Stash {short(x['name'])} as a keeper" + (f"; drop {short(d['name'])}" if d.get("name") else "")
    why = f"{x.get('line', '')}, adds {x.get('adds', 0):.1f} keeper pts for {ks.get('season', 'next season')}"
    if d.get("name"):
        why += f"; {short(d['name'])} costs {d.get('ros_cost', 0):.1f} pts this season, no playoff odds"
    return [item(text, why, 3, "keeper_stash", [x.get("id"), d.get("id")])]


# ---------------------------------------------------------------------------
# Trades
# ---------------------------------------------------------------------------
def _names(side: list[dict]) -> str:
    out = []
    for x in side or []:
        if x.get("kind") == "pick":
            out.append(f"a {x.get('name', '').split(' round ')[0]} {_ord(x.get('round'))}" if x.get("round") else "a pick")
        elif x.get("kind") == "faab":
            out.append(f"${num(x.get('amount')) or 0:g} FAAB")
        else:
            out.append(short(x.get("name")))
    return " + ".join(out) or "nothing"


def _ord(n) -> str:
    try:
        n = int(n)
    except (TypeError, ValueError):
        return "pick"
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def trades_deadline(b: dict) -> list[dict]:
    T = b.get("trades") or {}
    dl, wk = T.get("deadline_week"), b.get("week")
    if not dl or wk is None or wk > dl or wk < dl - 1:
        return []
    acc = sast(T.get("accept_by_utc"))
    lock = sast(T.get("deadline_utc"))
    if acc:
        return [item(f"Get trades accepted by {acc} SAST",
                     f"Week {dl} is the last trade week: Sleeper locks at its last game (~{lock} SAST) after a review",
                     1, "deadline")]
    note = (T.get("deadline_note") or "Trades lock after it").split(". ")[0]
    return [item(f"Week {dl} is the last trade week", note, 1, "deadline")]


def _best_offer(T: dict):
    best = None
    for t in T.get("targets") or []:
        for o in t.get("offers") or []:
            if num(o.get("my_gain")) is not None and (best is None or o["my_gain"] > best[0]["my_gain"]):
                best = (o, t.get("player") or {})
    return best


def _fav_why(o: dict, partner: str) -> str:
    fav = {"you": "favours you", "them": f"favours {partner}", "even": "about even"}.get(o.get("favours"), "")
    bits = [f"{num(o.get('my_gain')) or 0:+.1f} for you"]
    if num(o.get("my_ros")) is not None and num(o.get("my_keeper")) is not None:
        bits[0] += f" ({o['my_ros']:+.1f} this season, {o['my_keeper']:+.1f} keeper)"
    bits.append(f"{num(o.get('their_gain')) or 0:+.1f} for them")
    return f"With {partner}: " + ", ".join(bits) + (f"; {fav}" if fav else "")


def trades_offers(b: dict) -> list[dict]:
    T = b.get("trades") or {}
    out = []
    bo = _best_offer(T)
    if bo and bo[0]["my_gain"] > 0:
        o, p = bo
        partner = p.get("owner_name") or "them"
        out.append((o["my_gain"], item(f"Offer {_names(o.get('give'))} for {_names(o.get('get'))}",
                                       _fav_why(o, partner), 1 if o["my_gain"] >= 5 else 2, "target_offer")))
    # The trade tools' best suggested trade (scripts/trade_tools.py) supersedes the older ideas list.
    sug = [d for d in T.get("suggested") or [] if (num(d.get("mg")) or 0) > 0]
    if sug:
        d = sug[0]
        eng = T.get("engine") or {}
        pl = eng.get("players") or {}
        side = lambda ids, rounds, faab: ([{"name": (pl.get(str(i)) or {}).get("n", str(i))} for i in ids or []]  # noqa: E731
                                          + [{"kind": "pick", "round": r, "name": f"{eng.get('next_season', '')} round {r}"}
                                             for r in rounds or []]
                                          + ([{"kind": "faab", "amount": faab}] if faab else []))
        partner = ((eng.get("rosters") or {}).get(str(d.get("partner"))) or {}).get("n") or "them"
        o = {"give": side(d.get("g"), d.get("gp"), d.get("gf")), "get": side(d.get("r"), d.get("rp"), d.get("rf"))}
        why = d.get("why") or f"You {d['mg']:+.1f}, {partner} {num(d.get('tg')) or 0:+.1f}"
        # Players in the title (the 12-word cap would cut the far side); picks and FAAB in a word.
        pl_only = lambda xs: [x for x in xs if not x.get("kind")]  # noqa: E731
        extra = " (plus picks)" if (d.get("gp") or d.get("rp") or d.get("gf") or d.get("rf")) else ""
        out.append((d["mg"], item(f"Offer {_names(pl_only(o['give']))} for {_names(pl_only(o['get']))}{extra}", why,
                                  1 if d["mg"] >= 5 else 2, "suggested_trade")))
    ideas = [d for d in T.get("ideas") or [] if not d.get("acquire_pick") and (num(d.get("my_gain")) or 0) > 0]
    if ideas and not sug:
        d = max(ideas, key=lambda d: d["my_gain"])
        partner = (d.get("partner") or {}).get("name") or "them"
        out.append((d["my_gain"], item(f"Offer {_names(d.get('give'))} for {_names(d.get('get'))}",
                                       _fav_why(d, partner), 1 if d["my_gain"] >= 5 else 2, "trade_idea")))
    out.sort(key=lambda x: -x[0])
    if len(out) > 1:
        out[1][1]["priority"] = 3          # the runner-up only fills a spare slot
    return [x[1] for x in out]


def _reacquire_list(b: dict) -> list[dict]:
    return (b.get("trades") or {}).get("reacquire") or (b.get("keepers") or {}).get("reacquire") or []


def trades_keeper_pick(b: dict) -> list[dict]:
    out = []
    for q in _reacquire_list(b):
        if not q.get("worth") or q.get("available") is False:     # no team can spare the pick: no suggestion
            continue
        kept = [p for p in q.get("players") or [] if p.get("id") in (q.get("keep") or [])] or (q.get("players") or [])[:1]
        if not kept:
            continue
        o = _ord(q.get("round"))
        an = "an" if o.startswith(("8", "11", "18")) else "a"
        names = " and ".join(short(p["name"]) for p in kept)
        offer = next(iter(q.get("offers") or []), None)
        why = f"{short(kept[0]['name'])} as {an} {o}-round keeper is {kept[0]['keeper_value']:+.1f} over the pick"
        cost = f"; {an} {o} costs about {q.get('cost', 0):.1f}"
        held = f" ({q['holders_text']})" if q.get("holders_text") else ""
        eg = f"; e.g. {' + '.join(short(n) for n in offer['give'])} to {offer['partner']}" if offer else ""
        hunt = "; every team's options are under Get a pick" if (b.get("trades") or {}).get("pick_hunt") else ""
        T = b.get("trades") or {}
        open_ = T.get("deadline_week") and b.get("week") is not None and b["week"] <= T["deadline_week"]
        pr = 1 if open_ else 2
        # The best trade suggestion sends him away: then the pick isn't needed.
        bt = _best_trade(T)
        gone = [p for p in kept if bt and p.get("name") in {x.get("name") for x in bt.get("give") or []}]
        if gone:
            why += f"; skip it if the trade above sends {short(gone[0]['name'])} away"
            pr = 2
        if not open_:
            why += "; trades reopen after the season"
        # What he is worth and what changes the call stay. Over the cap the pointer to the page goes,
        # then who holds the pick, then its cost or the example offer.
        pick = f"a {q['season']} {o}" if q.get("season") else f"{an} {o}"
        out.append(item(f"Trade for {pick} to keep {names}",
                        say_fit(why + cost + held + eg + hunt, why + cost + held + eg, why + cost + eg, why + eg,
                                why + cost, why, stop=False), pr, "keeper_pick"))
    return out[:1]


def _best_trade(T: dict) -> dict | None:
    """The trade trades_offers leads with (the bigger gain of the best target offer and the best idea)."""
    cands = [o for t in T.get("targets") or [] for o in t.get("offers") or []]
    cands += [d for d in T.get("ideas") or [] if not d.get("acquire_pick")]
    cands = [o for o in cands if (num(o.get("my_gain")) or 0) > 0]
    return max(cands, key=lambda o: o["my_gain"]) if cands else None


# ---------------------------------------------------------------------------
# League
# ---------------------------------------------------------------------------
def league_odds(b: dict) -> list[dict]:
    L = b.get("league_odds") or {}
    me = next((t for t in L.get("teams") or [] if t.get("me")), None)
    if not me:
        return []
    if L.get("bracket"):
        return bracket_odds_item(b, L, me)
    path = _path(b)
    if path:
        P = L.get("path") or {}
        k, most, bk = P.get("likely"), P.get("most"), P.get("banked") or 0
        import league_sim
        settled = league_sim.path_state(P)
        sure = league_sim.path_exact(P)       # 99.5% is "all but", never "clinched" (owner, 21 Dec 2026)
        text = (("Playoffs clinched" if sure else "Playoffs all but clinched") if settled == "in" else
                f"{'Out' if sure else 'All but out'} of the playoffs: last place {pct(me.get('last_prob'))}" if settled == "out" else
                f"Playoffs: aim for {k - bk} of your {most - bk} win points left" if k is not None
                else f"Playoffs are a long shot: {pct(me.get('playoff_prob'))}")
        why = (path[0].upper() + path[1:] + f". Now {pct(me.get('playoff_prob'))} to make it (#{me.get('rank_now', '?')})"
               + (f"; last place {pct(me.get('last_prob'))}" if (me.get("last_prob") or 0) >= 0.03 else "") + ".")
        return [item(text, why, 1, "path")]
    sw = sorted(L.get("swing") or [], key=lambda s: s.get("week") or 99)
    s0 = sw[0] if sw else None
    if s0 and s0.get("playoff_if_win") is not None and s0.get("playoff_if_lose") is not None:
        d = s0["playoff_if_win"] - s0["playoff_if_lose"]
        opp = s0.get("opponent_name") or f"Roster {s0.get('opponent')}"
        m = b.get("matchup") or {}
        wp = s0.get("win_prob")
        if s0.get("week") == b.get("week") and m.get("win_prob") is not None:
            wp = m["win_prob"]          # this week's live odds, not the season simulation's
            s0 = {**s0, "win_prob": wp}
        if wp is not None and (wp >= 0.98 or wp <= 0.02):
            # Decided (stakes.decided): say so, and point at the next week that matters.
            won = wp >= 0.5
            then = s0["playoff_if_win"] if won else s0["playoff_if_lose"]
            nxt = next((x for x in sw[1:] if x.get("playoff_if_win") is not None
                        and x["playoff_if_win"] - (x.get("playoff_if_lose") or 0) >= 0.15), None)
            res = (matchup_result(b) if s0.get("week") == b.get("week")
                   and matchup_state(b) in ("settled", "over") else None)
            if res == "tied":
                return []      # a tie: neither "if win" nor "if lose" holds; the hero has the result
            if res:
                won = res == "won"
                then = s0["playoff_if_win"] if won else s0["playoff_if_lose"]
            why = (f"{pct(wp) + ' to win: p' if not res else 'P'}layoffs about {pct(then)} after it "
                   f"({pct(me.get('playoff_prob'))} before it, #{me.get('rank_now', '?')})")
            if nxt:
                why += (f". Next big one: Week {nxt.get('week')} vs "
                        f"{nxt.get('opponent_name') or 'Roster ' + str(nxt.get('opponent'))} "
                        f"(playoffs {pct(nxt['playoff_if_win'])} with a win, {pct(nxt['playoff_if_lose'])} with a loss)")
            word = res or ('as good as won' if won else 'as good as lost')
            return [item(f"Week {s0.get('week')} vs {opp}: {word}",
                         why, 2, "swing")]
        big = max(sw, key=lambda s: (s.get("playoff_if_win") or 0) - (s.get("playoff_if_lose") or 0))
        # "Must-win" only when a loss really ends it (playoffs 0 with a loss); else a big swing (owner, 21 Dec 2026).
        text = (f"Week {s0.get('week')} vs {opp} is a must-win" if d >= 0.3 and s0["playoff_if_lose"] <= 0 else
                f"Week {s0.get('week')} vs {opp} is a big swing" if d >= 0.3 else
                f"Week {s0.get('week')} vs {opp} swings your playoff odds")
        why = (f"Playoffs {pct(s0['playoff_if_win'])} with a win, {pct(s0['playoff_if_lose'])} with a loss "
               f"(now {pct(me.get('playoff_prob'))}, #{me.get('rank_now', '?')}; {pct(s0.get('win_prob'))} to win)")
        if s0.get("last_if_win") is not None and s0.get("last_if_lose") is not None \
                and s0["last_if_lose"] - s0["last_if_win"] >= 0.03:
            # The toilet bowl: last place is the other thing this game decides.
            why += (f"; last place {pct(s0['last_if_win'])} with a win, {pct(s0['last_if_lose'])} with a loss "
                    f"(now {pct(me.get('last_prob'))})")
        if big is not s0 and (big.get("playoff_if_win") or 0) - (big.get("playoff_if_lose") or 0) > d + 0.05:
            why += f"; Week {big.get('week')} swings it more"
        return [item(text, why, 1 if d >= 0.3 else 2, "swing")]
    return [item(f"Playoff odds {pct(me.get('playoff_prob'))}, title {pct(me.get('title_prob'))}",
                 f"You're #{me.get('rank_now', '?')} with {me.get('wins', 0):.1f} projected wins", 2, "odds")]


def bracket_odds_item(b: dict, L: dict, me: dict) -> list[dict]:
    """The playoff weeks (league_sim's bracket block): title odds in the winners bracket, last-place
    odds in the toilet bowl, and what this week's game does to them (playoff_swing)."""
    sw = next((s for s in L.get("playoff_swing") or [] if s.get("week") == b.get("week")), None)
    title, last = me.get("title_prob") or 0.0, me.get("last_prob") or 0.0
    if me.get("bracket") == "winners" and title > 0:
        text = f"Title odds {pct(title)}"
        key, a, z = "title", "title_if_win", "title_if_lose"
    elif me.get("bracket") == "losers" and last > 0:
        text = f"Last place {pct(last)}"
        key, a, z = "last place", "last_if_win", "last_if_lose"
    else:
        return [item("Your season's goals are settled", "Neither the title nor last place is in play for you: "
                     "waiver moves now are for next season's keepers only", 3, "odds")]
    if sw and sw.get("p_play") and sw.get(a) is not None and sw.get(z) is not None and sw[a] != sw[z]:
        why = (f"Week {b.get('week')}: {key} {pct(sw[a])} with a win, {pct(sw[z])} with a loss"
               f" ({pct(sw.get('win_prob'))} to win)")
    elif sw and not sw.get("p_play"):
        why = f"No game for you in Week {b.get('week')}: {key} odds hold at {pct(title if key == 'title' else last)}"
    else:
        why = f"{'In the playoffs' if key == 'title' else 'In the toilet bowl'}, as the brackets stand"
    return [item(text, why + ".", 1, "bracket")]


def league_keepers(b: dict) -> list[dict]:
    K = b.get("keepers") or {}
    mine = {x.get("id"): x for x in K.get("mine") or []}
    best = [mine[i] for i in K.get("best") or [] if i in mine]
    out = []
    rq = next((q for q in _reacquire_list(b) if q.get("worth") and q.get("available") is not False), None)
    no = next((q for q in _reacquire_list(b) if q.get("worth") and q.get("available") is False and q.get("players")), None)
    if best:
        names = " and ".join(f"{short(x['name'])} (rd {x.get('cost_round')})" for x in best)
        # Marks (sweep, 3 Dec 2026): "Over the pick: Smith +13.3 · no one else · Williams with a 6th back".
        why = "Over the pick: " + " · ".join(f"{short(x['name'])} {num(x.get('value')) or 0:+.1f}" for x in best)
        if len(best) < (K.get("keep") or 2):
            why += " · no one else"
        if rq:
            why += f" · {short(rq['players'][0]['name'])} with a {_ord(rq['round'])} back"
        elif no:
            why += f" · no team spares a {_ord(no['round'])} for {short(no['players'][0]['name'])}"
        out.append(item(f"Keepers for {K.get('season', 'next season')}: {names}", why, 2, "keepers"))
    elif rq:
        out.append(item(f"Keeper: {short(rq['players'][0]['name'])}, if you trade for a {_ord(rq['round'])}",
                        rq.get("text") or "", 2, "keepers"))
    elif K.get("mine"):
        out.append(item("Keep nobody: no one beats his pick cost", "Every keepable player is worth less than his pick",
                        3, "keepers"))
    return out


# ---------------------------------------------------------------------------
# Wrap
# ---------------------------------------------------------------------------
def _finished_wrap(b: dict) -> dict | None:
    """The finished week's wrap: board["wrap"] itself, or its "prev" during a week under way."""
    import wrap_live
    return wrap_live.finished(b.get("wrap"))


def wrap_result(b: dict) -> list[dict]:
    w = _finished_wrap(b) or {}
    L = w.get("lineup") or {}
    bench = num(L.get("left_on_bench"))
    if bench is None or L.get("started_points") is None:
        return []
    res = (f"{'Won' if L.get('result') == 'won' else 'Lost' if L.get('result') == 'lost' else 'Scored'} "
           f"{L['started_points']:.1f}–{num(L.get('opponent_points')) or 0:.1f}"
           + (f" vs {L['opponent']}" if L.get("opponent") else ""))
    # A swap: "Etienne instead of Brown (RB): +7.9" (wrap.py).
    # A wrap cached before 3 Dec still reads "Starting Etienne instead of Brown (RB) would have added 7.9 points.".
    scen = next((s for s in w.get("scenarios") or [] if " instead of " in s and "): +" in s), None)
    old = next((s for s in w.get("scenarios") or [] if s.startswith("Starting ")), None)
    if scen is None and old:
        import re as _re
        m = _re.match(r"Starting (.+) instead of (.+) \((\w+)\) would have added ([\d.]+) points\.?$", old)
        scen = f"{m[1]} instead of {m[2]} ({m[3]}): +{m[4]}" if m else old[0].lower() + old[1:]
    if bench >= 5:
        # The swap that cost the most is what to learn from: it stays, and the best lineup's total
        # (the line already says what was left on the bench), then the opponent's name, give way.
        best = f"; best lineup {num(L.get('best_points')) or 0:.1f}"
        swap = f"; {scen.rstrip('.')}" if scen else ""
        score = res.split(" vs ")[0]
        return [item(f"Week {w.get('week')}: {bench:.1f} points left on your bench",
                     say_fit(res + swap + best, res + swap, score + swap, stop=False), 2, "wrap_bench")]
    return [item(f"Week {w.get('week')}: your lineup was close to the best", f"{res}; {bench:.1f} left on the bench",
                 3, "wrap_bench")]


def wrap_lesson(b: dict) -> list[dict]:
    """The biggest miss among my starters with something to watch, by the size of the miss."""
    w = _finished_wrap(b) or {}
    rows = [p for p in w.get("players") or [] if p.get("started") and (p.get("lesson") or {}).get("watch")
            and num((p.get("lesson") or {}).get("miss")) is not None]
    if not rows:
        return []
    p = max(rows, key=lambda p: abs(p["lesson"]["miss"]))
    les = p["lesson"]
    # What happened, then what to do about it. Over the cap, the watch keeps its call (its last
    # clause), then stands alone: the advice stays and the game's numbers give way.
    what, watch = les.get("text", "").rstrip("."), les["watch"].rstrip(".")
    low = lambda s: s[0].lower() + s[1:]  # noqa: E731
    call = watch.split("; ")[-1]
    return [item(f"Lesson: {short(p['name'])} missed by {abs(les['miss']):.1f} ({les.get('reason')})",
                 say_fit(f"{what}; {low(watch)}" if what else watch, f"{what}; {low(call)}" if what else call, watch,
                         stop=False), 2, "wrap_lesson")]


def wrap_challengers(b: dict) -> list[dict]:
    c = (_finished_wrap(b) or {}).get("challengers") or {}
    out = []
    for p in c.get("promotions") or []:
        # the promotion's own line (challengers.run, protocol.promotion_text): the path and the
        # expected realised gain, never the measured one alone
        out.append(item(f"Promote {p.get('to')} at {p.get('pos')}",
                        p.get("text") or f"It passed the adoption rule against {p.get('from')} over 2021-26"
                                         f" ({p.get('path') or '2-SE'} path).",
                        1, "promote"))
    # On watch: the rule's own list (protocol.verdict "watch": pooled z 1.5 to 2 over 2021-26, seasons
    # conditions met). Not adopted; re-run at season end.
    watch = [r for r in c.get("table") or [] if r.get("watch") and not r.get("eligible")]
    if watch:
        r = max(watch, key=lambda r: num(r.get("pooled_z")) or 0)
        out.append(item(f"On watch: {r.get('challenger')} at {r.get('pos')}",
                        f"{num(r.get('pooled_pct')) or 0:+.2f}% over 2021-26 (z {num(r.get('pooled_z')) or 0:.2f});"
                        f" promotion needs over 2 SE. Re-run at season end", 3, "watch"))
    warn = ((_finished_wrap(b) or {}).get("scorecard") or {}).get("warnings") or []
    if warn and not out:
        x = warn[0]
        out.append(item(f"Scorecard: {x.get('pos')} projections run off", x.get("message") or "", 3, "scorecard"))
    return out[:2]


RULES = {
    "week": [week_lineup, week_late_swap, week_close_calls, week_risks, week_matchup],
    "coming": [byes_clashes, byes_single, byes_playoffs],
    "waivers": [waivers_plan, waivers_kdef, waivers_stash, waivers_timing],
    "trades": [trades_deadline, trades_offers, trades_keeper_pick],
    "league": [league_odds],
    "keepers": [league_keepers],          # the Keepers view under More (owner, 4 Dec 2026)
    "wrap": [wrap_result, wrap_lesson, wrap_challengers],
}


def suggestions(board: dict, now: datetime | None = None) -> dict:
    """{tab: [up to 3 suggestions]} for every tab (empty when its section is missing).
    `now`: the clock for matchup_state (default: the board's clock.built / generated_at)."""
    global _ROSTER, _NOW
    board = board or {}
    _NOW = now
    _ROSTER = short_names(p.get("name") for p in board.get("players") or [] if isinstance(p, dict))
    try:
        out = {tab: _run(RULES[tab], board) for tab in TABS}
        # A playoff week with no game (a bye, a season over: bracket.py): no start/sit, auto-sub or
        # late swap for a lineup that scores nothing; say so instead.
        import bracket
        why = bracket.no_game_reason((board.get("bracket") or {}).get("now"))
        if why:
            out["week"] = [item("No game this week", why + "; your lineup doesn't count this week", 1, "no_game")]
        return out
    finally:
        _ROSTER, _NOW = None, None


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path
    path = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data" / "board.json")
    print(json.dumps(suggestions(json.loads(path.read_text())), indent=1, ensure_ascii=False))
