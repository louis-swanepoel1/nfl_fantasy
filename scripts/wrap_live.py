"""The Wrap during the week under way (owner, 7 Dec 2026: "The Wrap is about the week under way,
and shows what hit"). Build side of the redesign; the page reads board["wrap"]["live"].

From the week's first kickoff the Wrap's week is that week (build_board.wrap_week). The finished
week's review (wrap.py: experiments, challengers, scorecard) stays reachable as wrap["prev"].

Per player, everything is against what we published before his kickoff (point-in-time or
nothing): the board's locked numbers, which are the prediction ledger's entry (model.use_published)
or the pre-kickoff recompute (matrix.live_pregame). His points are Sleeper's live matchup points
(league scoring); his stat line is Sleeper's weekly stats (the nflverse box score lags a day).

Pure functions, standard library only; `from_board` is the one adapter from a built board.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import lineup as LU
from actuals import score
import gameclock as GC
import status as AV
from sources import ET, SAST, kickoff_utc, nflverse_team

WINDOW_SPAN = timedelta(minutes=45)            # kickoffs this close (same ET day) share a window
STATES = ("final", "live", "to come")

# The stats shown per position, in page order. Sleeper stat keys are read by line().
STATS = {
    "QB": ("snap", "pass_att", "pass_yd", "pass_td", "pass_int", "rush_yd"),
    "RB": ("snap", "car", "tgt", "rec", "yds", "td"),
    "WR": ("snap", "tgt", "rec", "car", "yds", "td"),
    "TE": ("snap", "tgt", "rec", "car", "yds", "td"),
    "K": ("fga", "fgm", "xpm"),
    "DEF": ("sack", "int", "fum_rec", "pts_allow"),
}
# key -> (label, noun for the driver line, fmt)
LABELS = {
    "snap": ("Snaps", "of snaps", "pct"), "tgt": ("Targets", "targets", "n0"), "rec": ("Receptions", "catches", "n0"),
    "car": ("Carries", "carries", "n0"), "yds": ("Yards", "yards", "n0"), "td": ("TDs", "TDs", "n0"),
    "pass_att": ("Passes", "passes", "n0"), "pass_yd": ("Pass yards", "passing yards", "n0"),
    "pass_td": ("Pass TDs", "passing TDs", "n0"), "pass_int": ("INTs", "interceptions", "n0"),
    "rush_yd": ("Rush yards", "rushing yards", "n0"),
    "fga": ("Kicks tried", "field-goal tries", "n0"), "fgm": ("Field goals", "field goals", "n0"),
    "xpm": ("Extra points", "extra points", "n0"),
    "sack": ("Sacks", "sacks", "n0"), "int": ("Interceptions", "interceptions", "n0"), "fum_rec": ("Fumbles", "fumbles recovered", "n0"),
    "pts_allow": ("Points allowed", "points allowed", "n0"),
}
# wrap.review's tolerances, extended to every stat shown: a gap counts once |got - expected| reaches this.
TOL = {
    "snap": lambda e: 0.10, "tgt": lambda e: max(2.0, 0.3 * e), "rec": lambda e: max(2.0, 0.3 * e),
    "car": lambda e: max(3.0, 0.3 * e), "yds": lambda e: max(20.0, 0.3 * e), "td": lambda e: 1.0,
    "pass_att": lambda e: max(6.0, 0.2 * e), "pass_yd": lambda e: 40.0, "pass_td": lambda e: 1.0,
    "pass_int": lambda e: 1.0, "rush_yd": lambda e: 15.0,
    "fga": lambda e: 1.5, "fgm": lambda e: 1.0, "xpm": lambda e: 1.5,
    "sack": lambda e: 1.5, "int": lambda e: 1.0, "fum_rec": lambda e: 1.0, "pts_allow": lambda e: 7.0,
}
HURT_SHARE = 0.5      # in-game injury: under half his expected snap share ...
HURT_MIN_EXP = 0.3    # ... when he was expected to play 30%+ of snaps, and listed now
NEAR_MISS = 3.0       # a points miss this big picks a driver that moved points the same way
# What hit publishes a stat only when enough players have it, or when one miss drove the result
# (culture rule, 8 Dec 2026: only the few stats that changed the result). A miss "drove" it when it is
# that player's driver and its gap in fantasy points (`impact`) is this big.
WHAT_HIT_MIN_N = 3
DRIVE_IMPACT = 6.0
# The roll: the week's review (wrap.py) counts as ready once this share of my starters has a player review
# (the nflverse box score lags about a day, so a review built on Tuesday can be empty).
REVIEW_MIN_SHARE = 0.5
SETTLE = GC.GAME_LENGTH    # build_board's roll: the board moves to the next week one game length after the last kickoff


# ---------------------------------------------------------------------------
# Stat lines
# ---------------------------------------------------------------------------
def _f(raw: dict, k: str) -> float:
    v = (raw or {}).get(k)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def line(raw: dict | None) -> dict:
    """Sleeper's weekly stat line (rec_tgt, rush_att, off_snp, ...) in the Wrap's keys."""
    raw = raw or {}
    g = lambda k: _f(raw, k)  # noqa: E731
    out = {"snp": g("off_snp"), "tm_snp": g("tm_off_snp"), "tgt": g("rec_tgt"), "rec": g("rec"),
           "car": g("rush_att"), "rec_yd": g("rec_yd"), "rush_yd": g("rush_yd"),
           "yds": g("rec_yd") + g("rush_yd"), "td": g("rec_td") + g("rush_td"),
           "pass_att": g("pass_att"), "pass_yd": g("pass_yd"), "pass_td": g("pass_td"), "pass_int": g("pass_int"),
           "fga": g("fga"), "fgm": g("fgm"), "xpm": g("xpm"),
           "sack": g("sack"), "int": g("int"), "fum_rec": g("fum_rec"),
           "pts_allow": g("pts_allow")}
    out["snap"] = out["snp"] / out["tm_snp"] if out["tm_snp"] else None
    return out


def took_part(raw: dict | None, pos: str | None) -> bool:
    """Played this game: games played or offensive snaps (actuals.played); a kicker or defense
    by its kicking or points-allowed line."""
    raw = raw or {}
    if raw.get("gp") or raw.get("off_snp"):
        return True
    if pos == "K":
        return bool(raw.get("fga") or raw.get("xpa"))
    if pos == "DEF":
        return "pts_allow" in raw
    return False


def priors(lines: list[dict]) -> dict:
    """Season sums and games over his earlier games (lines already in the Wrap's keys)."""
    tot = {}
    for ln in lines:
        for k, v in ln.items():
            if isinstance(v, (int, float)) and k != "snap":
                tot[k] = tot.get(k, 0.0) + v
    tot["games"] = len(lines)
    return tot


def _per_game(pr: dict, k: str) -> float | None:
    return pr[k] / pr["games"] if pr.get("games") else None


def expected(pos: str | None, vol: dict | None, pr: dict) -> dict:
    """What we expected of each stat, known before kickoff: our model's volume (vol: snap share last
    4 healthy games, expected targets, expected carries, touchdowns a game) and his own rates over
    this season's earlier games (catch rate, yards per target and per carry); a stat with neither
    reads his per-game average."""
    vol = vol or {}
    g = lambda k: _per_game(pr, k)  # noqa: E731
    out = {}
    share = (pr.get("snp", 0) / pr["tm_snp"]) if pr.get("tm_snp") else None
    out["snap"] = vol.get("snap") if vol.get("snap") is not None else share
    if pos in ("RB", "WR", "TE"):
        xt = vol.get("tgt") if vol.get("tgt") is not None else g("tgt")
        xc = vol.get("car") if vol.get("car") is not None else g("car")
        out["tgt"], out["car"] = xt, xc
        catch = pr["rec"] / pr["tgt"] if pr.get("tgt", 0) >= 5 else None
        out["rec"] = xt * catch if (xt is not None and catch is not None) else g("rec")
        ypt = pr["rec_yd"] / pr["tgt"] if pr.get("tgt") else None
        ypc = pr["rush_yd"] / pr["car"] if pr.get("car") else None
        if xt is not None and ypt is not None:
            out["yds"] = xt * ypt + ((xc or 0.0) * ypc if ypc is not None else 0.0)
        else:
            out["yds"] = g("yds")
        out["td"] = vol.get("td") if vol.get("td") is not None else g("td")
    else:
        for k in STATS.get(pos or "", ()):
            if k != "snap":
                out[k] = g(k)
    return out


def units(pos: str | None, pr: dict, scoring: dict, healthy: float | None) -> dict:
    """Fantasy points one more of each stat is worth (league scoring, his own rates): how much a gap
    moved his points, so the driver is the stat that moved them most."""
    s = scoring or {}
    rec_pts = s.get("rec", 1.0) + (s.get("bonus_rec_te", 0.0) if pos == "TE" else 0.0)
    ppt = ((pr.get("rec", 0) * rec_pts + pr.get("rec_yd", 0) * s.get("rec_yd", 0.1)) / pr["tgt"]
           if pr.get("tgt") else 1.6)
    ppc = pr["rush_yd"] / pr["car"] * s.get("rush_yd", 0.1) if pr.get("car") else 0.45
    ppa = ((pr.get("pass_yd", 0) * s.get("pass_yd", 0.04) + pr.get("pass_td", 0) * s.get("pass_td", 4.0)
            + pr.get("pass_int", 0) * s.get("pass_int", -1.0)) / pr["pass_att"]) if pr.get("pass_att") else 0.45
    return {"snap": healthy or 0.0, "tgt": ppt, "rec": rec_pts, "car": ppc, "yds": s.get("rec_yd", 0.1),
            "td": s.get("rec_td", 6.0), "pass_att": ppa, "pass_yd": s.get("pass_yd", 0.04),
            "pass_td": s.get("pass_td", 4.0), "pass_int": s.get("pass_int", -1.0), "rush_yd": s.get("rush_yd", 0.1),
            "fga": 0.0, "fgm": 3.5, "xpm": s.get("xpm", 1.0), "sack": s.get("sack", 1.0), "int": s.get("int", 2.0),
            "fum_rec": s.get("fum_rec", 2.0), "pts_allow": -0.25}


def checks(pos: str | None, ln: dict, exp: dict, unit: dict) -> list[dict]:
    """Got against expected, stat by stat: {k, label, exp, act, fmt, gap: up|down|None, impact}.
    impact = the gap in fantasy points (units); snaps as a share of his expected share."""
    out = []
    for k in STATS.get(pos or "", ()):
        e, a = exp.get(k), ln.get(k)
        if e is None or a is None:
            continue
        if k == "car" and pos in ("WR", "TE") and e < 1 and not a:
            continue      # a receiver's carries only when he has some, or was expected to
        d = a - e
        tol = TOL[k](abs(e))
        gap = "up" if d >= tol - 1e-9 else "down" if d <= -tol + 1e-9 else None
        impact = (d / e * unit.get("snap", 0.0) if e else 0.0) if k == "snap" else d * unit.get(k, 0.0)
        label, _, fmt = LABELS[k]
        out.append({"k": k, "label": label, "exp": round(e, 3 if fmt == "pct" else 1),
                    "act": round(a, 3 if fmt == "pct" else 1), "fmt": fmt, "gap": gap, "impact": round(impact, 1)})
    return out


# ---------------------------------------------------------------------------
# The verdict and the driver
# ---------------------------------------------------------------------------
def range_for(rng: dict | None, played: bool) -> dict | None:
    """The range to judge him on: if he played and was in doubt, the range if he plays (sim's
    "plays"); otherwise the published range."""
    if not rng:
        return None
    return rng.get("plays") if played and rng.get("plays") else rng


def verdict(pts: float | None, rng: dict | None) -> str | None:
    """Final points against the pre-kickoff range: "over" above the ceiling (p90), "under" below the
    floor (p10), else "hit". None without a range or points."""
    if pts is None or not rng or rng.get("p10") is None or rng.get("p90") is None:
        return None
    if pts > rng["p90"]:
        return "over"
    if pts < rng["p10"]:
        return "under"
    return "hit"


def band(pts: float | None, rng: dict | None) -> str | None:
    """Inside the range: "middle" in the middle half (p25-p75), else "edge"."""
    if verdict(pts, rng) != "hit":
        return None
    lo, hi = rng.get("p25"), rng.get("p75")
    return "middle" if lo is not None and hi is not None and lo <= pts <= hi else "edge"


def hurt_in_game(ln: dict, exp_snap: float | None, played: bool, status_now: str | None) -> bool:
    """Left the game hurt, as the data shows it: he played, took under half his expected snap share
    (expected 30%+), and is listed now (any status but healthy)."""
    if not played or ln.get("snap") is None or not exp_snap or exp_snap < HURT_MIN_EXP:
        return False
    return ln["snap"] < HURT_SHARE * exp_snap and not AV.is_healthy(status_now)


def _fmt(v: float, fmt: str) -> str:
    return f"{v:.0%}" if fmt == "pct" else f"{v:.0f}" if abs(v - round(v)) < 0.05 else f"{v:.1f}"


def driver(cks: list[dict], pts: float | None, pre: float | None, hurt: bool = False,
           ln: dict | None = None, status_now: str | None = None) -> dict | None:
    """The stat that drove his week: of the stats with a clear gap, the one that moved his points
    most; when he missed his number by NEAR_MISS+, one that moved them the same way if any. Hurt in
    the game: his snaps, with the injury as the reason. None when every stat was about as expected."""
    if hurt and ln is not None:
        snp = int(ln.get("snp") or 0)
        sh = ln.get("snap")
        listed = AV.norm(status_now) or "injured"
        return {"k": "snap", "label": f"{snp} snaps", "gap": "down", "reason": "hurt",
                "why": f"Left the game hurt after {snp} snaps ({sh:.0%} of the team's); listed {listed} now. "
                       f"Not knowable before kickoff."}
    cands = [c for c in cks if c["gap"]]
    if not cands:
        return None
    miss = None if (pts is None or pre is None) else pts - pre
    if miss is not None and abs(miss) >= NEAR_MISS:
        same = [c for c in cands if c["impact"] * miss > 0]
        cands = same or cands
    c = max(cands, key=lambda c: (abs(c["impact"]), abs(c["act"] - c["exp"])))
    _, noun, fmt = LABELS[c["k"]]
    act, exp = _fmt(c["act"], fmt), _fmt(c["exp"], fmt)
    if c["k"] == "snap":
        label, why = f"{act} {noun}", f"Played {act} of snaps against the {exp} we expected."
    else:
        word = noun[:-1] if c["act"] == 1 and noun.endswith("s") and c["k"] != "yds" else noun
        label, why = f"{act} {word}", f"{act} {word} against the {exp} we expected."
    return {"k": c["k"], "label": label, "gap": c["gap"], "reason": "stat", "why": why}


# ---------------------------------------------------------------------------
# Windows and states
# ---------------------------------------------------------------------------
def state(ko: datetime | None, now: datetime, confirmed: bool | None = None) -> str | None:
    st = GC.state(ko, now, confirmed)      # the one game clock (week timing audit J8), confirmed final
    return "to come" if st == GC.UPCOMING else st


def window_name(ko: datetime) -> str:
    et = ko.astimezone(ET)
    h = et.hour + et.minute / 60
    if et.month == 12 and et.day == 25:
        return "Christmas"
    day = et.strftime("%a")
    if day == "Sun":
        return "Morning game" if h < 12 else "Early games" if h < 15 else "Late games" if h < 19 else "Sunday night"
    return {"Mon": "Monday night", "Thu": "Thursday night", "Sat": "Saturday", "Fri": "Friday"}.get(day, et.strftime("%A"))


def windows_of(kickoffs: list[datetime]) -> dict[datetime, datetime]:
    """{kickoff: its window's first kickoff}: kickoffs on the same ET day within WINDOW_SPAN of the
    window's first share it (the 16:05 and 16:25 ET games are one window)."""
    out, start = {}, None
    for ko in sorted(set(kickoffs)):
        if start is None or ko - start > WINDOW_SPAN or ko.astimezone(ET).date() != start.astimezone(ET).date():
            start = ko
        out[ko] = start
    return out


def _iso(dt: datetime | None) -> str | None:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def _sum_state(states) -> str:
    st = set(states)
    if not st or st == {"final"}:
        return "final"
    return "to come" if st == {"to come"} else "live"


# ---------------------------------------------------------------------------
# Lineup calls: my lineup against the one we suggested
# ---------------------------------------------------------------------------
def lineup_calls(slots: list[str], starters: list, roster: list, pos: dict, suggested: dict,
                 pts: dict, states: dict, names: dict) -> dict:
    """Each change from our suggestion, paired by slot: the player started instead of ours, and the
    points it gained (+) or lost (-). suggested: {pid: "start" | "bench"}, as published before his
    kickoff (unknown players are left out: no call is claimed without a record)."""
    started = [p for p in starters if p and p != "0"]
    slot_of = {p: slots[i] for i, p in enumerate(starters) if p and p != "0" and i < len(slots)}
    ours_benched = [p for p in roster if p not in started and suggested.get(p) == "start"]
    mine_only = [p for p in started if suggested.get(p) == "bench"]
    changes = []
    for s in mine_only:
        sl = slot_of.get(s)
        fits = [b for b in ours_benched if sl and LU.can_start(pos.get(b), sl)]
        fits.sort(key=lambda b: (pos.get(b) != pos.get(s),))
        b = fits[0] if fits else None
        if b:
            ours_benched.remove(b)
        st = _sum_state([states.get(s) or "final"] + ([states.get(b) or "final"] if b else []))
        gain = round((pts.get(s) or 0.0) - ((pts.get(b) or 0.0) if b else 0.0), 2) if b else None
        changes.append({"slot": sl, "started": s, "started_name": names.get(s), "started_pts": pts.get(s),
                        "instead_of": b, "instead_of_name": names.get(b) if b else None,
                        "instead_of_pts": pts.get(b) if b else None, "gain": gain, "state": st})
    for b in ours_benched:     # ours, on the bench, with nobody of mine named against him
        changes.append({"slot": None, "started": None, "started_name": None, "started_pts": None,
                        "instead_of": b, "instead_of_name": names.get(b), "instead_of_pts": pts.get(b),
                        "gain": None, "state": states.get(b) or "final"})
    yours = round(sum(pts.get(p) or 0.0 for p in started), 2)
    net = round(sum(c["gain"] for c in changes if c["gain"] is not None), 2)
    known = sum(1 for p in started if suggested.get(p) in ("start", "bench"))
    return {"yours": yours, "ours": round(yours - net, 2), "net": net, "changes": changes,
            "followed": not changes, "known": known, "starters": len(started)}


# ---------------------------------------------------------------------------
# The block
# ---------------------------------------------------------------------------
def _exp_of(v: dict | None) -> float | None:
    """Expected points for a sum (CLAUDE.md: sums use the mean): mean if he plays x chance of playing."""
    if not v:
        return None
    mean = v.get("mean_pts", v.get("mean"))
    pp = v.get("p_play")
    if mean is not None and pp is not None:
        return round(float(mean) * float(pp), 2)
    x = v.get("exp_pts", v.get("value"))
    return None if x is None else float(x)


def build(*, week: int, season: int, now: datetime, slots: list[str], mine: dict, theirs: dict | None,
          players: list[dict], others: dict, lines: dict, prior_lines: dict, kickoffs: dict, scoring: dict,
          league: list[dict] | None = None, names: dict | None = None, pregame_matchup: dict | None = None,
          live_matchup: dict | None = None, confirm: dict | None = None) -> dict:
    """The live Wrap for one team.

    mine / theirs: {"roster_id", "name", "starters": [pid], "players": [pid], "points": {pid: pts}}
      (Sleeper's matchup; theirs None without an opponent).
    players: my roster's board rows (id, name, pos, team, range, exp_pts, mean_pts, healthy_pts, p_play,
      injury.status, suggested_pre: "start"|"bench"|None, vol: expected volume, pregame source).
    others: {pid: {"name", "pos", "team", "mean_pts"/"mean", "p_play"}} for the opponent's starters.
    lines: {pid: Sleeper stat dict} this week; prior_lines: {pid: [Sleeper stat dicts, earlier weeks]}.
    kickoffs: {nflverse team: kickoff (UTC datetime)} this week.
    confirm: {nflverse team: gameclock confirmation} (gameclock.team_confirmations); None: the clock.
    league: every roster's {"roster_id", "points", "starters"} (Sleeper matchups), for the median.
    """
    names = names or {}
    confirm = confirm or {}
    ko_list = list(kickoffs.values())
    win_of = windows_of(ko_list)

    def ko_of(team):
        return kickoffs.get(team) if team else None

    def win_key(ko):
        return _iso(win_of.get(ko)) if ko else None

    rows, pts_mine, states, pos_of, name_of, sugg = [], mine.get("points") or {}, {}, {}, {}, {}
    starters = [p for p in mine.get("starters") or [] if p and p != "0"]
    slot_of = {p: slots[i] for i, p in enumerate(mine.get("starters") or []) if p and p != "0" and i < len(slots)}
    for p in players:
        pid = p["id"]
        ko = ko_of(p.get("team"))
        st = "bye" if p.get("bye") or ko is None else state(ko, now, confirm.get(p.get("team")))
        states[pid], pos_of[pid], name_of[pid] = st, p.get("pos"), p.get("name")
        sugg[pid] = p.get("suggested_pre")
        raw = lines.get(pid)
        ln = line(raw)
        # Without any stat lines (fetch failed) we can't say who played: unknown, not "didn't play".
        played = took_part(raw, p.get("pos")) if lines else None
        pr = priors([line(x) for x in prior_lines.get(pid) or [] if took_part(x, p.get("pos"))])
        exp = expected(p.get("pos"), p.get("vol"), pr)
        pts = pts_mine.get(pid)
        if pts is None and raw is not None:      # no matchup entry: his stat line on league scoring
            pts = score(raw, scoring or {})
        pts = None if (pts is None or st not in ("live", "final")) else round(float(pts), 2)
        rng = p.get("range")
        judge = range_for(rng, played)
        pre = p.get("exp_pts")
        healthy = p.get("healthy_pts")
        cks = checks(p.get("pos"), ln, exp, units(p.get("pos"), pr, scoring, healthy)) if (played and st in ("live", "final")) else []
        status_now = (p.get("injury") or {}).get("status")
        hurt = st in ("live", "final") and hurt_in_game(ln, exp.get("snap"), played, status_now)
        drv = driver(cks, pts, healthy if played and healthy is not None else pre, hurt, ln, status_now) if cks or hurt else None
        # A starter who didn't play gets no verdict: he is "Didn't play", not in or out of range.
        v = verdict(pts, judge) if st == "final" and played is not False else None
        rows.append({
            "id": pid, "name": p.get("name"), "pos": p.get("pos"), "team": p.get("team"),
            "started": pid in starters, "slot": slot_of.get(pid, "BN"),
            "state": st, "kickoff_utc": _iso(ko), "window": win_key(ko),
            "pts": pts, "played": played if st in ("live", "final") else None,
            "pre": {"exp_pts": pre, "healthy_pts": healthy, "mean_pts": p.get("mean_pts"), "p_play": p.get("p_play"),
                    "range": rng, "suggested": sugg[pid], "source": p.get("pregame_source")},
            "verdict": v, "band": band(pts, judge) if v else None,
            "hurt": hurt, "driver": drv, "stats": cks,
        })
    exp_mine = {p["id"]: _exp_of(p) for p in players}

    # ---- running score by kickoff window ---------------------------------------------------
    their_rows = []
    if theirs:
        tp = theirs.get("points") or {}
        for pid in [p for p in theirs.get("starters") or [] if p and p != "0"]:
            o = others.get(pid) or {}
            ko = ko_of(o.get("team"))
            st = "bye" if ko is None else state(ko, now, confirm.get(o.get("team")))
            pts = tp.get(pid)
            their_rows.append({"id": pid, "name": o.get("name") or names.get(pid) or pid, "pos": o.get("pos"),
                               "team": o.get("team"), "state": st, "window": win_key(ko), "kickoff_utc": _iso(ko),
                               "pts": None if pts is None else round(float(pts), 2), "exp": _exp_of(o)})
    wins = {}
    for k in sorted({w for w in win_of.values()}):
        wins[_iso(k)] = {"key": _iso(k), "label": k.astimezone(SAST).strftime("%a %H:%M"), "name": window_name(k),
                         "kickoff_utc": _iso(k), "me": 0.0, "them": 0.0, "me_exp": 0.0, "them_exp": 0.0,
                         "mine": [], "theirs": [], "_st": []}
    for r in rows:
        if r["started"] and r["window"] in wins:
            w = wins[r["window"]]
            w["me"] += r["pts"] or 0.0
            w["me_exp"] += exp_mine.get(r["id"]) or 0.0
            w["mine"].append(r["id"])
            w["_st"].append(r["state"])
    for r in their_rows:
        if r["window"] in wins:
            w = wins[r["window"]]
            w["them"] += r["pts"] or 0.0
            w["them_exp"] += r["exp"] or 0.0
            w["theirs"].append(r["id"])
            w["_st"].append(r["state"])
    windows, cm, ct, ce, cte = [], 0.0, 0.0, 0.0, 0.0
    for k in sorted(wins):
        w = wins[k]
        if not w["mine"] and not w["theirs"]:
            continue
        w["state"] = _sum_state(w.pop("_st"))
        cm, ct, ce, cte = cm + w["me"], ct + w["them"], ce + w["me_exp"], cte + w["them_exp"]
        for key in ("me", "them", "me_exp", "them_exp"):
            w[key] = round(w[key], 2)
        w.update({"cum_me": round(cm, 2), "cum_them": round(ct, 2), "cum_me_exp": round(ce, 2),
                  "cum_them_exp": round(cte, 2), "net": round(w["me"] - w["them"], 2)})
        windows.append(w)

    # ---- per-stat hit counts over my played starters, final games ---------------------------
    # A player hurt early in his game counts once, under the range check, not in every stat.
    metrics, order = {}, []
    done = [r for r in rows if r["started"] and r["state"] == "final" and r["played"] and not r["hurt"]]
    for r in done:
        for c in r["stats"]:
            if c["k"] not in metrics:
                metrics[c["k"]] = {"k": c["k"], "label": c["label"], "hit": 0, "n": 0, "misses": [], "drove": False}
                order.append(c["k"])
            m = metrics[c["k"]]
            m["n"] += 1
            if c["gap"] is None:
                m["hit"] += 1
            else:
                m["misses"].append({"id": r["id"], "name": r["name"], "gap": c["gap"], "impact": c["impact"]})
                if (r["driver"] or {}).get("k") == c["k"] and abs(c["impact"]) >= DRIVE_IMPACT:
                    m["drove"] = True
    # Published: a stat with enough players, or one a single miss drove. The rest stay off the board.
    shown = [metrics[k] for k in order if metrics[k]["n"] >= WHAT_HIT_MIN_N or metrics[k]["drove"]]
    for m in shown:
        m["miss_n"] = len(m["misses"])      # the full count of misses, so the page can say "and N more"
    judged = [r for r in rows if r["started"] and r["verdict"]]
    range_hits = {"hit": sum(r["verdict"] == "hit" for r in judged), "n": len(judged),
                  "middle": sum(r["band"] == "middle" for r in judged),
                  "over": sum(r["verdict"] == "over" for r in judged),
                  "under": sum(r["verdict"] == "under" for r in judged)}

    # ---- summary -----------------------------------------------------------------------------
    my_total = round(sum(pts_mine.get(p) or 0.0 for p in starters), 2)
    their_total = round(sum((theirs.get("points") or {}).get(p) or 0.0 for p in theirs.get("starters") or []
                            if p and p != "0"), 2) if theirs else None
    left_mine = [r["name"] for r in rows if r["started"] and r["state"] in ("live", "to come")]
    left_theirs = [r["name"] for r in their_rows if r["state"] in ("live", "to come")]
    # A starter with no game (or an empty spot) can still be swapped for a player whose game is to come:
    # the result is final only once no game of the week is still to kick off (suggestions.settled, 21 Dec 2026).
    open_spot = (any(r["started"] and r["state"] == "bye" for r in rows)
                 or any(r["state"] == "bye" for r in their_rows)
                 or any(not p or p == "0" for p in (mine.get("starters") or []) + ((theirs or {}).get("starters") or [])))
    to_kick = any(k and now < k for k in (kickoffs or {}).values())
    all_done = not left_mine and not left_theirs and not (open_spot and to_kick)
    if their_total is None:
        mstate = None
    elif all_done:
        mstate = "won" if my_total > their_total else "lost" if my_total < their_total else "tied"
    else:
        mstate = "leading" if my_total > their_total else "trailing" if my_total < their_total else "level"
    swings = []
    for r in rows:
        if r["started"] and r["state"] in ("live", "final") and r["pts"] is not None and exp_mine.get(r["id"]) is not None:
            swings.append({"id": r["id"], "name": r["name"], "side": "mine", "state": r["state"], "pts": r["pts"],
                           "exp": exp_mine[r["id"]], "diff": round(r["pts"] - exp_mine[r["id"]], 2),
                           "reason": (r["driver"] or {}).get("reason")})
    for r in their_rows:
        if r["state"] in ("live", "final") and r["pts"] is not None and r["exp"] is not None:
            swings.append({"id": r["id"], "name": r["name"], "side": "theirs", "state": r["state"], "pts": r["pts"],
                           "exp": r["exp"], "diff": round(r["pts"] - r["exp"], 2), "reason": None})
    swings.sort(key=lambda s: -abs(s["diff"]))
    out = {
        "season": season, "week": week, "as_of": _iso(now), "over": all_done,
        "matchup": {"me": my_total, "them": their_total, "opponent": (theirs or {}).get("name"),
                    "opponent_roster_id": (theirs or {}).get("roster_id"),
                    "me_exp": round(sum(exp_mine.get(p) or 0.0 for p in starters), 2),
                    "them_exp": round(sum(r["exp"] or 0.0 for r in their_rows), 2) if theirs else None,
                    "state": mstate, "my_left": left_mine, "their_left": left_theirs,
                    "win_prob_before": (pregame_matchup or {}).get("win_prob"),
                    "win_prob_now": (live_matchup or {}).get("win_prob"),
                    "beat_median_now": (live_matchup or {}).get("beat_median_prob")},
        "median": median_block(mine.get("roster_id"), league or [], kickoffs, now, names, confirm),
        "windows": windows,
        "players": rows,
        "opponent_players": their_rows,
        "metrics": shown,
        "range_hits": range_hits,
        "swing": swings[0] if swings else None,
        "swings": swings[:5],
        "lineup": lineup_calls(slots, mine.get("starters") or [], [p["id"] for p in players], pos_of, sugg,
                               {k: (None if v is None else round(float(v), 2)) for k, v in pts_mine.items()},
                               states, name_of),
    }
    # Games past the clock that the feed calls not complete (gameclock confirmed final): still live, so the
    # block was read before the final whistle (has_finals). Only when there is one, so other blocks are as before.
    still_on = sorted(t for t, c in confirm.items() if c is False and kickoffs.get(t)
                      and now >= kickoffs[t] + GC.GAME_LENGTH and state(kickoffs[t], now, False) == "live")
    if still_on:
        out["unconfirmed"] = still_on
    return out


def median_block(my_rid, league: list[dict], kickoffs: dict, now: datetime, names: dict | None = None,
                 confirm: dict | None = None) -> dict | None:
    """Where I stand against the league median now: rank by points, the cut (top half beats the
    median), and every team's starters still to play. league rows: {"roster_id", "points",
    "starters", "starter_teams": [nflverse team]}."""
    if not league:
        return None
    teams = []
    for m in league:
        left = sum(1 for t in m.get("starter_teams") or [] if t and kickoffs.get(t)
                   and not GC.game_over(kickoffs[t], now, (confirm or {}).get(t)))
        teams.append({"roster_id": m["roster_id"], "name": (names or {}).get(m["roster_id"]),
                      "points": round(float(m.get("points") or 0.0), 2), "left": left})
    teams.sort(key=lambda t: -t["points"])
    n = len(teams)
    me = next((t for t in teams if t["roster_id"] == my_rid), None)
    if me is None:
        return None
    rank = 1 + sum(1 for t in teams if t["points"] > me["points"])
    half = n // 2
    above = rank <= half
    ref = teams[half] if above and half < n else teams[half - 1] if half >= 1 else None
    return {"rank": rank, "teams": n, "above": above, "points": me["points"],
            "cut_points": ref["points"] if ref else None,
            "margin": round(me["points"] - ref["points"], 2) if ref else None,
            "my_left": me["left"], "table": teams}


def compose(finished: dict | None, live: dict | None, week: int, season: int) -> dict | None:
    """board["wrap"]: the finished week's wrap as before; during a week under way, {"week": that week,
    "live": its block, "prev": the finished week's wrap}."""
    if live is None:
        return finished
    return {"season": season, "week": week, "live": live, "prev": finished}


def finished(wrap: dict | None) -> dict | None:
    """The finished week's wrap inside board["wrap"], either shape."""
    if wrap and "live" in wrap and "prev" in wrap:
        return wrap.get("prev")
    return wrap


def frozen_week(schedule: list[dict], season, now: datetime) -> int | None:
    """The week whose live block is frozen as the Wrap's lead: the latest week finished (its last game
    + SETTLE) while no week is under way, i.e. until the next week's first kickoff. None before any
    week has finished, or while a week is under way (build_board.wrap_week's second answer)."""
    first, rows = {}, [g for g in schedule or [] if str(g.get("season")) == str(season)]
    for g in rows:
        w, ko = int(g["week"]), kickoff_utc(g)
        first[w] = min(first.get(w, ko), ko)
    over = GC.week_done(rows, now)      # every game final, confirmed (gameclock)
    if any(GC.kicked_off(first[w], now) and not over[w] for w in first):
        return None
    done = [w for w in over if over[w]]
    return max(done) if done else None


def review_ready(wrap: dict | None, week: int) -> bool:
    """The finished review (wrap.build, from published stats) for `week` is usable: it is that week's,
    has its result, and at least REVIEW_MIN_SHARE of my starters have a player review."""
    if not wrap or wrap.get("week") != week or not (wrap.get("lineup") or {}).get("result"):
        return False
    ps = [p for p in wrap.get("players") or [] if p.get("started")]
    return bool(ps) and sum(1 for p in ps if p.get("review")) >= REVIEW_MIN_SHARE * len(ps)


def freeze_path(cache_dir, season, week: int, roster_id) -> Path | None:
    return Path(cache_dir) / f"wrap_live_{season}_{int(week):02d}_{roster_id}.json" if cache_dir else None


def _freeze_write(cache_dir, season, week, roster_id, live: dict, prev: dict | None, inputs: dict | None = None) -> None:
    """Keep the last live block (and the review behind it) for the roll, with the inputs that rebuild it
    from fresh scores after the final whistle (refresh_frozen). Display only: never raises."""
    try:
        path = freeze_path(cache_dir, season, week, roster_id)
        if path:
            path.write_text(json.dumps({"season": season, "week": week, "live": live, "prev": prev, "inputs": inputs},
                                       default=str))
    except Exception:  # noqa: BLE001
        pass


def _freeze_read(cache_dir, season, week, roster_id) -> dict | None:
    try:
        path = freeze_path(cache_dir, season, week, roster_id)
        rec = json.loads(path.read_text()) if path and path.exists() else None
    except Exception:  # noqa: BLE001
        return None
    return rec if rec and rec.get("week") == week and rec.get("live") else None


def attach(board: dict, inp, values: dict, kickoffs: dict, now: datetime, first_lock: datetime | None,
           warnings: list, cache_dir=None) -> None:
    """board["wrap"] around a week under way.

    - Before the week's first kickoff: the finished week's wrap, as built (old shape).
    - Under way (inp.wrap_live_week is this week and its first game has kicked off): {"week", "live",
      "prev": last week's wrap}; the block is also kept in the cache for the roll.
    - After the week's last game + SETTLE, until the next week's first kickoff (the board is then on
      the next week): the frozen block, marked frozen, with `prev` = that week's review when it is
      ready (review_ready), else what `prev` was. With no frozen block the finished wrap stands.
    - From the next week's first kickoff: as under way (that week's block; prev = the review just built).
    If a block fails (a warning says so), the finished week's wrap stands."""
    cache_dir = cache_dir or getattr(getattr(getattr(inp, "matrix", None), "f", None), "cache_dir", None)
    rid = getattr(inp, "roster_id", None)
    if inp.wrap_live_week == board.get("week") and first_lock and first_lock <= now:
        try:
            state = frozen_inputs(board, inp, values)
            live = run(state, inp.matchups or [], getattr(inp, "live_lines", None) or {}, kickoffs, now,
                       board.get("matchup"),
                       GC.team_confirmations(getattr(inp, "schedule", None) or [], board["season"], board["week"]))
            board["wrap"] = compose(inp.wrap, live, board["week"], board["season"])
            _freeze_write(cache_dir, board["season"], board["week"], rid, live, inp.wrap, state)
        except Exception as e:  # noqa: BLE001
            warnings.append(f"This week's wrap unavailable ({type(e).__name__}: {e}); the Wrap shows the last finished week")
        return
    fw = frozen_week(getattr(inp, "schedule", None), board.get("season"), now)
    rec = _freeze_read(cache_dir, board.get("season"), fw, rid) if fw else None
    if rec:
        rec = refresh_frozen(rec, inp, now, warnings, cache_dir, rid)
        review = inp.wrap if review_ready(inp.wrap, fw) else rec.get("prev")
        if isinstance(review, dict) and "by_roster" in review:     # an owner's block kept before 30 Dec 2026
            review = {k: v for k, v in review.items() if k != "by_roster"}
        done = final_at(getattr(inp, "schedule", None), board.get("season"), fw)
        # final_next: a block kept with its inputs is rebuilt by the next build after the final whistle; one
        # kept without them (written before 16 Dec 2026) never is, so the page promises nothing.
        board["wrap"] = compose(review, {**rec["live"], "frozen": True, "final_in": has_finals(rec["live"], done),
                                         "final_next": bool(rec.get("inputs"))}, fw, board["season"])


# ---------------------------------------------------------------------------
# Every team's pre-kickoff win chance (board parity row 6, 30 Dec 2026; owner, 29 Dec: "Other teams' boars should
# look the same as mine"). Point-in-time: published before the week's first lock, never recomputed after it.
# ---------------------------------------------------------------------------
PREGAME_KEYS = ("win_prob", "my_mean", "their_mean", "beat_median_prob")


def _by_roster(games) -> dict[int, dict]:
    """{roster id: {win_prob, my_mean, their_mean, beat_median_prob}} from sim.league_games' rows (one per game,
    the first team's side; ties count half, so the second's chance is 1 - the first's)."""
    out = {}
    for g in games or []:
        try:
            a, b, p = int(g["a"]), int(g["b"]), float(g["a_win_prob"])
        except (KeyError, TypeError, ValueError):
            continue
        out[a] = {"win_prob": p, "my_mean": g.get("a_mean"), "their_mean": g.get("b_mean"),
                  "beat_median_prob": g.get("a_beat_median_prob")}
        out[b] = {"win_prob": round(1 - p, 4), "my_mean": g.get("b_mean"), "their_mean": g.get("a_mean"),
                  "beat_median_prob": g.get("b_beat_median_prob")}
    return out


def _before(published_at, first_ko: datetime | None) -> bool:
    try:
        return bool(published_at and first_ko and datetime.fromisoformat(
            str(published_at).replace("Z", "+00:00")) < first_ko)
    except ValueError:
        return False


def pregame_from_ledger(rec: dict | None, first_ko: datetime | None) -> dict[int, dict]:
    """Each roster's pre-kickoff win chance from the private ledger's week record as it already stands
    (ledger.update_matchups: "matchups" -> "last", every game's chance from the owner's board's one simulation,
    the last version before the first lock). Nothing when it was published at or after the first lock."""
    snap = ((rec or {}).get("matchups") or {}).get("last") or {}
    return _by_roster(snap.get("league_games")) if _before(snap.get("published_at"), first_ko) else {}


def pregame_path(store_dir, season, week: int) -> Path | None:
    return Path(store_dir) / f"pregame_{season}_{int(week):02d}.json" if store_dir else None


def keep_pregame(board: dict, store_dir, now: datetime) -> None:
    """The store beside .cache/boards (league_boards.pregame_dir) for builds without the ledger: a build before the
    week's first lock keeps every roster's chance from its board's simulation (board.matchup.league_games, the
    board's own team from board.matchup); at or after the lock nothing is written, so it is never recomputed."""
    lock = board.get("first_lock_utc")
    path = pregame_path(store_dir, board.get("season"), board.get("week") or 0)
    if not path or not lock or not _before(_iso(now), datetime.fromisoformat(str(lock).replace("Z", "+00:00"))):
        return
    mb = board.get("matchup") or {}
    by = _by_roster(mb.get("league_games"))
    rid = (board.get("team") or {}).get("roster_id")
    if rid is not None and mb.get("win_prob") is not None:
        by[int(rid)] = {k: mb.get(k) for k in PREGAME_KEYS}
    if not by:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"published_at": board.get("generated_at") or _iso(now),
                                "rosters": {str(k): v for k, v in sorted(by.items())}}))


