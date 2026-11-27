"""Offline tests for the trade tools (scripts/trade_tools.py): suggested trades, the
search, the analyser, and the page's JS analyser (index.html, run under Node)
against the Python reference. No network; passes with numpy hidden."""
import json
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import trade_tools as TT  # noqa: E402
import trades as T  # noqa: E402

WEEKS = list(range(12, 18))
ME = 11
TEAMS = (ME, 2, 3, 4, 5)
SHAPE = {"QB": 2, "RB": 4, "WR": 5, "TE": 2, "K": 1, "DEF": 1}
NAMES = {ME: "Questionable at Best", 2: "Skattle Ranch", 3: "Contender", 4: "Middling", 5: "Tankers"}


def league(seed: int = 7) -> dict:
    """A synthetic five-team league universe (trades.League shape): random weekly
    projections with byes, keepable players, traded picks, a locked game, contention."""
    rng = random.Random(seed)
    P, rosters = {}, {}
    base = {"QB": 17, "RB": 11, "WR": 11, "TE": 8, "K": 8, "DEF": 7}
    for rid in TEAMS:
        ids = []
        for pos, n in SHAPE.items():
            for i in range(n):
                pid = f"{rid}_{pos}{i}"
                bye = rng.choice(WEEKS + [None] * 4)
                lvl = max(0.5, base[pos] * (1.35 - 0.3 * i) + rng.uniform(-4, 4))
                weekly = {w: (None if w == bye else round(max(0.0, lvl + rng.uniform(-2.5, 2.5)), 3)) for w in WEEKS}
                if pos in ("K", "DEF"):
                    weekly = {}
                kr = rng.choice([None, None, 3, 5, 7, 9, 11]) if pos in T.TRADE_POS else None
                P[pid] = {"name": f"{NAMES[rid].split()[0]} {pos}{i}", "pos": pos, "team": rng.choice(["MIA", "KC", "DET", "SEA"]),
                          "weekly": weekly, "locked": rng.random() < 0.08, "ir_ok": rng.random() < 0.05,
                          "keep_round": kr, "keepable": kr is not None, "keep_why": "",
                          "par": round(rng.uniform(0, 60), 3) if kr else 0.0}
                ids.append(pid)
        picks = {r: 1 for r in range(1, 14)}
        rosters[rid] = {"name": NAMES[rid], "players": ids, "reserve": [], "faab": float(rng.choice([0, 12, 40, 90])),
                        "picks": picks, "record": "5-6", "playoff_prob": 0.5, "title_prob": 0.1}
    rosters[2]["picks"].pop(9)          # Skattle Ranch traded its 9th ...
    rosters[3]["picks"][9] = 2          # ... to the contender
    rosters[ME]["picks"].pop(4)
    rosters[ME]["picks"][7] = 2
    return {
        "season": 2026, "next_season": 2027, "week": 12, "weeks": WEEKS,
        "slots": ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX"], "active_max": 15, "ir_max": 1, "teams": len(TEAMS),
        "rounds": 13, "my_roster": ME, "players": P, "rosters": rosters,
        "repl": {"QB": 11.0, "RB": 6.5, "WR": 7.0, "TE": 4.5},
        "c": {ME: 1.1, 2: 0.4, 3: 1.8, 4: 1.0, 5: 0.3}, "delta": 0.3, "sims": {"source": "test"},
        "faab_per_dollar": 0.15, "pick_value": {r: round(70.0 / r, 2) for r in range(1, 14)},
        "deadline_week": 12, "review_days": 1, "now": "2026-11-25T12:00:00+00:00",
        "clears": "2026-11-26T12:00:00+00:00", "deadline_utc": "2026-12-01T04:45:00+00:00",
    }


def chart_block(u: dict) -> dict:
    with tempfile.TemporaryDirectory() as d:
        return T.build(u, targets=[], write_history=False, hist_path=Path(d) / "h.json", report={})


def experts(u: dict) -> dict:
    """FantasyPros-style ROS ranks that disagree with ours for a few players."""
    out = {}
    ranks = TT.our_ranks(T.League(TT.rounded(u)))
    for i, (pid, r) in enumerate(sorted(ranks.items())):
        pos = u["players"][pid]["pos"]
        shift = (12 if i % 5 == 0 else -12 if i % 7 == 0 else 0)
        out[pid] = {"ros": f"{pos}{max(1, r + shift)}"}
    return out


