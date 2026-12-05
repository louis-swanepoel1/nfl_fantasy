"""Offline tests for scripts/fsg/player.py, the player group of the feature store (Phase 2 job 4):
T1 truncation and T2 poison through the store's own checkers on the synthetic league; a hand-computed fixture for
each window type (last 4 skips games missed; last season at its own window; half-life weights; rates and their
shrinkage); a rookie's history is null with `_n = 0`; the profile as of the row. No network, standard library only.
    python -m unittest tests.test_fs_player -v
"""
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import features_store as FS  # noqa: E402
import fs_synth as S  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "fs_player" / "hand.json"
CLASS = {"schedule": "pregame", "player_stats": "game", "snaps": "game", "usage_ep": "game", "pfr_pass": "lag1",
         "pfr_rush": "lag1", "pfr_rec": "lag1", "ngs_pass": "game", "ngs_rush": "game", "ngs_rec": "game",
         "bio": "static", "draft": "static", "combine": "static", "injuries": "report", "players": "static"}


def registry():
    return FS.fresh_registry()


def player_feats(reg):
    return reg.by("player", "pw")


def hand_facts():
    raw = json.loads(FIX.read_text())
    f = FS.Facts(stamps={2025: "hand", 2026: "hand"})
    for src, rows in raw.items():
        f.add(src, CLASS[src], rows)
    return f


def hand_rows(facts, season, week, pids=(("00-P1", "WR"), ("00-P2", "WR"), ("00-Q1", "QB"))):
    g = [x for x in facts.rows("schedule") if (x["season"], x["week"]) == (season, week)][0]
    return [{"season": season, "week": week, "pid": p, "pos": pos, "team": "AAA", "opp": "BBB", "game_id": g["game_id"],
             "home": 1, "kickoff_utc": g["kickoff_utc"], "sleeper_id": None, "in_champ": 1} for p, pos in pids]


def compute(facts, rows, reg=None):
    reg = reg or registry()
    cols = FS.compute(facts, player_feats(reg), rows, "pw")
    return [{n: v[i] for n, v in cols.items()} for i in range(len(rows))]


