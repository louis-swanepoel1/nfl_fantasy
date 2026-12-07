"""Offline tests: a played game a source hasn't published yet (features_store.AsOf.published; fsg/player.py decision
13, fsg/team.py decision 1). Live, nflverse publishes the stats on game night and snap counts, PFR, expected points
and NGS a day or more later; next week's rows built in between must read the last game each source has published,
as a history row does, never a null for a game that is played but not yet out (the 6 Dec 2026 build: every
next-week column guard tripped on p_snap_offense_pct_l1, null share 0.32-0.34 vs 0.00, and the blend fell back for
RB, WR and TE). The column guard still trips on a genuinely null column. Synthetic facts, no network, standard
library only (deploy gate: OFFLINE_TESTS).
    python -m unittest tests.test_fs_unpublished -v
"""
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import features_store as FS  # noqa: E402


def registry():
    return FS.fresh_registry()


def compute(facts, rows, feats, table="pw"):
    cols = FS.compute(facts, feats, rows, table)
    return [{n: v[i] for n, v in cols.items()} for i in range(len(rows))]


# ---------------------------------------------------------------------------------------------- unpublished games
LATE, EARLY = ("AAA", "BBB"), ("CCC", "DDD")      # the late game's sources trail; the early game's are out


def unpub_facts(late_snaps_w3=False, late_w2_known=None, absent=(), n=4, same_ko=False):
    """2025 weeks 1-n (n = 4 by default), two games a week: CCC v DDD at 17:00 and AAA v BBB at 20:00 UTC (Sunday),
    six WRs a team. Stats for weeks 1 to n-1 everywhere; snap counts for every one but week n-1's late game unless
    `late_snaps_w3` (the live state after Sunday's late games: nflverse has the stats, not yet the snaps).
    `late_w2_known`: the late game's week-2 snaps known that week instead of week 2 (a lagged file). `absent`:
    (pid, week) pairs with no snap record in a game whose snaps are out. `same_ko`: both games kick off at 20:00."""
    f = FS.Facts(stamps={2025: "unpub"})
    sched, st, sn = [], [], []
    for w in range(1, n + 1):
        day = dt.datetime(2025, 9, 7, tzinfo=dt.timezone.utc) + dt.timedelta(days=7 * (w - 1))
        for (home, away), hour in ((EARLY, 20 if same_ko else 17), (LATE, 20)):
            gid = f"2025_{w:02d}_{away}_{home}"
            ko = (day + dt.timedelta(hours=hour)).strftime("%Y-%m-%dT%H:%M:%SZ")
            sched.append({"known": (2025, w), "utc": ko, "season": 2025, "week": w, "game_id": gid, "home": home,
                          "away": away, "kickoff_utc": ko})
            if w == n:
                continue
            for team in (home, away):
                for i in range(6):
                    pid = f"00-{team}{i}"
                    k = {"known": (2025, w), "pid": pid, "team": team, "game_id": gid, "season": 2025, "week": w,
                         "position": "WR"}
                    st.append(dict(k, targets=i + w, receptions=i, receiving_yards=10 * i, fantasy_points_ppr=i + w))
                    if (pid, w) in absent or (w == n - 1 and (home, away) == LATE and not late_snaps_w3):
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
        cls.feats = cls.reg.by("player", "pw")
        cls.live = unpub_facts()
        cls.rows = unpub_rows(cls.live, 4)
        cls.got = {r["pid"]: g for r, g in zip(cls.rows, compute(cls.live, cls.rows, cls.feats))}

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
        q = compute(f, r, self.feats)[0]
        self.assertIsNone(q["p_snap_offense_pct_l1"])    # the source published his game without him (decision 1)
        self.assertEqual(q["p_snap_l1_n"], 0)

    def test_once_published_the_late_game_counts(self):
        f = unpub_facts(late_snaps_w3=True)
        r = [x for x in unpub_rows(f, 4) if x["pid"] == "00-AAA2"]
        q = compute(f, r, self.feats)[0]
        self.assertAlmostEqual(q["p_snap_offense_pct_l1"], 0.4)
        self.assertEqual(q["p_snap_l4_n"], 3)

    def test_history_shape_rows_are_unchanged(self):
        """Every source caught up (a history row): the rows equal the old rule's (published() always true)."""
        f = unpub_facts(late_snaps_w3=True)
        rows = unpub_rows(f, 4)
        new = compute(f, rows, self.feats)
        orig = FS.AsOf.published
        try:
            FS.AsOf.published = lambda self, source, game_id: True
            old = compute(f.fork(), rows, self.feats)
        finally:
            FS.AsOf.published = orig
        self.assertEqual(new, old)

    def test_state_rebuilt_when_a_game_gets_published(self):
        """A game unpublished at one week's view and published at the next: the player's memo state is rebuilt,
        so the next row equals the same row computed alone (00-AAA0 has no week-2 record; the late game's other
        week-2 snaps are known only in week 3)."""
        f = unpub_facts(late_snaps_w3=True, late_w2_known=3, absent={("00-AAA0", 2)})
        rows3, rows4 = unpub_rows(f, 3), unpub_rows(f, 4)
        both = compute(f, rows3 + rows4, self.feats)[len(rows3):]
        alone = compute(f.fork(), rows4, self.feats)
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
            old = compute(self.live.fork(), self.rows, self.feats)
        finally:
            FS.AsOf.published = orig
        ok, det = BL.column_guard(M(), [dict(r, **g) for r, g in zip(self.rows, old)], 13, no_null=())
        self.assertFalse(ok)
        self.assertIn("null share 0.50", det["tripped"][0][1])
        broken = [dict(r, p_snap_offense_pct_l1=None) if i % 5 < 2 else r for i, r in enumerate(rows)]
        ok, det = BL.column_guard(M(), broken, 13, no_null=())
        self.assertFalse(ok)
        self.assertEqual(det["tripped"][0][0], "p_snap_offense_pct_l1")