class Shared:
    _cache = {}

    @classmethod
    def get(cls, seed=7):
        if seed not in cls._cache:
            u = league(seed)
            blk = chart_block(u)
            tools = TT.tools_block(u, blk, experts(u))
            L = T.League(TT.rounded(u))
            chart = {r["id"]: r for r in blk["chart"]}
            cls._cache[seed] = (u, blk, tools, L, chart)
        return cls._cache[seed]


def items(o):
    return o["g"] + o["r"]


class Suggestions(unittest.TestCase):
    def test_offers_are_legal_realistic_and_mine_to_win(self):
        u, blk, tools, L, chart = Shared.get()
        sug = tools["suggested"]
        self.assertTrue(sug, "no suggestions on a league with obvious needs")
        self.assertLessEqual(len(sug), TT.SUGGEST_N)
        for s in sug:
            them = s["partner"]
            self.assertNotEqual(them, ME)
            self.assertTrue(1 <= len(s["g"]) <= T.MAX_SIDE and 1 <= len(s["r"]) <= T.MAX_SIDE)
            self.assertTrue(all(p in L.R[ME]["players"] for p in s["g"]))
            self.assertTrue(all(p in L.R[them]["players"] for p in s["r"]))
            ev = L.evaluate(ME, them, s["g"], s["r"], tuple(s.get("gp", ())), tuple(s.get("rp", ())),
                            s.get("gf", 0), s.get("rf", 0))
            self.assertIsNotNone(ev, s)
            mg = ev[ME]["ros"] + ev[ME]["next"]
            tg = ev[them]["ros"] + ev[them]["next"]
            self.assertAlmostEqual(mg, s["mg"], places=0)
            self.assertGreater(mg, 0)
            given = TT.given_value(L, chart, s["r"], s.get("rp", ()), s.get("rf", 0))
            self.assertGreaterEqual(tg, -T.tolerance(given) - 0.05)
            self.assertTrue(s["why"])
            self.assertTrue(set(s["cats"]) <= set(TT.CATS))
        # Ranked by my gain; at most PER_TEAM per partner.
        self.assertEqual([s["mg"] for s in sug], sorted((s["mg"] for s in sug), reverse=True))
        for them in {s["partner"] for s in sug}:
            self.assertLessEqual(sum(1 for s in sug if s["partner"] == them), TT.PER_TEAM)

    def test_kdef_never_offered(self):
        u, blk, tools, L, chart = Shared.get()
        offers = list(tools["suggested"])
        for r in tools["search"]["players"]:
            offers += r["offers"] + ([r["best"]] if r.get("best") else [])
        self.assertTrue(offers)
        for o in offers:
            for p in items(o):
                self.assertIn(L.P[p]["pos"], T.TRADE_POS, o)

    def test_kinds_are_tagged(self):
        u, blk, tools, L, chart = Shared.get()
        cats = {c for s in tools["suggested"] for c in s["cats"]}
        self.assertTrue(cats & {"need", "playoffs"}, cats)     # the league is built with holes to fill
        for s in tools["suggested"]:
            self.assertEqual("consolidation" in s["cats"], len(s["g"]) > len(s["r"]))

    def test_only_three_and_all_fair(self):
        """Owner, Nov 2026: 3 suggestions, every one fair (within the "even" band; a close one may lean to me)."""
        u, blk, tools, L, chart = Shared.get()
        self.assertEqual(TT.SUGGEST_N, 3)
        self.assertLessEqual(len(tools["suggested"]), 3)
        for s in tools["suggested"]:
            self.assertEqual(T.favours(s["mg"], s["tg"]), "even", s)
            self.assertTrue(TT.fair(s["mg"], s["tg"]))
        self.assertTrue(TT.fair(5.0, 3.0))             # close, leaning to me: fair
        self.assertFalse(TT.fair(20.0, 1.0))           # lopsided to me: not suggested
        self.assertFalse(TT.fair(1.0, 20.0))           # lopsided to them

    def test_pick_note(self):
        """A searched player whose offers need one of my draft picks says so."""
        pk = lambda mine: {"_picks": (tuple(mine), ()), "_faab": (0, 0)}  # noqa: E731
        self.assertIn("Needs a draft pick", TT.pick_note([pk([4]), pk([4, 6])], 2026))
        self.assertIn("2027 round 4, round 6", TT.pick_note([pk([4]), pk([4, 6])], 2026))
        self.assertIn("there's an offer without one", TT.pick_note([pk([5]), pk([])], 2026))
        self.assertIsNone(TT.pick_note([pk([]), pk([5])], 2026))
        self.assertIsNone(TT.pick_note([], 2026))
        u, blk, tools, L, chart = Shared.get()
        for r in tools["search"]["players"]:
            if r.get("offers") and all(o.get("gp") for o in r["offers"]):
                self.assertIn("Needs a draft pick", r.get("pick_note", ""))

    def test_closed_after_deadline(self):
        u = league()
        u["week"], u["weeks"] = 13, WEEKS[1:]
        out = TT.tools_block(u, chart_block(u))
        self.assertEqual(out["suggested"], [])
        self.assertIn("closed", out["search"]["note"])
        self.assertIn("engine", out)