def rich_facts(seed=11):
    """The synthetic league (fs_synth) with every source this group reads, under nflverse's field names."""
    base = S.make_facts()
    rng = random.Random(seed)
    pos = {p["pid"]: p["pos"] for p in S.players()}
    out = {k: [] for k in CLASS}
    out["schedule"] = base.rows("schedule")
    out["injuries"] = base.rows("injuries")
    out["players"] = base.rows("players")   # the universe's roster (fs_synth.pw_universe)
    for r in base.rows("player_stats"):
        p = pos[r["pid"]]
        k = {"known": r["known"], "pid": r["pid"], "team": r["team"], "game_id": r["game_id"], "season": r["season"],
             "week": r["week"], "position": p}
        st = dict(k, targets=r["tgt"], receptions=r["rec"], receiving_yards=8 * r["rec"] + rng.randint(0, 20),
                  receiving_tds=rng.randint(0, 1), receiving_air_yards=rng.randint(0, 120), carries=r["rush_att"],
                  rushing_yards=4 * r["rush_att"], rushing_tds=rng.randint(0, 1), fantasy_points_ppr=r["pts"],
                  target_share=round(r["tgt"] / 35, 3))
        if rng.random() < 0.7:
            st["receiving_epa"] = round(rng.uniform(-3, 6), 2)
        if p == "QB":
            st.update(attempts=r["rush_att"] + 20, completions=r["rush_att"] + 12, passing_yards=210,
                      passing_tds=rng.randint(0, 3), sacks_suffered=rng.randint(0, 4), passing_interceptions=1)
        out["player_stats"].append(st)
        if rng.random() < 0.85:
            out["snaps"].append(dict(k, offense_snaps=rng.randint(10, 70), offense_pct=round(rng.uniform(.2, 1), 2)))
        out["usage_ep"].append(dict(k, rec_attempt=r["tgt"], rec_attempt_team=35, rush_attempt=r["rush_att"],
                                    rush_attempt_team=25, total_fantasy_points=r["pts"],
                                    total_fantasy_points_exp=round(rng.uniform(2, 20), 2),
                                    total_fantasy_points_exp_team=60.0))
        lag = dict(k, known=(r["season"], r["week"] + 1))   # PFR: one week late (lag1)
        out["pfr_rush"].append(dict(lag, carries=r["rush_att"], rushing_yards_before_contact=r["rush_att"] * 2,
                                    rushing_broken_tackles=rng.randint(0, 3)))
        if p != "QB":
            out["pfr_rec"].append(dict(lag, receiving_drop=rng.randint(0, 1), receiving_rat=90.0))
            if r["tgt"] >= 4:   # NGS: only above a volume minimum
                out["ngs_rec"].append(dict(k, avg_separation=round(rng.uniform(1, 5), 2), avg_cushion=6.0))
        else:
            out["pfr_pass"].append(dict(lag, times_pressured=rng.randint(2, 15), passing_bad_throws=3))
            out["ngs_pass"].append(dict(k, avg_time_to_throw=round(rng.uniform(2.4, 3.2), 2)))
    for i, p in enumerate(S.players()):
        if i % 3 == 0:
            continue   # some players without a profile
        out["bio"].append({"known": (2025, 1), "utc": "2025-09-01T00:00:00Z", "pid": p["pid"], "season": 2025, "week": 1,
                           "birth_date": f"{1995 + i % 6}-03-0{1 + i % 8}", "height": 70 + i % 8, "weight": 190 + i,
                           "rookie_year": 2020 + i % 6})
        out["bio"].append({"known": (2026, 3), "utc": "2026-09-15T00:00:00Z", "pid": p["pid"], "season": 2026,
                           "week": 3, "birth_date": f"{1995 + i % 6}-03-0{1 + i % 8}", "height": 70 + i % 8,
                           "weight": 200 + i, "rookie_year": 2020 + i % 6})   # an in-season weight change
        out["draft"].append({"known": (2020, 1), "utc": "2020-05-01T00:00:00Z", "pid": p["pid"], "season": 2020,
                             "round": 1 + i % 7, "pick": 5 + 30 * (i % 7), "age": 21 + i % 3})
        out["combine"].append({"known": (2020, 1), "utc": "2020-03-15T00:00:00Z", "pid": p["pid"], "season": 2020,
                               "forty": 4.4 + (i % 5) / 10, "wt": 200 + i, "ht_in": 72})
    f = FS.Facts(stamps={s: f"rich{seed}-{s}" for s in S.SEASONS})
    for src, rows in out.items():
        f.add(src, CLASS[src], rows)
    return f


def universe(facts, season):
    return dict(FS.default_universe(facts, season), pw=S.pw_universe(facts, season))


class TestLeaks(unittest.TestCase):
    """T1/T2 for the group, through the store's own checkers (fresh group modules, an empty memo each side)."""

    @classmethod
    def setUpClass(cls):
        cls.facts = rich_facts()

    def test_t1_truncation(self):
        self.assertEqual(FS.truncation_check(self.facts, seasons=S.SEASONS, groups=["player"], universe_fn=universe), {})

    def test_t2_poison(self):
        self.assertEqual(FS.poison_check(self.facts, seasons=S.SEASONS, groups=["player"], universe_fn=universe), {})

    def test_group_reads_its_sources(self):
        reg = registry()
        rows = universe(self.facts, 2026)["pw"]
        got = compute(self.facts, [r for r in rows if r["week"] == 5], reg)
        wr = [g for r, g in zip([r for r in rows if r["week"] == 5], got) if r["pos"] == "WR"]
        for col in ("p_targets_l4", "p_snap_offense_snaps_s", "p_ep_rec_attempt_c", "p_pfr_receiving_drop_ps",
                    "p_ngs_rec_avg_separation_c", "p_catch_rate_s_shr", "p_lvl_pl", "p_form_kal005", "p_age",
                    "p_gwq", "p_draft_pick", "p_receiving_epa_l4_n"):
            self.assertTrue(any(g.get(col) is not None for g in wr), col)

    def test_audit_clean(self):
        reg = registry()
        self.assertEqual([x for x in FS.audit(reg) if "player" in x or x.startswith("banned name p_")], [])
        names = [n for f in reg.by("player") for n in f.names]
        self.assertEqual(len(names), len(set(names)))


