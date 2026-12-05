"""Offline tests for scripts/fsg/cross.py (Phase 2 job 9): the receivers' expected-QB coverage splits (player.py's
expected QB, replaced when the week's final report rules him out; scheme.py's qb_hist of that QB), the two
interactions job 7 left open (x_cov_edge_share, x_q_cov), T1/T2 for the group through the store's own checkers.
No network, standard library only.
    python -m unittest tests.test_fs_cross -v
"""
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import features_store as FS  # noqa: E402
import fs_facts as FF  # noqa: E402
import fs_synth as S  # noqa: E402

FS.discover()
X = sys.modules["fsg_cross"]     # the group module, through the store's own discovery
SCH = sys.modules["fsg_scheme"]
ROLES = (("QB1", "QB"), ("QB2", "QB"), ("RB1", "RB"), ("WR1", "WR"), ("TE1", "TE"))
CLASS = {"schedule": "pregame", "player_stats": "game", "injuries": "report", "depth": "snapshot",
         "scheme_part_player": "season_after"}
OUT_AAA = (2026, 4)        # AAA's starter listed Out on the final report
MID_BBB = (2026, 4)        # BBB's starter listed Out on a mid-week line only (final 0)


def _ko(g):
    return dt.datetime.strptime(g["kickoff_utc"], "%Y-%m-%dT%H:%M:%SZ")


def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def pid(team, role):
    return f"00-{team}{role}"


def make(chart=True, qb3=None):
    """qb3: None; "chart" (a third QB on AAA's chart and the second also Out on the final report of OUT_AAA);
    "last_season" (a third AAA QB with the most attempts of 2025 and none in 2026)."""
    sched = S.make_facts().rows("schedule")
    out = {k: [] for k in CLASS}
    out["schedule"] = sched
    for g in sched:
        s, w, ko = g["season"], g["week"], _ko(g)
        for team in (g["home"], g["away"]):
            starter_out = (team == "AAA" and (s, w) == OUT_AAA)
            for role, pos in ROLES:
                p = pid(team, role)
                att = 0
                if role == "QB1" and not starter_out:
                    att = 30 + w
                elif role == "QB2":
                    att = 35 if starter_out else (2 if w % 2 else 0)
                out["player_stats"].append({"known": (s, w), "season": s, "week": w, "pid": p, "team": team,
                                            "game_id": g["game_id"], "position": pos, "attempts": att})
            if chart:
                qbs = ((1, "QB1"), (2, "QB2")) + (((3, "QB3"),) if qb3 == "chart" and team == "AAA" else ())
                out["depth"] += [{"known": (s, w), "utc": _iso(ko - dt.timedelta(days=2)), "season": s, "week": w,
                                  "team": team, "game_id": g["game_id"], "pid": pid(team, r), "slot": "QB",
                                  "depth": d, "group": "offense"} for d, r in qbs]
            if qb3 == "last_season" and team == "AAA" and s == 2025:
                out["player_stats"].append({"known": (s, w), "season": s, "week": w, "pid": pid(team, "QB3"),
                                            "team": team, "game_id": g["game_id"], "position": "QB", "attempts": 500})
            if team == "AAA" and (s, w) == OUT_AAA:
                out["injuries"].append({"known": (s, w), "utc": _iso(ko - dt.timedelta(days=1)), "season": s,
                                        "week": w, "pid": pid(team, "QB1"), "team": team, "game_id": g["game_id"],
                                        "status": "Out", "final": 1})
                if qb3 == "chart":
                    out["injuries"].append({"known": (s, w), "utc": _iso(ko - dt.timedelta(days=1)), "season": s,
                                            "week": w, "pid": pid(team, "QB2"), "team": team,
                                            "game_id": g["game_id"], "status": "Out", "final": 1})
            if team == "BBB" and (s, w) == MID_BBB:
                out["injuries"].append({"known": (s, w), "utc": _iso(ko - dt.timedelta(days=3)), "season": s,
                                        "week": w, "pid": pid(team, "QB1"), "team": team, "game_id": g["game_id"],
                                        "status": "Out", "final": 0})
    # 2025 participation: QB1s are better against man, QB2s against zone (so a swap moves the columns)
    for team in S.TEAMS:
        for role, (ym, yz) in (("QB1", (300, 150)), ("QB2", (120, 280))):
            for w in range(1, 7):
                out["scheme_part_player"].append({"known": (2025, 99), "season": 2025, "week": w,
                                                  "pid": pid(team, role), "team": team, "game_id": f"g{team}{w}",
                                                  "qatt_man": 20, "qyds_man": ym / 6 * 2, "qatt_zone": 20,
                                                  "qyds_zone": yz / 6 * 2, "qdb": 40, "qsk": 2, "qdb_bl": 10,
                                                  "qsk_bl": 1})
    f = FS.Facts(stamps={s: f"cross-{s}" for s in S.SEASONS})
    for src, cls in CLASS.items():
        FF.add(f, src, cls, out[src]) if src != "schedule" else f.add(src, cls, out[src])
    return f


