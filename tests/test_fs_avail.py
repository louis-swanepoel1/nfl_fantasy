"""Offline tests for scripts/fsg/avail.py, the availability, news and room-structure group (Phase 2 job 8):
T1 truncation and T2 poison through the store's own checkers on a synthetic league; the row's own week's roster
status is unreachable; a mid-week practice line is never read as final; the status table is status.py's (no
second copy); hand-computed values for one input of each family (a player back from two missed games; a teammate
ruled out with a 25% target share; a depth-chart demotion). No network, standard library only.
    python -m unittest tests.test_fs_avail -v
"""
import ast
import datetime as dt
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import features_store as FS  # noqa: E402
import fs_facts as FF  # noqa: E402
import fs_synth as S  # noqa: E402
import status as AV_TABLE  # noqa: E402

FS.discover()
A = sys.modules["fsg_avail"]   # the group module, through the store's own discovery
AVAIL_PY = ROOT / "scripts" / "fsg" / "avail.py"
OTHER_GROUPS = ("player", "role", "role_team", "legacy", "unplayed")
CLASS = {"schedule": "pregame", "player_stats": "game", "team_stats": "game", "snaps": "game",
         "injuries": "report", "rosters": "roster_prev", "depth": "snapshot", "players": "static"}
ROLES = (("QB", "QB"), ("RB1", "RB"), ("RB2", "RB"), ("WR1", "WR"), ("WR2", "WR"), ("WR3", "WR"), ("TE1", "TE"),
         ("TE2", "TE"), ("K", "K"))
INJ = ("Hamstring", "Knee", "Ankle", "Foot", "Groin", "Concussion", "Shoulder", "Back", "Illness", "Jaw",
       "Not injury related - personal")
PRAC = ("Full Participation in Practice", "Limited Participation in Practice", "Did Not Participate In Practice")


def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _ko(g):
    return dt.datetime.strptime(g["kickoff_utc"], "%Y-%m-%dT%H:%M:%SZ")


def roster():
    return [{"pid": f"00-{t}{r}", "pos": p, "team": t, "sleeper_id": None} for t in S.TEAMS for r, p in ROLES]


