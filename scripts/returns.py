"""Return timelines and roles after a return (rule 8: waivers).

A free agent's recent role can be inflated because the player ahead of him is
hurt. Projecting that role to Week 17 assumes nobody comes back. This module:

1. Return timelines: P(an absent player is back by his team's j-th next game),
   learned from 2020+ nflverse injury reports against who actually played, by
   status (IR, Out, Doubtful, Questionable, none), games missed so far (games
   served for IR), position and body part, with each level shrunk to the one
   above it. "IR" means he is missing games while off the weekly report, which
   is where reserve-list players go (the report only lists the active roster).
2. First choice: an absent teammate at the same position whose pre-injury role
   (last four healthy games before the absence) was a lead role.
3. Role after return: the fill-in keeps `with + lam * (during - with)` of his
   share, where `with` is his share in games next to the first choice and
   `during` is his share while he was out. `lam` is fitted on 2020+ returns by
   position.
4. Rest of season: each later week's share = share now x (1 - P(back) x (1 -
   post/during)); an absent player's own weekly value is scaled by P(back).

Point-in-time: a state at week W reads only games before W and injury reports
for weeks before W (plus Sleeper's live status, which is "now"). A player who
played his team's last game and is ruled out for week W (no game missed yet)
also reads week W's own report: its final status is published before the game.

Four families of cells, fitted apart (cell_root): 1+ games missed; no game
missed and ruled out (Out, Doubtful); a reserve list with no game served; hurt in
the game just played, before the week's report rules (HURT; who reads it, for this
week's chance and for his later weeks, is the table the fit wrote: HurtServed).
A reserve list with no game missed is the one state whose curve is fitted but
not used: his later weeks count 0 (served_curve).
On a live board, a player who has played this week's game is judged going into
next week: ruled out again (no game missed), or back (Returns.returned: his
fill-ins' share falls for certain).

Standard library only. Parameters live in data/returns_params.json, written by
scripts/returns_fit.py.
"""
from __future__ import annotations

import json
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import derived_keyrole
from model import SKILL, PLAYOFF_WEEKS, back_by, pct, player_games, say_fit, season_share, to_play
import status as AV
from sources import norm_name, num

ROOT = Path(__file__).resolve().parent.parent
PARAMS_PATH = ROOT / "data" / "returns_params.json"

HORIZON = 8              # team games ahead the return curve covers (j = 0..HORIZON)
SHRINK = 80.0            # pseudo-rows pulling a cell toward its parent (chosen on 2025)
NOT_INJURY = ("not injury related", "coach", "personal", "resting", "rest")
# Pre-injury role that makes a player the "first choice", and the jump in a
# fill-in's share that counts as an inflated role. Opportunity = carry share
# for RBs, target share for WR/TE.
LEAD = {"RB": 0.30, "WR": 0.15, "TE": 0.12}
INFLATED = {"RB": 0.10, "WR": 0.05, "TE": 0.05}
DIMS = {"RB": ("carry_share", "share"), "WR": ("share",), "TE": ("share",)}
WINDOW = 4
FORM = "ratio"           # how the return enters the share (chosen on 2025: see reports/returns.md)

BODY = (
    ("knee", ("knee", "acl", "mcl", "patella", "meniscus")),
    ("ankle", ("ankle",)),
    ("foot", ("foot", "toe", "heel", "achilles", "plantar")),
    ("hamstring", ("hamstring",)),
    ("soft", ("groin", "calf", "quad", "thigh", "hip", "oblique", "abdom", "pectoral", "core")),
    ("concussion", ("concussion", "head")),
    ("upper", ("shoulder", "elbow", "wrist", "hand", "finger", "thumb", "forearm", "arm", "collarbone", "clavicle")),
    ("trunk", ("back", "neck", "rib", "chest", "spine", "kidney")),
    ("illness", ("illness", "ill")),
)


def body_group(text: str | None) -> str:
    t = (text or "").lower()
    if not t:
        return "unknown"
    for g, keys in BODY:
        if any(k in t for k in keys):
            return g
    return "other"


def is_injury(text: str | None) -> bool:
    t = (text or "").strip().lower()
    return bool(t) and not any(k in t for k in NOT_INJURY)


# No game missed yet: he played his team's last game and is ruled out for the next one. Which
# statuses make that state (learned 2020-26, reports/returns.md, "No game missed yet"):
# - Out and Doubtful: 0 of 970 and 1 of 163 played that week, and only 28% and 47% were back
#   the game after (67% and 85% by the third game).
# - Questionable is NOT an absence: 69% played that week and 88% by the next game (1,630 rows),
#   and this week's chance of playing (features.PlayProbability) already prices him.
RULED_OUT = ("Out", "Doubtful")
# Status-table categories that are an injury listing (absence evidence).
INJURY_CATEGORIES = (AV.QUESTIONABLE, AV.DOUBTFUL, AV.OUT, AV.LONG_TERM)


def listing(status) -> str | None:
    """A status as an absence state reads it, from the one status table: "Out", "Doubtful" or
    "Questionable" (the injury report's terms: "OUT", "out" and a game-day inactive "INA" are
    Out), "IR" for a reserve list or not with the team, None for no listing.
    A string the table doesn't know is None here, not questionable as elsewhere: it is no injury
    evidence (absence: "Personal" is a non-injury absence), so it never sets or moves a state
    (reports/helpers_wave2.md: the shared rule would move a return curve, so this site keeps it)."""
    if not AV.known(status) or AV.is_healthy(status):
        return None
    return "IR" if AV.is_long_term(status) else AV.report_status(status)

