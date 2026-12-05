"""fsg/avail.py: availability, news and room structure (design: reports/foundation_design.md 1.1-1.5, 3.3-3.5;
Phase 2 job 8).

Every column is a pure function of what a row's `AsOf` view can see. Sources: injuries (report: the week's final
report, dated 24 h before kickoff), rosters (roster_prev: a week's roster status is visible from the next week on,
so the row's own week's status is unreachable), depth (snapshot), player_stats, team_stats and snaps (game).
The status table is `status.py`'s (imported as AV, no second copy); the injury-news fields are `news.News`'s
fields with the absence read right (decision 4), on its constants; body parts and "is it an injury" are
`returns.py`'s. Every name starts with one of `PREFIXES` (the `a_` entity: availability and news; `x_a_` for the one
interaction), and no other group's name does.

Families (pw; Q = QB, R = RB, W = WR, T = TE, K = kicker; DEF rows have none):
  report    QRWTK  a_report_final (1: the team's final report of the week is visible; 0: not yet, i.e. only a
                   mid-week line or no line of the team this week), a_rep_on (on it: nw_onrep), a_rep_sev (status
                   severity 0-3, AV.severity), a_rep_qd (Questionable or Doubtful: nw_q), a_rep_prac (final practice:
                   0 none, 1 full, 2 limited, 3 did not), a_rep_lim (nw_lim), a_rep_full (nw_full), a_rep_noninj
                   (listed for a non-injury reason); QRWT only: a_rep_body_<group> (returns.body_group of the
                   listing: knee ankle foot hamstring soft concussion upper trunk illness other)
  news      QRWT   news.News's fields for a returner (decision 4), adopted and dropped alike: a_nw_r_inj
                   (adopted: back from an absence with an injury listing; x_a_r_inj_shr = a_nw_r_inj x p_lvl_shr
                   is the second adopted input), a_nw_r_clean, a_nw_r_q, a_nw_r_lim, a_nw_r_ir, a_nw_r_dfr,
                   a_nw_r_prac, a_nw_r_soft, a_nw_r_conc, a_nw_r_noinj, a_nw_r_long (0 when not back)
  return    QRWT   a_miss (team games missed in a row, own_model's om_miss rule, uncapped), a_miss_s (team games
                   this season without a line of his), a_back (om_back), a_ret_served (games of the absence missed
                   off the report, most recent first: returns' ir_served); the return-ramp inputs of
                   research_return_ramp (return games 1-5 of an absence inside the season): a_ret_back1 (first
                   game back), a_ret_on (games 2-5), a_ret_since, a_ret_missed, a_ret_gsnap, a_ret_gsh, a_ret_gsnap_d,
                   a_ret_gsh_d, a_ret_gpts
  hurt      RWT    research_news's dropped "left his last game hurt": a_hurt_last, a_hurt_d_pts, a_hurt_d_opp,
                   a_hurt_d_snap
  depth     QRWTK  a_depth_ord (on the latest chart before kickoff, at his position's slot: 1 + teammates with a
                   smaller depth value), a_depth_n (players at the slot), a_depth_chg
                   (a_depth_ord now - on the team's previous chart: + is a demotion), a_depth_new (on this chart, not
                   on the previous one at the slot)
  roster    QRWTK  from his latest roster record (an earlier week): a_ros_act, a_ros_ina, a_ros_res, a_ros_nwt
                   (AV.category: healthy, game-day inactive, reserve list, not with the team), a_ros_dfr (designated
                   to return), a_ros_prev_wk (listed in the team's last roster week: after a bye, the week before
                   it), a_ros_team_chg (that record's team is not the row's), a_ros_res_n (consecutive weeks on a
                   reserve list up to that record)
  mates     QRWT   teammates expected out (this week's final report: AV.expected_out; or, off the report, a latest
                   roster record on a reserve list, not with the team, or with another team): a_mate_out_n,
                   a_mate_out_tsh, a_mate_out_csh (sums of their target and carry shares), a_mate_out_tsh_max,
                   a_mate_out_new_tsh, a_mate_out_new_csh (those who played the team's last game), a_mate_pos_out_sh
                   (his position group's usage share out: RB carries, WR/TE targets), a_mate_key_out (one with 20%+ of
                   the targets or 40%+ of the carries), a_mate_q_tsh, a_mate_q_csh (listed Questionable); RWT only,
                   research_news's dropped mate inputs: a_mate_ret_sh (nw_m_ret), a_mate_ret_core (nw_m_ret_core),
                   a_mate_qcore_sh (nw_m_q)
  room      QRWT   competitors at his position (teammates with a line at it in the share window, or on the chart at
                   its slot): a_room_n (expected active), a_room_best_sh (the best one's usage share), a_room_best_sev
                   (his status severity), a_room_best_act_sh (the best active one's share), a_room_act_sh (sum of the
                   active ones' shares). Usage: RB carry share, WR/TE target share, QB pass-attempt share

Decisions (where the job left a choice; the simplest reading):
 1. Games: a game he played is a player_stats line (fsg/player.py decision 1); a team's played games are its
    team_stats lines (unplayed or unpublished games are no games: own_model.History.played).
 2. Shares: over the share window, the team's played games this season (last season's when it has none yet): his
    targets (carries, pass attempts) in the games he played with the team / the team's (team_stats) in those games.
    The ramp's RB share divides by the team's RB carries (sum of its RB lines), as research_return_ramp.
 3. The report: only readable lines (`readable`, read through `report_lines`, the one reader cross.py and team.py
    call too): records with `final` = 1 (a record without the field is a history record: final) or `live` = 1 (the
    live build's merged report: fs_live decision 3, Sleeper's statuses merged and mid-week non-injury lines
    cleared, before or after the final report). A bare mid-week line (final 0, not live: a build without
    statuses) is never read. a_report_final is the finality flag: 1 when a line of the team carries `final` 1.
    No readable line of the team this week (only bare mid-week lines, or no line at all) is "not yet":
    a_report_final is 0 and every report, news-this-week, mates and room column is null (design 3.9), as is
    a_hurt_last when this week's listing would decide it. A live build before the final report reads the merged
    report (a_report_final 0, the other columns its values; a player off it 0s). Reading "no line" as "nobody listed" would make everyone healthy and off the
    report early in the week, and every returner a_nw_r_clean 1. History almost never takes this path (2025: every
    team that played had a line; 2024: 543 of 544). With a final line, a player off it is healthy there (0s). The
    news fields that read the week's report (r_clean, r_q, r_lim, r_noinj, r_inj) follow the same rule; the others
    read earlier weeks only.
 4. News: `news.News.features`' fields and `news.inputs`' nw_r_inj on the view's own records (this player's final
    reports and earlier rosters), when any report of the row's season is visible (seasons_rep; else null). This
    week's status is the final report's (as history rows: `cur` is not modelled). The as-of week is the row's week
    (own_model's news_week differs only for rows built ahead of an unplayed week: the live job's). The absence is
    read right, unlike news.py (whose value the champion uses and the legacy group keeps): (a) it is the calendar
    weeks after his last played game this season and before the row's (news.py looks back miss + 2 weeks, which
    can reach the listing of the week he last played and make an absence of healthy scratches an injury); (b) the
    reserve flag is his latest roster record inside the absence (news.py reads only the week before, which has no
    record after a bye); (c) no cap (the champion passes om_miss, capped at 8, so a 9+ game absence looked back
    short of its listings). A champion-faithful copy would duplicate the legacy group's nw_r_inj, so none is kept.
 5. Not built: game-day inactives (research_news's nw_ina reads the row's own week's roster: a leak by design);
    Sleeper statuses, depth order and news (no history before the ledger); nw_onrep / nw_lim / nw_full / nw_q
    under their own names (they are a_rep_on / a_rep_lim / a_rep_full / a_rep_qd); nw_r_inj_shr as a stored
    column (it is the interaction x_a_r_inj_shr over the player group's p_lvl_shr, the champion's om_shr).
 6. "Left his last game hurt" follows research_news.healthy, except "missed the next game" counts team games
    (a_miss >= 1) rather than calendar weeks, so a bye is not a missed game.
 7. Not applicable stays null (3.4): ramp gaps outside a return episode (and in game 1 back), hurt deltas when not
    hurt, depth when he is not on the chart, roster columns with no roster record, shares with no window games.
 8. Depth: the team's latest chart visible before kickoff (this week's when published, else an earlier week's) and
    the chart of the week before that; slot = the row's position (offense group; K: the special-teams K slot).
    The order a_depth_ord, not the chart's own value: the value means different things in the 2020-24 weekly charts
    (receivers by side: three at depth 1, so the depth-2 ones are 4th to 6th) and the 2025+ snapshots (one rank per
    player), so it is not stored.
 9. A teammate's state: this week's final report first (expected out; Questionable; else active); off the report,
    his latest roster record (reserve list or not with the team or another team: out; else active). A player is
    in the room by the position of his latest line with the team, or the chart's slot.
10. For Phase 3 (history vs live): in history a_report_final is always 1 (nflverse keeps final reports only) and
    there are no practice-only mid-week lines, so a model can't learn the mid-week gap, and a backtest on these rows
    overstates availability accuracy for early-week builds; live also adds Sleeper's status, which the store never
    sees. Recommended: score on the final report, then rebuild history with the view's cutoff at kickoff - 72 h and
    report that live gap separately.
Standard library only.
"""
from __future__ import annotations