class Search(unittest.TestCase):
    def test_covers_every_rostered_skill_player_on_other_teams(self):
        u, blk, tools, L, chart = Shared.get()
        want = {p for rid, r in L.R.items() if rid != ME for p in r["players"] if L.P[p]["pos"] in T.TRADE_POS}
        rows = tools["search"]["players"]
        self.assertEqual({r["id"] for r in rows}, want)
        self.assertFalse(tools["search"]["truncated"])
        for r in rows:
            self.assertLessEqual(len(r["offers"]), TT.TOP_SEARCH)
            self.assertEqual(r["o"], L.owner(r["id"]))
            if r["offers"]:
                for o in r["offers"]:
                    self.assertIn(r["id"], o["r"])
                    self.assertGreater(o["mg"], 0)
            else:
                self.assertTrue(r["none"].startswith("No realistic offer"), r)
        self.assertTrue(any(r["offers"] for r in rows))

    def test_time_budget_truncates_and_says_so(self):
        u = league()
        out = TT.tools_block(u, chart_block(u), budget=0.0)
        self.assertTrue(out["search"]["truncated"])
        self.assertIn("time limit", out["search"]["note"])
        self.assertEqual(len(out["search"]["players"]),
                         sum(1 for rid, r in u["rosters"].items() if rid != ME for p in r["players"]
                             if u["players"][p]["pos"] in T.TRADE_POS))