# Hurt in the game just played (Dec 2026, reports/returns.md, "Hurt in the game just played"). A
# live board between a player's game and the coming week's final injury report: he played his
# team's latest game and Sleeper now calls him Out or Doubtful (an injury, not a reserve list). That
# status is left over from the game he was hurt in; the week's report has not ruled on him yet. In
# history 46% of such players (left their last game early and on the next report, practice-only
# listings included) play the next game and 67% are back by the one after; concussions 33% and 68%;
# against 0% and 28% after a Friday Out. Its own family of cells (ROOT_HURT), fitted on that
# stand-in for every body part; the state ends when the report rules (report_pending).
HURT = "Hurt"
# Who reads the family is data, not code (HurtServed, below): the table returns_fit.py writes into
# data/returns_params.json ("hurt_served") from two rules, each on its own unit, with the numbers
# beside every verdict.
# - THIS WEEK's chance of playing is a probability, so it is adopted on calibration: an injury
#   group and a position read the family's game 0 when its Brier score beats today's reading (0)
#   on their own rows, rolling origin 2021-26, and at most one season is clearly worse, that one
#   remembered by a season guard (returns_fit.week_verdict, protocol.season_guard). Every injury group
#   passes (every injury: 0.462 -> 0.246, z +15.4), and all four positions: QB is served again with a
#   guard (25 Dec 2026, owner: "On, with a case-count guard"; pooled z +1.37, 2025 z -2.57 remembered,
#   data/season_guard.json qb_hurt_this_week). Off from 24 to 25 Dec 2026.
# - His LATER weeks are a rest-of-season points value, so they are adopted on points
#   (returns_fit.later_verdict). There the family loses to the Out reading for the state as a whole
#   (-10.4%, z -5.0: a player back from a knee, ankle or hamstring scores well under his level, and
#   the slower Out curve happens to offset that); a concussion (pass-or-fail protocol) is level
#   (z -0.13) and was adopted on the sound-and-not-harmful path. Widening that set is a rerun of
#   the fit's command, not a code change.
# A player served for this week only keeps today's curve for his later weeks, joined so the chance
# of being back never falls from one game to the next (week_only_curve).
# A position the table judged for this week and did NOT serve (week.pos[pos] with served false; none
# today, QB from 24 to 25 Dec 2026) is not served the family for his later weeks either, whatever the
# injury: he reads the status-only Out curve this week and every later week, so his chance never jumps
# from 0 this week to the family's game 1 next week (owner, 24 Dec 2026: "Out curve both weeks";
# reports/registry/season_rule_r4_20261224.jsonl). The rule is any position's, not a QB branch: with
# every position served, a concussed QB follows the family both weeks like an RB, WR or TE, and if a
# guard's "off" ever unserves a position this keeps it from jumping again. A position with no week row
# (a kicker: the family is not fitted on kickers; a parameter file with no table) keeps the later-weeks set.
# HURT_SERVED is the later-weeks set of a parameter file that carries no table (one written before
# the table existed): that file serves what it served then, and no this-week chance.
HURT_SERVED = ("concussion",)


class HurtServed:
    """Who reads the hurt family (params["hurt_served"], written by returns_fit.py hurt-served).
    week(pos, body): this week's chance is the family's game 0. Both his position and his injury
    group must be served; a group the table has no row for (an injury Sleeper doesn't name) takes
    the verdict of every injury together; a position it has no row for (a kicker: the family is
    not fitted on kickers) is not served.
    later(body, pos): his later weeks follow the family's curve (else today's, joined:
    week_only_curve); never for a position the table judged for this week and did not serve
    (week_pos_off: none today; QB from 24 to 25 Dec 2026, owner: "Out curve both weeks")."""

    def __init__(self, table: dict | None = None):
        week = (table or {}).get("week") or {}
        self.week_pos = {k for k, v in (week.get("pos") or {}).items() if v.get("served")}
        self.week_pos_off = {k for k, v in (week.get("pos") or {}).items() if not v.get("served")}
        self.week_body = {k: bool(v.get("served")) for k, v in (week.get("body") or {}).items()}
        self.week_other = bool(week.get("other"))
        later = (table or {}).get("later")
        self.later_body = set(later.get("body") or ()) if later is not None else set(HURT_SERVED)

    def week(self, pos: str | None, body: str | None) -> bool:
        return pos in self.week_pos and self.week_body.get(body, self.week_other)

    def later(self, body: str | None, pos: str | None = None) -> bool:
        return pos not in self.week_pos_off and body in self.later_body

    def flags(self, pos: str | None, body: str | None) -> dict | None:
        """{"week", "later"} for a player in the hurt spot, or None when he reads neither (then he
        is not in the HURT state at all: today's reading, unchanged)."""
        f = {"week": self.week(pos, body), "later": self.later(body, pos)}
        return f if f["week"] or f["later"] else None


# The final report (game statuses) is out for every game by the day before it (Friday afternoon for a
# Sunday game, Saturday for a Monday one, Wednesday for a Thursday one). After kickoff minus this, a
# Sleeper status is the final report's even if the nflverse file lags, so the state ends.
FINAL_REPORT_LEAD = timedelta(hours=24)


def missed_bucket(m: int) -> str:
    if m <= 0:
        return "0"
    return "1" if m <= 1 else "2" if m == 2 else "3" if m == 3 else "4-5" if m <= 5 else "6-8" if m <= 8 else "9+"


def served_bucket(m: int) -> str:
    return str(m) if m <= 3 else "4-5" if m <= 5 else "6-8" if m <= 8 else "9+"


# ---------------------------------------------------------------------------
# Injury reports, point-in-time
# ---------------------------------------------------------------------------
class Reports:
    """One season's nflverse injury reports: (status, body part) by player and week."""

    def __init__(self, rows: list[dict]):
        self.by_id = defaultdict(dict)
        self.by_name = defaultdict(dict)
        self.ruled = set()     # (team, week) whose final report (game statuses) is out
        for r in rows:
            if (r.get("game_type") or "REG") != "REG":
                continue
            wk = int(r["week"])
            v = ((r.get("report_status") or "").strip(), (r.get("report_primary_injury") or "").strip())
            if v[0]:
                self.ruled.add((r.get("team"), wk))
            if r.get("gsis_id"):
                self.by_id[r["gsis_id"]][wk] = v
            self.by_name[(norm_name(r.get("full_name", "")), r.get("team"))][wk] = v

    def get(self, gsis: str | None, name: str, team: str, week: int, before: int):
        """The listing for `week`, only if that report was out before `before`."""
        if week >= before:
            return None
        return self.final(gsis, name, team, week)

    def final(self, gsis: str | None, name: str, team: str, week: int):
        """The listing for `week` itself: the final report, published before that week's game.
        Only for the state going into `week` (never for a later week's)."""
        if gsis and week in self.by_id.get(gsis, {}):
            return self.by_id[gsis][week]
        return self.by_name.get((norm_name(name), team), {}).get(week)


def report_pending(rep: Reports, team: str | None, week: int | None, now: datetime | None = None,
                   kickoff: datetime | None = None, kickoffs: dict | None = None) -> bool:
    """Has the week's final injury report NOT ruled on his team yet? The one test of "before the
    week's report" (the hurt-in-the-game state, Returns.state; mid-week practice lines,
    matrix.midweek_lines). It has ruled once:
    - the nflverse report gives any player of his team a game status (Out, Doubtful, Questionable)
      for that week: game statuses come only with the final report, so from then on a player it
      leaves without one is cleared, and one it lists is read by today's rules; or
    - it gives one to any player of a team whose game that week is on the same date (ET) as his
      (kickoffs: {team: kickoff} for the week): the final reports for a day's games come out
      together, so a team that lists nobody has ruled too; or
    - it is the day before his team's game or later (kickoff - FINAL_REPORT_LEAD): the report is
      out by then even if the nflverse file lags, and Sleeper's status carries it.
    No week (no game left) is never pending."""
    if not team or week is None:
        return False
    if (team, week) in rep.ruled:
        return False
    if kickoff is not None and kickoffs:
        day = _et_date(kickoff)
        if any((t, week) in rep.ruled for t, k in kickoffs.items() if k is not None and _et_date(k) == day):
            return False
    return not (now is not None and kickoff is not None and now >= kickoff - FINAL_REPORT_LEAD)