def rich_facts(seed=5):
    """The synthetic league's schedule with deeper rooms (two backs, three receivers, two tight ends, a kicker) and
    every source the group reads, under nflverse's field names: absences with listings, reserve lists, mid-week
    lines, post-kickoff listings, weekly depth charts."""
    rng = random.Random(seed)
    sched = S.make_facts().rows("schedule")
    out = {k: [] for k in CLASS}
    out["schedule"] = sched
    out["players"] = [{"known": (0, 0), "pid": p["pid"], "pos": p["pos"], "team": p["team"]} for p in roster()]
    res = {p["pid"]: set() for p in roster()}
    for p in roster():
        if rng.random() < 0.25:   # a stint on a reserve list
            s = rng.choice(S.SEASONS)
            w0 = rng.randint(1, 2)
            res[p["pid"]] |= {(s, w) for w in range(w0, w0 + rng.randint(1, 4))}
    for g in sched:
        s, w, ko = g["season"], g["week"], _ko(g)
        for team in (g["home"], g["away"]):
            tot = {"targets": 0, "carries": 0, "attempts": 0}
            mine = [p for p in roster() if p["team"] == team]
            order = {}
            for p in mine:
                pid = p["pid"]
                on_res = (s, w) in res[pid]
                st = "" if on_res else rng.choices(["", "Questionable", "Doubtful", "Out"], [6, 2, 1, 1])[0]
                listed = st or rng.random() < 0.2
                if listed and not on_res:
                    base = {"known": (s, w), "pid": pid, "team": team, "season": s, "week": w,
                            "game_id": g["game_id"], "practice": rng.choice(PRAC), "injury": rng.choice(INJ)}
                    if st:
                        base["status"] = st
                    if rng.random() < 0.3:   # a mid-week line before the final one (live only)
                        out["injuries"].append(dict(base, utc=_iso(ko - dt.timedelta(days=3)), final=0,
                                                    status="Out", practice=PRAC[2]))
                    out["injuries"].append(dict(base, utc=_iso(ko - dt.timedelta(hours=24)), final=1))
                scratch = not listed and not on_res and rng.random() < 0.08   # a healthy scratch: no listing
                rs = "RES" if on_res else "INA" if st == "Out" else rng.choice(["INA", "DEV"]) if scratch else "ACT"
                if rs != "DEV" or rng.random() < 0.5:   # else off every roster that week
                    moved = pid.endswith("WR3") and (s, w) <= (S.SEASONS[-1], 2) and s == S.SEASONS[-1]
                    out["rosters"].append({"known": (s, w), "pid": pid, "team": "ZZZ" if moved else team,
                                           "season": s, "week": w,
                                           "position": p["pos"], "roster_status": rs,
                                           "roster_status_abbr": rng.choice(["R01", "R48"]) if on_res else "A01"})
                if rs not in ("RES", "DEV"):   # off the chart while on a reserve list or the practice squad
                    order[pid] = rng.random()
                if on_res or scratch or st in ("Out", "Doubtful") or p["pos"] == "K":
                    continue
                tgt = rng.randint(0, 10) if p["pos"] in ("RB", "WR", "TE") else 0
                car = rng.randint(0, 16) if p["pos"] in ("RB", "QB") else 0
                att = rng.randint(25, 40) if p["pos"] == "QB" else 0
                tot["targets"] += tgt
                tot["carries"] += car
                tot["attempts"] += att
                k = {"known": (s, w), "pid": pid, "team": team, "game_id": g["game_id"], "season": s, "week": w}
                out["player_stats"].append(dict(k, position=p["pos"], targets=tgt, carries=car, attempts=att,
                                                 fantasy_points_ppr=round(rng.uniform(0, 25), 2)))
                if rng.random() < 0.9:
                    out["snaps"].append(dict(k, offense_pct=round(rng.uniform(0.1, 1.0), 2)))
                if rng.random() < 0.1:   # hurt in the game: listed after kickoff (never this row's)
                    out["injuries"].append({"known": (s, w), "utc": _iso(ko + dt.timedelta(hours=2)), "pid": pid,
                                            "team": team, "season": s, "week": w, "game_id": g["game_id"],
                                            "status": "Out", "final": 1})
            out["team_stats"].append({"known": (s, w), "team": team, "game_id": g["game_id"], "season": s, "week": w,
                                      **tot})
            for pos in ("QB", "RB", "WR", "TE", "K"):
                grp = sorted((p for p in mine if p["pos"] == pos and p["pid"] in order), key=lambda p: order[p["pid"]])
                for i, p in enumerate(grp):
                    d = i // 2 + 1 if pos == "WR" else i + 1   # receivers by side: two at depth 1 (the weekly format)
                    out["depth"].append({"known": (s, w), "utc": _iso(ko - dt.timedelta(hours=24)), "season": s,
                                         "week": w, "team": team, "game_id": g["game_id"], "pid": p["pid"],
                                         "group": "special" if pos == "K" else "offense", "slot": pos, "depth": d})
    f = FS.Facts(stamps={s: f"avail{seed}-{s}" for s in S.SEASONS})
    for src, rows in out.items():
        FF.add(f, src, CLASS[src], rows)
    return f


def universe(facts, season):
    by_team = {}
    for p in facts.rows("players"):
        by_team.setdefault(p["team"], []).append(p)
    pw = []
    for g in facts.rows("schedule"):
        if g["season"] != season:
            continue
        for team, opp, home in ((g["home"], g["away"], 1), (g["away"], g["home"], 0)):
            base = {"season": season, "week": g["week"], "team": team, "opp": opp, "game_id": g["game_id"],
                    "home": home, "in_champ": int(g["week"] >= 2), "kickoff_utc": g["kickoff_utc"]}
            pw += [dict(base, pid=p["pid"], pos=p["pos"], sleeper_id=None) for p in by_team[team]]
            pw.append(dict(base, pid=f"DEF_{team}", pos="DEF", sleeper_id=None))
    return dict(FS.default_universe(facts, season), pw=pw)


def registry():
    return FS.fresh_registry()


def compute(facts, rows, reg=None):
    reg = reg or registry()
    cols = FS.compute(facts, reg.by("avail", "pw"), rows, "pw")
    return [{n: v[i] for n, v in cols.items()} for i in range(len(rows))]