def universe(facts, season):
    rows = []
    for g in facts.rows("schedule"):
        if g["season"] != season:
            continue
        for team, opp, home in ((g["home"], g["away"], 1), (g["away"], g["home"], 0)):
            for role, pos in ROLES[2:]:
                rows.append({"season": season, "week": g["week"], "team": team, "opp": opp, "game_id": g["game_id"],
                             "home": home, "in_champ": 1, "kickoff_utc": g["kickoff_utc"], "pid": pid(team, role),
                             "pos": pos, "sleeper_id": None})
    return {"pw": rows}


def row_of(facts, s, w, team):
    return next(r for r in universe(facts, s)["pw"] if r["week"] == w and r["team"] == team and r["pos"] == "WR")


def compute(facts, s, w, team):
    r = row_of(facts, s, w, team)
    view = FS.AsOf(facts, s, w, r["kickoff_utc"])
    return view, X.qb_cov(view, r)


class TestExpectedQB(unittest.TestCase):
    def setUp(self):
        self.f = make()

    def test_last_games_passer_and_his_splits(self):
        view, out = compute(self.f, 2026, 3, "CCC")
        self.assertEqual(X.expected_qb(view, "CCC"), (pid("CCC", "QB1"), 0))
        want = SCH.qb_hist(view, pid("CCC", "QB1"))
        self.assertEqual(out, {**{X.QB_MAP[k]: v for k, v in want.items()}, "q_swap": 0})
        self.assertGreater(out["q_cov_ypa_man_d"], out["q_cov_ypa_zone_d"])   # QB1: better against man

    def test_ruled_out_starter_replaced_from_the_chart(self):
        view, out = compute(self.f, *OUT_AAA, "AAA")
        self.assertEqual(X.expected_qb(view, "AAA"), (pid("AAA", "QB2"), 1))
        self.assertEqual(out["q_swap"], 1)
        self.assertLess(out["q_cov_ypa_man_d"], out["q_cov_ypa_zone_d"])     # QB2: better against zone

    def test_mid_week_line_is_not_read(self):
        view, out = compute(self.f, *MID_BBB, "BBB")
        self.assertEqual(X.expected_qb(view, "BBB"), (pid("BBB", "QB1"), 0))

    def test_without_a_chart_most_attempts_this_season(self):
        f = make(chart=False)
        view, out = compute(f, *OUT_AAA, "AAA")
        self.assertEqual(X.expected_qb(view, "AAA"), (pid("AAA", "QB2"), 1))

    def test_backup_ruled_out_too_takes_the_next_on_the_chart(self):
        view, out = compute(make(qb3="chart"), *OUT_AAA, "AAA")
        self.assertEqual(X.expected_qb(view, "AAA"), (pid("AAA", "QB3"), 1))

    def test_most_attempts_fallback_counts_this_season_only(self):
        view, out = compute(make(chart=False, qb3="last_season"), *OUT_AAA, "AAA")
        self.assertEqual(X.expected_qb(view, "AAA"), (pid("AAA", "QB2"), 1))

    def test_no_game_yet_no_value(self):
        view, out = compute(self.f, 2025, 1, "AAA")
        self.assertEqual(out, {})


class TestInteractions(unittest.TestCase):
    def test_registered_for_receivers(self):
        for n in ("x_cov_edge_share", "x_q_cov"):
            self.assertEqual(FS.REGISTRY.inter[n]["positions"], ["RB", "TE", "WR"])
        self.assertIn("p_target_share_h4", FS.REGISTRY.inter["x_cov_edge_share"]["deps"])
        self.assertIn("o_man_best", FS.REGISTRY.inter["x_q_cov"]["deps"])

    def test_values(self):
        v = {"p_ppt_man_d": 0.4, "p_ppt_zone_d": -0.1, "o_man_best": 0.3, "p_target_share_h4": 0.2,
             "q_cov_ypa_man_d": 0.5, "q_cov_ypa_zone_d": -0.25}
        self.assertAlmostEqual(FS.eval_formula(FS.REGISTRY.inter["x_cov_edge_share"]["formula"], v), 0.5 * 0.3 * 0.2)
        self.assertAlmostEqual(FS.eval_formula(FS.REGISTRY.inter["x_q_cov"]["formula"], v), 0.75 * 0.3)
        self.assertIsNone(FS.eval_formula(FS.REGISTRY.inter["x_q_cov"]["formula"], dict(v, o_man_best=None)))

    def test_every_dependency_is_registered(self):
        names = {n for f in FS.REGISTRY.features for n in f.names}
        for n in ("x_cov_edge_share", "x_q_cov"):
            for d in FS.REGISTRY.inter[n]["deps"]:
                self.assertIn(d if not d.startswith("o_") else "d_" + d[2:], names)

    def test_names_inside_prefixes_and_hash_folds_siblings(self):
        feats = FS.REGISTRY.by("cross")
        for f in feats:
            for n in f.names:
                self.assertTrue(n.startswith(X.PREFIXES), n)
            self.assertNotEqual(f.src_hash, FS._src_hash(f.fn))
            self.assertTrue(f.status_dependent)


class TestPointInTime(unittest.TestCase):
    """T1/T2 for the group (fresh group modules, an empty memo each side)."""

    def test_truncation(self):
        self.assertEqual(FS.truncation_check(make(), seasons=[2026], groups=["cross"], universe_fn=universe), {})

    def test_poison(self):
        self.assertEqual(FS.poison_check(make(), seasons=[2026], groups=["cross"], universe_fn=universe), {})


if __name__ == "__main__":
    unittest.main()