def _et_date(kickoff: datetime):
    from sources import ET
    return kickoff.astimezone(ET).date() if kickoff.tzinfo else kickoff.date()


def _on_team(g: dict) -> bool:
    return g["snap"] is not None or g["row"] is not None


def absence(games: list[dict], rep: Reports, gsis: str | None, name: str, team: str, before: int,
            pos: str | None = None, live: dict | None = None, ruled_out: tuple = RULED_OUT,
            pending: bool = False, served: HurtServed | None = None) -> dict | None:
    """Is he in an injury absence going into week `before`? games: player_games
    output (most recent first) for weeks before `before`. live: Sleeper's
    {"status", "body"} now (live boards only). None if he never played for the
    team this season, or there is no sign of an injury (cuts, trades and healthy
    scratches are not absences). A player who played his team's latest game is
    absent only when he is ruled out for week `before` (ruled_out_state)."""
    games = [g for g in games if g["week"] < before]
    m = 0
    while m < len(games) and not games[m]["played"]:
        m += 1
    if m == len(games):
        return None
    if m == 0:
        return ruled_out_state(games[0], rep, gsis, name, team, before, pos, live, ruled_out, pending, served)
    missed = games[:m]
    last = games[m]
    if last["team"] != team:
        return None
    listings = [(g["week"], rep.get(gsis, name, team, g["week"], before)) for g in missed + [last]]
    live_status = AV.norm((live or {}).get("status"))      # "OUT" -> "Out", as below
    live_body = (live or {}).get("body")
    if live_body and not is_injury(live_body):
        live_status = None  # e.g. Sleeper "Out (Coach's Decision)": not an injury
    # Only an injury listing is evidence: a status the table files as injury-related. Not with the
    # team (Inactive, Practice Squad, DNR, NA) or a string the table doesn't know ("Personal") is
    # a healthy scratch or a non-injury absence, which is not an absence (CLAUDE.md).
    evidence = (any(lst and is_injury(lst[1]) for _, lst in listings) or bool(last.get("left_injured"))
                or (AV.known(live_status) and AV.category(live_status) in INJURY_CATEGORIES))
    if not evidence:
        return None
    served = 0
    while served < m and rep.get(gsis, name, team, missed[served]["week"], before) is None:
        served += 1
    latest = rep.get(gsis, name, team, missed[0]["week"], before)
    status = "IR" if latest is None else (listing(latest[0]) or "None")
    confirmed = AV.is_long_term(live_status)
    if confirmed:
        status = "IR"
    elif listing(live_status) and status != "IR":
        status = listing(live_status)
    body = next((lst[1] for _, lst in listings if lst and is_injury(lst[1])), None) or (
        live_body if live_status else None)
    return {"missed": m, "status": status, "ir_served": served if status == "IR" else 0, "ir_confirmed": confirmed,
            "body": body_group(body), "body_text": body, "pos": pos, "team": team,
            "last_played": last["week"], "spell_start": missed[-1]["week"],
            "missed_weeks": sorted(g["week"] for g in missed)}


def ruled_out_state(last: dict, rep: Reports, gsis: str | None, name: str, team: str, before: int,
                    pos: str | None = None, live: dict | None = None, ruled_out: tuple = RULED_OUT,
                    pending: bool = False, served: HurtServed | None = None) -> dict | None:
    """The absence of a player who has missed no game yet: he played his team's last game before
    week `before` (`last`) and is ruled out for week `before`.
    - History and replays: week `before`'s own report (final status, out before the game) lists
      him Out or Doubtful with an injury.
    - Live boards: Sleeper's status now says Out, Doubtful or a reserve list (the more serious of
      the two counts, as everywhere).
    Questionable is not an absence (RULED_OUT), nor is a coach's decision, rest or a personal
    matter. Sleeper's status early in the week and the Friday report are one state here: the
    history only has each week's final report, so the data can't tell a player called Out on
    Monday from one ruled out on Friday. A status left over from the game he was hurt in, before
    the week's report rules (pending), is the HURT state (Dec 2026, below) for every injury and
    position the family is served for (`served`: HurtServed, the fit's table); for anyone else it
    is still read as ruled out for the next game.
    A reserve list is "IR" with 0 games served. Its curve (nobody back before the 4-game
    minimum, then as players placed on a reserve list returned: nflverse weekly rosters) is
    fitted but not used for his own weeks, which count 0 (served_curve).
    pending (live boards only, Dec 2026): the coming week's final report has not ruled on his team
    (report_pending). Then a Sleeper Out or Doubtful is left over from the game he was hurt in, and
    the state is HURT, its own family, not "ruled out for the next game". Once the report rules,
    the state is read as above, unchanged.
    served: who reads the family (HurtServed; None: a file with no table, HURT_SERVED). The state
    carries its verdicts (hurt_served {"week", "later"}) for served_curve and this week's chance."""
    if last["team"] != team:
        return None
    now = rep.final(gsis, name, team, before)
    if now and not is_injury(now[1]):
        now = None
    live_status, live_body = AV.norm((live or {}).get("status")), (live or {}).get("body")
    if live_body and not is_injury(live_body):
        live_status = None  # e.g. Sleeper "Out (Coach's Decision)": not an injury
    listed = listing(now[0]) if now else None
    # Ruled long-term by the words (status.ruled_long_term: a surgery, a reserve list, the season,
    # weeks): a ruling, never a status left over from the game, so never HURT. A reserve list or
    # the season is priced as a reserve-list player (IR, 0 served, confirmed); a surgery or weeks
    # keeps his status's curve (Out|0 by position and body part).
    lt = AV.ruled_long_term(*((live_status, live_body, (live or {}).get("notes")) if live_status else ()),
                            *((now[0], now[1]) if now else ()))
    confirmed = AV.is_long_term(live_status) or (lt == AV.LONG_TERM and (listing(live_status) in RULED_OUT or listed in RULED_OUT))
    prev = rep.get(gsis, name, team, last["week"], before)   # hurt in a game he had been listed for
    body = (now[1] if now else None) or (live_body if live_status else None) or (
        prev[1] if prev and is_injury(prev[1]) else None)
    if confirmed:
        status = "IR"
    elif pending and not (now and now[0]) and not lt and listing(live_status) in RULED_OUT and (served or HurtServed()).flags(pos, body_group(body)):
        status = HURT
    else:
        status = next((s for s in ("Out", "Doubtful", "Questionable") if s in (listed, listing(live_status))), None)
        if status not in ruled_out:
            return None
    out = {"missed": 0, "status": status, "ir_served": 0, "ir_confirmed": confirmed,
           "body": body_group(body), "body_text": body, "pos": pos, "team": team,
           "last_played": last["week"], "spell_start": before, "missed_weeks": []}
    if status == HURT:
        out["live_status"] = listing(live_status)     # today's reading: the curve his unserved weeks keep
        out["hurt_served"] = (served or HurtServed()).flags(pos, out["body"])
    return out