# ---------------------------------------------------------------------------------------------- hand league
SEASON = 2025
TEAM, OPP = "AAA", "BBB"
P, M, Q, R = "00-P", "00-M", "00-Q", "00-R"   # P: receiver back from 2 games; M: receiver ruled out; Q, R: WRs


def hand_sched(weeks=range(1, 8)):
    out = []
    for w in weeks:
        ko = dt.datetime(SEASON, 9, 7, 17) + dt.timedelta(weeks=w - 1)
        out.append({"known": (SEASON, w), "utc": _iso(ko - dt.timedelta(minutes=90)), "season": SEASON, "week": w,
                    "game_id": f"{SEASON}_{w:02d}_{OPP}_{TEAM}", "home": TEAM, "away": OPP, "kickoff_utc": _iso(ko)})
    return out


def hand_facts(extra_inj=(), extra_ros=(), depth=None, last=7, bye=None, p_play=(1, 2, 5, 6), p_out=(3, 4),
               p_ina=(3, 4), p_res=(), team_line=True):
    """Weeks 1 to last - 1 played (none on the bye). Team targets 40 a game. P (WR) plays p_play (6 targets, snap 0.8;
    in week 5 3 targets, 0.5), is listed Out (Hamstring) in p_out, game-day inactive in p_ina and on a reserve list in
    p_res (rosters). M (WR) plays every game with 10 targets of 40 (25%) and is Out on the last week's final report.
    Q (WR) plays every game with 4 targets. R (TE) is on the chart only; with team_line he is on every week's final
    report (full practice, no status), so the team has a final line each week."""
    sched = [g for g in hand_sched(range(1, last + 1)) if g["week"] != bye]
    stats, team, snaps, inj, ros = [], [], [], list(extra_inj), []
    for g in sched:
        w = g["week"]
        k = lambda pid: {"known": (SEASON, w), "pid": pid, "team": TEAM, "game_id": g["game_id"], "season": SEASON,  # noqa: E731
                         "week": w}
        if w < last:
            team.append({"known": (SEASON, w), "team": TEAM, "game_id": g["game_id"], "season": SEASON, "week": w,
                         "targets": 40, "carries": 25, "attempts": 38})
            if w in p_play:
                stats.append(dict(k(P), position="WR", targets=6 if w != 5 else 3, carries=0,
                                  fantasy_points_ppr=12.0 if w != 5 else 6.0))
                snaps.append(dict(k(P), offense_pct=0.8 if w != 5 else 0.5))
            stats.append(dict(k(M), position="WR", targets=10, carries=0, fantasy_points_ppr=15.0))
            stats.append(dict(k(Q), position="WR", targets=4, carries=0, fantasy_points_ppr=5.0))
        ko = _ko(g)
        if w in p_out:
            inj.append(dict(k(P), utc=_iso(ko - dt.timedelta(hours=24)), status="Out", injury="Hamstring",
                            practice=PRAC[2], final=1))
        if w == last:
            inj.append(dict(k(M), utc=_iso(ko - dt.timedelta(hours=24)), status="Out", injury="Knee",
                            practice=PRAC[2], final=1))
        if team_line:
            inj.append(dict(k(R), utc=_iso(ko - dt.timedelta(hours=25)), practice=PRAC[0], final=1))
        for pid in (P, M, Q):
            st = ("RES" if w in p_res else "INA" if w in p_ina else "ACT") if pid == P else "ACT"
            ros.append(dict(k(pid), position="WR", roster_status=st,
                            roster_status_abbr="R01" if st == "RES" else "A01"))
    ros += list(extra_ros)   # after the regular lines: the latest record of its week
    f = FS.Facts(stamps={SEASON: "hand"})
    FF.add(f, "schedule", "pregame", sched)
    FF.add(f, "player_stats", "game", stats)
    FF.add(f, "team_stats", "game", team)
    FF.add(f, "snaps", "game", snaps)
    FF.add(f, "injuries", "report", inj)
    FF.add(f, "rosters", "roster_prev", ros)
    FF.add(f, "depth", "snapshot", depth or [])
    return f