import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import features_store as FS  # noqa: E402
import news as NW  # noqa: E402
import returns as RT  # noqa: E402
import status as AV  # noqa: E402

PREFIXES = ("a_report_final", "a_rep_", "a_nw_", "a_miss", "a_back", "a_ret_", "a_hurt_", "a_depth", "a_ros_",
            "a_mate_", "a_room_", "x_a_")
QRWTK = ("QB", "RB", "WR", "TE", "K")
QRWT = ("QB", "RB", "WR", "TE")
RWT = ("RB", "WR", "TE")
BODY = tuple(g for g, _ in RT.BODY) + ("other",)
PRACTICE = {"none": 0, "full": 1, "limited": 2, "dnp": 3}
KEY_TSH, KEY_CSH = 0.20, 0.40          # a key teammate (CLAUDE.md: 20%+ of the targets, 40%+ of the carries)
RAMP_PRE, RAMP_MAX = 4, 4              # research_return_ramp: PRE_N, MAX_SINCE
HURT_RATIO, HURT_USUAL = 0.6, 0.2      # research_news.healthy

REPORT = ["a_report_final", "a_rep_on", "a_rep_sev", "a_rep_qd", "a_rep_prac", "a_rep_lim", "a_rep_full", "a_rep_noninj"]
REPORT_BODY = [f"a_rep_body_{g}" for g in BODY]
NEWS_FIELDS = ("nw_r_clean", "nw_r_q", "nw_r_lim", "nw_r_ir", "nw_r_dfr", "nw_r_prac", "nw_r_soft", "nw_r_conc",
               "nw_r_noinj", "nw_r_long")