ROOT_ALL, ROOT_NONE_MISSED, ROOT_RESERVE, ROOT_HURT = "*", "*0", "IR|0", "*H"


def ladder(state: dict) -> list[str]:
    """Most general first: status, status x games-missed, + position, + body part."""
    st = state["status"]
    b = served_bucket(state["ir_served"]) if st == "IR" else missed_bucket(state["missed"])
    pos = state.get("pos") or "?"
    base = f"{st}|{b}"
    return [st, base, f"{base}|{pos}", f"{base}|{pos}|{state['body']}"]


def cell_root(state: dict) -> str:
    """The pooled cell a state's ladder starts from. Four families, fitted apart, so the new ones
    change no cell of the first:
    - "*"     1+ games missed (every state before Dec 2026);
    - "*0"    no game missed, ruled out for the next one (Out, Doubtful);
    - "IR|0"  a reserve list with no game served. Its rows are real placements (weekly rosters).
              The older IR cells are "missing games off the report", which is a reserve list only
              about 60% of the time and returns far sooner, so it is not this cell's parent;
    - "*H"    hurt in the game just played, before the week's report rules (HURT, Dec 2026)."""
    if state["status"] == "IR":
        return ROOT_RESERVE if state["ir_served"] == 0 else ROOT_ALL
    if state["status"] == HURT:
        return ROOT_HURT
    return ROOT_NONE_MISSED if state["missed"] == 0 else ROOT_ALL


def cell_keys(state: dict) -> list[str]:
    """The cells under cell_root(state), most general first. 1+ games missed: status, status x
    games missed, + position, + body part. No game missed: the status level IS status x bucket
    "0" (Out|0, + position, + body part). A reserve list with 0 served: + position, + body part."""
    keys = ladder(state)
    root = cell_root(state)
    return keys[2:] if root == ROOT_RESERVE else keys[1:] if root in (ROOT_NONE_MISSED, ROOT_HURT) else keys


# ---------------------------------------------------------------------------
# Return curves: fit (offline or tests) and predict (runtime)
# ---------------------------------------------------------------------------
def outcome_rows(season: int, games_all: list[dict], state: dict, week: int, team_weeks: list[int]) -> dict:
    """Training row: the state going into `week` and the weeks of his team's next
    games (team_weeks, ascending, from `week` on) with the index of the first one
    he played (None if he didn't come back in the data)."""
    played = {g["week"] for g in games_all if g["played"]}
    fweeks = [w for w in team_weeks if w >= week][:HORIZON + 1]
    g = next((i for i, w in enumerate(fweeks) if w in played), None)
    row = {"season": season, "week": week, "keys": cell_keys(state), "fweeks": fweeks, "g": g,
           "status": state["status"], "missed": state["missed"], "pos": state.get("pos"),
           "body": state["body"], "ir_served": state["ir_served"]}
    if cell_root(state) != ROOT_ALL:
        row["root"] = cell_root(state)   # its own family: fit() weighs and pools it apart
    return row


def labels(row: dict, cutoff: int | None = None) -> list[int | None]:
    """back-by-game-j labels (1/0), None where the outcome is not yet known
    (beyond the season, or at/after `cutoff` for the current season)."""
    fweeks = [w for w in row["fweeks"] if cutoff is None or w < cutoff]
    g = row["g"] if row["g"] is not None and row["g"] < len(fweeks) else None
    out = []
    for j in range(HORIZON + 1):
        if g is not None and g <= j:
            out.append(1)
        elif j < len(fweeks):
            out.append(0)
        else:
            out.append(None)
    return out


def fit(rows: list[dict], current: int, before: int | None = None, policy: bool = True) -> dict:
    """Weighted counts per cell and j. Rows from the current season count only
    if they and their outcomes were known before week `before`. Seasons split
    the weight per the data policy (current 50%, then 20%, 12% ...)."""
    use = []
    for r in rows:
        if r["season"] > current:
            continue
        if r["season"] == current:
            if before is None or r["week"] >= before:
                continue
            lab = labels(r, before)
        else:
            lab = labels(r)
        use.append((r, lab))
    # Season weights are set within each family (rows that share a pooled cell), so a new family
    # (no game missed) leaves every cell of the old one exactly as it was.
    count, fam_n = defaultdict(int), defaultdict(int)
    for r, _ in use:
        count[(r.get("root", ROOT_ALL), r["season"])] += 1
        fam_n[r.get("root", ROOT_ALL)] += 1
    shares = {s: season_share(s, current) for s in {r["season"] for r, _ in use}}
    tot_share = {f: sum(shares[s] for (f2, s) in count if f2 == f) or 1.0 for f in fam_n}
    n = len(use)
    cells = defaultdict(lambda: [[0.0] * (HORIZON + 1), [0.0] * (HORIZON + 1), [0.0] * (HORIZON + 1)])
    for r, lab in use:
        f = r.get("root", ROOT_ALL)
        w = (fam_n[f] * shares[r["season"]] / tot_share[f] / count[(f, r["season"])]) if policy else 1.0
        for key in [f] + r["keys"]:
            c = cells[key]
            for j, y in enumerate(lab):
                if y is None:
                    continue
                c[0][j] += w * y
                c[1][j] += w
                c[2][j] += w * w
    out = {}
    for key, (num_, den, sq) in cells.items():
        # Effective sample size per j, so a few heavily weighted rows don't
        # pass for many.
        eff = [(d * d / s) if s else 0.0 for d, s in zip(den, sq)]
        out[key] = {"p": [round(a / d, 4) if d else None for a, d in zip(num_, den)],
                    "n": [round(e, 1) for e in eff]}
    return {"cells": out, "rows": n, "current": current, "before": before}


class ReturnModel:
    def __init__(self, params: dict):
        self.cells = params.get("cells", {})
        self.hurt = HurtServed(params.get("hurt_served"))     # who reads the hurt family (the fit's table)

    def curve(self, state: dict) -> list[float]:
        """P(back by his team's j-th next game), j = 0..HORIZON, monotone."""
        root, keys = cell_root(state), cell_keys(state)
        if root not in self.cells:
            # Parameters fitted before this family existed: the first ladder, from the status.
            root, keys = ROOT_ALL, ladder(state)
        base = self.cells.get(root, {"p": [0.5] * (HORIZON + 1), "n": [0] * (HORIZON + 1)})
        p = [x if x is not None else (p_prev if j else 0.5)
             for j, (x, p_prev) in enumerate(zip(base["p"], [0.5] + base["p"][:-1]))]
        for key in keys:
            c = self.cells.get(key)
            if not c:
                continue
            nxt = []
            for j in range(HORIZON + 1):
                cp, cn = c["p"][j], c["n"][j]
                if cp is None or not cn:
                    nxt.append(p[j])
                else:
                    nxt.append((cp * cn + p[j] * SHRINK) / (cn + SHRINK))
            p = nxt
        # Confirmed IR (Sleeper, live): nobody comes back before the minimum
        # stay of 4 games. Missing games off the report (history) is not proof
        # of IR (10% of those players are back the next game), so no floor there.
        if state["status"] == "IR" and state.get("ir_confirmed"):
            wait = max(0, 4 - state["ir_served"])
            p = [0.0 if j < wait else v for j, v in enumerate(p)]
        out, run = [], 0.0
        for v in p:
            run = max(run, min(1.0, max(0.0, v)))
            out.append(round(run, 4))
        return out