def read_pregame(store_dir, season, week: int, first_ko: datetime | None) -> dict[int, dict]:
    """The kept store's chances, if they were published before the first lock; {} otherwise or unreadable."""
    path = pregame_path(store_dir, season, week)
    try:
        doc = json.loads(path.read_text()) if path and path.exists() else {}
    except (OSError, ValueError):
        return {}
    if not _before(doc.get("published_at"), first_ko):
        return {}
    return {int(k): v for k, v in (doc.get("rosters") or {}).items()}


def final_at(schedule: list[dict] | None, season, week: int) -> datetime | None:
    """When the week's scores are final: its last kickoff + GAME_LENGTH (gameclock). None with no games."""
    last = GC.last_kickoff(kickoff_utc(g) for g in GC.week_games(schedule or [], season, week))
    return last + GC.GAME_LENGTH if last else None


def has_finals(live: dict, done: datetime | None) -> bool:
    """The block's scores were read after the final whistle (owner, 16 Dec 2026: "It can't still say data
    as of before last game ended"). Unknown end: the block's own word (`over`). A block that saw a game past
    the clock still on (`unconfirmed`, gameclock confirmed final) was read before the final whistle."""
    if live.get("unconfirmed"):
        return False
    if done is None:
        return bool(live.get("over"))
    try:
        return datetime.fromisoformat(str(live.get("as_of")).replace("Z", "+00:00")) >= done
    except ValueError:
        return False


