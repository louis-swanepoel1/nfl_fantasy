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

FS.discover()
P = sys.modules["fsg_player"]   # the group module (its tables: RATES, RATE_N, prefixes)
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
    moved = {p["pid"] for i, p in enumerate(S.players()) if i % 3 == 1}   # with another team early in 2025
    out = {k: [] for k in CLASS}
    out["schedule"] = base.rows("schedule")
    out["injuries"] = base.rows("injuries")
    out["players"] = base.rows("players")   # the universe's roster (fs_synth.pw_universe)
    for r in base.rows("player_stats"):
        p = pos[r["pid"]]
        team = "ZZZ" if r["pid"] in moved and (r["season"], r["week"]) <= (2025, 2) else r["team"]
        k = {"known": r["known"], "pid": r["pid"], "team": team, "game_id": r["game_id"], "season": r["season"],
             "week": r["week"], "position": p}
        tgt = r["tgt"] if p != "QB" else rng.choice((0, 0, 0, 1))
        st = dict(k, targets=tgt, receptions=r["rec"], receiving_yards=8 * r["rec"] + rng.randint(0, 20),
                  receiving_tds=rng.randint(0, 1), receiving_air_yards=rng.randint(0, 120), carries=r["rush_att"],
                  rushing_yards=4 * r["rush_att"], rushing_tds=rng.randint(0, 1), fantasy_points_ppr=r["pts"],
                  target_share=round(r["tgt"] / 35, 3))
        if rng.random() < 0.7:
            st["receiving_epa"] = round(rng.uniform(-3, 6), 2)
        if p == "QB":
            st.update(attempts=r["rush_att"] + 20, completions=r["rush_att"] + 12, passing_yards=rng.randint(120, 330),
                      passing_tds=rng.randint(0, 3), sacks_suffered=rng.randint(0, 4),
                      passing_interceptions=rng.randint(0, 2))
        out["player_stats"].append(st)
        if rng.random() < 0.85:
            out["snaps"].append(dict(k, offense_snaps=rng.randint(10, 70), offense_pct=round(rng.uniform(.2, 1), 2)))
        if rng.random() < 0.8:   # usage EP: its pid join misses some games
            out["usage_ep"].append(dict(k, rec_attempt=r["tgt"], rec_attempt_team=35, rush_attempt=r["rush_att"],
                                        rush_attempt_team=25, total_fantasy_points=r["pts"],
                                        total_fantasy_points_exp=round(rng.uniform(2, 20), 2),
                                        total_fantasy_points_exp_team=60.0))
        lag = dict(k, known=(r["season"], r["week"] + 1))   # PFR: one week late (lag1)
        if rng.random() < 0.9:   # each PFR table misses some games on its own; its carries can differ from S1's
            out["pfr_rush"].append(dict(lag, carries=r["rush_att"] + (rng.random() < 0.1),
                                        rushing_yards_before_contact=r["rush_att"] * 2,
                                        rushing_broken_tackles=rng.randint(0, 3)))
        if p != "QB":
            if rng.random() < 0.9:
                out["pfr_rec"].append(dict(lag, receiving_drop=rng.randint(0, 1), receiving_rat=90.0))
            if r["tgt"] >= 4 and p != "RB":   # NGS receiving: WR/TE above a volume minimum
                out["ngs_rec"].append(dict(k, targets=r["tgt"], receptions=r["rec"], avg_cushion=6.0,
                                           avg_separation=round(rng.uniform(1, 5), 2)))
            if r["rush_att"] >= 3 and p == "RB":   # NGS rushing: backs above a volume minimum
                out["ngs_rush"].append(dict(k, rush_attempts=r["rush_att"], rush_yards=4 * r["rush_att"],
                                            efficiency=round(rng.uniform(3, 5), 2),
                                            rush_yards_over_expected=rng.randint(-5, 9)))
        else:
            if rng.random() < 0.9:
                out["pfr_pass"].append(dict(lag, times_pressured=rng.randint(2, 15), passing_bad_throws=3,
                                            passing_drops=rng.randint(0, 3)))
            if rng.random() < 0.9:
                out["ngs_pass"].append(dict(k, attempts=r["rush_att"] + 20, completions=r["rush_att"] + 12,
                                            avg_time_to_throw=round(rng.uniform(2.4, 3.2), 2)))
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
        rows = [r for r in universe(self.facts, 2026)["pw"] if r["week"] == 5]
        got = compute(self.facts, rows, reg)
        cols = {"WR": ("p_targets_l4", "p_snap_offense_snaps_s", "p_ep_rec_attempt_c", "p_pfr_receiving_drop_ps",
                       "p_ngs_rec_avg_separation_c", "p_den_ngs_rec_targets_s_n", "p_rec_pts_per_tgt_s_shr",
                       "p_lvl_pl", "p_form_kal005", "p_age", "p_gwq", "p_draft_pick", "p_receiving_epa_l4_n"),
                "RB": ("p_ngs_rush_efficiency_s", "p_ngs_rush_rush_yards_over_expected_c", "p_ybc_per_car_h4_shr"),
                "QB": ("p_ngs_pass_avg_time_to_throw_s", "p_pass_drop_rate_ps", "p_den_attempts_w_pfr_pass_c_n")}
        for pos, names in cols.items():
            mine = [g for r, g in zip(rows, got) if r["pos"] == pos]
            for col in names:
                self.assertTrue(any(g.get(col) is not None for g in mine), (pos, col))

    def test_audit_clean(self):
        reg = registry()
        self.assertEqual([x for x in FS.audit(reg) if "player" in x or x.startswith("banned name p_")], [])
        names = [n for f in reg.by("player") for n in f.names]
        self.assertEqual(len(names), len(set(names)))

    def test_declared_prefix(self):
        """Every name is `p_` and outside the prefixes fsg/role.py declares (no clash with its p_tgt_*, p_car_*)."""
        names = [n for f in registry().by("player") for n in f.names]
        self.assertEqual([n for n in names if not n.startswith(P.PREFIX) or n.startswith(P.FOREIGN_PREFIXES)], [])

    def test_source_columns_only_where_published(self):
        reg = registry()
        by_pos = {pos: {n for f in player_feats(reg) if f.applies(pos) for n in f.names} for pos in P.ALL}
        for pos, prefix in (("RB", "p_ngs_pass_"), ("WR", "p_ngs_pass_"), ("TE", "p_ngs_rush_"), ("QB", "p_ngs_rush_"),
                            ("QB", "p_ngs_rec_"), ("RB", "p_ngs_rec_"), ("WR", "p_ngs_rush_"), ("RB", "p_pfr_pass_")):
            self.assertEqual([n for n in by_pos[pos] if n.startswith(prefix)], [], (pos, prefix))
        self.assertIn("p_ngs_rush_s_n", by_pos["RB"])
        self.assertIn("p_ngs_rec_s_n", by_pos["TE"])
        self.assertNotIn("p_ngs_pass_s_n", by_pos["WR"])
        self.assertNotIn("p_games_h2_n", by_pos["WR"])            # source counts at l1 l4 s ps c only
        self.assertIn("p_den_targets_h2_n", by_pos["WR"])
        self.assertNotIn("p_catch_rate_s_shr", by_pos["WR"])      # `_shr` only for the champion's shrunk rates
        self.assertIn("p_rush_pts_per_car_s_shr", by_pos["QB"])
        self.assertFalse([n for n in by_pos["WR"] if "_l2" in n or "_l8" in n])

    # equal whenever a player has 16 or fewer games, all this season and last (own_model's om_pl has K = 1), as
    # on every row of the 12-week synthetic league; real rows differ (16-game cap, older seasons)
    SAME_ON_SYNTH = {frozenset(("p_lvl_pl", "p_lvl_shr_k1"))}

    def test_no_duplicate_columns(self):
        """No two registered columns of one position are equal on every row of the synthetic league. Columns with
        fewer than 5 distinct values there are left out (fields the synthetic league doesn't fill, 0/1 counts, last
        season's windows over a handful of players): they coincide by chance in a league this small."""
        reg = registry()
        rows = [r for s in S.SEASONS for r in universe(self.facts, s)["pw"]]
        cols = FS.compute(self.facts.fork(), player_feats(reg), rows, "pw")
        dup, checked = [], 0
        for pos in P.ALL:
            ix = [i for i, r in enumerate(rows) if r["pos"] == pos]
            seen = {}
            for f in player_feats(reg):
                if not f.applies(pos):
                    continue
                for n in f.names:
                    vals = tuple(None if cols[n][i] is None else round(cols[n][i], 9) for i in ix)
                    if len(set(vals) - {None}) < 5:
                        continue
                    checked += 1
                    if vals in seen and frozenset((n, seen[vals])) not in self.SAME_ON_SYNTH:
                        dup.append((pos, n, seen[vals]))
                    seen[vals] = n
        self.maxDiff = None
        self.assertEqual(dup, [])
        self.assertGreater(checked, 1500)

    def test_rate_to_count_map(self):
        """RATE_N covers every rate; the module docstring's table says the same."""
        rates = {f"p_{r[0]}" for r in P.RATES}
        self.assertEqual(set(P.RATE_N), rates)
        doc, table = P.__doc__, {}
        body = doc[doc.index("Rate -> its"):doc.index("Decisions (")].splitlines()[2:]
        cur = None
        for line in body:
            parts = line.split()
            if not parts:
                continue
            if not line.startswith(" " * 10):
                cur, parts = "p_den_" + parts[0], parts[1:]
            for r in parts:
                table["p_" + r] = cur
        self.assertEqual(table, P.RATE_N)
        self.assertEqual(P.N_COLS["p_catch_rate_s"], "p_den_targets_s_n")
        self.assertEqual(P.N_COLS["p_adot_h4"], P.N_COLS["p_yds_per_tgt_h4"])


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
        self.assertEqual(p["p_targets_l4"], 6.25)              # 10, 3, 5, 7: week 2 (missed) is skipped
        self.assertEqual(p["p_games_l4_n"], 4)
        self.assertEqual(p["p_games_l1_n"], 1)
        self.assertAlmostEqual(p["p_catch_rate_l4"], (5 + 2 + 4 + 6) / 25, places=6)
        self.assertEqual(p["p_den_targets_l4_n"], 25)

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

    def test_career_capped_at_three_seasons(self):
        """P3 played 2023 week 1 (20 targets) and 2025 week 1 (10): on a 2026 row `c` is 2024-26, h4 every game."""
        p3 = compute(self.facts.fork(), hand_rows(self.facts, 2026, 5, pids=(("00-P3", "WR"),)))[0]
        self.assertEqual((p3["p_targets_c"], p3["p_games_c_n"], p3["p_den_targets_c_n"]), (10, 1, 10))
        self.assertEqual((p3["p_targets_ps"], p3["p_games_ps_n"]), (10, 1))
        self.assertAlmostEqual(p3["p_targets_h4"], (10 + 0.5 ** 0.25 * 20) / (1 + 0.5 ** 0.25), places=3)
        self.assertEqual(P.CAREER_SEASONS, 3)

    def test_half_life_weights(self):
        vals = [7, 5, 3, 10, 8, 6, 4, 2]                       # latest first
        for w, hl in (("h2", 2.0), ("h4", 4.0)):
            wt = [0.5 ** (i / hl) for i in range(len(vals))]
            want = sum(a * b for a, b in zip(wt, vals)) / sum(wt)
            self.assertAlmostEqual(self.p1[f"p_targets_{w}"], want, places=3)
            self.assertAlmostEqual(self.p1[f"p_den_targets_{w}_n"], sum(a * b for a, b in zip(wt, vals)), places=3)

    def test_rates_counts_and_shrinkage(self):
        p = self.p1
        self.assertAlmostEqual(p["p_catch_rate_s"], 12 / 15, places=4)      # (2 + 4 + 6) / (3 + 5 + 7)
        self.assertEqual(p["p_den_targets_s_n"], 15)                         # shared by every rate over targets
        self.assertAlmostEqual(p["p_yds_per_tgt_s"], 150 / 15, places=4)
        wr25 = [r for r in self.facts.rows("player_stats") if r["season"] == 2025 and r["position"] == "WR"]
        prior = (sum(r["receptions"] + 0.1 * r["receiving_yards"] + 6 * r["receiving_tds"] for r in wr25)
                 / sum(r["targets"] for r in wr25))                         # 2025 WRs, P3 included
        num = 12 + 15 + 6 * 3                                               # receptions, yards / 10, TDs
        self.assertAlmostEqual(p["p_rec_pts_per_tgt_s"], num / 15, places=4)
        self.assertAlmostEqual(p["p_rec_pts_per_tgt_s_shr"], (num + 15 * prior) / (15 + 15), places=4)
        self.assertAlmostEqual(p["p_targets_per_snap_s"], (3 + 7) / (40 + 50), places=4)   # games with snaps only
        self.assertEqual(p["p_den_snap_offense_snaps_s_n"], 90)
        self.assertEqual(p["p_snap_s_n"], 2)

    def test_published_averages_pooled_by_volume(self):
        p = self.p1                                            # NGS: week 1 (2 targets, 1.0), week 4 (8, 3.0)
        self.assertAlmostEqual(p["p_ngs_rec_avg_separation_s"], (2 * 1.0 + 8 * 3.0) / 10, places=6)
        self.assertEqual(p["p_den_ngs_rec_targets_s_n"], 10)
        self.assertAlmostEqual(p["p_ngs_rec_avg_yac_s"], (1 * 4.0 + 6 * 2.0) / 7, places=4)
        self.assertEqual(p["p_den_ngs_rec_receptions_s_n"], 7)
        self.assertAlmostEqual(p["p_ngs_rec_catch_rate_s"], 7 / 10, places=6)
        self.assertEqual(p["p_ngs_rec_s_n"], 2)

    def test_lagged_source_counted_once_published(self):
        self.assertEqual(self.by[(4, "00-P1")]["p_pfr_rec_s_n"], 0)         # week 3's PFR line: known week 4
        self.assertEqual(self.p1["p_pfr_rec_s_n"], 1)
        self.assertAlmostEqual(self.p1["p_drop_rate_s"], 1 / 5, places=4)
        self.assertEqual(self.p1["p_den_targets_w_pfr_rec_s_n"], 5)         # targets in games with a PFR line
        alone = compute(self.facts.fork(), hand_rows(self.facts, 2026, 5))[0]      # the same row computed on its own
        for k, v in self.p1.items():
            self.assertEqual(alone[k], v, k)

    def test_rookie_history_null(self):
        p2 = self.by[(5, "00-P2")]
        for w in ("l1", "l4", "s", "ps", "c", "h2"):
            self.assertIsNone(p2[f"p_targets_{w}"])
            self.assertIsNone(p2[f"p_catch_rate_{w}"])
            self.assertEqual(p2[f"p_den_targets_{w}_n"], 0)
        for w in ("l1", "l4", "s", "ps", "c"):
            self.assertEqual(p2[f"p_games_{w}_n"], 0)
            self.assertEqual(p2[f"p_snap_{w}_n"], 0)
            self.assertEqual(p2[f"p_receiving_epa_{w}_n"], 0)
        for n in ("p_form_dev2", "p_form_odev2", "p_form_hot"):   # 3.4: no history is unknown, not 0
            self.assertIsNone(p2[n], n)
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
        self.assertEqual(p["p_wq_tgt"], 7)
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



