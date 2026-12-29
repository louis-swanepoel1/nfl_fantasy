"""scripts/derived_keeper.py: the keeper and stash values' one switch (reports/derived_keeper.md, Job 6). Committed
OFF (Committed). Off, every reader gets today's very object and the outputs it feeds are unchanged; flipped on (in
a test only), each derived value is the one read and the output moves where it should; a reader that ignores the
switch fails here. Offline, synthetic, standard library (the keepers_fit readers skip without numpy; the grep
check covers them everywhere).
    python -m unittest tests.test_derived_keeper -v
"""
import ast
import gzip
import json
import re
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import derived_keeper as DKP  # noqa: E402
import keepers as K  # noqa: E402
import waivers  # noqa: E402

try:
    import numpy  # noqa: F401
    import keepers_fit as KF
except ImportError:          # CI's runtime gate has no numpy: keepers_fit (an offline fit) needs it
    KF = None

REGISTRY = ROOT / "reports" / "registry" / "derive_keeper_bars_20261229.jsonl"
# constant -> its registered idea (one primary each)
IDEA = {"keepers.DYN_MAX_AGE": "dyn_max_age", "keepers.STASH_SUGGEST_ADD": "stash_suggest",
        "keepers.RELEVANT_PPG": "relevant_ppg"}
TODAY = {"keepers.DYN_MAX_AGE": 45, "keepers.STASH_SUGGEST_ADD": 3.0,
         "keepers.RELEVANT_PPG": {"QB": 10.0, "RB": 6.0, "WR": 6.0, "TE": 5.0, "K": 5.0, "DEF": 4.0}}


def on(entries=None):
    """The switch on (optionally with only `entries`), inside a test only."""
    ps = [mock.patch.object(DKP, "ON", True)]
    if entries is not None:
        ps.append(mock.patch.object(DKP, "DERIVED", entries))
    return _Multi(ps)


class _Multi:
    def __init__(self, ps):
        self.ps = ps

    def __enter__(self):
        for p in self.ps:
            p.start()

    def __exit__(self, *a):
        for p in reversed(self.ps):
            p.stop()


