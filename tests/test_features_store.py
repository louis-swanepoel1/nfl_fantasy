"""Offline tests for scripts/features_store.py, the feature store's core (reports/foundation_design.md, 3.6):
T1 truncation, T2 poison, T3 a planted leak and a mutated as-of rule must fail, T5 banned inputs, T8 schema,
and a build interrupted and restarted writes identical files. Synthetic league (tests/fs_synth.py), no network,
standard library only.
    python -m unittest tests.test_features_store -v
"""
import gzip
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import features_store as FS  # noqa: E402
import fs_synth as S  # noqa: E402

MUTATION = ("keys[mid] < cut", "keys[mid] <= cut")


def toy_registry(fs=FS):
    return S.register_toys(fs.Registry())


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = S.make_facts()
        cls.reg = toy_registry()


class TestView(Base):
    def test_own_week_game_stats_invisible(self):
        v = FS.AsOf(self.facts, 2026, 3, "2026-09-21T17:00:00Z")
        weeks = {(g["season"], g["week"]) for g in v.player_games("00-00AAA2")}
        self.assertTrue(weeks)
        self.assertTrue(all(w < (2026, 3) for w in weeks))
        self.assertIn((2025, 6), weeks)   # last season is there

    def test_report_before_kickoff_only(self):
        for r in self.facts.rows("injuries"):
            g = [x for x in self.facts.rows("schedule") if (x["season"], x["week"]) == (r["season"], r["week"])
                 and r["team"] in (x["home"], x["away"])][0]
            v = FS.AsOf(self.facts, r["season"], r["week"], g["kickoff_utc"])
            seen = r in v.this_week("injuries", "pid", r["pid"])
            self.assertEqual(seen, r["utc"] < g["kickoff_utc"])

    def test_next_week_line_invisible_and_this_week_visible(self):
        g = [x for x in self.facts.rows("schedule") if (x["season"], x["week"]) == (2026, 2)][0]
        v = FS.AsOf(self.facts, 2026, 2, g["kickoff_utc"])
        self.assertEqual(v.game(g["game_id"])["total"], g["total"])
        nxt = [x for x in self.facts.rows("schedule") if (x["season"], x["week"]) == (2026, 3)][0]
        self.assertIsNone(v.game(nxt["game_id"]))

    def test_no_kickoff_no_same_week(self):
        v = FS.AsOf(self.facts, 2026, 2)
        self.assertEqual(v.this_week("injuries"), [])