NEWS = ["a_nw_r_inj"] + ["a_" + f for f in NEWS_FIELDS]
NEWS_THIS_WEEK = {"a_nw_r_inj", "a_nw_r_clean", "a_nw_r_q", "a_nw_r_lim", "a_nw_r_noinj"}
RETURN = ["a_miss", "a_miss_s", "a_back", "a_ret_served", "a_ret_back1", "a_ret_on", "a_ret_since", "a_ret_missed",
          "a_ret_gsnap", "a_ret_gsh", "a_ret_gsnap_d", "a_ret_gsh_d", "a_ret_gpts"]
HURT = ["a_hurt_last", "a_hurt_d_pts", "a_hurt_d_opp", "a_hurt_d_snap"]
DEPTH = ["a_depth_ord", "a_depth_n", "a_depth_chg", "a_depth_new"]
ROSTER = ["a_ros_act", "a_ros_ina", "a_ros_res", "a_ros_nwt", "a_ros_dfr", "a_ros_prev_wk", "a_ros_team_chg",
          "a_ros_res_n"]
MATES = ["a_mate_out_n", "a_mate_out_tsh", "a_mate_out_csh", "a_mate_out_tsh_max", "a_mate_out_new_tsh",
         "a_mate_out_new_csh", "a_mate_pos_out_sh", "a_mate_key_out", "a_mate_q_tsh", "a_mate_q_csh"]
MATES_NEWS = ["a_mate_ret_sh", "a_mate_ret_core", "a_mate_qcore_sh"]
ROOM = ["a_room_n", "a_room_best_sh", "a_room_best_sev", "a_room_best_act_sh", "a_room_act_sh"]


# ---------------------------------------------------------------------------------------------- helpers
def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def _final(r) -> bool:
    return r.get("final", 1) == 1


def readable(r) -> bool:
    """The one test of a report line a feature reads (decision 3): the final report's (`final` 1; a history record
    has no field: final) or the live merged report's (`live` 1: fs_live, Sleeper's statuses merged)."""
    return r.get("final", 1) == 1 or r.get("live") == 1


def report_lines(view, by, value):
    """This week's readable report lines (records of the `injuries` source) of a player (by "pid") or a team (by
    "team"). cross.py and team.py read the report through this."""
    return [r for r in view.this_week("injuries", by, value) if readable(r)]


def _vk(view):
    return (view.season, view.week, view.kickoff)


