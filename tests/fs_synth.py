"""The synthetic league for the feature store's tests: 4 teams, 6 weeks, 2 seasons, generated (no network).

    facts = make_facts()                 # Facts with schedule (pregame), players (static), player_stats and
                                         # team_stats (game), injuries (report; one post-kickoff listing per week)
    reg = Registry(); register_toys(reg) # two toy groups (toy_player on pw, toy_team on tw and gm), one x_* formula,
                                         # and the pw universe
    register_leak(reg)                   # T3: a group that reads this week's targets through a back door
    register_text_leaks(reg)             # T1/T2 on text: a post-kickoff status and next week's home team
    big_league(...)                      # a scaled-up league (32 teams, 17 weeks) for matrix timings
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


def register_text_leaks(reg):
    """Back doors through text fields: this week's last injury listing (posted after kickoff for some players)
    and whether the team is at home next week (a later schedule record)."""
    @reg.feature("toy_leak_status", ["a_leak_status"], positions=POSITIONS, sources=["injuries"], classes=["report"])
    def leak_status(view, row):
        hit = [r["status"] for r in view._facts.rows("injuries")
               if (r["season"], r["week"], r["pid"]) == (row["season"], row["week"], row["pid"])]
        return {"a_leak_status": STATUS_CODE.get(hit[-1], 0) if hit else 0}

    @reg.feature("toy_leak_home", ["t_leak_home_next"], table="tw", sources=["schedule"], classes=["pregame"])
    def leak_home(view, row):
        hit = [r["home"] == row["team"] for r in view._facts.rows("schedule")
               if (r["season"], r["week"]) == (row["season"], row["week"] + 1) and row["team"] in (r["home"], r["away"])]
        return {"t_leak_home_next": int(hit[0]) if hit else None}
    return reg


def big_league(fs=FS, season=2026, teams=32, weeks=17, per_team=15):
    """(facts, registry): a schedule of `teams` teams for `weeks` weeks and `per_team` players a team (about 8,000
    pw rows), with cheap features that read no history (pw p_a, p_b; tw t_a, d_b; gm g_a; one x_* formula)."""
    names = [f"T{i:02d}" for i in range(teams)]
    sched = []
    for w in range(1, weeks + 1):
        ko = dt.datetime(season, 9, 7, 17) + dt.timedelta(days=7 * (w - 1))
        order = names[w % teams:] + names[:w % teams]
        for g in range(teams // 2):
            home, away = order[g], order[-1 - g]
            sched.append({"known": (season, w), "utc": _iso(ko - dt.timedelta(days=5)), "game_id": f"{season}_{w}_{g}",
                          "season": season, "week": w, "home": home, "away": away, "kickoff_utc": _iso(ko)})
    f = fs.Facts(stamps={season: "big"})
    f.add("schedule", "pregame", sched)
    reg = fs.Registry()

    @reg.universe("pw")
    def pw(facts, s):
        rows = []
        for g in facts.rows("schedule"):
            for team, opp in ((g["home"], g["away"]), (g["away"], g["home"])):
                for i in range(per_team):
                    rows.append({"season": s, "week": g["week"], "team": team, "opp": opp, "game_id": g["game_id"],
                                 "kickoff_utc": g["kickoff_utc"], "pid": f"{team}{i:02d}", "pos": POSITIONS[i % 4],
                                 "home": int(team == g["home"]), "sleeper_id": None, "in_champ": 1})
        return rows

    reg.feature("big_p", ["p_a", "p_b"])(lambda v, r: {"p_a": r["week"] * 1.5, "p_b": len(r["pid"]) + r["week"]})
    reg.feature("big_t", ["t_a", "d_b"], table="tw")(lambda v, r: {"t_a": r["week"] + 0.25, "d_b": r["week"] * 2})
    reg.feature("big_g", ["g_a"], table="gm")(lambda v, r: {"g_a": r["week"] / 4})
    reg.interaction("x_ab", "p_a * t_a - o_b")
    return f, reg