class Analyser(unittest.TestCase):
    def setUp(self):
        self.u, self.blk, self.tools, self.L, self.chart = Shared.get()

    def best_of(self, rid, pos):
        ps = [p for p in self.L.R[rid]["players"] if self.L.P[p]["pos"] == pos]
        return max(ps, key=lambda p: self.chart[p]["value"])

    def worst_of(self, rid, pos):
        ps = [p for p in self.L.R[rid]["players"] if self.L.P[p]["pos"] == pos]
        return min(ps, key=lambda p: self.chart[p]["value"])

    def test_lopsided_trade_is_declined(self):
        # My best RB and WR for their worst WR.
        a = TT.analyse(self.L, ME, 3, [self.best_of(ME, "RB"), self.best_of(ME, "WR")], [self.worst_of(3, "WR")],
                       chart=self.chart)
        self.assertTrue(a["legal"])
        self.assertLess(a["my_gain"], -a["counter_room"])
        self.assertEqual(a["verdict"], "decline")
        self.assertIsNone(a["counter"])
        self.assertTrue(a["starts_out"])

    def test_fair_trade_is_accepted(self):
        s = self.tools["suggested"][0]
        a = TT.analyse(self.L, ME, s["partner"], s["g"], s["r"], s.get("gp", ()), s.get("rp", ()), s.get("gf", 0),
                       s.get("rf", 0), chart=self.chart)
        self.assertEqual(a["verdict"], "accept")
        self.assertGreaterEqual(a["my_gain"], TT.ACCEPT_MIN)

    def test_close_trade_gets_a_counter_that_works(self):
        found = 0
        for r in self.tools["search"]["players"]:
            for o in r["offers"]:
                # Make it slightly worse for me: drop the best thing I get back after the target.
                if len(o["r"]) < 2:
                    continue
                get = [o["r"][0]]
                a = TT.analyse(self.L, ME, r["o"], o["g"], get, o.get("gp", ()), o.get("rp", ()), o.get("gf", 0),
                               o.get("rf", 0), chart=self.chart)
                if a["verdict"] != "counter":
                    continue
                c = a["counter"]
                b = TT.analyse(self.L, ME, r["o"], c["give"], c["get"], c["my_picks"], c["their_picks"], c["my_faab"],
                               c["their_faab"], chart=self.chart, with_counter=False)
                self.assertGreaterEqual(b["my_gain"], TT.ACCEPT_MIN)
                given = TT.given_value(self.L, self.chart, c["get"], c["their_picks"], c["their_faab"])
                self.assertGreaterEqual(b["their_gain"], -T.tolerance(given) - 0.01)
                found += 1
        self.assertGreater(found, 0)

    def test_illegal_trade(self):
        # Sending a pick I don't hold (round 4 went away) or a player who isn't mine.
        self.assertFalse(TT.analyse(self.L, ME, 2, [], [self.best_of(2, "WR")], mp=(4,))["legal"])
        self.assertFalse(TT.analyse(self.L, ME, 2, [self.best_of(3, "WR")], [self.best_of(2, "WR")])["legal"])
        # Both my QBs for a WR leaves me without a QB.
        qbs = [p for p in self.L.R[ME]["players"] if self.L.P[p]["pos"] == "QB"]
        self.assertFalse(TT.analyse(self.L, ME, 2, qbs, [self.best_of(2, "WR")])["legal"])

    def test_lineup_assign_matches_lineup_points(self):
        rng = random.Random(3)
        for _ in range(300):
            c = [(f"p{i}", rng.choice(["QB", "RB", "WR", "TE"]), rng.choice([None, 0.0, round(rng.uniform(0, 25), 2)]))
                 for i in range(rng.randint(0, 14))]
            tot, slots = TT.lineup_assign(c, self.L.slots, self.L.repl)
            self.assertAlmostEqual(tot, T.lineup_points([(p, v) for _, p, v in c], self.L.slots, self.L.repl), places=9)
            used = [s[1] for s in slots if s[1]]
            self.assertEqual(len(used), len(set(used)))

    def test_engine_export_is_compact_and_complete(self):
        E = self.tools["engine"]
        self.assertEqual(set(E["rosters"]), {str(r) for r in TEAMS})
        for rid, r in self.L.R.items():
            self.assertEqual(E["rosters"][str(rid)]["pl"], list(r["players"]))
        for pid, x in self.L.P.items():
            self.assertEqual(len(E["players"][pid]["w"]), len(WEEKS))
        self.assertLess(len(json.dumps(E, separators=(",", ":"))), 40000)