def served_curve(model: ReturnModel, state: dict) -> list[float]:
    """The curve the board counts a player's own later weeks by: the measured one, with one
    exception. A reserve list with no game missed counts 0 in every game the curve covers, as
    before Dec 2026. Its measured curve (model.curve: nothing for four games, then 18% back by
    his team's fourth game after the placement and 53% by the eighth) is right about who comes
    back, but it loses to 0 on
    rest-of-season points, the unit a rule is adopted on: raw MAE 1.48 against 1.30, z -1.5, as a
    board reads these players at game time (310 player-weeks 2021-26; z -2.4 on the 203 who were
    not on the week's report). Most of them score nothing more that season, and absolute error
    rewards saying so (reports/returns.md, "No game missed yet")."""
    if state["status"] == "IR" and state["missed"] == 0:
        return [0.0] * (HORIZON + 1)
    if state["status"] == HURT and state.get("hurt_served"):
        # Hurt in the game just played: the family where it is served for his later weeks, else
        # today's curve for his status (no game missed) with this week's chance from the family.
        today = model.curve({**state, "status": state.get("live_status") or RULED_OUT[0]})
        return hurt_served_curve(model.curve(state), today, state["hurt_served"])
    return model.curve(state)


def hurt_served_curve(family: list[float], today: list[float], served: dict) -> list[float]:
    """The curve a player in the hurt state is counted by, from the two fitted readings and his
    verdicts (HurtServed.flags):
    - later weeks served: the family's curve, whole. Whether its game 0 is this week's number is
      decided where this week's chance is set (Returns.this_week_hurt: served["week"]);
    - this week only: the family's game 0, then today's curve, never under it (week_only_curve)."""
    return list(family) if served.get("later") else week_only_curve(family[0], today)


def week_only_curve(p0: float, later: list[float]) -> list[float]:
    """The curve of a player hurt in the game just played whose THIS week's chance is the hurt
    family's (p0, its game 0) while his later weeks still read today's curve (`later`: Out or
    Doubtful with no game missed, whose game 0 is 0). Joined so the two readings are coherent: he
    can't be less likely to be back by a later game than to play this one, so every later game
    counts max(p0, today's). Only the games where today's curve is still under p0 move (the game
    after this one, as a rule); from there on it is today's curve, unchanged.
    On later-weeks points the join is level with today's curve alone (-0.5%, z -0.9, 2026 z +0.4;
    joining the two by total probability instead is the family in all but name and loses as it
    does: -8.5%, z -4.5; reports/returns.md, "This week's chance")."""
    return [round(p0, 4)] + [round(max(p0, x), 4) for x in later[1:]]


def status_curve(model: ReturnModel, status: str) -> list[float]:
    """The served curve by status alone, with no game missed: what is known of a player no state
    can be built for (waivers.absent_share). `status` is "Out", "Doubtful" or "IR" (a reserve
    list: 0, served_curve)."""
    return served_curve(model, {"status": status, "missed": 0, "ir_served": 0, "ir_confirmed": status == "IR",
                                "pos": "?", "body": "?"})


def by_week(curve: list[float], team_weeks: list[int], start: int, last: int = 17) -> dict[int, float]:
    """Map a per-game curve onto calendar weeks start..last (bye weeks repeat the
    previous value; weeks past the horizon keep the last value)."""
    games = [w for w in team_weeks if w >= start]
    out, j, val = {}, 0, 0.0
    for w in range(start, last + 1):
        if w in games:
            j = games.index(w)
            val = curve[min(j, len(curve) - 1)]
        out[w] = val
    return out


# ---------------------------------------------------------------------------
# Who is the first choice, and what share does the fill-in keep?
# ---------------------------------------------------------------------------
def _mean(vals: list[float]) -> float | None:
    return statistics.mean(vals) if vals else None


def pre_role(games_a: list[dict], state: dict) -> dict:
    """The absent player's share in his last healthy games before the absence."""
    team = state["team"]
    before = [g for g in games_a if g["week"] < state["spell_start"] and g["healthy"] and g["team"] == team][:WINDOW]
    return {"share": _mean([g["share"] for g in before]) or 0.0,
            "carry_share": _mean([g["carry_share"] for g in before]) or 0.0, "games": len(before)}


def split_shares(games_x: list[dict], a_played: set[int], spell: set[int], spell_start: int,
                 team: str | None = None) -> dict:
    """The fill-in's shares in games he played next to the first choice (before
    the absence) and in games he played while the first choice was out."""
    games_x = [g for g in games_x if team is None or g["team"] == team]
    with_g = [g for g in games_x if g["week"] < spell_start and g["week"] in a_played and g["played"]][:WINDOW]
    during = [g for g in games_x if g["week"] in spell and g["played"]][:WINDOW]
    out = {"with_games": len(with_g), "during_games": len(during)}
    for dim in ("share", "carry_share"):
        out[f"with_{dim}"] = _mean([g[dim] for g in with_g])
        out[f"during_{dim}"] = _mean([g[dim] for g in during])
    return out


def opp(pos: str) -> str:
    return DIMS.get(pos, ("share",))[0]


def is_first_choice(pos: str, pre: dict, split: dict) -> bool:
    k = opp(pos)
    if pre["games"] < 2 or pre[k] < derived_keyrole.get("returns.LEAD", LEAD).get(pos, 0.15):
        return False
    w = split[f"with_{k}"]
    return w is None or pre[k] >= w


def is_inflated(pos: str, split: dict) -> bool:
    k = opp(pos)
    d = split[f"during_{k}"]
    if d is None:
        return False
    w = split[f"with_{k}"] or 0.0
    return d - w >= derived_keyrole.get("returns.INFLATED", INFLATED).get(pos, 0.05)


def post_share(params: dict, pos: str, dim: str, split: dict) -> float | None:
    """Expected share once the first choice is back."""
    d = split[f"during_{dim}"]
    if d is None:
        return None
    lam = (params.get("lam") or {}).get(f"{pos}|{dim}", {})
    w = split[f"with_{dim}"]
    if w is None:
        return max(0.0, min(d, d * lam.get("ratio_no_with", 0.5)))
    return max(0.0, min(max(d, w), w + lam.get("lam", 0.3) * (d - w)))


