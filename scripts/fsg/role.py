"""fsg/role.py: play-by-play role detail (design: reports/foundation_design.md 1.3, 1.5, 3.3; job 5 of section 7).

Reads the facts `pbp_player` and `pbp_team` (scripts/fs_facts_pbp.py), plus `player_stats` and `snaps` (which games
a player played) and `schedule` (head coaches). Groups:

  role       (pw) a player's role mix: target depth and location, end zone, inside-10 and inside-5, third and fourth
             down, two-minute, neutral and trailing shares of his team's targets and carries, run gaps; his team's
             trailing-pass share in his last games (`p_trail_*`); the dropped RB inputs (`p_role_*`: carry and
             RB-target share, targets per opportunity, carry-share volatility, third-down and two-minute touch
             shares over research_rb's six-game window)
  role_team  (tw) the offence's neutral pass rate, trailing-pass share, inside-10 plays, end-zone targets, depth,
             RB target and carry shares, the top back's carry share (team and head coach: `t_rb1_share_*`)

Names: `p_pbp_adot` is the mean air yards of his targets *that carry air yards* (play-by-play's `air_yards`;
`tgt_ay / tgt_ay_n`). It is not the player group's `p_adot` (nflverse's receiving air yards over *all* his
targets, so a target without air yards counts as 0 there): close, but a distinct metric. Every name starts with
one of `PREFIXES`.

Windows (3.3): l4 (his last 4 games played), s (this season), ps (last season), h4 (every game, half-life 4 games
played); `_n` (the denominator behind the rate: targets, carries, team plays or games) at l4, s and ps.

Decisions (the simplest reading where the design left a choice):
 1. A rate over a window is pooled (sum of numerators / sum of denominators), never a mean of per-game rates;
    a per-game count (`_g`) is the mean over games played. No denominator -> null, `_n` = 0.
 2. Games played: every game with a `player_stats` record, positive offensive snaps or a `pbp_player` record, that
    has a `pbp_team` record for his team (a game without play-by-play is outside every window). A played game
    without targets or carries counts as zeros.
 3. Receiving metrics on RB, WR and TE rows; rushing metrics on QB and RB rows; `p_trail_*` on all four; `p_role_*`
    on RB rows only. A column is null on other positions (the store's rule 7).
 4. `p_role_*` keep research_rb's window: his last 6 games this season, or, with fewer than 4 this season, his last
    6 over this and last season. Carry share and RB-target share are per-game means over games where his team's
    backs had a carry (a target); volatility is their population SD with 3+ games, else null.
 5. Head coach (`t_rb1_share_hc`): the coach of the row's game (schedule, known before kickoff) and every visible
    team-game he coached, any team, from the first cached season. The coach of a past game comes from that game's
    schedule record; schedule records of the row's own week are never read for past games.
Standard library only.
"""
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import features_store as FS  # noqa: E402

WINDOWS = ("l4", "s", "ps", "h4")
N_WINDOWS = ("l4", "s", "ps")
HALF_LIFE = 4.0
RECV_POS = ("RB", "WR", "TE")
RUSH_POS = ("QB", "RB")
ALL_POS = ("QB", "RB", "WR", "TE")
SITU = ("i10", "i5", "3d", "2m", "neu", "trail")
# Every column this module registers starts with one of these (tests.test_fs_role checks it): the player group
# (fsg/player.py) owns the other p_ names, so a play-by-play metric that echoes one of its names takes `p_pbp_`.
PREFIXES = ("p_pbp_", "p_tgt_", "p_car_", "p_trail_", "p_role_", "t_")

# (name, numerator, denominator, kind): kind "own" (his record), "team" (his team's that game), "game" (games)
RECV = [("p_pbp_adot", "tgt_ay", "tgt_ay_n", "own"),
        ("p_tgt_beh_sh", "tgt_beh", "tgt", "own"),
        ("p_tgt_short_sh", "tgt_short", "tgt", "own"),
        ("p_tgt_inter_sh", "tgt_mid", "tgt", "own"),
        ("p_tgt_deep_sh", "tgt_deep", "tgt", "own"),
        ("p_tgt_mdl_sh", "tgt_middle", "tgt_loc_n", "own"),
        ("p_tgt_ez_g", "tgt_ez", None, "game"),
        ("p_tgt_ez_tsh", "tgt_ez", "tgt_ez", "team")] + \
       [(f"p_tgt_{x}_tsh", f"tgt_{x}", f"tgt_{x}", "team") for x in SITU]