def _fetch_scores(inp, season, week: int) -> tuple[list[dict], dict]:
    """The week's Sleeper matchups and stat lines, refetched (the final-whistle refresh)."""
    f = getattr(getattr(inp, "matrix", None), "f", None)
    lid = (inp.league or {}).get("league_id")
    if f is None or not lid:
        raise RuntimeError("no fetcher")
    rows = f.sleeper_root_cached(f"/stats/nfl/{season}/{week}?season_type=regular", 120)
    lines = {r["player_id"]: r.get("stats") or {} for r in rows or [] if r.get("player_id")}
    return f.sleeper(f"/league/{lid}/matchups/{week}") or [], lines


def refresh_frozen(rec: dict, inp, now: datetime, warnings: list, cache_dir=None, roster_id=None) -> dict:
    """A kept block read before the final whistle is rebuilt from fresh scores (Sleeper's matchups and
    stat lines for its week; the numbers known before kickoff come from the kept inputs) and kept again.
    A block already final, one kept without inputs, or a failed fetch stays as it was (the page then says
    the final scores aren't in yet)."""
    season, week, state = rec.get("season"), rec.get("week"), rec.get("inputs")
    done = final_at(getattr(inp, "schedule", None), season, week)
    if not state or done is None or now < done or has_finals(rec["live"], done):
        return rec
    try:
        fetch = getattr(inp, "fetch_scores", None) or (lambda s, w: _fetch_scores(inp, s, w))
        matchups, lines = fetch(season, week)
        if state.get("matchup_ids") is not None:
            # The pairs the live block had (a playoff week's from the brackets, build_board.playoff_matchups):
            # Sleeper's raw matchups can keep regular-schedule placeholder pairs, so a bye never gets an opponent.
            ids = {rid: mid for rid, mid in state["matchup_ids"]}
            matchups = [{**m, "matchup_id": ids.get(m.get("roster_id"))} for m in matchups or []]
        kos = GC.team_kickoffs(getattr(inp, "schedule", None) or [], season, week)
        live = run(state, matchups, lines, kos, now, None,
                   GC.team_confirmations(getattr(inp, "schedule", None) or [], season, week))
    except Exception as e:  # noqa: BLE001  (display only: the kept block stands, marked not final)
        # every board's own warnings: the team it concerns (board parity row 12)
        warnings.append(f"Week {week}'s final scores unavailable ({type(e).__name__}); the Wrap keeps its last scores")
        return rec
    rec = {**rec, "live": live}
    _freeze_write(cache_dir, season, week, roster_id, live, rec.get("prev"), state)
    return rec