# ---------------------------------------------------------------------------
# Runtime: everything for one player at one week
# ---------------------------------------------------------------------------
def load_params(path: Path | None = None) -> dict | None:
    try:        # PARAMS_PATH read at call time (a private asset: scripts/assets.py; missing reads as None)
        return json.loads(Path(path or PARAMS_PATH).read_text())
    except (OSError, ValueError):
        return None


def team_game_weeks(d, team: str) -> list[int]:
    return sorted(w for (t, w) in d.games if t == team)


def live_statuses(ctx, sleeper_players: dict | None) -> dict:
    """Sleeper's status now for every RB, WR and TE with one, by nflverse id: {gsis: {"status",
    "body"}}, what Returns reads as `live_status`. The one reading for the board's Returns
    (waivers.returns_context) and the matrix's this-week hook (matrix.hurt_this_week)."""
    live = {}
    for sp in (sleeper_players or {}).values():
        if sp.get("position") in SKILL and sp.get("injury_status") and sp.get("team"):
            gsis = ctx.cur.gsis_for(sp)
            if gsis:
                live[gsis] = {"status": sp.get("injury_status"), "body": sp.get("injury_body_part"),
                              "notes": sp.get("injury_notes")}
    return live


class Returns:
    """Return-aware context for one board (one season, one week)."""

    def __init__(self, ctx, params: dict, live_status: dict | None = None):
        """live_status: gsis or Sleeper id -> {"status", "body"} (Sleeper's now)."""
        self.ctx, self.params = ctx, params
        self.d, self.week = ctx.cur, ctx.inp.week
        self.rep = Reports(ctx.inp.injuries)
        self.model = ReturnModel(params)
        self.live = live_status or {}
        # Hurt in the game just played (HURT): only with a fitted family, else today's reading.
        self.hurt_on = ROOT_HURT in self.model.cells
        self.now = getattr(ctx.inp, "now", None) or datetime.now(timezone.utc)
        # Live boards only: who has played this week's game already (published stats for a game
        # that has kicked off). His status now is about his team's NEXT game.
        self.played_now = set()
        locked = set(getattr(ctx, "locked_teams", None) or ())
        if locked and getattr(ctx.inp, "injury_source", None) == "sleeper":
            for r in getattr(ctx.inp, "player_weeks", None) or []:
                if r.get("season_type") == "REG" and int(r["week"]) == self.week and r.get("team") in locked:
                    self.played_now.add((r["player_id"], r["team"]))
            for r in getattr(ctx.inp, "snaps", None) or []:
                if (r.get("game_type") == "REG" and int(r["week"]) == self.week and r.get("team") in locked
                        and num(r.get("offense_pct")) > 0):
                    self.played_now.add((norm_name(r["player"]), r["team"]))
        self._abs = {}
        self._returned = {}     # (gsis, team) -> the absence a player ended by playing this week's game
        self._games = {}
        self.names = {}
        self.pos_of = {}
        for r in self.d.pw:
            self.names[r["player_id"]] = r["player_display_name"]
            self.pos_of[r["player_id"]] = r["position"]

    def games(self, gsis: str, team: str) -> list[dict]:
        key = (gsis, team)
        if key not in self._games:
            self._games[key] = player_games(self.d, gsis, self.names.get(gsis, ""), team, self.week)
        return self._games[key]

    def state(self, gsis: str, team: str) -> dict | None:
        key = (gsis, team)
        if key not in self._abs:
            games, before = self.games(gsis, team), self.week
            if key in self.played_now or (norm_name(self.names.get(gsis, "")), team) in self.played_now:
                # He played this week's game (Strange, Week 12 of 2026: hurt in it, then ruled out):
                # the state is the one going into next week, with no game missed. Without published
                # stats for the game we can't know he played, and the status is read as being about
                # this week's game (a game-day inactive looks the same until then).
                games = [{"week": self.week, "team": team, "played": True, "healthy": True, "snap": None,
                          "row": None, "share": 0.0, "carry_share": 0.0}] + games
                before = self.week + 1
            name, pos = self.names.get(gsis, ""), self.pos_of.get(gsis)
            live = self.live.get(gsis)
            st = absence(games, self.rep, gsis, name, team, before, pos, live,
                         pending=bool(live) and self.pending(team, before), served=self.model.hurt)
            if st:
                st["start"] = before     # the week the curve's game 0 is
            elif before > self.week:
                # He played this week's game and isn't ruled out now. If he went into it absent
                # (1+ games missed), he is back: no absence of his own any more, but the teammates
                # who filled in still carry his share in their recent games (returned()).
                prev = absence(self.games(gsis, team), self.rep, gsis, name, team, self.week, pos)
                if prev and prev["missed"] > 0:
                    self._returned[key] = {**prev, "returned": True, "start": self.week}
            self._abs[key] = st
        return self._abs[key]

    def next_game(self, team: str, before: int) -> int | None:
        """The week of his team's first game from week `before` on (None: none left)."""
        return next((w for w in team_game_weeks(self.d, team) if w >= before), None)

    def pending(self, team: str, before: int) -> bool:
        """The coming game's final report has not ruled on his team yet (report_pending), with the
        hurt family fitted. False without it: the state is then read as before Dec 2026."""
        if not self.hurt_on:
            return False
        nw = self.next_game(team, before)
        kick = (self.d.games.get((team, nw)) or {}).get("kickoff") if nw else None
        slate = {t: g.get("kickoff") for (t, w), g in self.d.games.items() if w == nw} if nw else None
        return report_pending(self.rep, team, nw, self.now, kick, slate)

    def hurt_spot(self, gsis: str | None, team: str | None, played_now: bool = False) -> bool:
        """For a player no state is built for (a QB, a kicker: waivers' fallback by status): is he
        where a receiver would be HURT? He played his team's latest game (published stats: a box-score
        row or snaps; a kicker has no offensive snaps) and the coming game's report has not ruled
        (pending). played_now: he played this week's game (Returns.played_now), so the coming game
        is next week's. The caller checks his status (Out or Doubtful for an injury)."""
        if not gsis or not team or not self.hurt_on:
            return False
        if played_now:
            return self.pending(team, self.week + 1)
        games = self.games(gsis, team)
        if not games:
            return False
        g = games[0]
        if g["team"] != team or not (g["played"] or g["row"] is not None):
            return False
        return self.pending(team, self.week)

    def hurt_served(self, pos: str | None, body: str | None) -> dict | None:
        """{"week", "later"} for his position and injury (HurtServed.flags), None when neither."""
        return self.model.hurt.flags(pos, body_group(body))

    def hurt_curve(self, gsis: str | None, team: str | None, pos: str | None, body: str | None,
                   played_now: bool = False, status: str | None = None,
                   week_chance: float | None = None, notes: str | None = None) -> list[float] | None:
        """The curve of a player with no state of his own (a QB, a kicker, no id match) who is in
        the hurt spot (hurt_spot) and whose position and injury the family is served for
        (hurt_served), by his position and body part as far as the cells go (a kicker reads the
        pooled cell); else None. Game 0 is the game his left-over status is about. Read as a
        receiver's (hurt_served_curve); today's curve is the one by status alone (status_curve),
        what this player's later weeks read without the family. The caller checks the status (Out
        or Doubtful for an injury).
        week_chance: this week's chance as the matrix served it when that is lower than the
        family's game 0 (a QB capped by his starter certainty). A player served for this week only
        is joined to today's curve at THAT chance: his later weeks move no more than keeping the
        chance of being back from falling needs."""
        served = self.hurt_served(pos, body)
        if AV.ruled_long_term(status, body, notes):
            return None                       # ruled long-term by the words: not left over from the game
        if not served or not self.hurt_spot(gsis, team, played_now):
            return None
        family = self.model.curve({"status": HURT, "missed": 0, "ir_served": 0, "pos": pos or "?",
                                   "body": body_group(body)})
        today = status_curve(self.model, status if status in RULED_OUT else RULED_OUT[0])
        if week_chance is not None and not served["later"]:
            family = [min(family[0], week_chance)] + family[1:]
        return hurt_served_curve(family, today, served)

    def this_week_hurt(self, gsis: str | None, team: str | None, pos: str | None, status: str | None = None,
                       body: str | None = None, notes: str | None = None) -> float | None:
        """This week's chance of playing for a player hurt in the game just played (Dec 2026,
        reports/returns.md, "This week's chance"): the family's chance that he plays his team's next
        game (its game 0), when that game is this week's and his position and injury are served
        for this week (HurtServed.week: the fit's table, on calibration). The same state as his
        later weeks, read through the same functions: an RB, WR or TE by his own state
        (Returns.state: HURT, from Sleeper's status in self.live), anyone else by the fallback
        (hurt_curve, as waivers.hurt_fallback: Out or Doubtful for an injury). None otherwise: no
        family, not in the state, not served this week, or his team's next game after his last one
        is not this week's (he has played this week's game, or the week asked for is a later one).
        Graded as a probability, game 0, 2021-26 rolling origin (returns_fit.py hurt-now)."""
        if not self.hurt_on or not gsis or not team:
            return None
        if pos in SKILL:
            st = self.state(gsis, team)
            if not st or st["status"] != HURT or not st["hurt_served"]["week"]:
                return None
            last = st["last_played"]
            curve = served_curve(self.model, st)
        else:
            s = (status or "").split(" (")[0].strip()
            if s not in RULED_OUT or (body and not is_injury(body)) or not (self.hurt_served(pos, body) or {}).get("week"):
                return None
            curve = self.hurt_curve(gsis, team, pos, body, status=s, notes=notes)
            games = self.games(gsis, team)
            last = games[0]["week"] if games else None
        # Game 0 is his team's first game after his last one: this week's, or not at all (a bye this
        # week, he has played this week's game, or the rows are next week's while this one is unplayed).
        if not curve or last is None or self.next_game(team, last + 1) != self.week:
            return None
        return curve[0]

    def returned(self, gsis: str, team: str) -> dict | None:
        """The absence he ended by playing this week's game (live boards, after his game), else
        None. Until this week's game is in the role windows, a fill-in's share is still the one
        he had without him: it falls as after any return, with the return now certain."""
        self.state(gsis, team)
        return self._returned.get((gsis, team))

    def back_by_week(self, state: dict, team: str) -> dict[int, float]:
        """P(back by each week from this one on). A week he has already played counts 1."""
        if state.get("returned"):
            return {w: 1.0 for w in range(self.week, 18)}
        start = state.get("start", self.week)
        out = by_week(served_curve(self.model, state), team_game_weeks(self.d, team), start)
        out.update({w: 1.0 for w in range(self.week, start)})
        return out

    def teammates(self, team: str, pos: str) -> list[str]:
        seen = set()
        for (t, w), rows in self.d.by_team_week.items():
            if t == team:
                seen.update(r["player_id"] for r in rows if r["position"] == pos)
        return sorted(seen)

    def absent_leaders(self, gsis: str | None, team: str, pos: str) -> list[dict]:
        """Absent first choices whose absence inflates this player's role."""
        if pos not in SKILL or not gsis:
            return []
        gx = self.games(gsis, team)
        out = []
        for a in self.teammates(team, pos):
            if a == gsis:
                continue
            st = self.state(a, team) or self.returned(a, team)
            if not st:
                continue
            ga = self.games(a, team)
            pre = pre_role(ga, st)
            a_played = {g["week"] for g in ga if g["played"]}
            split = split_shares(gx, a_played, set(st["missed_weeks"]), st["spell_start"], team)
            if not (is_first_choice(pos, pre, split) and is_inflated(pos, split)):
                continue
            post = {dim: post_share(self.params, pos, dim, split) for dim in DIMS[pos]}
            out.append({"gsis": a, "name": self.names.get(a, a), "state": st, "pre": pre, "split": split,
                        "post": post, "p_back": self.back_by_week(st, team)})
        return out

    def adjust(self, prof: dict, k: float = 1.0) -> dict | None:
        """Return-aware rest of season for a skill player: his share shrinks as
        absent first choices come back; if he is the absent one, each week counts
        by his chance of being back. None when nothing applies."""
        if not prof or prof["pos"] not in SKILL or not prof.get("gsis"):
            return None
        team, pos, gsis = prof["team"], prof["pos"], prof["gsis"]
        own = self.state(gsis, team)
        leaders = [] if own else self.absent_leaders(gsis, team, pos)
        if not own and not leaders:
            return None
        weekly, factors = {}, {}
        own_p = self.back_by_week(own, team) if own else None
        r = prof["role"]
        for w in range(self.week, 18):
            sh = {"share": r["share"], "carry_share": r["carry_share"]}
            for L in leaders:
                p = L["p_back"].get(w, 0.0)
                for dim in DIMS[pos]:
                    dur, post = L["split"][f"during_{dim}"], L["post"][dim]
                    if not dur or post is None:
                        continue
                    if FORM == "mix":   # (1 - P) x share now + P x share after his return
                        sh[dim] = (1.0 - p) * sh[dim] + p * min(sh[dim], post)
                    else:               # share now x (1 - P x (1 - after/during))
                        sh[dim] *= 1.0 - p * (1.0 - min(1.0, post / dur))
            f = {dim: (sh[dim] / r[dim] if r[dim] else 1.0) for dim in sh}
            prof_w = {**prof, "role": {**r, **sh}}
            x = self.ctx.skill_week(prof_w, w)
            if x is None:
                weekly[w] = None
                continue
            v = x["exp_pts"] * k
            if own_p is not None:
                v *= own_p.get(w, 0.0)
            weekly[w] = v
            factors[w] = round(f[opp(pos)], 3)
        out = self.ctx.ros(weekly)
        out["weekly"] = {w: (None if v is None else round(v, 1)) for w, v in weekly.items()}
        out["share_factor"] = factors
        out["own"] = own and {**own, "p_back": own_p, "curve": served_curve(self.model, own),
                              "games": [w for w in team_game_weeks(self.d, team) if w >= own.get("start", self.week)]}
        out["leaders"] = leaders
        return out