def _memo(view, key, fn):
    m = view.memo
    k = ("avail",) + key + _vk(view)
    hit = m.get(k)
    if hit is None:
        hit = m[k] = fn()
    return hit


def _usage_key(pos):
    return "car" if pos == "RB" else "att" if pos == "QB" else "tgt"


def _group(pos):
    return "RB" if pos == "RB" else "REC" if pos in ("WR", "TE") else pos


def _share(p, k):
    den = p["den_" + k]
    return p[k] / den if den else None


def _rep_season(view):
    """The row's season has a visible report (news.News.seasons_rep, point-in-time)."""
    def fn():
        recs = view.records("injuries")
        return bool(recs) and recs[-1]["known"][0] == view.season
    return _memo(view, ("repseason",), fn)


# ---------------------------------------------------------------------------------------------- team state
def _team(view, team):
    return _memo(view, ("team", team), lambda: _team_state(view, team))


def _team_state(view, team):
    s = view.season
    tst = view.team_games(team)
    played = [r for r in tst if r["season"] == s]
    window = played or [r for r in tst if r["season"] == s - 1]
    tot = {r["game_id"]: (_num(r.get("targets")), _num(r.get("carries")), _num(r.get("attempts"))) for r in window}
    last_gid = tst[-1]["game_id"] if tst else None
    players: dict = {}
    rb_car: dict = {}
    for ln in view.records("player_stats", "team", team):
        gid = ln.get("game_id")
        if ln["season"] == s and ln.get("position") == "RB":
            rb_car[gid] = rb_car.get(gid, 0.0) + _num(ln.get("carries"))
        if gid not in tot or not ln.get("pid"):
            continue
        p = players.setdefault(ln["pid"], {"pos": None, "tgt": 0.0, "car": 0.0, "att": 0.0, "den_tgt": 0.0,
                                           "den_car": 0.0, "den_att": 0.0, "last": False})
        p["pos"] = ln.get("position") or p["pos"]
        t = tot[gid]
        for k, d in zip(("tgt", "car", "att"), t):
            p[k] += _num(ln.get({"tgt": "targets", "car": "carries", "att": "attempts"}[k]))
            p["den_" + k] += d
        p["last"] = p["last"] or gid == last_gid
    this = view.this_week("injuries", "team", team)
    lines = report_lines(view, "team", team)
    rep = {}
    for r in lines:
        if r.get("pid"):
            rep[r["pid"]] = r
    return {"weeks": [r["week"] for r in played], "gids": {r["week"]: r["game_id"] for r in played},
            "players": players, "rb_car": rb_car, "final": any(_final(r) for r in this), "read": bool(lines),
            "rep": rep, "last_gid": last_gid}


def _mate_state(view, T, team, pid):
    """('out' | 'q' | 'ok', severity) for a teammate: this week's final report first, else his latest roster
    record (decision 9)."""
    r = T["rep"].get(pid)
    if r is not None:
        st = r.get("status")
        if AV.expected_out(st):
            return "out", AV.severity(st)
        return ("q" if AV.category(st) == AV.QUESTIONABLE else "ok"), AV.severity(st)
    ro = view.latest("rosters", "pid", pid)
    if ro is None:
        return "ok", 0
    if ro.get("team") != team or AV.category(ro.get("roster_status")) in (AV.LONG_TERM, AV.NOT_WITH_TEAM):
        return "out", 3
    return "ok", 0


# ---------------------------------------------------------------------------------------------- player state
def _me(view, pid, team):
    return _memo(view, ("me", pid, team), lambda: _player_state(view, pid, team))


def _player_state(view, pid, team):
    s, w = view.season, view.week
    T = _team(view, team)
    games = view.player_games(pid)
    cur = [g for g in games if g["season"] == s]
    last_wk = max((g["week"] for g in cur), default=0)
    miss = sum(1 for x in T["weeks"] if x > last_wk)
    mine = {g["week"] for g in cur}
    back = miss >= 1 and bool(games)
    out = {"miss": miss, "miss_s": sum(1 for x in T["weeks"] if x not in mine), "back": back, "games": games}
    listed = {(r["season"], r["week"]): r for r in view.records("injuries", "pid", pid) if readable(r)}
    out["listed"] = listed
    out["news"] = _news(view, pid, listed, last_wk, miss, back) if _rep_season(view) else None
    # returns: games of the absence missed off the report, most recent first
    served = 0
    for x in sorted((x for x in T["weeks"] if x > last_wk), reverse=True):
        if (s, x) in listed:
            break
        served += 1
    out["served"] = served
    return out