def hand_row(facts, week, pid, pos="WR"):
    g = [x for x in facts.rows("schedule") if x["week"] == week][0]
    return {"season": SEASON, "week": week, "pid": pid, "pos": pos, "team": TEAM, "opp": OPP, "game_id": g["game_id"],
            "home": 1, "kickoff_utc": g["kickoff_utc"], "sleeper_id": None, "in_champ": 1}


def one(facts, week, pid, pos="WR"):
    return compute(facts, [hand_row(facts, week, pid, pos)])[0]


def depth_chart(w, order, hours=24):
    """The team's WR chart of week w in this order, published `hours` before kickoff (negative: after it)."""
    g = [x for x in hand_sched() if x["week"] == w][0]
    return [{"known": (SEASON, w), "utc": _iso(_ko(g) - dt.timedelta(hours=hours)), "season": SEASON, "week": w,
             "team": TEAM, "game_id": g["game_id"], "pid": pid, "group": "offense", "slot": "WR", "depth": d}
            for d, pid in enumerate(order, 1)]


# ---------------------------------------------------------------------------------------------- tests
class TestLeaks(unittest.TestCase):
    """T1/T2 for the group, through the store's own checkers (fresh group modules, an empty memo each side)."""

    @classmethod
    def setUpClass(cls):
        cls.facts = rich_facts()

    def test_t1_truncation(self):
        self.assertEqual(FS.truncation_check(self.facts, seasons=S.SEASONS, groups=["avail"], universe_fn=universe), {})

    def test_t2_poison(self):
        self.assertEqual(FS.poison_check(self.facts, seasons=S.SEASONS, groups=["avail"], universe_fn=universe), {})

    def test_every_family_has_values(self):
        rows = [r for s in S.SEASONS for r in universe(self.facts, s)["pw"]]
        got = compute(self.facts, rows)
        names = [n for f in registry().by("avail", "pw") for n in f.names]
        for n in names:
            vals = {g[n] for g in got if g[n] is not None}
            self.assertGreater(len(vals), 1 if n != "a_report_final" else 0, n)   # not empty, not constant
        self.assertTrue(all(not any(v is not None for v in g.values()) for r, g in zip(rows, got) if r["pos"] == "DEF"))

    def test_no_duplicate_columns(self):
        rows = [r for s in S.SEASONS for r in universe(self.facts, s)["pw"] if r["pos"] != "DEF"]
        got = compute(self.facts, rows)
        names = [n for f in registry().by("avail", "pw") for n in f.names]
        self.assertEqual(len(names), len(set(names)))
        seen = {}
        for n in names:
            key = tuple(g[n] for g in got)
            if key in seen:
                self.fail(f"{n} duplicates {seen[key]}")
            seen[key] = n