class OffByDefault(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(DKP, "ON", False)
        p.start()
        self.addCleanup(p.stop)


def registry_primaries():
    """{idea: the primary's result} from the run's registry (latest result line per idea)."""
    out = {}
    for line in REGISTRY.read_text().splitlines():
        e = json.loads(line)
        if e.get("kind") == "result" and str(e.get("primary")) == "True":
            out[e["idea"]] = e["result"]
    return out


def verdict_of(res):
    return res.get("verdict") if isinstance(res.get("verdict"), dict) and "adopt" in res["verdict"] \
        else (res.get("nested") or {}).get("verdict")


class Committed(unittest.TestCase):
    def test_the_switch_is_committed_off(self):
        self.assertIs(DKP.ON, False)               # fails if the switch is committed on
        self.assertEqual(DKP.state(), "")

    def test_the_entries_are_served_or_held_once_each(self):
        self.assertEqual(sorted(DKP.DERIVED), sorted(IDEA))
        self.assertEqual(sorted(DKP.SERVED + DKP.HELD), sorted(DKP.DERIVED))
        self.assertFalse(set(DKP.SERVED) & set(DKP.HELD))
        self.assertEqual(DKP.HELD, ("keepers.RELEVANT_PPG",))   # changes data/keepers_params.json: a refit

    def test_todays_values_are_as_listed(self):
        self.assertEqual((K.DYN_MAX_AGE, K.STASH_SUGGEST_ADD, K.RELEVANT_PPG),
                         (TODAY["keepers.DYN_MAX_AGE"], TODAY["keepers.STASH_SUGGEST_ADD"],
                          TODAY["keepers.RELEVANT_PPG"]))

    def test_every_derived_value_differs_from_todays(self):
        for name, v in DKP.DERIVED.items():
            self.assertNotEqual(v, TODAY[name], name)

    def test_relevant_ppg_moves_only_the_scored_positions(self):
        d = DKP.DERIVED["keepers.RELEVANT_PPG"]
        self.assertEqual(set(d), set(K.RELEVANT_PPG))
        for pos in ("K", "DEF"):                               # not scored: today's
            self.assertEqual(d[pos], K.RELEVANT_PPG[pos])


class Registry(unittest.TestCase):
    """No key outside the registry's passed primaries, each at the value its result proposes."""

    def test_each_key_is_a_passed_primary_at_its_proposed_value(self):
        res = registry_primaries()
        for name, idea in IDEA.items():
            r = res[idea]
            v = verdict_of(r)
            self.assertTrue(v and v.get("adopt"), name)
            self.assertEqual(v.get("season_block"), [], name)    # no season below z -2: no guard entry
            prop = r["proposed"]
            want = DKP.DERIVED[name]
            if name == "keepers.RELEVANT_PPG":                   # a multiplier on the four scored bars
                for pos in ("QB", "RB", "WR", "TE"):
                    self.assertAlmostEqual(want[pos], K.RELEVANT_PPG[pos] * prop, msg=pos)
            else:
                self.assertEqual(want, prop, name)

    def test_failed_or_equal_primaries_have_no_entry(self):
        res = registry_primaries()
        for idea in ("rookie_comp_pick", "undrafted_pick", "dyn_cap"):
            self.assertFalse((verdict_of(res[idea]) or {}).get("adopt"), idea)
        for name in ("keepers.ROOKIE_COMP_PICK", "keepers.UNDRAFTED_PICK", "keepers.DYN_CAP", "keepers.STASH_MIN_ADD",
                     "keepers.CONTENDER_P", "keepers.MARKET_MIN_TRADES", "keepers.MARKET_BOUNDS", "keepers.FA_ROUND",
                     "keepers.POSSIBLE_P", "waivers.STASH_GAIN_1", "waivers.STASH_GAIN_2"):
            self.assertNotIn(name, DKP.DERIVED)


class Readers(unittest.TestCase):
    """Every DERIVED key has a reader that calls derived_keeper.get at use time (never an import-time copy)."""

    def calls(self):
        out = {}
        for f in sorted((ROOT / "scripts").glob("*.py")):
            if f.name == "derived_keeper.py":
                continue
            src = f.read_text()
            if "derived_keeper" not in src:
                continue
            for node in ast.walk(ast.parse(src)):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get"
                        and isinstance(node.func.value, ast.Name) and node.func.value.id == "derived_keeper"):
                    out.setdefault(node.args[0].value, []).append(f.name)
        return out

    def test_every_key_has_a_reader_and_every_reader_a_key(self):
        c = self.calls()
        self.assertEqual(set(c), set(DKP.DERIVED))
        self.assertIn("keepers.py", c["keepers.DYN_MAX_AGE"])
        self.assertIn("keepers_fit.py", c["keepers.DYN_MAX_AGE"])
        self.assertEqual(c["keepers.STASH_SUGGEST_ADD"], ["waivers.py"])
        self.assertEqual(c["keepers.RELEVANT_PPG"], ["keepers_fit.py"])

    def test_no_module_level_copy(self):
        for f in ("keepers.py", "keepers_fit.py", "waivers.py"):
            tree = ast.parse((ROOT / "scripts" / f).read_text())
            for node in tree.body:
                if isinstance(node, (ast.Assign, ast.AnnAssign)):
                    self.assertNotIn("derived_keeper.get", ast.unparse(node), f)

    def test_the_bare_constants_are_read_nowhere_else_in_the_live_readers(self):
        # the served readers: no comparison against the bare constant left beside the switch
        src = (ROOT / "scripts" / "keepers.py").read_text()
        self.assertEqual(len(re.findall(r"<= DYN_MAX_AGE\b", src)), 0)
        self.assertEqual(len(re.findall(r">= keepers\.STASH_SUGGEST_ADD\b", (ROOT / "scripts" / "waivers.py").read_text())), 0)


class Switch(unittest.TestCase):
    def test_off_hands_back_the_very_object(self):
        with mock.patch.object(DKP, "ON", False):
            for name in list(DKP.DERIVED) + ["not.a.constant"]:
                today = object()
                self.assertIs(DKP.get(name, today), today)
            self.assertIs(DKP.get("keepers.RELEVANT_PPG", K.RELEVANT_PPG), K.RELEVANT_PPG)

    def test_on_hands_back_the_derived_value_and_keeps_an_unknown_name(self):
        today = object()
        with on():
            for name, v in DKP.DERIVED.items():
                self.assertEqual(DKP.get(name, today), v)
            self.assertIs(DKP.get("not.a.constant", today), today)
            self.assertIn("DYN_MAX_AGE", DKP.state())


def write_dynasty(tdp: Path, scrape: str):
    (tdp / "db_playerids.csv").write_text("fantasypros_id,sleeper_id\nf1,a\n")
    (tdp / "db_fpecr_latest.csv").write_text(
        f"fp_page,id,ecr,scrape_date\n/nfl/rankings/dynasty-wr.php,f1,1.0,{scrape}\n")