BODY_WORDS = {"soft": "soft tissue", "upper": "upper body", "trunk": "back or torso", "unknown": "injury",
              "other": "injury"}


def body_words(group: str | None, text: str | None = None) -> str:
    """The injury in words for a card: the body part as the source names it ("Chest" -> "chest",
    "Knee - MCL" -> "knee - MCL"), else its group in words ("soft tissue"), else "injury"."""
    t = " ".join(w if w.isupper() and len(w) > 1 else w.lower() for w in (text or "").split())
    return t or BODY_WORDS.get(group, group or "injury")


def hurt_text(st: dict, curve: list[float], games: list[int], now: str | None = None,
              cautious: bool = False) -> str:
    """What is known about a player hurt in the game just played, before the week's report rules:
    what happened, his chance in his team's next game and one later-week number, in two sentences
    within the cap (model.SAY_MAX), e.g. "Hurt in Week 12 (concussion), not ruled on yet: 46% to play
    Week 13. 68% back by Week 14" (game 0 is next week when he has played this week's game). The
    chances are per cents in the page's one wording (model.to_play, model.back_by), the numbers his
    card, Coming weeks and Future lineups show.
    cautious: his later weeks are not the family's but today's slower curve, never under this
    week's chance (week_only_curve). The words are the same; the later number is the one used.
    now: the curve's first game is this week, whose number is our mean x the matrix's chance of
    playing from today's status (Sleeper's left-over Out: 0), not the curve. Then the text gives no
    chance for this week that the number doesn't use (review, 1 Dec 2026): "...: counts as Out in
    Week 13. 68% back by Week 14".
    A long injury word gives way before any number: the source's words, then the body group's, then
    none (say_fit)."""
    bodies = list(dict.fromkeys((body_words(st.get("body"), st.get("body_text")), body_words(st.get("body")), "")))
    g0 = f"Week {games[0]}" if games else "the next game"
    g1 = games[1] if len(games) > 1 else "the game after"
    if len(curve) < 2:
        tail = "."
    elif now:
        tail = f": counts as {now} in {g0}. {back_by(curve[1], g1)}."
    else:
        tail = f": {to_play(curve[0], games[0] if games else None)}. {back_by(curve[1], g1)}."
    return say_fit(*(f"Hurt in Week {st['last_played']}" + (f" ({b})" if b else "") + ", not ruled on yet" + tail
                     for b in bodies))