class TestPointInTime(unittest.TestCase):
    def test_own_week_roster_unreachable(self):
        """Flipping the row's own week's roster status (to a reserve list, another team) changes nothing; the week
        before is read. A roster status in any same-week class is refused by the facts layer."""
        base = hand_facts()
        flip = hand_facts(extra_ros=[{"known": (SEASON, 6), "pid": "00-Q", "team": "ZZZ", "season": SEASON, "week": 6,
                                      "roster_status": "RES", "roster_status_abbr": "R01"}])
        a, b = one(base, 6, Q), one(flip, 6, Q)
        self.assertEqual(a, b)
        self.assertEqual((a["a_ros_act"], a["a_ros_prev_wk"]), (1, 1))
        c = one(flip, 7, Q)   # the next week sees it
        self.assertEqual((c["a_ros_res"], c["a_ros_team_chg"]), (1, 1))
        self.assertEqual(one(base, 4, P)["a_ros_ina"], 1)   # week 3's game-day inactive, read in week 4
        f = FS.Facts()
        with self.assertRaises(FF.BlockedField):
            FF.add(f, "injuries", "report", [{"known": (SEASON, 6), "utc": "2025-10-01T00:00:00Z", "pid": Q,
                                              "roster_status": "RES"}])

    def test_midweek_line_never_final(self):
        g7 = [x for x in hand_sched() if x["week"] == 7][0]
        ko = _ko(g7)
        mid = {"known": (SEASON, 7), "pid": Q, "team": TEAM, "season": SEASON, "week": 7, "game_id": g7["game_id"],
               "status": "Out", "practice": PRAC[2], "injury": "Ankle", "final": 0}
        # only mid-week lines of the team: nothing of this week's report is read
        f = hand_facts()
        f2 = hand_facts()
        inj = [r for r in f2.rows("injuries") if r["week"] != 7] + [dict(mid, utc=_iso(ko - dt.timedelta(days=3)))]
        FF.add(f2, "injuries", "report", inj)
        got = one(f2, 7, Q)
        self.assertEqual(got["a_report_final"], 0)
        for n in A.REPORT[1:] + A.REPORT_BODY + A.MATES + A.ROOM + sorted(A.NEWS_THIS_WEEK):
            self.assertIsNone(got[n], n)
        self.assertEqual(one(f, 7, Q)["a_report_final"], 1)
        # a mid-week line next to the final one (even a later one): the final line is read
        fin = dict(mid, final=1, status="Questionable", practice=PRAC[1], utc=_iso(ko - dt.timedelta(hours=24)))
        late = dict(mid, utc=_iso(ko - dt.timedelta(hours=2)))
        for extra in ([dict(mid, utc=_iso(ko - dt.timedelta(days=3))), fin], [fin, late]):
            got = one(hand_facts(extra_inj=extra), 7, Q)
            self.assertEqual((got["a_report_final"], got["a_rep_sev"], got["a_rep_prac"], got["a_rep_qd"],
                              got["a_rep_body_ankle"]), (1, 1, 2, 1, 1))


    def test_no_line_is_not_healthy(self):
        """No line of the team this week (every Monday or Tuesday live build) is "not yet", never "nobody listed":
        a_report_final 0, every report, news-this-week, mates and room column null, so a returner is not read clean.
        Earlier weeks are still read."""
        got = one(hand_facts(team_line=False), 5, P)   # back from two games; nobody of the team listed in week 5
        self.assertEqual(got["a_report_final"], 0)
        for n in A.REPORT[1:] + A.REPORT_BODY + A.MATES + A.MATES_NEWS + A.ROOM + sorted(A.NEWS_THIS_WEEK):
            self.assertIsNone(got[n], n)
        self.assertEqual((got["a_miss"], got["a_back"], got["a_nw_r_soft"], got["a_nw_r_long"]), (2, 1, 1, 0))
        got = one(hand_facts(), 5, P)   # the team's final report is out and he is off it: clean
        self.assertEqual((got["a_report_final"], got["a_rep_on"], got["a_nw_r_clean"], got["a_nw_r_inj"]), (1, 0, 1, 1))


class TestStatusTable(unittest.TestCase):
    def test_status_table_is_status_py(self):
        """The group reads status.py's table (imported, the same module object) and holds no status string of its
        own: no string constant in its source is a key of status.STATUS, and it defines no status mapping."""
        self.assertIs(A.AV, AV_TABLE)
        tree = ast.parse(AVAIL_PY.read_text())
        consts = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        self.assertEqual(consts & set(AV_TABLE.STATUS), set())
        self.assertEqual(consts & {s.upper() for s in AV_TABLE.STATUS}, set())
        imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        self.assertIn("status", imports)

    def test_severity_follows_the_table(self):
        """A string only status.py knows (Sleeper's 'Sus') is read through it: ruled out, severity 3."""
        g7 = [x for x in hand_sched() if x["week"] == 7][0]
        sus = {"known": (SEASON, 7), "pid": Q, "team": TEAM, "season": SEASON, "week": 7, "game_id": g7["game_id"],
               "status": "Sus", "utc": _iso(_ko(g7) - dt.timedelta(hours=24)), "final": 1}
        got = one(hand_facts(extra_inj=[sus]), 7, Q)
        self.assertEqual((got["a_rep_sev"], got["a_rep_on"]), (AV_TABLE.severity("Sus"), 1))
        self.assertEqual(got["a_rep_sev"], 3)