def _in_doubt(st) -> bool:
    return st is not None and AV.category(st) in (AV.QUESTIONABLE, AV.DOUBTFUL)


def _text(r) -> str:
    return (r.get("injury") or r.get("practice_injury") or "").strip().lower()


def _news(view, pid, listed, last_wk, miss, back):
    """news.News.features with the absence read right (decision 4): the absence is the calendar weeks after his last
    played game this season and before the row's week (all of them: no cap), its reserve flag is the latest roster
    record inside it."""
    s, w = view.season, view.week
    out = dict.fromkeys(NW.FIELDS, 0.0)
    rep = listed.get((s, w))
    st = AV.report_status(rep.get("status")) if rep else None
    pr = AV.practice(rep.get("practice")) if rep else "none"
    if rep:
        out["nw_onrep"] = 1.0 if (st or pr != "none") else 0.0
        out["nw_q"] = 1.0 if _in_doubt(st) else 0.0
        out["nw_lim"] = 1.0 if pr in ("limited", "dnp") else 0.0
        out["nw_full"] = 1.0 if (pr == "full" and out["nw_onrep"]) else 0.0
    if back:
        out["nw_r_q"] = 1.0 if _in_doubt(st) else 0.0
        out["nw_r_lim"] = 1.0 if pr in ("limited", "dnp") else 0.0
        out["nw_r_clean"] = 1.0 if (not st and pr in ("none", "full")) else 0.0
        out["nw_r_long"] = 1.0 if miss >= 4 else 0.0
        on, injuries = False, []
        for x in range(last_wk + 1, w):
            r = listed.get((s, x))
            if r is None:
                continue
            on = True
            if _text(r):
                injuries.append(_text(r))
            if AV.practice(r.get("practice")) in ("limited", "full"):
                out["nw_r_prac"] = 1.0
        ros = [r for r in view.records("rosters", "pid", pid) if r["season"] == s and last_wk < r["week"] < w]
        for r in ros:
            if (r.get("roster_status_abbr") or "").strip() in NW.DFR_CODES:
                out["nw_r_dfr"] = out["nw_r_prac"] = 1.0
        if ros and (ros[-1].get("roster_status") or "").strip() in NW.RESERVE:
            out["nw_r_ir"] = 1.0
        inj = injuries[0] if injuries else (_text(rep) if rep else "")   # the absence's first listing
        out["nw_r_soft"] = 1.0 if any(t in inj for t in NW.SOFT_TISSUE) else 0.0
        out["nw_r_conc"] = 1.0 if "concussion" in inj else 0.0
        out["nw_r_noinj"] = 1.0 if not (on or out["nw_r_ir"] or inj or out["nw_onrep"]) else 0.0
    out["nw_r_inj"] = NW.inputs(out, back, 0.0)["nw_r_inj"]
    return out


# ---------------------------------------------------------------------------------------------- report
def _report(view, row):
    """Both report features' values (one reading of the team's report)."""
    T = _team(view, row["team"])
    if not T["read"]:
        return {"a_report_final": 0}
    out = dict.fromkeys(REPORT + REPORT_BODY, 0)
    out["a_report_final"] = int(T["final"])
    r = T["rep"].get(row["pid"])
    if r is None:
        return out
    st = AV.report_status(r.get("status"))
    pr = AV.practice(r.get("practice"))
    out["a_rep_on"] = int(bool(st) or pr != "none")
    out["a_rep_sev"] = AV.severity(st)
    out["a_rep_qd"] = int(st is not None and AV.category(st) in (AV.QUESTIONABLE, AV.DOUBTFUL))
    out["a_rep_prac"] = PRACTICE[pr]
    out["a_rep_lim"] = int(pr in ("limited", "dnp"))
    out["a_rep_full"] = int(pr == "full" and out["a_rep_on"] == 1)
    text = r.get("injury") or r.get("practice_injury") or ""
    out["a_rep_noninj"] = int(bool(text.strip()) and not RT.is_injury(text))
    if RT.is_injury(text):
        out[f"a_rep_body_{RT.body_group(text)}"] = 1
    return out


@FS.feature("avail", REPORT, positions=QRWTK, sources=["injuries"], classes=["report"], status_dependent=True)
def report(view, row):
    out = _report(view, row)
    return {k: out[k] for k in REPORT if k in out}


@FS.feature("avail", REPORT_BODY, positions=QRWT, sources=["injuries"], classes=["report"], status_dependent=True)
def report_body(view, row):
    out = _report(view, row)
    return {k: out[k] for k in REPORT_BODY if k in out}


