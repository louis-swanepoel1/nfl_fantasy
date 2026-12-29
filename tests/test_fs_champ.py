"""Offline tests for scripts/fsg/champ.py (reports/foundation_design.md, T6 and job 3): the row universe, the champion's
inputs as the `legacy` group, `a_unplayed_before`. Fixture: Kansas City, 2025 Weeks 1-5 (tests/fixtures/fs_champ),
the Week 5 rows as the champion packs them. No network, standard library only.
    python -m unittest tests.test_fs_champ -v
"""
import csv
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import features_store as FS  # noqa: E402
import own_model as OM  # noqa: E402
import sources as SRC  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "fs_champ"
FSG = ROOT / "scripts" / "fsg"
S = 2025
MAHOMES = "00-0033873"


def load_champ():
    """The group module as the store's own discovery loads it, so a run with other group tests (which also call
    `FS.discover()`) registers each feature once."""
    FS.discover()
    return sys.modules["fsg_champ"]


CH = load_champ()


def cfg(**kw):
    base = dict(cache=FIX, packed=FIX, current=2026, last_week={}, first=2020, hist_seasons=[S])
    base.update(kw)
    return CH.Config(**base)


def reference_rows():
    """The champion's own path, written out here: packed rows + own_model.add_fields with a History from the files."""
    with (FIX / f"stats_player_week_{S}.csv").open(newline="") as fh:
        seasons = {S: [r for r in csv.DictReader(fh) if r["position"] in SRC.PLAYER_POSITIONS]}
    with (FIX / "games.csv").open(newline="") as fh:
        sched = [g for g in csv.DictReader(fh) if g["game_type"] == "REG"]
    with (FIX / f"snap_counts_{S}.csv").open(newline="") as fh:
        snaps = {S: [r for r in csv.DictReader(fh) if SRC.snap_label_kept(r.get("position"))]}
    import fs_facts
    h = OM.History(seasons, sched, OM.load_draft(FIX / "db_playerids.csv"), snaps,
                   scoring=fs_facts.league_scoring(FIX))      # the fixture's league file (as the live league's)
    import news
    h.news = news.News.from_cache(FIX, [S])
    ids = {}
    with (FIX / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["sleeper_id"] not in ("", "NA") and r["gsis_id"] not in ("", "NA"):
                ids[r["sleeper_id"]] = r["gsis_id"]
    rows = json.loads(gzip.decompress((FIX / f"rows_{S}.json.gz").read_bytes()))
    OM.add_fields(rows, h, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    for r in rows:
        r["pid"] = "DEF_" + r["team"] if r["pos"] == "DEF" else ids[r["sleeper_id"]]
    return rows


def build_store(facts, root, groups=("legacy",), universe_fn=None):
    reg = FS.fresh_registry(FSG)
    FS.build(facts, [S], groups=list(groups), registry=reg, root=root, universe_fn=universe_fn)
    return FS.read_table("pw", S, root=root)


class TestColumns(unittest.TestCase):
    def test_fields_version(self):
        self.assertEqual(OM.FIELDS_VERSION, 22)   # 22: K/DEF priors on; 21: WR carry-over on (20: share split by games at RB too; reports/wr_carry_on.md)

    def test_no_rank_or_sleeper_field(self):
        banned = set(OM.RANK_FIELDS) | set(OM.SLEEPER_FIELDS)
        reg = FS.fresh_registry(FSG)
        names = [n for f in reg.features for n in f.names]
        self.assertIn("om_shr", names)
        for n in names:
            self.assertNotIn(n, banned)
            self.assertFalse(FS.banned_name(n), n)
            self.assertFalse(OM.is_sleeper_field(n), n)
            self.assertNotRegex(n, r"ecr|rank|dyn|adp|sleeper|proj")
        self.assertEqual(FS.audit(reg, FSG), [])

    def test_every_champion_input_is_a_column_for_its_position(self):
        reg = FS.fresh_registry(FSG)
        for pos in OM.FEATURES:
            names = OM.rank_free(pos)        # the store holds no rank (the audit bans them): the rank-free champion
            have = {n for f in reg.by("legacy") if f.applies(pos) for n in f.names}
            self.assertTrue(set(names) <= have, pos)
            self.assertFalse(OM.RANK_FIELDS & have, pos)
            for alt in ("vol", "om_opp_x_imp", "qb_good_delta") if pos in OM.SKILL else ():
                self.assertIn(alt, have)     # the fill chains and the QB layer read them
            self.assertFalse({"actual", "played", "sleeper"} & have)
        for f in reg.by("legacy"):
            self.assertTrue(f.legacy)

    def test_vol_not_registered_at_qb(self):
        """The matrix makes `vol` for the skill group only: at QB it would be an all-null column (job 10)."""
        reg = FS.fresh_registry(FSG)
        qb = {n for f in reg.by("legacy") if f.applies("QB") for n in f.names}
        self.assertNotIn("vol", qb)
        self.assertNotIn("vol", CH.NEEDS["QB"])
        self.assertIn("recent", qb)
        for pos in OM.SKILL:
            self.assertIn("vol", CH.NEEDS[pos])
        # the QB's fill chains find nothing in a missing vol, exactly as in a null one
        row = {"pos": "QB", "recent": None, "xfp": None, "om_shr": 4.0}
        self.assertEqual(OM.value(row, "recent"), OM.value(dict(row, vol=None), "recent"))

    def test_group_hash_covers_the_champions_code(self):
        h1 = FS.fresh_registry(FSG).group_hash("legacy")
        old = OM.FIELDS_VERSION
        try:
            OM.FIELDS_VERSION = 99
            h2 = FS.fresh_registry(FSG).group_hash("legacy")
        finally:
            OM.FIELDS_VERSION = old
        self.assertNotEqual(h1, h2)
        self.assertEqual(h1, FS.fresh_registry(FSG).group_hash("legacy"))

    def test_group_hash_covers_the_matrix_code(self):
        names = {p.name for p in CH.code_files()}
        self.assertTrue({"matrix.py", "own_model.py", "news.py", "status.py", "sources.py", "features.py",
                         "model.py", "kdef.py", "returns.py"} <= names, names)


class TestRowFilesRebuild(unittest.TestCase):
    """A rewritten row file (a repack, a cached_rows rewrite) rebuilds the legacy part instead of skipping it."""

    def build(self, d, store):
        c = cfg(cache=d, packed=d)
        facts = FS.Facts(stamps={S: "fix"}, loader_version="fix")
        CH.attach(facts, [S], c)
        reg = FS.fresh_registry(FSG)
        CH.use_config(reg, c)
        res = FS.build(facts, [S], groups=["legacy"], registry=reg, root=store)
        ids, cols = FS.read_table("pw", S, root=store)
        return res, {p: v for p, v in zip(ids["pid"], cols["vol"]) if v is not None}

    def test_rewritten_rows_rebuild(self):
        import shutil
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as store:
            for p in FIX.iterdir():
                shutil.copy(p, d)
            res, v0 = self.build(d, store)
            self.assertTrue(res["written"])
            res, v1 = self.build(d, store)
            self.assertFalse(res["written"])          # unchanged files: fresh, skipped
            self.assertEqual(v0, v1)
            path = Path(d) / f"rows_{S}.json.gz"
            rows = json.loads(gzip.decompress(path.read_bytes()))
            for r in rows:
                if r.get("vol") is not None:
                    r["vol"] += 5
            path.write_bytes(gzip.compress(json.dumps(rows).encode()))
            res, v2 = self.build(d, store)
            self.assertTrue(res["written"], res)
            self.assertTrue(v0)
            self.assertEqual(set(v2), set(v0))
            for k, v in v0.items():
                self.assertAlmostEqual(v2[k], v + 5)


class TestParity(unittest.TestCase):
    """T6 offline: the store's legacy columns (built and read back) equal the champion's rows to 1e-9."""

    @classmethod
    def setUpClass(cls):
        cls.ref = reference_rows()
        cls.facts = FS.Facts(stamps={S: "fix"}, loader_version="fix")
        cls.got = CH.attach(cls.facts, [S], cfg())
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ids, cls.cols = build_store(cls.facts, cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_inputs_equal_and_keys_equal(self):
        res = CH.compare(self.ids, self.cols, self.ref)
        self.assertEqual(res["rows"], 14)
        self.assertTrue(res["keys_equal"], res)
        self.assertLessEqual(res["max_abs"], 1e-9, res)
        self.assertGreater(res["cells"], 300)

    def test_values_are_real(self):
        i = self.ids["pid"].index(MAHOMES)
        self.assertEqual((self.ids["pos"][i], self.ids["in_champ"][i], self.ids["week"][i]), ("QB", 1, 5))
        self.assertIsNotNone(self.cols["om_shr"][i])
        self.assertIsNone(self.cols["om_xpts_cq"][i])      # not a QB column: null there
        k = self.ids["pos"].index("K")
        self.assertIsNotNone(self.cols["om_k_ppa"][k])
        self.assertIn("DEF_KC", self.ids["pid"])
        self.assertIn("def_nq_late", self.cols)   # null here: the opponent's QBs are not in the fixture
        wr = [j for j, p in enumerate(self.ids["pos"]) if p == "WR"]
        self.assertTrue(any(self.cols["om_tsh_c"][j] for j in wr))
        self.assertEqual(self.ids["game_id"][i], "2025_05_KC_JAX")
        self.assertEqual((self.ids["opp"][i], self.ids["home"][i]), ("JAX", 0))

    def test_full_precision(self):
        r = next(r for r in self.ref if r["pid"] == MAHOMES)
        i = self.ids["pid"].index(MAHOMES)
        self.assertEqual(self.cols["om_shr"][i], r["om_shr"])   # exactly, not rounded to 5 digits

    def test_a_difference_or_a_missing_key_is_caught(self):
        cols = {k: list(v) for k, v in self.cols.items()}
        i = self.ids["pid"].index(MAHOMES)
        cols["om_shr"][i] += 1e-6
        self.assertGreater(CH.compare(self.ids, cols, self.ref)["max_abs"], 1e-9)
        cols = {k: list(v) for k, v in self.cols.items()}
        cols["implied"][i] = None
        self.assertEqual(CH.compare(self.ids, cols, self.ref)["max_abs"], float("inf"))
        ids = {k: list(v) for k, v in self.ids.items()}
        ids["in_champ"][i] = 0
        self.assertFalse(CH.compare(ids, self.cols, self.ref)["keys_equal"])

    def test_current_season_reads_the_matrix_cache(self):
        c = CH.Champion(cfg(current=S, last_week={S: 5}))
        a = sorted((r["week"], r["pid"]) for r in c.rows(S))
        b = sorted((r["week"], r["pid"]) for r in self.ref)
        self.assertEqual(a, b)
        self.assertEqual(CH.Champion(cfg(current=S, last_week={S: 4})).rows(S), [])

    def test_stale_champion_fields_are_rebuilt(self):
        rows = json.loads((FIX / f"matrix_rows_{S}_05.json").read_text())
        for r in rows:
            r.update(om_shr=-99.0, om_rb_esh=0.5, om_opp_x_imp=-1.0)
        c = CH.Champion(cfg())
        got = {r["pid"]: r for r in c.keyed(c.rebuild(rows))}
        self.assertNotEqual(got[MAHOMES]["om_shr"], -99.0)
        self.assertNotIn("om_rb_esh", got[MAHOMES])
        ref = {r["pid"]: r for r in self.ref}
        for p, r in got.items():
            for n in CH.NEEDS[r["pos"]]:
                self.assertEqual(CH._eq(r.get(n), ref[p].get(n)), 0.0, (p, n))

    def test_legacy_is_point_in_time(self):
        """T1 and T2 for the group: each row reads only its own week's record dated before kickoff."""
        ids = self.facts.memo[("champ", "ids", S)]
        uf = lambda f, s: {"pw": list(ids)}  # noqa: E731
        self.assertEqual(FS.truncation_check(self.facts, seasons=[S], groups=["legacy"], universe_fn=uf,
                                             fresh=lambda: FS.fresh_registry(FSG)), {})
        self.assertEqual(FS.poison_check(self.facts, seasons=[S], groups=["legacy"], universe_fn=uf,
                                         fresh=lambda: FS.fresh_registry(FSG)), {})
        # a record dated after kickoff is not read
        late = FS.Facts()
        recs = [dict(r, utc="2025-10-07T12:00:00Z") for r in self.facts.rows("champ")]
        late.add("champ", "pregame", recs, index=("pid",))
        v = FS.AsOf(late, S, 5, ids[0]["kickoff_utc"])
        self.assertIsNone(CH._record(v, ids[0]))


class TestBlendExtra(unittest.TestCase):
    """blendfix round: the expected starter's quality columns the blend's WR members read (blend_model.INPUT_EXTRA)
    are stored at WR too, with the two interactions, without touching the champion's own inputs."""

    def test_registered_for_the_blend_not_the_champion(self):
        import blend_model as BM
        reg = FS.fresh_registry(FSG)
        for pos in ("WR", "TE"):
            have = {n for f in reg.by("legacy") if f.applies(pos) for n in f.names}
            for n in BM.INPUT_EXTRA[pos]:
                if n in BM.DERIVED_X.get(pos, {}):         # blendfix2: made by the matrix and the scorer, not stored
                    self.assertNotIn(n, have)
                    continue
                self.assertIn(n, have)
                self.assertIn(pos, CH.POS_OF[n])
                self.assertNotIn(n, OM.FEATURES[pos])          # the champion's inputs are unchanged
            self.assertNotIn("qb_good", CH.NEEDS[pos])
        self.assertEqual(CH.POS_OF["qbq_x_tsh"], frozenset({"WR", "TE"}))
        self.assertIs(CH.BLEND_EXTRA, BM.INPUT_EXTRA)
        # RB's rows had the QB inputs already, as champion inputs; RB's extra inputs are only its derived ones
        # (blend RB round), computed, never stored
        self.assertEqual(BM.INPUT_EXTRA["RB"], tuple(BM.DERIVED_X["RB"]))
        for p in ("QB", "K", "DEF"):
            have = {n for f in reg.by("legacy") if f.applies(p) for n in f.names}
            self.assertFalse(have & {"qbq_x_tsh", "qbq_x_xtgt"}, p)

    def test_derived_field(self):
        r = {"qb_good": -0.2, "om_tsh_c": 0.25, "om_xtgt_cq": 8.0}
        self.assertAlmostEqual(CH.field(r, "qbq_x_tsh"), -0.05)
        self.assertAlmostEqual(CH.field(r, "qbq_x_xtgt"), -1.6)
        self.assertIsNone(CH.field(dict(r, qb_good=None), "qbq_x_tsh"))
        self.assertIsNone(CH.field({"qb_good": 0.1}, "qbq_x_xtgt"))
        self.assertIsNone(CH.field(dict(r, om_tsh_c="x"), "qbq_x_tsh"))
        self.assertEqual(CH.field(r, "qb_good"), -0.2)

    def test_records_carry_them_at_wr_and_te_only(self):
        rows = json.loads((FIX / f"matrix_rows_{S}_05.json").read_text())
        c = CH.Champion(cfg())
        keyed = c.keyed(c.rebuild(rows))
        src = {r["pid"]: r for r in keyed}
        recs, ids = c.records(keyed)
        pos = {i["pid"]: i["pos"] for i in ids}
        wr = [r for r in recs if pos[r["pid"]] in ("WR", "TE")]
        self.assertTrue({pos[r["pid"]] for r in wr} == {"WR", "TE"})
        for r in wr:
            for n in ("qb_good", "om_qvol", "om_newqb", "qbq_x_tsh", "qbq_x_xtgt"):
                self.assertIn(n, r, n)
            row = src[r["pid"]]
            self.assertAlmostEqual(r["qbq_x_tsh"], row["qb_good"] * row["om_tsh_c"])
            self.assertAlmostEqual(r["qbq_x_xtgt"], row["qb_good"] * row["om_xtgt_cq"])
        for r in recs:
            if pos[r["pid"]] not in ("WR", "TE"):
                self.assertNotIn("qbq_x_tsh", r)
            if pos[r["pid"]] in ("QB", "K", "DEF"):
                self.assertNotIn("qb_good", r)


class TestLiveKeys(unittest.TestCase):
    """week_rows_live keys rows with the history's rule: an id-less kicker gets the same key live and in history."""

    def test_idless_kicker_same_key(self):
        import copy
        import types
        from unittest import mock
        c = CH.Champion(cfg())
        rows = json.loads((FIX / f"matrix_rows_{S}_05.json").read_text())
        for r in rows:
            if r["pos"] == "K":
                r["sleeper_id"] = None
                r.pop("gsis", None)
        hist = c.keyed(c.rebuild(copy.deepcopy(rows)))
        U = types.SimpleNamespace(id_map=c.ids(), _own_history=c.history())
        stub = types.ModuleType("matrix")
        stub.week_rows = lambda U, s, w, **kw: copy.deepcopy(rows)
        with mock.patch.dict(sys.modules, {"matrix": stub}):
            live = CH.week_rows_live(U, S, 5, champ=c)
        kh = next(r["pid"] for r in hist if r["pos"] == "K")
        kl = next(r["pid"] for r in live if r["pos"] == "K")
        self.assertFalse(kh.startswith("noid:"), kh)
        self.assertEqual(kl, kh)
        self.assertEqual(sorted(r["pid"] for r in live), sorted(r["pid"] for r in hist))


def week1_facts(lac_kickers=("00-0099021", "00-0099020")):
    """The champion's rows plus Week 1 rosters and charts (synthetic records)."""
    facts = FS.Facts(stamps={S: "fix"}, loader_version="fix")
    CH.attach(facts, [S], cfg())
    ko = "2025-09-06T00:00:00Z"
    ros = [("KC", MAHOMES, "QB", "ACT"), ("KC", "00-0099006", "WR", "ACT"),     # a rookie: no line last season
           ("KC", "00-0099007", "RB", "RES"), ("KC", "00-0099009", "TE", "INA"),  # reserve list, game-day inactive
           ("KC", "00-0099008", "WR", "CUT"), ("KC", "00-0099013", "TE", "DEV"),  # cut, practice squad
           ("KC", "00-0099002", "LB", "ACT"), ("KC", "00-0099014", "K", "ACT")]   # not a skill position; K by chart
    recs = [{"known": (S, 1), "season": S, "week": 1, "team": t, "pid": p, "position": pos, "roster_status": st}
            for t, p, pos, st in ros]
    recs.append({"known": (S, 2), "season": S, "week": 2, "team": "KC", "pid": "00-0099015", "position": "WR",
                 "roster_status": "ACT"})                                       # joined in Week 2
    chart = [{"known": (S, 1), "utc": "2025-09-05T00:00:00Z", "season": S, "week": 1, "team": "KC", "pid": p,
              "slot": slot, "depth": d} for p, slot, d in ((MAHOMES, "QB", 1), ("00-0099011", "K", 2),
                                                           ("00-0099010", "K", 1))]
    chart.append({"known": (S, 1), "utc": "2025-09-06T01:00:00Z", "season": S, "week": 1, "team": "KC",
                  "pid": "00-0099012", "slot": "K", "depth": 0})    # dated after kickoff: never read
    chart += [{"known": (S, 1), "utc": "2025-09-05T00:00:00Z", "season": S, "week": 1, "team": "LAC", "pid": p,
               "slot": "K", "depth": 1} for p in lac_kickers]
    facts.add("rosters", "roster_prev", recs)
    facts.add("depth", "snapshot", chart)
    return facts, ko


class TestUniverse(unittest.TestCase):
    def test_week1_rows(self):
        facts, ko = week1_facts()
        rows = CH.pw_universe(facts, S)
        w1 = [r for r in rows if r["week"] == 1]
        self.assertTrue(all(r["in_champ"] == 0 for r in w1))
        self.assertTrue(all(r["in_champ"] == 1 for r in rows if r["week"] != 1))
        got = {(r["pid"], r["pos"], r["team"]) for r in w1}
        # the Week 1 roster at QB/RB/WR/TE (a rookie, a reserve-list and an inactive player included; no cut,
        # practice-squad, linebacker or Week 2 signing); one kicker per team, the chart's lowest depth (a tie to the
        # lower id), nothing dated after kickoff; each defense
        self.assertEqual(got, {(MAHOMES, "QB", "KC"), ("00-0099006", "WR", "KC"), ("00-0099007", "RB", "KC"),
                               ("00-0099009", "TE", "KC"), ("00-0099010", "K", "KC"), ("DEF_KC", "DEF", "KC"),
                               ("00-0099020", "K", "LAC"), ("DEF_LAC", "DEF", "LAC")})
        r = next(r for r in w1 if r["pid"] == MAHOMES)
        self.assertEqual((r["opp"], r["game_id"], r["kickoff_utc"]), ("LAC", "2025_01_KC_LAC", ko))
        self.assertTrue(r["sleeper_id"])
        self.assertEqual(len({(r["week"], r["pid"]) for r in rows}), len(rows))

    def test_week1_no_kicker_on_the_chart(self):
        facts, _ = week1_facts(lac_kickers=())
        w1 = CH.week1_rows(facts, S, CH._champ(facts))
        self.assertEqual({r["pos"] for r in w1 if r["team"] == "LAC"}, {"DEF"})     # none on the roster either
        self.assertEqual(sum(r["pos"] == "K" for r in w1), 1)
        # the roster's one active kicker (a reserve-list kicker doesn't count); two on the roster: none
        lac = [{"known": (S, 1), "season": S, "week": 1, "team": "LAC", "pid": p, "position": "K", "roster_status": st}
               for p, st in (("00-0099030", "ACT"), ("00-0099031", "RES"))]
        facts.add("rosters", "roster_prev", list(facts.rows("rosters")) + lac)
        w1 = CH.week1_rows(facts, S, CH._champ(facts))
        self.assertEqual([r["pid"] for r in w1 if r["team"] == "LAC" and r["pos"] == "K"], ["00-0099030"])
        lac.append(dict(lac[0], pid="00-0099032", roster_status="INA"))
        facts.add("rosters", "roster_prev", [r for r in facts.rows("rosters") if r["team"] != "LAC"] + lac)
        w1 = CH.week1_rows(facts, S, CH._champ(facts))
        self.assertEqual([r for r in w1 if r["team"] == "LAC" and r["pos"] == "K"], [])

    def test_week1_legacy_null_and_build(self):
        facts, _ = week1_facts()
        with tempfile.TemporaryDirectory() as d:
            ids, cols = build_store(facts, d)
            w1 = [i for i, w in enumerate(ids["week"]) if w == 1]
            self.assertEqual(len(w1), 8)
            for c in CH.LEGACY:
                self.assertTrue(all(cols[c][i] is None for i in w1), c)
            self.assertEqual(sum(ids["in_champ"]), 14)
            self.assertEqual(FS.validate(d, FS.fresh_registry(FSG)), [])


class TestUnplayed(unittest.TestCase):
    """a_unplayed_before: scheduled earlier games of the team this season with no published team stats."""

    def facts(self, published):
        f = FS.Facts()
        sched, ts = [], []
        for w in range(1, 6):
            ko = f"2025-09-{7 * w:02d}T17:00:00Z" if 7 * w < 31 else f"2025-10-{7 * w - 30:02d}T17:00:00Z"
            gid = f"2025_{w:02d}_AAA_BBB"
            sched.append({"known": (S, w), "utc": ko.replace("T17", "T15"), "season": S, "week": w, "game_id": gid,
                          "home": "BBB", "away": "AAA", "kickoff_utc": ko})
            if w in published:
                for t in ("AAA", "BBB"):
                    ts.append({"known": (S, w), "season": S, "week": w, "team": t, "game_id": gid})
        f.add("schedule", "pregame", sched)
        f.add("team_stats", "game", ts)
        return f, sched

    def rows(self, sched):
        return [{"season": S, "week": g["week"], "pid": f"p{t}", "pos": "WR", "team": t, "opp": "x", "game_id": g["game_id"],
                 "home": 0, "sleeper_id": None, "in_champ": 1, "kickoff_utc": g["kickoff_utc"]}
                for g in sched for t in ("AAA", "BBB")]

    def test_counts(self):
        f, sched = self.facts(published={1, 3})
        reg = FS.fresh_registry(FSG)
        rows = sorted(self.rows(sched), key=lambda r: (r["season"], r["week"], r["pid"]))
        cols = FS.compute(f, reg.by("unplayed"), rows, "pw")
        got = {(r["week"], r["team"]): v for r, v in zip(rows, cols["a_unplayed_before"])}
        self.assertEqual([got[(w, "AAA")] for w in range(1, 6)], [0, 0, 1, 1, 2])
        self.assertEqual(got[(5, "BBB")], 2)

    def test_point_in_time(self):
        f, sched = self.facts(published={1, 2, 3, 4, 5})
        uf = lambda facts, s: {"pw": self.rows(sched)}  # noqa: E731
        fresh = lambda: FS.fresh_registry(FSG)  # noqa: E731
        self.assertEqual(FS.truncation_check(f, seasons=[S], groups=["unplayed"], universe_fn=uf, fresh=fresh), {})
        self.assertEqual(FS.poison_check(f, seasons=[S], groups=["unplayed"], universe_fn=uf, fresh=fresh), {})

    def test_no_sources_null(self):
        reg = FS.fresh_registry(FSG)
        f, sched = self.facts(published=set())
        rows = self.rows(sched)[:2]
        cols = FS.compute(FS.Facts(), reg.by("unplayed"), rows, "pw")
        self.assertEqual(cols["a_unplayed_before"], [None, None])


if __name__ == "__main__":
    unittest.main()