RUSH = [("p_car_i10_g", "car_i10", None, "game"),
        ("p_car_i5_g", "car_i5", None, "game")] + \
       [(f"p_car_{x}_tsh", f"car_{x}", f"car_{x}", "team") for x in SITU] + \
       [("p_car_end_sh", "car_end", "car_gap_n", "own"),
        ("p_car_tackle_sh", "car_tackle", "car_gap_n", "own"),
        ("p_car_guard_sh", "car_guard", "car_gap_n", "own"),
        ("p_car_mid_sh", "car_mid", "car_gap_n", "own")]
TEAM = [("t_neu_pass_rate", "neu_db", ("neu_db", "neu_rush")),
        ("t_trail_sh", "pa_trail", "pa"),
        ("t_i10_plays_g", "plays_i10", None),
        ("t_ez_tgt_g", "tgt_ez", None),
        ("t_deep_sh", "tgt_deep", "tgt"),
        ("t_adot", "tgt_ay", "tgt_ay_n"),
        ("t_rb_tgt_sh", "rb_tgt", "tgt"),
        ("t_rb_car_sh", "rb_car", "car"),
        ("t_rb1_share", "rb1_car", "rb_car")]
ROLE = ("p_role_csh_l6", "p_role_rtsh_l6", "p_role_tpo_l6", "p_role_cvol_l6", "p_role_3d_l6", "p_role_2m_l6",
        "p_role_l6_n")


def names(metrics):
    return [f"{m[0]}_{w}" for m in metrics for w in WINDOWS] + [f"{m[0]}_{w}_n" for m in metrics for w in N_WINDOWS]


def _get(rec, k):
    if isinstance(k, tuple):
        return sum(rec.get(x, 0) for x in k)
    return rec.get(k, 0)


def _windows(games, season):
    """{window: [(weight, game)]} over games (oldest first), each game (season, own record, team record)."""
    n = len(games)
    return {"l4": [(1.0, g) for g in games[-4:]],
            "s": [(1.0, g) for g in games if g[0] == season],
            "ps": [(1.0, g) for g in games if g[0] == season - 1],
            "h4": [(0.5 ** ((n - 1 - i) / HALF_LIFE), g) for i, g in enumerate(games)]}


def _rates(metrics, games, season, own_of, team_of):
    out = {}
    win = _windows(games, season)
    for name, num, den, kind in metrics:
        for w, gs in win.items():
            a = b = 0.0
            for wt, g in gs:
                a += wt * _get(own_of(g), num)
                b += wt * (1.0 if kind == "game" else _get(own_of(g) if kind == "own" else team_of(g), den))
            out[f"{name}_{w}"] = a / b if b > 0 else None
            if w in N_WINDOWS:
                out[f"{name}_{w}_n"] = b
    return out


def played_games(view, pid):
    """[(season, week, game_id, team, own pbp record or {}, team pbp record)], oldest first: decision 2."""
    own = {r["game_id"]: r for r in view.records("pbp_player", "pid", pid)}
    played = {}
    for r in view.records("player_stats", "pid", pid):
        if r.get("game_id"):
            played.setdefault(r["game_id"], (r["season"], r["week"], r.get("team")))
    for r in view.records("snaps", "pid", pid):
        if r.get("game_id") and (r.get("offense_snaps") or 0) > 0:
            played.setdefault(r["game_id"], (r["season"], r["week"], r.get("team")))
    for gid, r in own.items():
        played[gid] = (r["season"], r["week"], r["team"])
    out = []
    for gid, (s, w, t) in played.items():
        tr = [x for x in view.records("pbp_team", "game_id", gid) if x["team"] == t]
        if tr:
            out.append((s, w, gid, t, own.get(gid, {}), tr[0]))
    out.sort(key=lambda g: (g[0], g[1]))
    return out


def _games(view, row):
    key = ("role_games", row["pid"], view.season, view.week)
    hit = view.memo.get(key)
    if hit is None:
        hit = view.memo[key] = [(g[0], g[4], g[5]) for g in played_games(view, row["pid"])]
    return hit


_OWN = lambda g: g[1]   # noqa: E731
_TEAM = lambda g: g[2]  # noqa: E731


@FS.feature("role", names(RECV), positions=RECV_POS, sources=["pbp_player", "pbp_team", "player_stats", "snaps"],
            classes=["game"])
def receiving(view, row):
    return _rates(RECV, _games(view, row), row["season"], _OWN, _TEAM)


@FS.feature("role", names(RUSH), positions=RUSH_POS, sources=["pbp_player", "pbp_team", "player_stats", "snaps"],
            classes=["game"])