# ---------------------------------------------------------------------------
# The adapter from a built board
# ---------------------------------------------------------------------------
def from_board(board: dict, inp, values: dict, kickoffs: dict, now: datetime) -> dict:
    """The live block for the board's team: its board rows (numbers known before kickoff), the week's
    Sleeper matchups, Sleeper's stat lines (inp.live_lines, inp.prior_lines) and values for the
    opponent's players ({**matrix_values, **pregame_values})."""
    return run(frozen_inputs(board, inp, values), inp.matchups or [], getattr(inp, "live_lines", None) or {},
               kickoffs, now, board.get("matchup"),
               GC.team_confirmations(getattr(inp, "schedule", None) or [], board.get("season"), board.get("week")))


def frozen_inputs(board: dict, inp, values: dict) -> dict:
    """Everything the block needs but the scores, as JSON (kept with the frozen block, so a build after
    the final whistle rebuilds it from fresh scores alone, refresh_frozen): my board rows, the opponent's
    starters' values, earlier weeks' lines, slots, scoring, names and each starter's team (the median)."""
    from model import player_name
    import sim       # the one rule for "is there a median game this week" (none in playoff weeks)
    sp = inp.sleeper_players or {}
    mus = inp.matchups or []
    me_m = next((m for m in mus if m.get("roster_id") == inp.roster_id), None) or {}
    opp_m = next((m for m in mus if me_m.get("matchup_id") is not None and m.get("matchup_id") == me_m.get("matchup_id")
                  and m.get("roster_id") != inp.roster_id), None)
    pub = inp.published or {}
    prior_weeks = getattr(inp, "prior_lines", None) or {}
    ids = {p["id"] for p in board.get("players", [])}
    if opp_m:
        ids |= set(opp_m.get("starters") or [])
    prior = {}
    for w in sorted(prior_weeks):
        wl = prior_weeks[w] or {}
        for pid in ids:
            if pid in wl:
                prior.setdefault(pid, []).append(wl[pid])
    rows = []
    for p in board.get("players", []):
        e = pub.get(p["id"])
        # Our suggestion: as published before his kickoff (the ledger), else (game to come) the board's now;
        # run() picks by the clock, so both are kept.
        v = values.get(p["id"]) or {}
        rows.append({**{k: p.get(k) for k in ("id", "name", "pos", "team", "range", "exp_pts", "mean_pts",
                                               "healthy_pts", "p_play", "injury", "bye")},
                     # Listed now: Sleeper's status today (a locked row keeps its pre-kickoff status).
                     "injury": {"status": AV.more_serious((p.get("injury") or {}).get("status"),
                                                          (sp.get(p["id"]) or {}).get("injury_status"))},
                     "sug_ledger": (e or {}).get("suggested"), "sug_board": p.get("suggested"),
                     "pregame_src": (p.get("pregame") or {}).get("source"),
                     "vol": v.get("vol")})
    others = {}
    if opp_m:
        for pid in opp_m.get("starters") or []:
            s = sp.get(pid, {})
            v = values.get(pid) or {}
            others[pid] = {"name": player_name(pid, s), "pos": s.get("position") or ("DEF" if pid.isalpha() else None),
                           "team": nflverse_team(s.get("team") or (pid if pid.isalpha() else None)),
                           "mean": v.get("mean"), "p_play": v.get("p_play"), "value": v.get("value")}
    team_of = {pid: nflverse_team(sp.get(pid, {}).get("team") or (pid if pid.isalpha() else None))
               for m in mus for pid in m.get("starters") or [] if pid and pid != "0"}
    return {"week": board["week"], "season": board["season"], "roster_id": inp.roster_id,
            "starters": list(inp.starters or []), "slots": LU.starting_slots(inp.league["roster_positions"]),
            "players": rows, "others": others, "prior_lines": prior,
            "scoring": inp.league.get("scoring_settings") or {},
            "names": [[k, v] for k, v in (inp.team_names or {}).items()],
            "team_of": team_of, "matchup_ids": [[m.get("roster_id"), m.get("matchup_id")] for m in mus],
            "median": bool(sim.median_week((inp.league or {}).get("settings"), board.get("week"))),
            # every team's own pre-kickoff win chance (board parity row 6: build_board.live_wrap_inputs, pregame_*)
            "pregame_matchup": getattr(inp, "pregame_matchup", None)}


