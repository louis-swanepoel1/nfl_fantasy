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


def unpub_facts(late_snaps_w3=False, late_w2_known=None, absent=()):
    """2025 weeks 1-4, two games a week: CCC v DDD at 17:00 and AAA v BBB at 20:00 UTC (Sunday), six WRs a team.
    Stats for weeks 1-3 everywhere; snap counts for weeks 1-2, and week 3 only for the early game unless
    `late_snaps_w3` (the live state after Sunday's late games: nflverse has the stats, not yet the snaps).
    `late_w2_known`: the late game's week-2 snaps known that week instead of week 2 (a lagged file). `absent`:
    (pid, week) pairs with no snap record in a game whose snaps are out."""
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