def last_name(name: str) -> str:
    parts = [x for x in (name or "").split() if x.rstrip(".").lower() not in ("jr", "sr", "ii", "iii", "iv", "v")]
    return parts[-1] if parts else name


STATUS_WORDS = {"Out": "out", "Doubtful": "doubtful", "IR": "on IR"}


def note(name: str, adj: dict, pos: str, first_week: int) -> str | None:
    """A card's note about an absence, in two sentences within the cap (model.SAY_MAX), each number
    once and every chance in the page's one wording (model.back_by, model.to_play):
    - his own: "Absent: Out (ankle), missed 2 games. 69% back by Week 15, 87% by Week 17." The weeks
      are the first two, in order, of: the first week he is likelier back than not, the first playoff
      week, Week 17. No sentence about how his value is counted (that is in How this works).
    - hurt in the game just played: hurt_text.
    - a teammate's: "Role inflated: Washington out, 67% back by Week 15. Target share 20% falls to
      ~11% when he returns." One week (the first playoff week, or two weeks on once it is near; Week 17
      when he can't be back by then), then whose share falls: this card's. Two or more teammates out: the one whose return costs him the
      most share, then "and 1 more"."""
    po = PLAYOFF_WEEKS[0]
    if adj.get("own") and adj["own"]["status"] == HURT:
        return hurt_text(adj["own"], adj["own"].get("curve") or [], adj["own"].get("games") or [],
                         adj["own"].get("now"), not (adj["own"].get("hurt_served") or {"later": True})["later"])
    if adj.get("own"):
        st, p = adj["own"], adj["own"]["p_back"]
        body = body_words(st.get("body"), st.get("body_text"))
        if st["status"] == "IR" and st["missed"] == 0:
            return (f"Ruled out: on a reserve list ({body}), no game missed yet; four games out at least. "
                    f"His later weeks count 0.")
        half = next((w for w in sorted(p) if w >= st.get("start", 0) and p[w] >= 0.5), None)
        weeks = sorted({w for w in (half, po, 17) if w and w >= first_week})[:2] or [17]
        nums = back_by(p.get(weeks[0], 0), weeks[0]) + "".join(f", {pct(p.get(w, 0))} by Week {w}" for w in weeks[1:])
        what = "on a reserve list" if st["status"] == "IR" else st["status"]
        heads = [(f"Ruled out: {what}{b}, no game missed yet" if st["missed"] == 0 else
                  f"Absent: {st['status']}{b}, missed {st['missed']} game{'s' * (st['missed'] != 1)}")
                 for b in dict.fromkeys((f" ({body})", ""))]
        return say_fit(*(f"{h}. {nums}." for h in heads))
    k = opp(pos)
    fall = lambda L: (L["split"][f"during_{k}"] or 0) - (L["post"][k] or 0)   # noqa: E731
    leaders = sorted(adj.get("leaders", []), key=fall, reverse=True)       # the bigger one first; ties keep their order
    if not leaders:
        return None
    L = leaders[0]
    st, p = L["state"], L["p_back"]
    # His last name, unless it is this card's own ("Washington out" on a Washington's card).
    who = L["name"] if last_name(L["name"]) == last_name(name) else last_name(L["name"])
    share = (f"{'Carry' if k == 'carry_share' else 'Target'} share {round(100 * (L['split'][f'during_{k}'] or 0))}% "
             f"→ ~{round(100 * (L['post'][k] or 0))}%")
    more = f", and {len(leaders) - 1} more" if len(leaders) > 1 else ""
    if st.get("returned"):
        forms = [f"Role inflated: {who} is back (played Week {st['start']}){m}. {share} with him." for m in (more, "")]
    else:
        wk = max(po, min(first_week + 2, 17))
        if round(100 * p.get(wk, 0)) == 0:      # he can't be back by then (a reserve list): the last week says more
            wk = 17
        out = STATUS_WORDS.get(st["status"], f"out ({st['status']})")
        forms = [f"Role inflated: {who} {out}, {back_by(p.get(wk, 0), wk)}{m}. {share} when he returns."
                 for m in (more, "")]
    return say_fit(*dict.fromkeys(forms))