# ---------------------------------------------------------------------------------------------- unpublished games
LATE, EARLY = ("AAA", "BBB"), ("CCC", "DDD")      # the late game's sources trail; the early game's are out


def unpub_facts(late_snaps_w3=False, late_w2_known=None, absent=()):
    """2025 weeks 1-4, two games a week: CCC v DDD at 17:00 and AAA v BBB at 20:00 UTC (Sunday), six WRs a team.
    Stats for weeks 1-3 everywhere; snap counts for weeks 1-2, and week 3 only for the early game unless
    `late_snaps_w3` (the live state after Sunday's late games: nflverse has the stats, not yet the snaps).
    `late_w2_known`: the late game's week-2 snaps known that week instead of week 2 (a lagged file). `absent`:
    (pid, week) pairs with no snap record in a game whose snaps are out."""
    import datetime as dt
    f = FS.Facts(stamps={2025: "unpub"})
    sched, st, sn = [], [], []
    for w in range(1, 5):
        day = dt.datetime(2025, 9, 7, tzinfo=dt.timezone.utc) + dt.timedelta(days=7 * (w - 1))
        for (home, away), hour in ((EARLY, 17), (LATE, 20)):
            gid = f"2025_{w:02d}_{away}_{home}"
            ko = (day + dt.timedelta(hours=hour)).strftime("%Y-%m-%dT%H:%M:%SZ")
            sched.append({"known": (2025, w), "utc": ko, "season": 2025, "week": w, "game_id": gid, "home": home,
                          "away": away, "kickoff_utc": ko})
            if w == 4:
                continue
            for team in (home, away):
                for i in range(6):
                    pid = f"00-{team}{i}"
                    k = {"known": (2025, w), "pid": pid, "team": team, "game_id": gid, "season": 2025, "week": w,
                         "position": "WR"}
                    st.append(dict(k, targets=i + w, receptions=i, receiving_yards=10 * i, fantasy_points_ppr=i + w))
                    if (pid, w) in absent or (w == 3 and (home, away) == LATE and not late_snaps_w3):
                        continue
                    kn = (2025, late_w2_known) if (w == 2 and (home, away) == LATE and late_w2_known) else (2025, w)
                    sn.append(dict(k, known=kn, offense_snaps=40 + 5 * w + i, offense_pct=round(0.1 * w + 0.05 * i, 2)))
    f.add("schedule", "pregame", sched)
    f.add("player_stats", "game", st)
    f.add("snaps", "game", sn)
    return f