class TestTeamWindows(unittest.TestCase):
    """fsg/team.py decision 1: the team's last-n windows of a metric whose source hasn't published the last game
    read the last game it has published; a game a source lacks while it has published a later one stays a hole."""

    @staticmethod
    def facts(pfr_late_w3=False, hole_w2=False):
        f = unpub_facts()
        ts, pp = [], []
        for g in f.rows("schedule"):
            w = g["week"]
            if w == 4:
                continue
            for team, opp in ((g["home"], g["away"]), (g["away"], g["home"])):
                k = {"known": (2025, w), "team": team, "opp": opp, "game_id": g["game_id"], "season": 2025, "week": w}
                ts.append(dict(k, attempts=30, sacks_suffered=2, carries=20))
                late = (g["home"], g["away"]) == LATE
                if (w == 3 and late and not pfr_late_w3) or (w == 2 and team == "AAA" and hole_w2):
                    continue
                pp.append(dict(k, times_pressured=w + (team == "AAA"), times_hit=1, times_hurried=1))
        f.add("team_stats", "game", ts)
        f.add("pfr_pass", "lag1", pp)
        return f

    def prot(self, f):
        reg = registry()
        feats = [x for x in reg.by("team", "tw") if "t_prot_prs_rate_l1" in x.names]
        g = [x for x in f.rows("schedule") if x["week"] == 4 and x["home"] == "AAA"][0]
        row = {"season": 2025, "week": 4, "team": "AAA", "opp": "BBB", "game_id": g["game_id"],
               "kickoff_utc": g["kickoff_utc"]}
        return compute(f, [row], feats, "tw")[0]

    def test_unpublished_last_game_shifts(self):
        p = self.prot(self.facts())
        self.assertAlmostEqual(p["t_prot_prs_rate_l1"], 3 / 32, places=4)       # week 2's pressures / dropbacks
        self.assertAlmostEqual(p["t_prot_prs_rate_l4"], (2 + 3) / 64, places=4)
        self.assertAlmostEqual(self.prot(self.facts(pfr_late_w3=True))["t_prot_prs_rate_l1"], 4 / 32, places=4)

    def test_a_hole_behind_a_published_game_stays_a_hole(self):
        p = self.prot(self.facts(pfr_late_w3=True, hole_w2=True))
        self.assertAlmostEqual(p["t_prot_prs_rate_l1"], 4 / 32, places=4)
        self.assertAlmostEqual(p["t_prot_prs_rate_l4"], (2 + 4) / 64, places=4)   # week 2 left out, not shifted