class TestHand(unittest.TestCase):
    """Hand-computed answers on tests/fixtures/fs_player/hand.json (one WR, P1, whose targets are 2, 4, 6, 8, 10
    in 2025 weeks 1-5 and 3, -, 5, 7 in 2026 weeks 1-4: he missed 2026 week 2; his week-5 game has 100)."""

    @classmethod
    def setUpClass(cls):
        cls.facts = hand_facts()
        rows = [r for w in range(1, 6) for r in hand_rows(cls.facts, 2026, w)]   # in order, as `build`
        got = compute(cls.facts, rows)
        cls.by = {(r["week"], r["pid"]): g for r, g in zip(rows, got)}
        cls.p1 = cls.by[(5, "00-P1")]

    def test_last_n_skip_games_missed(self):
        p = self.p1
        self.assertEqual(p["p_targets_l1"], 7)
        self.assertEqual(p["p_targets_l2"], 6)                 # (5 + 7) / 2
        self.assertEqual(p["p_targets_l4"], 6.25)              # 10, 3, 5, 7: week 2 (missed) is skipped
        self.assertEqual(p["p_games_l4_n"], 4)
        self.assertEqual(p["p_targets_l8"], 5.625)             # all eight games he played
        self.assertEqual(p["p_games_l8_n"], 8)

    def test_season_last_season_career(self):
        p = self.p1
        self.assertEqual(p["p_targets_s"], 5)                  # 3, 5, 7: never the row's own game (100)
        self.assertEqual(p["p_games_s_n"], 3)
        self.assertEqual(p["p_targets_ps"], 6)                 # last season at its own window: 2..10
        self.assertEqual(p["p_games_ps_n"], 5)
        self.assertEqual(p["p_targets_c"], 5.625)
        early = self.by[(1, "00-P1")]                          # week 1: nothing this season, last season whole
        self.assertIsNone(early["p_targets_s"])
        self.assertEqual(early["p_games_s_n"], 0)
        self.assertEqual(early["p_targets_ps"], 6)
        self.assertEqual(early["p_targets_l1"], 10)

    def test_half_life_weights(self):
        vals = [7, 5, 3, 10, 8, 6, 4, 2]                       # latest first
        for w, hl in (("h2", 2.0), ("h4", 4.0)):
            wt = [0.5 ** (i / hl) for i in range(len(vals))]
            want = sum(a * b for a, b in zip(wt, vals)) / sum(wt)
            self.assertAlmostEqual(self.p1[f"p_targets_{w}"], want, places=3)

    def test_rates_counts_and_shrinkage(self):
        p = self.p1
        self.assertAlmostEqual(p["p_catch_rate_s"], 12 / 15, places=4)      # (2 + 4 + 6) / (3 + 5 + 7)
        self.assertEqual(p["p_catch_rate_s_n"], 15)
        prior = (1 + 2 + 3 + 4 + 5 + 8) / (2 + 4 + 6 + 8 + 10 + 10)          # 2025 WRs, P3 included
        self.assertAlmostEqual(p["p_catch_rate_s_shr"], (12 + 15 * prior) / (15 + 15), places=4)
        self.assertAlmostEqual(p["p_tgt_per_snap_s"], (3 + 7) / (40 + 50), places=4)   # games with snaps only
        self.assertEqual(p["p_snap_s_n"], 2)

    def test_lagged_source_counted_once_published(self):
        self.assertEqual(self.by[(4, "00-P1")]["p_pfr_rec_s_n"], 0)         # week 3's PFR line: known week 4
        self.assertEqual(self.p1["p_pfr_rec_s_n"], 1)
        self.assertAlmostEqual(self.p1["p_drop_rate_s"], 1 / 5, places=4)
        alone = compute(self.facts.fork(), hand_rows(self.facts, 2026, 5))[0]      # the same row computed on its own
        for k, v in self.p1.items():
            self.assertEqual(alone[k], v, k)

    def test_rookie_history_null(self):
        p2 = self.by[(5, "00-P2")]
        for w in ("l1", "l4", "s", "ps", "c", "h2"):
            self.assertIsNone(p2[f"p_targets_{w}"])
            self.assertIsNone(p2[f"p_catch_rate_{w}"])
            self.assertEqual(p2[f"p_catch_rate_{w}_n"], 0)
        for w in ("l1", "l4", "s", "ps", "c"):
            self.assertEqual(p2[f"p_games_{w}_n"], 0)
            self.assertEqual(p2[f"p_snap_{w}_n"], 0)
            self.assertEqual(p2[f"p_receiving_epa_{w}_n"], 0)
        self.assertEqual(p2["p_gwt"], 0)
        self.assertEqual(p2["p_rookie"], 1)
        self.assertEqual(p2["p_exp"], 0)
        self.assertEqual(p2["p_ht"], 73)                       # "6-1"

    def test_profile_as_of_row(self):
        p = self.p1
        self.assertAlmostEqual(p["p_age"], (FS_date("2026-10-05") - FS_date("2002-09-14")).days / 365.25, places=3)
        self.assertEqual((p["p_exp"], p["p_rookie"], p["p_draft_rd"], p["p_draft_pick"], p["p_undrafted"]),
                         (1, 0, 2, 40, 0))
        self.assertAlmostEqual(p["p_cmb_speed"], 198 * 200 / 4.4 ** 4, places=2)
        self.assertEqual(p["p_cmb_vertical"], 38)
        self.assertIsNone(self.by[(5, "00-P2")]["p_draft_rd"])

    def test_games_with_team_and_qb(self):
        p = self.p1
        self.assertEqual((p["p_gwt"], p["p_gwt_s"]), (8, 3))
        self.assertEqual(p["p_gwq"], 1)                        # Q2 started week 4: one game with him
        self.assertEqual(p["p_tgt_wq"], 7)
        self.assertEqual(self.by[(4, "00-P1")]["p_gwq"], 7)    # before week 4, Q1 is the expected QB

    def test_level_variants_match_own_model(self):
        import own_model as OM
        p = self.p1
        cur, prev = [3 + 2 + 6, 5 + 4 + 6, 7 + 6 + 6], [1 + 2, 2 + 4, 3 + 6, 4 + 8, 5 + 10]
        prior = OM.PRIOR_PPG["WR"]
        self.assertAlmostEqual(p["p_lvl_shr"], (sum(cur) + 0.5 * sum(prev) + 3 * prior) / (3 + 2.5 + 3), places=3)
        self.assertAlmostEqual(p["p_lvl_shr_k0"], (sum(cur) + 0.5 * sum(prev)) / 5.5, places=3)
        self.assertEqual(p["p_form_hot"], 3.0)
        self.assertIsNotNone(p["p_form_kal005"])

    def test_qb_columns_not_on_receivers(self):
        reg = registry()
        f = [f for f in player_feats(reg) if "p_comp_pct_s" in f.names][0]
        self.assertFalse(f.applies("WR"))
        self.assertIsNone(self.p1.get("p_comp_pct_s"))
        self.assertAlmostEqual(self.by[(5, "00-Q1")]["p_comp_pct_ps"], 20 / 30, places=4)


def FS_date(s):
    import datetime as dt
    return dt.date.fromisoformat(s)


if __name__ == "__main__":
    unittest.main()