@unittest.skipUnless(shutil.which("node"), "Node not installed")
class PageAgreesWithPython(unittest.TestCase):
    """The analyser on the page (index.html, the 'Trade tools engine' block) gives the
    same gains, verdicts, lineup changes, keepers and counters as trade_tools.analyse."""
    RUNNER = r"""
const fs = require("fs");
const src = fs.readFileSync(process.argv[process.argv.length - 1], "utf8");
const a = src.indexOf("/* ---- Trade tools engine ---- */"), b = src.indexOf("/* ---- end Trade tools engine ---- */");
if (a < 0 || b < 0) throw new Error("engine block not found in index.html");
const ttEngine = new Function(src.slice(a, b) + "\nreturn ttEngine;")();
const inp = JSON.parse(fs.readFileSync(0, "utf8"));
const eng = ttEngine(inp.engine);
const out = inp.cases.map(c => eng.analyse(c.them, c.give, c.get, c.mp, c.tp, c.mf, c.tf));
const lp = inp.lineups.map(c => eng.lineupPoints(c));
process.stdout.write(JSON.stringify({ out, lp }));
"""

    def cases(self, L, n=60, seed=5):
        rng = random.Random(seed)
        out = []
        for i in range(n):
            them = rng.choice([r for r in TEAMS if r != ME])
            mine = list(L.R[ME]["players"])
            theirs = list(L.R[them]["players"])
            give = rng.sample(mine, rng.randint(0 if i % 9 == 0 else 1, 3))
            get = rng.sample(theirs, rng.randint(1, 3))
            mp = rng.sample(sorted(L.R[ME]["picks"]), rng.randint(0, 1)) if i % 3 == 0 else []
            tp = rng.sample(sorted(L.R[them]["picks"]), 1) if i % 4 == 0 else []
            mf = rng.choice([0, 0, 5, 20]) if i % 5 == 0 else 0
            tf = rng.choice([0, 10]) if i % 6 == 0 else 0
            if i == 7:
                mp = [4]          # a pick I don't hold: illegal
            out.append({"them": them, "give": give, "get": get, "mp": mp, "tp": tp, "mf": mf, "tf": tf})
        # The suggested and searched offers themselves, and a few near-misses (counters).
        return out

    def test_js_matches_python(self):
        for seed in (7, 11):
            if seed == 7:
                u, blk, tools, L, chart = Shared.get(seed)
            else:   # a second league: the engine alone (no search, to keep the test quick)
                u = league(seed)
                L = T.League(TT.rounded(u))
                chart = {r["id"]: r for r in chart_block(u)["chart"]}
                tools = {"engine": TT.engine(L, chart), "suggested": []}
            cs = self.cases(L, seed=seed)
            for s in tools["suggested"][:5]:
                cs.append({"them": s["partner"], "give": s["g"], "get": s["r"], "mp": s.get("gp", []),
                           "tp": s.get("rp", []), "mf": s.get("gf", 0), "tf": s.get("rf", 0)})
                cs.append({"them": s["partner"], "give": s["g"], "get": s["r"][:1], "mp": s.get("gp", []),
                           "tp": [], "mf": s.get("gf", 0), "tf": 0})
            rng = random.Random(seed)
            lineups = [[[rng.choice(["QB", "RB", "WR", "TE"]), rng.choice([None, round(rng.uniform(0, 25), 2)])]
                        for _ in range(rng.randint(0, 12))] for _ in range(50)]
            res = subprocess.run(["node", "-e", self.RUNNER, str(ROOT / "index.html")],
                                 input=json.dumps({"engine": tools["engine"], "cases": cs, "lineups": lineups}),
                                 capture_output=True, text=True, timeout=120)
            self.assertEqual(res.returncode, 0, res.stderr)
            js = json.loads(res.stdout)
            for c, l in zip(lineups, js["lp"]):
                self.assertAlmostEqual(T.lineup_points([tuple(x) for x in c], L.slots, L.repl), l, places=9)
            verdicts = set()
            for c, j in zip(cs, js["out"]):
                p = TT.analyse(L, ME, c["them"], c["give"], c["get"], c["mp"], c["tp"], c["mf"], c["tf"], chart=chart)
                msg = json.dumps(c)
                self.assertEqual(p["legal"], j["legal"], msg)
                self.assertEqual(p["verdict"], j["verdict"], msg)
                verdicts.add(p["verdict"] if p["legal"] else "illegal")
                if not p["legal"]:
                    continue
                for k in ("my_gain", "my_ros", "my_keeper", "their_gain", "their_ros", "their_keeper", "playoffs",
                          "counter_room"):
                    self.assertAlmostEqual(p[k], j[k], delta=0.011, msg=f"{k} {msg}")
                self.assertEqual(p["favours"], j["favours"], msg)
                self.assertEqual([w for w, _ in p["weekly"]], [w for w, _ in j["weekly"]])
                for (_, a), (_, b) in zip(p["weekly"], j["weekly"]):
                    self.assertAlmostEqual(a, b, delta=0.011)
                self.assertEqual(dict(map(tuple, p["starts_in"])), dict(map(tuple, j["starts_in"])), msg)
                self.assertEqual(dict(map(tuple, p["starts_out"])), dict(map(tuple, j["starts_out"])), msg)
                self.assertEqual(set(p["keepers_before"]), set(j["keepers_before"]), msg)
                self.assertEqual(set(p["keepers_after"]), set(j["keepers_after"]), msg)
                self.assertEqual(len(p["drops_me"]), len(j["drops_me"]), msg)
                self.assertEqual(len(p["drops_them"]), len(j["drops_them"]), msg)
                if p["counter"]:
                    pc, jc = p["counter"], j["counter"]
                    self.assertEqual((pc["kind"], pc["what"]), (jc["kind"], jc["what"]), msg)
                    self.assertAlmostEqual(pc["my_gain"], jc["my_gain"], delta=0.011)
                    self.assertAlmostEqual(pc["their_gain"], jc["their_gain"], delta=0.011)
            self.assertIn("illegal", verdicts)
            self.assertTrue({"accept", "decline"} <= verdicts, verdicts)


if __name__ == "__main__":
    unittest.main()
