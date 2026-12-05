"""The synthetic league for the feature store's tests: 4 teams, 6 weeks, 2 seasons, generated (no network).

    facts = make_facts()                 # Facts with schedule (pregame), players (static), player_stats and
                                         # team_stats (game), injuries (report; one post-kickoff listing per week)
    reg = Registry(); register_toys(reg) # two toy groups (toy_player on pw, toy_team on tw and gm), one x_* formula,
                                         # and the pw universe
    register_leak(reg)                   # T3: a group that reads this week's targets through a back door
Standard library only."""
import datetime as dt
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import features_store as FS  # noqa: E402

TEAMS = ("AAA", "BBB", "CCC", "DDD")
POSITIONS = ("QB", "RB", "WR", "TE")
SEASONS = (2025, 2026)
WEEKS = range(1, 7)
PAIRS = ((("AAA", "BBB"), ("CCC", "DDD")), (("AAA", "CCC"), ("BBB", "DDD")), (("AAA", "DDD"), ("BBB", "CCC")))
STATUS_CODE = {"Out": 2, "Doubtful": 2, "Questionable": 1}


def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def players():
    return [{"pid": f"00-00{t}{i}", "pos": p, "team": t, "sleeper_id": f"{t}{i}"}
            for t in TEAMS for i, p in enumerate(POSITIONS)]


def make_facts(fs=FS, seed=7):
    rng = random.Random(seed)
    sched, pstats, tstats, inj = [], [], [], []
    roster = players()
    for s in SEASONS:
        for w in WEEKS:
            sunday = dt.datetime(s, 9, 7, 17, 0) + dt.timedelta(days=7 * (w - 1))
            for gi, (home, away) in enumerate(PAIRS[(w - 1) % 3]):
                ko = sunday - dt.timedelta(days=3, hours=-7) if gi == 0 else sunday   # a Thursday game and a Sunday one
                gid = f"{s}_{w:02d}_{away}_{home}"
                sched.append({"known": (s, w), "utc": _iso(ko - dt.timedelta(days=5)), "game_id": gid, "season": s,
                              "week": w, "home": home, "away": away, "kickoff_utc": _iso(ko),
                              "total": round(rng.uniform(38, 54), 1), "spread": round(rng.uniform(-9, 9), 1)})
                for team, opp in ((home, away), (away, home)):
                    tstats.append({"known": (s, w), "team": team, "game_id": gid, "season": s, "week": w,
                                   "pass_att": rng.randint(25, 45), "pts_allowed": rng.randint(10, 35)})
                    for p in (r for r in roster if r["team"] == team):
                        st = rng.choices(["", "Questionable", "Out"], [7, 2, 1])[0]
                        if st:
                            inj.append({"known": (s, w), "utc": _iso(ko - dt.timedelta(days=1, hours=2)), "pid": p["pid"],
                                        "team": team, "season": s, "week": w, "status": st})
                        if st != "Out":
                            tgt = rng.randint(0, 11) if p["pos"] != "QB" else 0
                            pstats.append({"known": (s, w), "pid": p["pid"], "team": team, "game_id": gid, "season": s,
                                           "week": w, "tgt": tgt, "rec": rng.randint(0, tgt),
                                           "rush_att": rng.randint(0, 18), "pts": round(rng.uniform(0, 25), 2)})
                            if rng.random() < 0.15:   # hurt in the game: listed Out after kickoff (never this row's)
                                inj.append({"known": (s, w), "utc": _iso(ko + dt.timedelta(hours=2)), "pid": p["pid"],
                                            "team": team, "season": s, "week": w, "status": "Out"})
    f = fs.Facts(stamps={s: f"synth{seed}-{s}" for s in SEASONS})
    f.add("schedule", "pregame", sched)
    f.add("players", "static", [dict(r, known=(0, 0)) for r in roster])
    f.add("player_stats", "game", pstats)
    f.add("team_stats", "game", tstats)
    f.add("injuries", "report", inj)
    return f


def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def pw_universe(facts, season):
    rows = []
    by_team = {}
    for p in facts.rows("players"):
        by_team.setdefault(p["team"], []).append(p)
    for g in facts.rows("schedule"):
        if g["season"] != season:
            continue
        for team, opp, home in ((g["home"], g["away"], 1), (g["away"], g["home"], 0)):
            base = {"season": season, "week": g["week"], "team": team, "opp": opp, "game_id": g["game_id"],
                    "home": home, "in_champ": int(g["week"] >= 2), "kickoff_utc": g["kickoff_utc"]}
            for p in by_team[team]:
                rows.append(dict(base, pid=p["pid"], pos=p["pos"], sleeper_id=p["sleeper_id"]))
            rows.append(dict(base, pid=f"DEF_{team}", pos="DEF", sleeper_id=team))
    return rows


def register_toys(reg):
    reg.universe("pw")(pw_universe)

    @reg.feature("toy_player", ["p_tgt_l1", "p_tgt_l4", "p_tgt_l4_n", "p_tgt_s", "p_tgt_ps"],
                 positions=POSITIONS, sources=["player_stats"], classes=["game"], na_flag=True)
    def tgt_windows(view, row):
        games = view.player_games(row["pid"])
        tg = [g["tgt"] for g in games]
        last4 = tg[-4:]
        return {"p_tgt_l1": tg[-1] if tg else None, "p_tgt_l4": _mean(last4), "p_tgt_l4_n": len(last4),
                "p_tgt_s": _mean([g["tgt"] for g in games if g["season"] == row["season"]]),
                "p_tgt_ps": _mean([g["tgt"] for g in games if g["season"] == row["season"] - 1])}

    @reg.feature("toy_player", ["a_status"], positions=POSITIONS, sources=["injuries"], classes=["report"],
                 status_dependent=True, nullable=False)
    def status(view, row):
        rep = view.report(row["pid"])
        return {"a_status": STATUS_CODE.get(rep["status"], 0) if rep else 0}

    @reg.feature("toy_team", ["t_pass_l4", "d_pa_s"], table="tw", sources=["team_stats"], classes=["game"])
    def team(view, row):
        games = view.team_games(row["team"])
        allowed = [g["pts_allowed"] for g in games if g["season"] == row["season"]]
        return {"t_pass_l4": _mean([g["pass_att"] for g in games[-4:]]), "d_pa_s": _mean(allowed)}

    @reg.feature("toy_team", ["g_total", "g_spread"], table="gm", sources=["schedule"], classes=["pregame"],
                 nullable=False)
    def game(view, row):
        g = view.game(row["game_id"])
        return {"g_total": g["total"], "g_spread": g["spread"]}

    reg.interaction("x_tgt_pass", "p_tgt_l4 * t_pass_l4 / 100")
    return reg


def register_leak(reg):
    """T3: this week's targets, read past the view straight from its facts (the back door a feature must never open)."""
    @reg.feature("toy_leak", ["p_leak"], positions=POSITIONS, sources=["player_stats"], classes=["game"])
    def leak(view, row):
        back = view._facts.rows("player_stats")
        hit = [r["tgt"] for r in back if (r["season"], r["week"], r["pid"]) == (row["season"], row["week"], row["pid"])]
        return {"p_leak": hit[0] if hit else None}
    return reg