class TestLeaks(Base):
    def test_t1_truncation_clean(self):
        self.assertEqual(FS.truncation_check(self.facts, self.reg, S.SEASONS), {})

    def test_t2_poison_clean(self):
        self.assertEqual(FS.poison_check(self.facts, self.reg, S.SEASONS), {})

    def test_t3_planted_leak_fails_by_name(self):
        reg = S.register_leak(toy_registry())
        bad = FS.truncation_check(self.facts, reg, S.SEASONS)
        self.assertEqual(set(bad), {"p_leak"})
        self.assertEqual(set(FS.poison_check(self.facts, reg, S.SEASONS)), {"p_leak"})

    def test_t3_mutated_as_of_rule_fails(self):
        """`<` -> `<=` in the as-of rule (as scripts/dev/mutate.py does) must make T1 and T2 fail."""
        src = Path(FS.__file__).read_text()
        self.assertEqual(src.count(MUTATION[0]), 1, "the as-of rule moved: update MUTATION")
        mut = self._load(src.replace(*MUTATION))
        facts, reg = S.make_facts(mut), toy_registry(mut)
        bad = mut.truncation_check(facts, reg, S.SEASONS)
        self.assertIn("p_tgt_l1", bad)
        self.assertIn("t_pass_l4", bad)
        self.assertTrue(mut.poison_check(facts, reg, S.SEASONS))

    @staticmethod
    def _load(text):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "features_store_mut.py"
            p.write_text(text)
            spec = importlib.util.spec_from_file_location("features_store_mut", p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        return mod


class TestBanned(Base):
    def test_t5_clean_registry(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(FS.audit(self.reg, fsg_dir=d), [])

    def test_t5_banned_words_refused_at_registration(self):
        for w in FS.BANNED_WORDS:
            with self.assertRaises(ValueError, msg=w):
                FS.Registry().feature("g", [f"p_{w}_l4"])
        with self.assertRaises(ValueError):
            FS.Registry().interaction("x_proj_tgt", "p_a * p_b")

    def test_t5_banned_sources_refused(self):
        for s in ("ecr_hist", "sleeper_proj", "lb", "bm", "labels", "benchmarks", "dynasty_ranks"):
            with self.assertRaises(ValueError, msg=s):
                FS.Registry().feature("g", ["p_x"], sources=[s])
            with self.assertRaises(ValueError, msg=s):
                FS.Facts().add(s, "game", [])

    def test_t5_own_model_fields_flagged(self):
        import own_model as OM
        reg = FS.Registry()
        name = "p_" + sorted(n for n in OM.RANK_FIELDS if not FS.banned_name(n))[0]   # passes the word rules
        reg.feature("g", [name])(lambda v, r: {})
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(any(name in x for x in FS.audit(reg, fsg_dir=d)))

    def test_t5_banned_import_in_group_module(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "bad_ranks_mod.py").write_text("import ecr_hist\n")
            self.assertTrue(any("ecr_hist" in x for x in FS.audit(self.reg, fsg_dir=d)))
            with self.assertRaises(ImportError):
                FS.discover(FS.Registry(), d)
            (Path(d) / "bad_ranks_mod.py").write_text("from features_store import read_labels\n")
            self.assertTrue(FS.audit(self.reg, fsg_dir=d))

    def test_discover_imports_group_modules(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "okgroup_zz91.py").write_text("LOADED = True\n")
            (Path(d) / "_private.py").write_text("raise RuntimeError\n")
            self.assertEqual(FS.discover(FS.Registry(), d), ["okgroup_zz91"])
            self.assertTrue(sys.modules["fsg_okgroup_zz91"].LOADED)

    def test_matrix_refuses_unusable_labels_and_not_applicable(self):
        reg = toy_registry()

        @reg.feature("toy_oracle", ["p_oracle_cov"], usable=False)
        def oracle(view, row):
            return {"p_oracle_cov": 1.0}
        with tempfile.TemporaryDirectory() as d:
            FS.build(self.facts, S.SEASONS, registry=reg, root=d)
            for pos, col in (("WR", "p_oracle_cov"), ("WR", "y_pts"), ("DEF", "p_tgt_l4"), ("WR", "p_nothing"),
                             ("DEF", "x_tgt_pass")):
                with self.assertRaises(ValueError, msg=col):
                    FS.matrix(pos, S.SEASONS, [col], root=d)


class TestStorage(Base):
    def build(self, d, **kw):
        return FS.build(self.facts, S.SEASONS, registry=self.reg, root=d, **kw)

    def test_t8_schema_clean(self):
        with tempfile.TemporaryDirectory() as d:
            self.build(d)
            self.assertEqual(FS.validate(d, self.reg), [])
            man = FS.load_manifest(d)["features"]
            self.assertEqual(man["p_tgt_l4"]["first_season"], 2025)
            self.assertEqual(man["p_tgt_ps"]["first_season"], 2026)
            self.assertEqual(man["x_tgt_pass"]["deps"], ["p_tgt_l4", "t_pass_l4"])
            self.assertEqual(man["x_tgt_pass"]["positions"], sorted(S.POSITIONS))
            self.assertEqual(man["p_tgt_l4"]["coverage"]["2025"]["DEF"], 0.0)

    def _rewrite(self, path, fn):
        h, keys, cols = FS.read_part(path)
        fn(h, keys, cols)
        FS.write_table(path, h, keys, cols)

    def test_t8_detects_drift(self):
        with tempfile.TemporaryDirectory() as d:
            self.build(d)
            p = FS.part_path(d, "pw", 2026, "toy_player")
            self._rewrite(p, lambda h, k, c: c.update(p_extra=[None] * h["n"]))
            self.assertTrue(any("p_extra" in x for x in FS.validate(d, self.reg)))
            self._rewrite(p, lambda h, k, c: (c.pop("p_extra"), c.pop("p_tgt_s")))
            self.assertTrue(any("p_tgt_s is missing" in x for x in FS.validate(d, self.reg)))
            self.build(d)
            self._rewrite(p, lambda h, k, c: c["a_status"].__setitem__(k["pos"].index("WR"), None))
            self.assertTrue(any("a_status is null" in x for x in FS.validate(d, self.reg)))
            self.build(d)
            self._rewrite(p, lambda h, k, c: h.update(registry_hash="0" * 16))
            self.assertTrue(any("stale" in x for x in FS.validate(d, self.reg)))
            self.build(d)
            raw = gzip.decompress(p.read_bytes()).decode().replace('["p_tgt_l1",[', '["p_tgt_l1",[NaN,', 1)
            p.write_bytes(gzip.compress(raw.encode()))
            self.assertTrue(FS.validate(d, self.reg))
            self.assertEqual(FS.validate(d, self.reg)[0].split(":")[0], p.name)

    def test_no_nan_written(self):
        reg = FS.Registry()
        reg.universe("pw")(S.pw_universe)
        reg.feature("g", ["p_bad"])(lambda v, r: {"p_bad": float("nan")})
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            FS.build(self.facts, S.SEASONS, registry=reg, root=d)

    def test_interrupted_build_restarts_identical(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            first = self.build(a)
            self.assertEqual(len(first["written"]), 2 * 3)   # 2 seasons x (pw toy_player, tw toy_team, gm toy_team)
            n = []

            def stop(path):
                n.append(path)
                if len(n) == 3:
                    raise KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                self.build(b, on_file=stop)
            self.assertFalse(list(Path(b).glob("*.tmp")))
            again = self.build(b)
            self.assertEqual(len(again["skipped"]), 3)
            self.assertEqual(sorted(p.name for p in Path(a).iterdir()), sorted(p.name for p in Path(b).iterdir()))
            for p in Path(a).iterdir():
                self.assertEqual(p.read_bytes(), (Path(b) / p.name).read_bytes(), p.name)
            self.assertEqual(len(self.build(b)["skipped"]), 6)

    def test_changed_group_rebuilds_only_that_group(self):
        with tempfile.TemporaryDirectory() as d:
            self.build(d)
            reg = toy_registry()
            reg.feature("toy_team", ["t_one"], table="tw")(lambda v, r: {"t_one": 1})
            res = FS.build(self.facts, S.SEASONS, registry=reg, root=d)
            self.assertEqual(sorted(res["written"]), sorted(f"{t}_{s}__toy_team.jsonl.gz"
                                                            for s in S.SEASONS for t in ("tw", "gm")))
            res = FS.build(self.facts, S.SEASONS, ["toy_player"], registry=reg, root=d)
            self.assertEqual(res["written"], [])

    def test_reader_column_selection(self):
        with tempfile.TemporaryDirectory() as d:
            self.build(d)
            ids, cols = FS.read_table("pw", 2026, ["p_tgt_l4", "t_pass_l4"], root=d)
            self.assertEqual(set(cols), {"p_tgt_l4"})
            self.assertEqual(len(ids["pid"]), len(cols["p_tgt_l4"]))
            self.assertIn("in_champ", ids)
            ids, cols = FS.read_table("pw", 2026, root=d)
            self.assertEqual(set(cols), {"p_tgt_l1", "p_tgt_l4", "p_tgt_l4_n", "p_tgt_s", "p_tgt_ps", "a_status"})
            line = gzip.decompress(FS.part_path(d, "pw", 2026, "toy_player").read_bytes()).decode().splitlines()[0]
            self.assertEqual(set(json.loads(line)) - {"group", "cov"},
                             {"v", "table", "season", "registry_hash", "built", "n", "facts_through"})


class TestMatrix(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = tempfile.TemporaryDirectory()
        FS.build(cls.facts, S.SEASONS, registry=cls.reg, root=cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_join_and_formula(self):
        m = FS.matrix("WR", S.SEASONS, ["p_tgt_l4", "t_pass_l4", "o_pa_s", "g_total", "x_tgt_pass"], root=self.tmp.name)
        ids, X = m["ids"], m["X"]
        self.assertTrue(ids["pid"] and set(m["ids"]["pos"]) == {"WR"})
        for i in range(0, len(ids["pid"]), 7):
            s, w, team, opp, gid = (ids[k][i] for k in ("season", "week", "team", "opp", "game_id"))
            ko = [g for g in self.facts.rows("schedule") if g["game_id"] == gid][0]["kickoff_utc"]
            v = FS.AsOf(self.facts, s, w, ko)
            tp = S._mean([g["pass_att"] for g in v.team_games(team)[-4:]])
            pa = S._mean([g["pts_allowed"] for g in v.team_games(opp) if g["season"] == s])
            self.assertAlmostEqual(X["t_pass_l4"][i] or 0, FS._clean(tp, "t") or 0)
            self.assertAlmostEqual(X["o_pa_s"][i] or 0, FS._clean(pa, "o") or 0)
            self.assertEqual(X["g_total"][i], v.game(gid)["total"])
            a, b = X["p_tgt_l4"][i], X["t_pass_l4"][i]
            self.assertEqual(X["x_tgt_pass"][i], None if a is None or b is None else a * b / 100)

    def test_fold_mean_uses_training_rows_only(self):
        cols = ["p_tgt_l4", "t_pass_l4"]
        with self.assertRaises(ValueError):
            FS.matrix("RB", S.SEASONS, cols, impute="fold_mean", root=self.tmp.name)
        train = lambda r: r["season"] == 2025   # noqa: E731
        m = FS.matrix("RB", S.SEASONS, cols, impute="fold_mean", train=train, root=self.tmp.name)
        raw = FS.matrix("RB", S.SEASONS, cols, root=self.tmp.name)
        tv = [v for v, s in zip(raw["X"]["p_tgt_l4"], raw["ids"]["season"]) if s == 2025 and v is not None]
        self.assertAlmostEqual(m["fill"]["p_tgt_l4"], sum(tv) / len(tv))
        self.assertIn("p_tgt_l4__na", m["cols"])          # na_flag
        self.assertNotIn("t_pass_l4__na", m["cols"])
        self.assertTrue(all(v is not None for c in cols for v in m["X"][c]))
        na = m["X"]["p_tgt_l4__na"]
        self.assertEqual(sum(na), sum(v is None for v in raw["X"]["p_tgt_l4"]))
        self.assertGreater(sum(na), 0)   # Week 1 of 2025 has no history
        again = FS.matrix("RB", [2026], cols, impute="fold_mean", fill=m["fill"], root=self.tmp.name)
        self.assertEqual(again["fill"], m["fill"])



CACHE_MODULE = """
import features_store as FS
import fs_synth as S
S.register_toys(FS.REGISTRY)
_CACHE = {{}}


@FS.feature("toy_cache", ["p_cached_tgt"], positions=S.POSITIONS, sources=["player_stats"], classes=["game"])
def cached(view, row):
    store = {store}
    if "by_pid" not in store:
        by = store["by_pid"] = {{}}
        for r in view._facts.rows("player_stats"):
            by.setdefault(r["pid"], []).append(r)
    rs = [r for r in store["by_pid"].get(row["pid"], []) if r["known"] {op} (view.season, view.week)]
    return {{"p_cached_tgt": rs[-1]["tgt"] if rs else None}}
"""


def group_dir(d, name, text):
    (Path(d) / f"{name}.py").write_text(text)
    return d


class TestFreshModules(Base):
    """Fix 1: a module-level cache must not carry the clean run's values into the truncated or poisoned run."""

    def checks(self, d):
        fresh = lambda: FS.fresh_registry(d)   # noqa: E731
        return (FS.truncation_check(self.facts, seasons=S.SEASONS, fresh=fresh),
                FS.poison_check(self.facts, seasons=S.SEASONS, fresh=fresh))

    def test_module_level_cache_leak_caught(self):
        with tempfile.TemporaryDirectory() as d:
            group_dir(d, "cachegrp", CACHE_MODULE.format(store="_CACHE", op="<="))
            t1, t2 = self.checks(d)
            self.assertIn("p_cached_tgt", t1)
            self.assertIn("p_cached_tgt", t2)

    def test_memo_cache_is_legitimate(self):
        with tempfile.TemporaryDirectory() as d:
            group_dir(d, "memogrp", CACHE_MODULE.format(store="view.memo.setdefault('toy_cache', {})", op="<"))
            self.assertEqual(self.checks(d), ({}, {}))
            group_dir(d, "memogrp", CACHE_MODULE.format(store="view.memo.setdefault('toy_cache', {})", op="<="))
            t1, t2 = self.checks(d)
            self.assertIn("p_cached_tgt", t1)
            self.assertIn("p_cached_tgt", t2)

    def test_fresh_registry_is_isolated(self):
        before = (FS.REGISTRY, FS.feature, len(FS.REGISTRY.features))
        with tempfile.TemporaryDirectory() as d:
            group_dir(d, "cachegrp", CACHE_MODULE.format(store="_CACHE", op="<"))
            a, b = FS.fresh_registry(d), FS.fresh_registry(d)
            self.assertIsNot(a, b)
            self.assertIn("toy_cache", a.groups())
            self.assertIsNot(a.by("toy_cache")[0].fn, b.by("toy_cache")[0].fn)
            self.assertEqual(a.group_hash("toy_cache"), b.group_hash("toy_cache"))
        self.assertEqual(before, (FS.REGISTRY, FS.feature, len(FS.REGISTRY.features)))

    def test_memo_scoped_to_facts(self):
        v = FS.AsOf(self.facts, 2026, 2)
        v.memo["k"] = 1
        self.assertEqual(FS.AsOf(self.facts, 2026, 5).memo["k"], 1)
        self.assertNotIn("k", self.facts.truncated(2026, 2).memo)
        self.assertNotIn("k", self.facts.fork().memo)
        self.facts.memo.clear()


class TestReviewFixes(Base):
    def test_fold_fill_without_train_must_cover_every_column(self):   # fix 2
        with tempfile.TemporaryDirectory() as d:
            FS.build(self.facts, S.SEASONS, registry=self.reg, root=d)
            with self.assertRaises(ValueError):
                FS.matrix("RB", S.SEASONS, ["p_tgt_l4", "t_pass_l4"], impute="fold_mean", fill={"p_tgt_l4": 3.0},
                          root=d)
            m = FS.matrix("RB", S.SEASONS, ["p_tgt_l4", "t_pass_l4"], impute="fold_mean",
                          fill={"p_tgt_l4": 3.0, "t_pass_l4": 30.0}, root=d)
            self.assertEqual(m["fill"], {"p_tgt_l4": 3.0, "t_pass_l4": 30.0})

    def test_hash_covers_function_and_module_source(self):   # fix 3 and 10
        body = ("import features_store as FS\n\ndef _k():\n    return {k}\n\n\n"
                "@FS.feature('hgrp', ['p_h'])\ndef h(view, row):\n    return {{'p_h': _k(){extra}}}\n")
        with tempfile.TemporaryDirectory() as d:
            def h(k, extra=""):
                group_dir(d, "hgrp", body.format(k=k, extra=extra))
                return FS.fresh_registry(d).group_hash("hgrp")
            base = h(1)
            self.assertEqual(base, h(1))
            self.assertNotEqual(base, h(2))              # a helper changed
            self.assertNotEqual(base, h(1, " + 1"))      # the function changed

    def test_loader_version_rebuilds(self):   # fix 3
        with tempfile.TemporaryDirectory() as d:
            FS.build(self.facts, S.SEASONS, registry=self.reg, root=d)
            self.assertEqual(FS.build(self.facts, S.SEASONS, registry=self.reg, root=d)["written"], [])
            f2 = self.facts.fork()
            f2.loader_version = "2"
            self.assertEqual(len(FS.build(f2, S.SEASONS, registry=self.reg, root=d)["written"]), 6)

    def test_old_group_parts_never_read(self):   # fix 4
        with tempfile.TemporaryDirectory() as d:
            FS.build(self.facts, S.SEASONS, registry=self.reg, root=d)
            good = FS.read_table("pw", 2026, ["p_tgt_l4"], root=d)[1]["p_tgt_l4"]
            h, keys, cols = FS.read_part(FS.part_path(d, "pw", 2026, "toy_player"))
            h["group"] = "zz_old"
            FS.write_table(FS.part_path(d, "pw", 2026, "zz_old"), h, keys, {"p_tgt_l4": [99.0] * h["n"]})
            self.assertEqual(FS.read_table("pw", 2026, ["p_tgt_l4"], root=d)[1]["p_tgt_l4"], good)
            m = FS.matrix("WR", [2026], ["p_tgt_l4"], root=d)
            self.assertNotIn(99.0, m["X"]["p_tgt_l4"])
            res = FS.build(self.facts, S.SEASONS, registry=self.reg, root=d)
            self.assertEqual(res["removed"], ["pw_2026__zz_old.jsonl.gz"])
            self.assertFalse(FS.part_path(d, "pw", 2026, "zz_old").exists())
            # a registered group whose parts are stale (only another group rebuilt): not read, and matrix refuses
            reg = toy_registry()
            reg.feature("toy_team", ["t_one"], table="tw")(lambda v, r: {"t_one": 1})
            FS.build(self.facts, S.SEASONS, ["toy_player"], registry=reg, root=d)
            self.assertNotIn("t_pass_l4", FS.read_table("tw", 2026, root=d)[1])
            with self.assertRaises(ValueError):
                FS.matrix("WR", [2026], ["t_pass_l4"], root=d)

    def test_utc_canonical(self):   # fix 5
        self.assertEqual(FS.canon_utc("2026-09-21T17:00:00+00:00"), "2026-09-21T17:00:00Z")
        self.assertEqual(FS.canon_utc("2026-09-21 19:00:00.75+02:00"), "2026-09-21T17:00:00Z")
        for bad in ("2026-09-21", "2026-09-21T17:00:00", "Sunday", "", None, 5):
            with self.assertRaises(ValueError, msg=repr(bad)):
                FS.canon_utc(bad)
        ko = "2026-09-21T17:00:00Z"
        f = FS.Facts().add("injuries", "report", [
            {"known": (2026, 3), "utc": "2026-09-21T17:00:00+00:00", "pid": "a", "status": "Out"},
            {"known": (2026, 3), "utc": "2026-09-21T16:59:59+00:00", "pid": "b", "status": "Out"}])
        v = FS.AsOf(f, 2026, 3, "2026-09-21T19:00:00+02:00")
        self.assertEqual(v.kickoff, ko)
        self.assertEqual([r["pid"] for r in v.this_week("injuries")], ["b"])   # the one at kickoff is not before it
        with self.assertRaises(ValueError):
            FS.Facts().add("injuries", "report", [{"known": (2026, 3), "utc": "2026-09-21", "pid": "a"}])

    def test_add_validates_known_and_utc(self):   # fix 6
        with self.assertRaises(ValueError):
            FS.Facts().add("player_stats", "game", [{"known": (2026, 2), "season": 2026, "week": 3, "pid": "a"}])
        with self.assertRaises(ValueError):
            FS.Facts().add("injuries", "report", [{"known": (2026, 3), "pid": "a", "status": "Out"}])
        FS.Facts().add("player_stats", "game", [{"known": (2026, 4), "season": 2026, "week": 3, "pid": "a"}])
        FS.Facts().add("players", "static", [{"known": (0, 0), "pid": "a"}])

    def test_formula_over_opponent_and_defense_refused(self):   # fix 7
        reg = toy_registry()
        reg.interaction("x_tgt_opp", "p_tgt_l4 * o_pa_s")
        with tempfile.TemporaryDirectory() as d:
            FS.build(self.facts, S.SEASONS, registry=reg, root=d)
            man = FS.load_manifest(d)["features"]
            self.assertEqual(man["x_tgt_opp"]["positions"], sorted(S.POSITIONS))
            m = FS.matrix("WR", S.SEASONS, ["p_tgt_l4", "o_pa_s", "x_tgt_opp"], root=d)
            X = m["X"]
            self.assertTrue(any(v is not None for v in X["x_tgt_opp"]))
            for a, b, x in zip(X["p_tgt_l4"], X["o_pa_s"], X["x_tgt_opp"]):
                self.assertEqual(x, None if a is None or b is None else a * b)
            with self.assertRaises(ValueError):
                FS.matrix("WR", S.SEASONS, ["d_pa_s"], root=d)
        bad = toy_registry()
        bad.interaction("x_own_def", "p_tgt_l4 * d_pa_s")
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            FS.build(self.facts, S.SEASONS, registry=bad, root=d)

    def test_matrix_speed(self):   # fix 8
        facts, reg = S.big_league()
        cols = ["p_a", "p_b", "t_a", "o_b", "g_a", "x_ab"]
        with tempfile.TemporaryDirectory() as d:
            FS.build(facts, [2026], registry=reg, root=d)
            man = FS.load_manifest(d)
            n = len(FS.read_table("pw", 2026, ["p_a"], root=d, manifest=man)[0]["pid"])
            self.assertGreater(n, 8000)
            best = min(_timed(lambda: FS.matrix("WR", [2026], cols, root=d, manifest=man)) for _ in range(3))
            per_col_ms = best * 1000 / len(cols)
            print(f"\n  matrix: {n} pw rows, {len(cols)} columns, {per_col_ms:.2f} ms a column a season",
                  file=sys.stderr)
            self.assertLess(per_col_ms, 25)   # target well under 5 ms; generous for slow CI machines
            m = FS.matrix("WR", [2026], cols, root=d, manifest=man)
            i = len(m["ids"]["pid"]) // 2
            w = m["ids"]["week"][i]
            self.assertEqual(m["X"]["x_ab"][i], w * 1.5 * (w + 0.25) - 2 * w)
            self.assertEqual(m["X"]["g_a"][i], w / 4)

    def test_legacy_full_precision_and_own_names(self):   # fix 9
        reg = toy_registry()
        v = 1.2345678912345678
        reg.feature("legacy", ["om_tgt", "nw_r_inj", "def_x"], legacy=True)(
            lambda view, r: {"om_tgt": v, "nw_r_inj": v / 3, "def_x": 2})
        reg.feature("toy_round", ["p_round"])(lambda view, r: {"p_round": v})
        for bad in ("om_sl_pts", "om_ecr_wk", "x_om", "o_om"):
            with self.assertRaises(ValueError, msg=bad):
                FS.Registry().feature("legacy", [bad], legacy=True)
        with self.assertRaises(ValueError):
            FS.Registry().feature("g", ["om_tgt"])
        with tempfile.TemporaryDirectory() as d:
            FS.build(self.facts, S.SEASONS, registry=reg, root=d)
            self.assertEqual(FS.validate(d, reg), [])
            m = FS.matrix("WR", [2026], ["om_tgt", "nw_r_inj", "def_x", "p_round"], root=d)
            self.assertEqual(set(m["X"]["om_tgt"]), {v})
            self.assertEqual(set(m["X"]["nw_r_inj"]), {v / 3})
            self.assertEqual(set(m["X"]["p_round"]), {1.2346})

    def test_text_leaks_caught(self):   # fix 10
        reg = S.register_text_leaks(toy_registry())
        t1 = FS.truncation_check(self.facts, reg, S.SEASONS)
        t2 = FS.poison_check(self.facts, reg, S.SEASONS)
        self.assertIn("a_leak_status", t1)    # a same-week listing posted after kickoff
        self.assertIn("t_leak_home_next", t2)  # a later record's text field
        self.assertIn("a_leak_status", t2)
        self.assertEqual(set(t1) | set(t2), {"a_leak_status", "t_leak_home_next"})

    def test_nits(self):
        for n in ("p_sl_pts", "p_fantasypros_wk", "p_fpros_l4"):
            with self.assertRaises(ValueError, msg=n):
                FS.Registry().feature("g", [n])
        FS.Registry().feature("g", ["p_slot_share"])
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "lbgrp.py").write_text("import features_store as FS\nY = FS.read_table('lb', 2026)\n")
            self.assertTrue(any("labels" in x for x in FS.audit(self.reg, fsg_dir=d)))
        v = FS.AsOf(self.facts, 2026, 4, "2026-09-28T17:00:00Z")
        self.assertIs(v.records("player_stats"), v.records("player_stats"))


def _timed(fn):
    import time
    t = time.perf_counter()
    fn()
    return time.perf_counter() - t


if __name__ == "__main__":
    unittest.main()