# ---------------------------------------------------------------------------------------------- news
@FS.feature("avail", NEWS, positions=QRWT, sources=["injuries", "rosters", "player_stats", "team_stats"],
            classes=["report", "roster_prev", "game"], status_dependent=True)
def news(view, row):
    me = _me(view, row["pid"], row["team"])
    f = me["news"]
    if f is None:
        return {}
    out = {"a_" + k: f[k] for k in NEWS_FIELDS}
    out["a_nw_r_inj"] = f["nw_r_inj"]
    if not _team(view, row["team"])["read"]:
        for k in NEWS_THIS_WEEK:
            out[k] = None
    return out


FS.interaction("x_a_r_inj_shr", "a_nw_r_inj * p_lvl_shr", positions=RWT)


# ---------------------------------------------------------------------------------------------- return state
def _episode(view, T, me, pid, team, pos):
    """research_return_ramp.episode on the view: None, or the return episode inside this season."""
    tg = T["weeks"]
    played = {g["week"]: g for g in me["games"] if g["season"] == view.season and g.get("team") == team}
    if not tg or not played:
        return None
    i = len(tg) - 1
    since = 0
    while i >= 0 and tg[i] in played:
        since += 1
        i -= 1
    missed = 0
    while i >= 0 and tg[i] not in played:
        missed += 1
        i -= 1
    if missed == 0 or i < 0 or since > RAMP_MAX:
        return None
    pre_wk = [x for x in tg[:i + 1] if x in played][-RAMP_PRE:]
    ret_wk = tg[len(tg) - since:] if since else []
    snaps = {r.get("game_id"): r.get("offense_pct") for r in view.records("snaps", "pid", pid)}

    def share(x):
        gm = played[x]
        if pos == "RB":
            den = T["rb_car"].get(gm.get("game_id"))
            return _num(gm.get("carries")) / den if den else None
        tr = view.records("team_stats", "team", team)
        den = next((_num(t.get("targets")) for t in reversed(tr) if t.get("game_id") == gm.get("game_id")), 0)
        return _num(gm.get("targets")) / den if den else None

    def lv(wks):
        sn = [snaps.get(played[x].get("game_id")) for x in wks]
        sn = [x for x in sn if isinstance(x, (int, float))]
        sh = [share(x) for x in wks]
        return sn, [x for x in sh if x is not None]
    psn, psh = lv(pre_wk)
    rsn, rsh = lv(ret_wk)
    if not psh:
        return None
    last2 = [_num(g.get("fantasy_points_ppr")) for g in me["games"][-2:]]
    return {"since": since, "missed": missed, "pre_snap": statistics.mean(psn) if psn else None,
            "pre_sh": statistics.mean(psh), "ret_snap": statistics.mean(rsn) if rsn else None,
            "ret_sh": statistics.mean(rsh) if rsh else None,
            "pre_pts": statistics.mean(_num(played[x].get("fantasy_points_ppr")) for x in pre_wk),
            "l2": statistics.mean(last2) if last2 else None}


@FS.feature("avail", RETURN, positions=QRWT, sources=["player_stats", "team_stats", "snaps", "injuries"],
            classes=["game", "report"])
def return_state(view, row):
    pid, team = row["pid"], row["team"]
    T = _team(view, team)
    me = _me(view, pid, team)
    out = {"a_miss": me["miss"], "a_miss_s": me["miss_s"], "a_back": int(me["back"]),
           "a_ret_served": me["served"] if me["miss"] else 0, "a_ret_back1": 0, "a_ret_on": 0}
    e = _episode(view, T, me, pid, team, row["pos"])
    if e is None:
        return out
    out["a_ret_since"], out["a_ret_missed"] = e["since"], e["missed"]
    if e["since"] == 0:
        out["a_ret_back1"] = 1
        return out
    out["a_ret_on"] = 1
    if e["pre_snap"] is not None and e["ret_snap"] is not None:
        out["a_ret_gsnap"] = e["pre_snap"] - e["ret_snap"]
        out["a_ret_gsnap_d"] = out["a_ret_gsnap"] / e["since"]
    if e["ret_sh"] is not None:
        out["a_ret_gsh"] = e["pre_sh"] - e["ret_sh"]
        out["a_ret_gsh_d"] = out["a_ret_gsh"] / e["since"]
    if e["l2"] is not None:
        out["a_ret_gpts"] = e["pre_pts"] - e["l2"]
    return out