class TestRulesPinned(unittest.TestCase):
    """One synthetic case per rule of decision 13 (fsg/player.py) and decision 1 (fsg/team.py) that the guard
    round's review found no test would notice breaking (reports/nextweek_guard_review.md, S3)."""

    @classmethod
    def setUpClass(cls):
        cls.feats = registry().by("player", "pw")

    def row(self, f, week, pid="00-AAA2"):
        r = [x for x in unpub_rows(f, week) if x["pid"] == pid]
        return compute(f, r, self.feats)[0]

    def test_l4_finds_four_games_behind_an_unpublished_one(self):
        """UNPUB_SPARE: weeks 1-5 played, week 5's snaps not out. l4 reads weeks 1-4 (four games), not the three
        published games among the last four played."""
        p = self.row(unpub_facts(n=6), 6)
        self.assertEqual(p["p_snap_l4_n"], 4)
        self.assertAlmostEqual(p["p_snap_offense_pct_l4"], (0.2 + 0.3 + 0.4 + 0.5) / 4, places=4)
        self.assertEqual(p["p_games_l4_n"], 4)
        self.assertEqual(p["p_targets_l1"], 2 + 5)                     # S1's last game is week 5

    def test_half_life_windows_neither_decay_nor_add_an_unpublished_game(self):
        """h2/h4 masking: the decayed snap count behind the per-snap rates reads week 2 at weight 1 and week 1 at d,
        as if week 3 were no snap game, not one more decay step."""
        p = self.row(unpub_facts(), 4)
        for w, hl in (("h2", 2.0), ("h4", 4.0)):
            d = 0.5 ** (1 / hl)
            self.assertAlmostEqual(p[f"p_den_snap_offense_snaps_{w}_n"], 52 + d * 47, places=3)
            self.assertAlmostEqual(p[f"p_targets_per_snap_{w}"], (4 + d * 3) / (52 + d * 47), places=4)

    def test_a_rate_whose_numerator_source_is_unpublished(self):
        """R_DEPS reads both sides: drops (PFR) over targets (S1). Week 5's PFR line isn't out: l1 and l4 read the
        last games PFR has published, as the drops count does."""
        f = unpub_facts(n=6)
        pc = [dict(k, receiving_drop=1, receiving_broken_tackles=0, receiving_int=0)
              for k in ({x: r[x] for x in ("known", "pid", "team", "game_id", "season", "week")}
                        for r in f.rows("player_stats"))
              if not (k["week"] == 5 and k["team"] in LATE)]
        f.add("pfr_rec", "lag1", pc)
        p = self.row(f, 6)
        self.assertAlmostEqual(p["p_drop_rate_l1"], 1 / (2 + 4), places=4)                  # week 4
        self.assertAlmostEqual(p["p_drop_rate_l4"], 4 / (3 + 4 + 5 + 6), places=4)          # weeks 1-4
        self.assertEqual(p["p_pfr_rec_l4_n"], 4)
        q = self.row(f, 6, "00-CCC2")                                                      # its week 5 is out
        self.assertAlmostEqual(q["p_drop_rate_l1"], 1 / (2 + 5), places=4)

    def test_a_game_sharing_the_last_batchs_kickoff_is_not_published(self):
        """`published` asks for a record of a game kicking off *after* it: a game at the same kickoff as the
        source's newest published one has not been caught up past (`>`, not `>=`), so it shifts rather than
        reading as a hole."""
        f = unpub_facts(same_ko=True)
        v = FS.AsOf(f, 2025, 4)
        self.assertTrue(v.published("snaps", "2025_03_DDD_CCC"))
        self.assertFalse(v.published("snaps", "2025_03_BBB_AAA"))
        self.assertAlmostEqual(self.row(f, 4)["p_snap_offense_pct_l1"], 0.3)

    def test_opponent_windows_shift_too(self):
        """fsg/team.py D_UNPUB: the target mix a defense allowed reads the opposing offence's play-by-play. Week 5's
        late game isn't in it yet: l4 reads the defense's last four published games (weeks 1-4), not weeks 2-5
        with week 5 left out."""
        f = unpub_facts(n=6)
        ts, pb = [], []
        for g in f.rows("schedule"):
            if g["week"] == 6:
                continue
            for team, opp in ((g["home"], g["away"]), (g["away"], g["home"])):
                k = {"known": (2025, g["week"]), "team": team, "opp": opp, "game_id": g["game_id"], "season": 2025,
                     "week": g["week"]}
                ts.append(dict(k, attempts=30, sacks_suffered=2, carries=20))
                if not (g["week"] == 5 and team in LATE):
                    pb.append(dict(k, tgt=10, tgt_deep=g["week"], tgt_loc_n=10, tgt_left=5, tgt_ay=80, tgt_ay_n=10))
        f.add("team_stats", "game", ts)
        f.add("pbp_team", "game", pb)
        feats = [x for x in registry().by("team_def", "tw") if "d_tmix_deep_sh_l4" in x.names]
        g = [x for x in f.rows("schedule") if x["week"] == 6 and x["home"] == "AAA"][0]
        row = {"season": 2025, "week": 6, "team": "AAA", "opp": "BBB", "game_id": g["game_id"],
               "kickoff_utc": g["kickoff_utc"]}
        p = compute(f, [row], feats, "tw")[0]
        self.assertAlmostEqual(p["d_tmix_deep_sh_l4"], (1 + 2 + 3 + 4) / 40, places=4)
        self.assertEqual(p["d_tmix_n_s"], 40)

    def test_a_weight_from_a_third_source_is_refused(self):
        """F_DEPS reads a product field as its own source's: its weight is its own source's or S1's (published with
        every game). A weight from a third source would make decision 13 read the field wrong, so it is refused
        (the review's breakage "F_DEPS without the weight's source" changed nothing: no field had one)."""
        FS.discover()
        P = sys.modules["fsg_player"]
        n = len(P.DERIVED)
        with self.assertRaises(ValueError):
            P._wavg("nc", P.WT, "avg_cushion", "offense_snaps", "sn")
        self.assertEqual(len(P.DERIVED), n)                                  # refused before anything is added