class TestHand(unittest.TestCase):
    """Hand-computed values, one input of each family."""

    def test_back_from_two_missed_games(self):
        f = hand_facts()
        got = one(f, 5, P)
        # weeks 3 and 4 missed (team played both), listed Out with a hamstring both weeks
        self.assertEqual((got["a_miss"], got["a_miss_s"], got["a_back"], got["a_ret_served"]), (2, 2, 1, 0))
        self.assertEqual((got["a_ret_back1"], got["a_ret_on"], got["a_ret_since"], got["a_ret_missed"]), (1, 0, 0, 2))
        self.assertIsNone(got["a_ret_gsh"])
        self.assertEqual((got["a_nw_r_inj"], got["a_nw_r_soft"], got["a_nw_r_ir"], got["a_nw_r_noinj"],
                          got["a_nw_r_clean"], got["a_nw_r_long"]), (1, 1, 0, 0, 1, 0))
        # week 6: the second game back. Pre-absence share 6/40 = .15 and snaps .8; game 1 back 3/40 = .075, .5
        got = one(f, 6, P)
        self.assertEqual((got["a_miss"], got["a_back"], got["a_ret_on"], got["a_ret_since"], got["a_ret_missed"]),
                         (0, 0, 1, 1, 2))
        self.assertAlmostEqual(got["a_ret_gsh"], 0.15 - 0.075)
        self.assertAlmostEqual(got["a_ret_gsnap"], 0.8 - 0.5)
        self.assertAlmostEqual(got["a_ret_gsnap_d"], 0.3)
        self.assertAlmostEqual(got["a_ret_gpts"], 12.0 - (12.0 + 6.0) / 2)   # pre 12 a game; last two 12 (wk 2), 6
        # off the report while missing (reserve list): both missed games served off it
        f2 = hand_facts()
        FF.add(f2, "injuries", "report", [])
        got = one(f2, 5, P)
        self.assertEqual((got["a_ret_served"], got["a_miss"]), (2, 2))

    def test_injury_return_reads_the_absence_only(self):
        """a_nw_r_inj looks only at the weeks after his last played game: a Questionable listing in the week he last
        played does not make an absence of healthy scratches an injury (news.py's n + 2 week look-back reaches it)."""
        g2 = [x for x in hand_sched() if x["week"] == 2][0]
        q2 = {"known": (SEASON, 2), "pid": P, "team": TEAM, "season": SEASON, "week": 2, "game_id": g2["game_id"],
              "status": "Questionable", "injury": "Ankle", "practice": PRAC[1], "final": 1,
              "utc": _iso(_ko(g2) - dt.timedelta(hours=24))}
        got = one(hand_facts(extra_inj=[q2], p_out=()), 5, P)   # inactive in weeks 3 and 4, never listed
        self.assertEqual((got["a_miss"], got["a_back"]), (2, 1))
        self.assertEqual((got["a_nw_r_inj"], got["a_nw_r_noinj"], got["a_nw_r_soft"]), (0, 1, 0))

    def test_reserve_list_across_a_bye(self):
        """On a reserve list in week 3, bye in week 4, back in week 5: the latest roster record of the absence (week
        3) sets the reserve flag (news.py reads only the week before, which has no record after a bye)."""
        got = one(hand_facts(bye=4, p_out=(), p_ina=(), p_res=(3,)), 5, P)
        self.assertEqual((got["a_miss"], got["a_back"]), (1, 1))
        self.assertEqual((got["a_nw_r_ir"], got["a_nw_r_noinj"], got["a_nw_r_inj"]), (1, 0, 1))
        # the week before (the bye) has no roster record of the team: the team's last roster week (3) is the
        # previous week
        self.assertEqual((got["a_ros_res"], got["a_ros_prev_wk"]), (1, 1))
        self.assertEqual(one(hand_facts(bye=4, p_out=(), p_ina=(), p_res=(3,)), 5, Q)["a_ros_prev_wk"], 1)

    def test_long_absence_uncapped(self):
        """Twelve games missed, listed only in the first two: still an injury return, and a long one."""
        got = one(hand_facts(last=16, p_play=(1, 2, 15), p_ina=range(3, 15)), 15, P)
        self.assertEqual((got["a_miss"], got["a_back"]), (12, 1))
        self.assertEqual((got["a_nw_r_inj"], got["a_nw_r_long"], got["a_nw_r_soft"], got["a_nw_r_noinj"]),
                         (1, 1, 1, 0))

    def test_teammate_ruled_out_with_a_quarter_of_the_targets(self):
        got = one(hand_facts(), 7, Q)
        self.assertAlmostEqual(got["a_mate_out_tsh"], 0.25)   # M: 60 of 240 targets in his six games
        self.assertAlmostEqual(got["a_mate_out_tsh_max"], 0.25)
        self.assertAlmostEqual(got["a_mate_out_new_tsh"], 0.25)   # he played week 6
        self.assertAlmostEqual(got["a_mate_pos_out_sh"], 0.25)
        self.assertEqual((got["a_mate_out_n"], got["a_mate_key_out"], got["a_mate_out_csh"]), (1, 1, 0))
        self.assertEqual(got["a_mate_q_tsh"], 0)
        # the room: M out (best share .25, severity 3), P active (24 of 160 in his four games = .15)
        self.assertEqual((got["a_room_n"], got["a_room_best_sev"]), (1, 3))
        self.assertAlmostEqual(got["a_room_best_sh"], 0.25)
        self.assertAlmostEqual(got["a_room_best_act_sh"], (6 + 6 + 3 + 6) / 160)
        # a week earlier he was not out
        self.assertEqual(one(hand_facts(), 6, Q)["a_mate_out_tsh"], 0)

    def test_depth_chart_demotion(self):
        f = hand_facts(depth=depth_chart(4, [P, Q, M]) + depth_chart(5, [Q, M, P]))
        got = one(f, 5, P)
        self.assertEqual((got["a_depth_ord"], got["a_depth_n"], got["a_depth_chg"], got["a_depth_new"]), (3, 3, 2, 0))
        self.assertNotIn("a_depth", got)   # dropped: the chart's own value means different things by format
        self.assertEqual(one(f, 5, Q)["a_depth_chg"], -1)
        got = one(f, 6, P)   # no chart for week 6 yet: the latest (week 5) and the one before it
        self.assertEqual((got["a_depth_ord"], got["a_depth_chg"]), (3, 2))
        self.assertIsNone(one(f, 4, P)["a_depth_chg"])   # no earlier chart

    def test_post_kickoff_chart_never_read(self):
        """A chart of the row's own week published after kickoff is never read (neither as this chart nor merged
        into it); the same chart an hour before kickoff is."""
        pre = depth_chart(4, [P, Q, M]) + depth_chart(5, [Q, M, P])
        after = hand_facts(depth=pre + depth_chart(5, [P, Q, M], hours=-1))
        got = one(after, 5, P)
        self.assertEqual((got["a_depth_ord"], got["a_depth_chg"]), (3, 2))
        self.assertEqual(got, one(hand_facts(depth=pre), 5, P))
        before = hand_facts(depth=depth_chart(4, [P, Q, M]) + depth_chart(5, [P, Q, M], hours=1))
        self.assertEqual(one(before, 5, P)["a_depth_ord"], 1)