# ---------------------------------------------------------------------------------------------- hurt last game
@FS.feature("avail", HURT, positions=RWT, sources=["player_stats", "team_stats", "snaps", "injuries"],
            classes=["game", "report"], status_dependent=True)
def hurt(view, row):
    pid, s = row["pid"], view.season
    me = _me(view, pid, row["team"])
    past = [g for g in me["games"] if g["season"] >= s - 1]
    if len(past) < 3:
        return {}
    snaps = {r.get("game_id"): r.get("offense_pct") for r in view.records("snaps", "pid", pid)}
    sn = [snaps.get(g.get("game_id")) for g in past]
    sn = [x if isinstance(x, (int, float)) else None for x in sn]
    usual = [x for x in sn[-5:-1] if x is not None]
    if sn[-1] is None or not usual:
        return {"a_hurt_last": 0}
    u = statistics.mean(usual)
    last = past[-1]
    nxt = (last["season"], last["week"] + 1)
    drop = sn[-1] < HURT_RATIO * u and u >= HURT_USUAL
    known = nxt in me["listed"] or me["miss"] >= 1
    if drop and not known and not _team(view, row["team"])["read"]:
        return {}   # this week's report would decide it, and it is not out yet (decision 3)
    if not (drop and (known or (s, view.week) in me["listed"])):
        return {"a_hurt_last": 0}

    def m(xs, f):
        return statistics.mean(f(x) for x in xs)
    raw, clean = past[-4:], past[-5:-1]
    pts = lambda g: _num(g.get("fantasy_points_ppr"))  # noqa: E731
    opp = lambda g: _num(g.get("carries")) + _num(g.get("targets"))  # noqa: E731
    sn_raw = [x for x in sn[-4:] if x is not None]
    sn_cl = [x for x in sn[-5:-1] if x is not None]
    return {"a_hurt_last": 1, "a_hurt_d_pts": m(clean, pts) - m(raw, pts), "a_hurt_d_opp": m(clean, opp) - m(raw, opp),
            "a_hurt_d_snap": statistics.mean(sn_cl) - statistics.mean(sn_raw) if sn_raw and sn_cl else None}


# ---------------------------------------------------------------------------------------------- depth
def _charts(view, team):
    """(this chart, previous chart): {slot: {pid: depth}} of the team's latest visible chart week and the one before."""
    def fn():
        weeks: dict = {}
        for r in view.records("depth", "team", team):
            if r.get("group") == "defense" or r.get("pid") is None or r.get("depth") is None:
                continue
            weeks.setdefault((r["season"], r["week"]), {}).setdefault(r.get("slot"), {})
            d = weeks[(r["season"], r["week"])][r.get("slot")]
            d[r["pid"]] = min(d.get(r["pid"], 99), r["depth"])
        ks = sorted(weeks)
        return (weeks[ks[-1]] if ks else None, weeks[ks[-2]] if len(ks) > 1 else None)
    return _memo(view, ("charts", team), fn)


def _ord(chart, pid):
    v = chart[pid]
    return 1 + sum(1 for x in chart.values() if x < v)


@FS.feature("avail", DEPTH, positions=QRWTK, sources=["depth"], classes=["snapshot"])
def depth(view, row):
    cur, prev = _charts(view, row["team"])
    pid = row["pid"]
    slot = row["pos"]
    c = (cur or {}).get(slot) or {}
    if pid not in c:
        return {"a_depth_n": len(c) if cur is not None else None}
    out = {"a_depth_ord": _ord(c, pid), "a_depth_n": len(c)}
    if prev is not None:
        p = prev.get(slot) or {}
        out["a_depth_new"] = int(pid not in p)
        if pid in p:
            out["a_depth_chg"] = out["a_depth_ord"] - _ord(p, pid)
    return out


# ---------------------------------------------------------------------------------------------- roster
@FS.feature("avail", ROSTER, positions=QRWTK, sources=["rosters"], classes=["roster_prev"])
def roster(view, row):
    recs = view.records("rosters", "pid", row["pid"])
    if not recs:
        return {}
    last = recs[-1]
    cat = AV.category(last.get("roster_status"))
    team = row["team"]
    prev = _memo(view, ("roswk", team), lambda: (lambda r: (r["season"], r["week"]) if r else None)(
        view.latest("rosters", "team", team)))
    res_n = 0
    for r in reversed(recs):
        if r["season"] != last["season"] or AV.category(r.get("roster_status")) != AV.LONG_TERM:
            break
        res_n += 1
    return {"a_ros_act": int(cat == AV.HEALTHY), "a_ros_ina": int(cat == AV.OUT), "a_ros_res": int(cat == AV.LONG_TERM),
            "a_ros_nwt": int(cat == AV.NOT_WITH_TEAM), "a_ros_dfr": int(last.get("roster_status_abbr") in NW.DFR_CODES),
            "a_ros_prev_wk": int((last["season"], last["week"]) == prev), "a_ros_team_chg": int(last.get("team") != row["team"]),
            "a_ros_res_n": res_n}