def run(state: dict, matchups: list[dict], lines: dict, kickoffs: dict, now: datetime,
        live_matchup: dict | None, confirm: dict | None = None) -> dict:
    """The live block from frozen_inputs and the scores (Sleeper's matchups and stat lines) at `now`."""
    names = {k: v for k, v in state.get("names") or []}
    rid = state["roster_id"]
    me_m = next((m for m in matchups if m.get("roster_id") == rid), None) or {}
    opp_m = next((m for m in matchups if me_m.get("matchup_id") is not None and m.get("matchup_id") == me_m.get("matchup_id")
                  and m.get("roster_id") != rid), None)
    rows = []
    for p in state["players"]:
        ko = kickoffs.get(p.get("team"))
        locked = ko is not None and ko <= now
        sug = p.get("sug_ledger") if locked else p.get("sug_board")
        rows.append({**{k: v for k, v in p.items() if k not in ("sug_ledger", "sug_board", "pregame_src")},
                     "suggested_pre": sug if sug in ("start", "bench") else None,
                     "pregame_source": p.get("pregame_src") if locked else None})

    def side(m):
        if not m:
            return None
        return {"roster_id": m.get("roster_id"), "name": names.get(m.get("roster_id")),
                "starters": list(m.get("starters") or []), "players": list(m.get("players") or []),
                "points": m.get("players_points") or {}}
    team_of = state.get("team_of") or {}
    league = [{"roster_id": m.get("roster_id"), "points": m.get("points"),
               "starter_teams": [team_of.get(pid) for pid in m.get("starters") or [] if pid and pid != "0"]}
              for m in matchups] if state.get("median") else []
    return build(week=state["week"], season=state["season"], now=now, slots=state["slots"],
                 mine=side(me_m) or {"roster_id": rid, "starters": list(state.get("starters") or []), "points": {}},
                 theirs=side(opp_m), players=rows, others=state.get("others") or {}, lines=lines or {},
                 prior_lines=state.get("prior_lines") or {}, kickoffs=kickoffs, scoring=state.get("scoring") or {},
                 league=league, names=names, pregame_matchup=state.get("pregame_matchup"), live_matchup=live_matchup,
                 confirm=confirm)