class TestRegistry(unittest.TestCase):
    def test_names_inside_declared_prefixes(self):
        """Every avail name (and its interaction) starts with one of PREFIXES; no other group's name does, and no
        avail name starts with another group's declared prefixes."""
        reg = registry()
        mine = [n for f in reg.by("avail") for n in f.names] + [n for n in reg.inter if n.startswith("x_a_")]
        self.assertTrue(mine)
        self.assertEqual([n for n in mine if not n.startswith(A.PREFIXES)], [])
        groups = set(reg.groups())
        self.assertTrue(set(OTHER_GROUPS) <= groups, groups)
        others = [n for f in reg.features if f.group != "avail" for n in f.names] + \
                 [n for n in reg.inter if not n.startswith("x_a_")]
        self.assertEqual([n for n in others if n.startswith(A.PREFIXES)], [])
        self.assertEqual(set(mine) & set(others), set())
        foreign = (sys.modules["fsg_player"].PREFIX,) + tuple(sys.modules["fsg_role"].PREFIXES)
        self.assertEqual([n for n in mine if n.startswith(foreign)], [])

    def test_audit_clean(self):
        reg = registry()
        names = {n for f in reg.by("avail") for n in f.names}
        self.assertEqual([x for x in FS.audit(reg) if any(n in x for n in names) or "avail" in x], [])

    def test_no_dk_on_def(self):
        for f in registry().by("avail"):
            self.assertFalse(f.applies("DEF"), f.names)


if __name__ == "__main__":
    unittest.main()