# ---------------------------------------------------------------------------------------------- mates and room
def _others(view, T, team, pid):
    """Teammates in the share window (not him): [(pid, info, state, severity)]."""
    return [(j, p) + _mate_state(view, T, team, j) for j, p in T["players"].items() if j != pid]


@FS.feature("avail", MATES, positions=QRWT, sources=["player_stats", "team_stats", "injuries", "rosters"],
            classes=["game", "report", "roster_prev"], status_dependent=True)
def mates(view, row):
    team, pid = row["team"], row["pid"]
    T = _team(view, team)
    if not T["read"]:
        return {}
    grp = _group(row["pos"])
    out = dict.fromkeys(MATES, 0)
    for j, p, state, _sev in _others(view, T, team, pid):
        tsh, csh = _share(p, "tgt") or 0.0, _share(p, "car") or 0.0
        if state == "q":
            out["a_mate_q_tsh"] += tsh
            out["a_mate_q_csh"] += csh
        if state != "out":
            continue
        if tsh > 0 or csh > 0:
            out["a_mate_out_n"] += 1
        out["a_mate_out_tsh"] += tsh
        out["a_mate_out_csh"] += csh
        out["a_mate_out_tsh_max"] = max(out["a_mate_out_tsh_max"], tsh)
        if p["last"]:
            out["a_mate_out_new_tsh"] += tsh
            out["a_mate_out_new_csh"] += csh
        if _group(p["pos"]) == grp:
            out["a_mate_pos_out_sh"] += _share(p, _usage_key(row["pos"])) or 0.0
        if tsh >= KEY_TSH or csh >= KEY_CSH:
            out["a_mate_key_out"] = 1
    return out


@FS.feature("avail", MATES_NEWS, positions=RWT, sources=["player_stats", "team_stats", "injuries", "rosters"],
            classes=["game", "report", "roster_prev"], status_dependent=True)
def mates_news(view, row):
    """research_news.mate_columns: teammates in his position group (RB; WR+TE) returning from an injury absence and
    expected to play, and core teammates (more usage than him) listed Questionable/Doubtful or limited."""
    team, pid = row["team"], row["pid"]
    T = _team(view, team)
    if not T["read"]:
        return {}
    grp, k = _group(row["pos"]), _usage_key(row["pos"])
    mine = T["players"].get(pid)
    use_me = (_share(mine, k) or 0.0) if mine else 0.0
    out = dict.fromkeys(MATES_NEWS, 0)
    for j, p, state, _sev in _others(view, T, team, pid):
        if _group(p["pos"]) != grp or state == "out":
            continue
        use = _share(p, k) or 0.0
        nj = _me(view, j, team)["news"] or {}
        if nj.get("nw_r_inj") == 1.0:
            out["a_mate_ret_sh"] += use
            if use > use_me:
                out["a_mate_ret_core"] = 1
        if (nj.get("nw_q") == 1.0 or nj.get("nw_lim") == 1.0) and use > use_me:
            out["a_mate_qcore_sh"] += use
    return out


@FS.feature("avail", ROOM, positions=QRWT, sources=["player_stats", "team_stats", "injuries", "rosters", "depth"],
            classes=["game", "report", "roster_prev", "snapshot"], status_dependent=True)
def room(view, row):
    team, pid, pos = row["team"], row["pid"], row["pos"]
    T = _team(view, team)
    if not T["read"]:
        return {}
    k = _usage_key(pos)
    comp = {j: (_share(p, k) or 0.0, state, sev) for j, p, state, sev in _others(view, T, team, pid) if p["pos"] == pos}
    cur, _prev = _charts(view, team)
    for j in ((cur or {}).get(pos) or {}):
        if j != pid and j not in comp:
            comp[j] = (0.0,) + _mate_state(view, T, team, j)
    act = [sh for sh, state, _ in comp.values() if state != "out"]
    best = max(comp.values(), key=lambda v: v[0], default=None)
    return {"a_room_n": len(act), "a_room_best_sh": best[0] if best else None,
            "a_room_best_sev": best[2] if best else None, "a_room_best_act_sh": max(act) if act else None,
            "a_room_act_sh": sum(act)}