def rushing(view, row):
    return _rates(RUSH, _games(view, row), row["season"], _OWN, _TEAM)


@FS.feature("role", ["p_trail_l1", "p_trail_l4", "p_trail_l4_n"], positions=ALL_POS,
            sources=["pbp_player", "pbp_team", "player_stats", "snaps"], classes=["game"])
def trailing(view, row):
    """His team's share of pass attempts thrown while trailing by 9+, in his last game and his last 4 (rule 3's
    reason: a game whose volume came from chasing)."""
    games = _games(view, row)
    out = {}
    for name, gs in (("l1", games[-1:]), ("l4", games[-4:])):
        a = sum(g[2].get("pa_trail", 0) for g in gs)
        b = sum(g[2].get("pa", 0) for g in gs)
        out[f"p_trail_{name}"] = a / b if b else None
    out["p_trail_l4_n"] = sum(g[2].get("pa", 0) for g in games[-4:])
    return out


@FS.feature("role", list(ROLE), positions=["RB"], sources=["pbp_player", "pbp_team", "player_stats", "snaps"],
            classes=["game"])
def rb_role(view, row):
    """research_rb's dropped inputs (decision 4)."""
    games, s = _games(view, row), row["season"]
    cur = [g for g in games if g[0] == s][-6:]
    win = cur if len(cur) >= 4 else [g for g in games if g[0] >= s - 1][-6:]
    shs = [g[1].get("car", 0) / g[2]["rb_car"] for g in win if g[2].get("rb_car", 0) > 0]
    rts = [g[1].get("tgt", 0) / g[2]["rb_tgt"] for g in win if g[2].get("rb_tgt", 0) > 0]
    tgt = sum(g[1].get("tgt", 0) for g in win)
    car = sum(g[1].get("car", 0) for g in win)
    t3 = sum(g[1].get("tgt_3d", 0) + g[1].get("car_3d", 0) for g in win)
    t2 = sum(g[1].get("tgt_2m", 0) + g[1].get("car_2m", 0) for g in win)
    opp = tgt + car
    return {"p_role_csh_l6": statistics.mean(shs) if shs else None,
            "p_role_rtsh_l6": statistics.mean(rts) if rts else None,
            "p_role_tpo_l6": tgt / opp if opp else None,
            "p_role_cvol_l6": statistics.pstdev(shs) if len(shs) >= 3 else None,
            "p_role_3d_l6": t3 / opp if opp else None,
            "p_role_2m_l6": t2 / opp if opp else None,
            "p_role_l6_n": len(win)}


TEAM_M = [(n, num, den, "game" if den is None else "own") for n, num, den in TEAM]


@FS.feature("role_team", names(TEAM_M), table="tw", sources=["pbp_team"], classes=["game"])
def team_role(view, row):
    games = [(r["season"], r, r) for r in view.records("pbp_team", "team", row["team"])]
    return _rates(TEAM_M, games, row["season"], _OWN, _OWN)


def _coach(rec, team):
    if not rec:
        return None
    return rec.get("home_coach") if rec.get("home") == team else rec.get("away_coach") if rec.get("away") == team \
        else None


def _coach_table(view):
    """{coach: [top back's carries, backs' carries, games]} over every visible past team-game (memo per as-of week)."""
    key = ("role_hc", view.season, view.week)
    hit = view.memo.get(key)
    if hit is not None:
        return hit
    cut = (view.season, view.week)
    coach = {}
    for g in view.records("schedule"):
        if g["known"] < cut:
            coach[(g["game_id"], g.get("home"))] = g.get("home_coach")
            coach[(g["game_id"], g.get("away"))] = g.get("away_coach")
    out = {}
    for r in view.records("pbp_team"):
        c = coach.get((r["game_id"], r["team"]))
        if c and r.get("rb_car", 0) > 0:
            a = out.setdefault(c, [0, 0, 0])
            a[0] += r.get("rb1_car", 0)
            a[1] += r["rb_car"]
            a[2] += 1
    view.memo[key] = out
    return out


@FS.feature("role_team", ["t_rb1_share_hc", "t_rb1_share_hc_n"], table="tw", sources=["pbp_team", "schedule"],
            classes=["game", "pregame"])
def coach_rb1(view, row):
    """The top back's share of the backs' carries in the games the row's head coach coached before this week."""
    c = _coach(view.game(row["game_id"]), row["team"])
    a = _coach_table(view).get(c) if c else None
    return {"t_rb1_share_hc": a[0] / a[1] if a and a[1] else None, "t_rb1_share_hc_n": a[2] if a else 0}