class Dynasty(OffByDefault):
    """keepers.load_dynasty (the live WR prospect input): a page 60 days old reads the fill off, the rank on."""

    def test_off_a_stale_page_is_unknown_on_it_is_read(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            write_dynasty(tdp, "2026-09-01")
            day60, day400 = date(2026, 10, 31), date(2027, 10, 6)
            self.assertIsNone(K.load_dynasty(tdp, day60))                      # today: over 45 days, the fill
            with mock.patch.object(DKP, "get", lambda name, today: today):     # no switch at all
                self.assertIsNone(K.load_dynasty(tdp, day60))
            with on({"keepers.DYN_MAX_AGE": DKP.DERIVED["keepers.DYN_MAX_AGE"]}):
                self.assertEqual(K.load_dynasty(tdp, day60)["ranks"]["WR"], {"a": 1})   # a missing reader: None
                self.assertIsNone(K.load_dynasty(tdp, day400))                 # past 365: the fill
            fresh = K.load_dynasty(tdp, date(2026, 9, 20))
            with on():
                self.assertEqual(K.load_dynasty(tdp, date(2026, 9, 20)), fresh)  # a fresh page: the same either way

    def test_prospect_input_moves_with_the_switch(self):
        """The WR prospect projection (keepers.player_value) off is the fill's, on the stale rank's."""
        from test_keepers import PARAMS
        coef = {"intercept": 80.0, "ppg": 2.0, "games": 1.0, "capital": -3.0, "rookie": -3.0, "team_off": 1.0,
                "trend": 0.0, "osh_s": 150.0, "osh_l4": 170.0, "dyn_l": -12.0, "dyn_na": -5.0, "vac": 38.0,
                "comp": -18.0, "moved": -17.0}
        fill = {"dyn_l": 4.0, "dyn_na": 0.3, "vac": 0.25, "comp": 0.25, "moved": 0.1}
        P = {**PARAMS, "prospect": {"WR": {"coef": coef, "sd": 39.0, "n": 400, "fill": fill}}}
        sp, pts = {"team": "SF", "birth_date": "2002-12-18"}, {"ppg": 8.0, "games": 8, "last4": 9.0}
        H = type("H", (), {"games": {}, "team_week": {}})()
        day60 = date(2026, 10, 31)
        try:
            K.set_prospect_inputs({"a": (2026, 177)}, {"SF": 0.0})
            with tempfile.TemporaryDirectory() as td:
                tdp = Path(td)
                write_dynasty(tdp, "2026-09-01")
                K.set_prospect_usage(H, {}, 2026, dynasty=K.load_dynasty(tdp, day60))
                off = K.player_value("a", "WR", sp, pts, 8, 2026, 12, P)["proj_pts"]
                K.set_prospect_usage(H, {}, 2026, dynasty=None)
                self.assertEqual(off, K.player_value("a", "WR", sp, pts, 8, 2026, 12, P)["proj_pts"])   # the fill
                with on():
                    K.set_prospect_usage(H, {}, 2026, dynasty=K.load_dynasty(tdp, day60))
                    on_pts = K.player_value("a", "WR", sp, pts, 8, 2026, 12, P)["proj_pts"]
                self.assertGreater(on_pts, off + 20)                            # WR1 read instead of the fill
        finally:
            K._PROSPECT.pop("dynasty", None)
            K.set_prospect_inputs(None, None)


def stash_board(rows, open_spots=1):
    return {"week": 14, "generated_at": "2026-12-07T10:00:00Z", "matchup": {"win_prob": 0.5, "p10": -20, "p90": 20},
            "waivers": {"keeper_stash": {"rows": rows, "season": 2027, "open_spots": open_spots,
                                         "last_run": {"run_utc": "2027-01-04T15:00:00Z"}}}}


def srow(adds, pid="s1"):
    return {"id": pid, "name": "Stash Wr", "pos": "WR", "kind": "contender", "adds": adds, "round": 7, "p_worth": 0.3,
            "games": 10, "line": "7th-round keeper: 30% worth it", "_loss_weeks": {}}


class Stash(OffByDefault):
    """waivers.price_stashes (the one suggested stash) and keepers.stash_list (the list, no derived entry)."""

    def priced(self, rows):
        b = stash_board(rows)
        waivers.price_stashes(b)
        return [bool(r.get("suggest")) for r in b["waivers"]["keeper_stash"]["rows"]]

    def test_off_the_suggestion_is_todays(self):
        rows = lambda: [srow(6.0, "a"), srow(40.0, "b")]                       # noqa: E731
        want = self.priced(rows())
        with mock.patch.object(DKP, "get", lambda name, today: today):
            self.assertEqual(self.priced(rows()), want)
        self.assertEqual(want, [True, False])                                   # 6 >= 3.0: the first row

    def test_on_the_derived_bar_is_read(self):
        with on({"keepers.STASH_SUGGEST_ADD": DKP.DERIVED["keepers.STASH_SUGGEST_ADD"]}):
            self.assertEqual(self.priced([srow(6.0, "a"), srow(40.0, "b")]), [False, True])   # a missing reader: [T, F]
            self.assertEqual(self.priced([srow(34.0)]), [False])

    def test_today_patched_still_reads_while_off(self):
        with mock.patch.object(K, "STASH_SUGGEST_ADD", 10.0):
            self.assertEqual(self.priced([srow(6.0)]), [False])

    def fa_row(self, pid, rnd, margin, sd=40.0):
        return {"id": pid, "name": pid.upper(), "pos": "WR", "keep_round": rnd, "cost_round": rnd, "keepable": True,
                "margin": margin, "sd_proj": sd, "value": margin, "option": K.option_value(margin, sd),
                "p_worth": K.p_worth(margin, sd)}

    def test_stash_list_and_rookie_competition_unchanged_by_the_switch(self):
        mine = [self.fa_row("k1", 5, 40.0), self.fa_row("k2", 6, 20.0)]
        fa = [self.fa_row("big", 3, 35.0), self.fa_row("late", 9, -60.0), self.fa_row("mid", 7, 2.0)]
        rows = [{"entry_year": 2026, "gsis_id": f"g{i}", "draft_number": pk, "team": "SF", "position": "WR"}
                for i, pk in enumerate((10, 90, 101, 200))]
        off = (K.stash_list(mine, fa), K.rookie_competition(rows, 2026))
        with on():
            self.assertEqual((K.stash_list(mine, fa), K.rookie_competition(rows, 2026)), off)
        self.assertTrue(off[0]["rows"])


@unittest.skipIf(KF is None, "keepers_fit needs numpy (an offline fit)")
class Fit(OffByDefault):
    """keepers_fit.pairs (the carryover training filter, HELD) and pack_dynasty (the training pack)."""

    def tables(self):
        mk = lambda pos, ppg: {"pos": pos, "ppg": ppg, "games": 10, "pts14": 50.0}   # noqa: E731
        s0 = KF.SEASONS[0]
        return {s0: {"qb": mk("QB", 9.0), "rb": mk("RB", 5.5), "wr": mk("WR", 6.5), "te": mk("TE", 4.5),
                     "k": mk("K", 4.8)},
                s0 + 1: {"qb": mk("QB", 9.0)}}

    def ids(self):
        return sorted(r["pid"] for r in KF.pairs(self.tables(), {}))

    def test_off_the_bars_are_todays_on_the_derived_bars(self):
        want = self.ids()
        with mock.patch.object(DKP, "get", lambda name, today: today):
            self.assertEqual(self.ids(), want)
        self.assertEqual(want, ["wr"])
        with on({"keepers.RELEVANT_PPG": DKP.DERIVED["keepers.RELEVANT_PPG"]}):
            self.assertEqual(self.ids(), ["qb", "rb", "te", "wr"])          # K at 4.8 stays out (K's bar is today's)

    def pack(self, td: Path):
        import csv
        (td / "db_playerids.csv").write_text("fantasypros_id,sleeper_id\nf1,a\n")
        with (td / "games.csv").open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["season", "game_type", "home_score", "gameday"])
            w.writerow([2025, "REG", 20, "2026-01-04"])
        arc = td / "arc.csv.gz"
        with gzip.open(arc, "wt", newline="") as fh:
            fh.write("fp_page,id,ecr,scrape_date\n/nfl/rankings/dynasty-wr.php,f1,1.0,2025-10-20\n")
        with mock.patch.object(KF, "CACHE", td):
            return KF.pack_dynasty(arc, None, td / "out.json.gz")

    def test_pack_reads_the_switch(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(self.pack(Path(td)), {})                          # 76 days before the season's end
            with on({"keepers.DYN_MAX_AGE": DKP.DERIVED["keepers.DYN_MAX_AGE"]}):
                self.assertEqual(list(self.pack(Path(td))), ["2025"])


if __name__ == "__main__":
    unittest.main()