def unpub_rows(facts, week):
    out = []
    for g in (x for x in facts.rows("schedule") if x["week"] == week):
        for team, opp in ((g["home"], g["away"]), (g["away"], g["home"])):
            for i in range(6):
                out.append({"season": 2025, "week": week, "pid": f"00-{team}{i}", "pos": "WR", "team": team, "opp": opp,
                            "game_id": g["game_id"], "home": int(team == g["home"]), "kickoff_utc": g["kickoff_utc"],
                            "sleeper_id": f"s{team}{i}", "in_champ": 1})
    return out


class TestUnpublished(unittest.TestCase):
    """Decision 13 (and CLAUDE.md rule 3's published-games principle): a game whose stats are out but whose snap
    counts aren't is not one of the snap columns' games. Next week's rows built on Sunday night read the last game
    with snaps, as a history row does, not a null (the 6 Dec 2026 build: every next-week guard tripped on
    p_snap_offense_pct_l1, null share 0.32-0.34 vs 0.00)."""

    @classmethod
    def setUpClass(cls):
        cls.reg = registry()
        cls.live = unpub_facts()
        cls.rows = unpub_rows(cls.live, 4)
        cls.got = {r["pid"]: g for r, g in zip(cls.rows, compute(cls.live, cls.rows, cls.reg))}

    def test_published_reads_records_and_later_kickoffs(self):
        f = unpub_facts(absent={("00-CCC0", 3)})
        v = FS.AsOf(f, 2025, 4)
        self.assertTrue(v.published("snaps", "2025_03_DDD_CCC"))       # the early game's snaps are out
        self.assertFalse(v.published("snaps", "2025_03_BBB_AAA"))      # the late game's are not
        self.assertTrue(v.published("snaps", "2025_02_BBB_AAA"))
        self.assertTrue(v.published("player_stats", "2025_03_BBB_AAA"))
        self.assertFalse(v.published("usage_ep", "2025_03_BBB_AAA"))   # a source with no records at all
        self.assertTrue(v.published("snaps", "no_such_game"))          # no kickoff known: can't tell
        self.assertTrue(v.published("snaps", None))
        # a week-3 view sees no week-3 record: week 2's late game is published (its own records)
        self.assertTrue(FS.AsOf(f, 2025, 3).published("snaps", "2025_02_BBB_AAA"))

    def test_last_game_reads_the_last_game_with_snaps(self):
        p = self.got["00-AAA2"]
        self.assertEqual(p["p_targets_l1"], 5)                          # week 3's stats are out: S1's last game
        self.assertAlmostEqual(p["p_snap_offense_pct_l1"], 0.3)         # week 2 (0.2 + 0.1), not null
        self.assertEqual(p["p_snap_offense_snaps_l1"], 52)
        self.assertEqual(p["p_snap_l1_n"], 1)
        self.assertAlmostEqual(p["p_targets_per_snap_l1"], 4 / 52, places=6)    # week 2's targets over its snaps
        self.assertEqual(p["p_den_snap_offense_snaps_l1_n"], 52)
        self.assertAlmostEqual(p["p_snap_offense_pct_l4"], (0.2 + 0.3) / 2, places=6)  # weeks 1-2 only
        self.assertEqual(p["p_snap_l4_n"], 2)
        self.assertEqual(p["p_games_l4_n"], 3)
        self.assertAlmostEqual(p["p_snap_offense_pct_s"], 0.25, places=6)
        d = 0.5 ** 0.5     # h2: week 2 weighs 1 and week 1 d, as if week 3 had no snap game at all
        self.assertAlmostEqual(p["p_snap_offense_pct_h2"], (0.3 + d * 0.2) / (1 + d), places=4)

    def test_early_game_unchanged_and_a_missing_record_still_null(self):
        p = self.got["00-CCC2"]
        self.assertAlmostEqual(p["p_snap_offense_pct_l1"], 0.4)         # its week-3 snaps are out
        f = unpub_facts(absent={("00-CCC0", 3)})
        r = [x for x in unpub_rows(f, 4) if x["pid"] == "00-CCC0"]
        q = compute(f, r, self.reg)[0]
        self.assertIsNone(q["p_snap_offense_pct_l1"])    # the source published his game without him (decision 1)
        self.assertEqual(q["p_snap_l1_n"], 0)

    def test_once_published_the_late_game_counts(self):
        f = unpub_facts(late_snaps_w3=True)
        r = [x for x in unpub_rows(f, 4) if x["pid"] == "00-AAA2"]
        q = compute(f, r, self.reg)[0]
        self.assertAlmostEqual(q["p_snap_offense_pct_l1"], 0.4)
        self.assertEqual(q["p_snap_l4_n"], 3)

    def test_history_shape_rows_are_unchanged(self):
        """Every source caught up (a history row): the rows equal the old rule's (published() always true)."""
        f = unpub_facts(late_snaps_w3=True)
        rows = unpub_rows(f, 4)
        new = compute(f, rows, self.reg)
        orig = FS.AsOf.published
        try:
            FS.AsOf.published = lambda self, source, game_id: True
            old = compute(f.fork(), rows, self.reg)
        finally:
            FS.AsOf.published = orig
        self.assertEqual(new, old)

    def test_state_rebuilt_when_a_game_gets_published(self):
        """A game unpublished at one week's view and published at the next: the player's memo state is rebuilt,
        so the next row equals the same row computed alone (00-AAA0 has no week-2 record; the late game's other
        week-2 snaps are known only in week 3)."""
        f = unpub_facts(late_snaps_w3=True, late_w2_known=3, absent={("00-AAA0", 2)})
        rows3, rows4 = unpub_rows(f, 3), unpub_rows(f, 4)
        both = compute(f, rows3 + rows4, self.reg)[len(rows3):]
        alone = compute(f.fork(), rows4, self.reg)
        for a, b, r in zip(both, alone, rows4):
            self.assertEqual(a, b, r["pid"])

    def test_without_the_rule_the_guard_trips_with_it_passes(self):
        """The next-week column guard on these rows: passes with decision 13; with every game read as published
        (the old rule) the late game's half of the rows reads null and it trips. A column truly null still trips."""
        import blend_live as BL

        class M:
            pos = "WR"
            exp = {"guards": {"columns": {"cols": {"p_snap_offense_pct_l1": [0.35, 0.2, 0.0, 1.0, 0.35, None, 0.0]}}}}
        rows = [dict(r, **g) for r, g in zip(self.rows, self.got.values())]
        ok, det = BL.column_guard(M(), rows, 13, no_null=())
        self.assertTrue(ok, det)
        orig = FS.AsOf.published
        try:
            FS.AsOf.published = lambda self, source, game_id: True
            old = compute(self.live.fork(), self.rows, self.reg)
        finally:
            FS.AsOf.published = orig
        ok, det = BL.column_guard(M(), [dict(r, **g) for r, g in zip(self.rows, old)], 13, no_null=())
        self.assertFalse(ok)
        self.assertIn("null share 0.50", det["tripped"][0][1])
        broken = [dict(r, p_snap_offense_pct_l1=None) if i % 5 < 2 else r for i, r in enumerate(rows)]
        ok, det = BL.column_guard(M(), broken, 13, no_null=())
        self.assertFalse(ok)
        self.assertEqual(det["tripped"][0][0], "p_snap_offense_pct_l1")


if __name__ == "__main__":
    unittest.main()