class TestFreshness(unittest.TestCase):
    """fs_build decision 5: a late source read through its last published games must not go quiet. Each source's
    lag behind the stats' newest played games is measured; one missing a game played more than STALE_DAYS ago is
    stale, logged and worded for the page."""

    def test_lag_measured_against_the_stats(self):
        import fs_build as B
        f = unpub_facts()
        late = dt.datetime(2025, 9, 21, 20, tzinfo=dt.timezone.utc)          # week 3's late game, snaps not out
        fresh = B.freshness(f, now=late + dt.timedelta(days=2), sources=["snaps", "player_stats", "usage_ep"])
        self.assertEqual(fresh["snaps"], {"last": (2025, 3), "behind": 1, "days": 2.0, "stale": False})
        self.assertEqual(fresh["player_stats"]["behind"], 0)
        self.assertEqual(fresh["usage_ep"]["last"], None)                     # nothing at all: every game behind
        self.assertEqual(fresh["usage_ep"]["behind"], 6)
        self.assertEqual(B.stale_warnings(fresh), ["Expected-points usage: no update for 16 days (nothing this "
                                                   "season). The new model reads its older games, so its inputs "
                                                   "from this source are out of date."])
        old = B.freshness(f, now=late + dt.timedelta(days=B.STALE_DAYS + 1), sources=["snaps"])
        self.assertTrue(old["snaps"]["stale"])
        self.assertEqual(B.stale_warnings(old), ["Snap counts: no update for 9 days (newest: Week 3). The new model "
                                                 "reads its older games, so its inputs from this source are out of "
                                                 "date."])
        self.assertTrue(any("STALE snaps" in x for x in B.fresh_lines(old)))
        caught = B.freshness(unpub_facts(late_snaps_w3=True), now=late + dt.timedelta(days=30), sources=["snaps"])
        self.assertEqual((caught["snaps"]["behind"], caught["snaps"]["stale"]), (0, False))

    def test_one_line_per_source_name(self):
        import fs_build as B
        v = {"last": (2026, 11), "behind": 16, "days": 12.0, "stale": True}
        lines = B.stale_warnings({"pfr_pass": v, "pfr_rush": dict(v, days=13.4), "pfr_rec": v,
                                  "snaps": dict(v, stale=False)})
        self.assertEqual(lines, ["PFR advanced stats: no update for 13 days (newest: Week 11). The new model reads "
                                 "its older games, so its inputs from this source are out of date."])
