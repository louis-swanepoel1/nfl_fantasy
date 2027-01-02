"""Published boards carry no weights (owner, 5 Dec 2026: "remove the "why 13.5 pts" etc from all
locations. It basically gives our entire weighting system away").

display.public_board strips factor tables, coefficients and per-factor contributions from every
board written for the site (data/board.json, data/boards/*.json, data/teams.json); the ledger's
private copy (data/ledger_board.json) keeps them for grading.
"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import display  # noqa: E402
import league_boards as LB  # noqa: E402


def synthetic_board():
    player = {
        "id": "1", "name": "A Back", "pos": "RB", "team": "LA", "exp_pts": 12.3, "healthy_pts": 13.5,
        "vol_pts": 11.0, "own_pts": 12.9, "mean_pts": 13.0, "window_weights": [0.4, 0.3, 0.3],
        "matrix": {"intercept": 9.1, "base": 9.0, "fit": "median",
                   "factors": [{"factor": "implied", "label": "Team implied points", "value": 27.5, "points": 1.4}]},
        "adjustments": [{"label": "Game script", "pct": 6.1, "points": 0.4, "detail": "total 47.5, favoured by 3.5"},
                        {"label": "Injuries around him", "pct": 2.0, "points": 0.3, "detail": "+0.3 pts from teammates out"},
                        {"label": "QB change", "pct": -13.0, "points": -1.2, "detail": "QB downgrade −13%: B in for C"},
                        {"label": "Weather", "pct": -2.9, "points": -0.5, "detail": "wind 13 mph", "wind_dir_deg": 90}],
        "qb": {"starter": "C Passer", "new_qb": False, "quality": 1.04, "pts_effect": 0.7, "player_delta": 0.6,
               "good_pct": 70, "basis": "On 6.2 expected targets that is +0.7 pts a game."},
        "ros": {"value": 11.0, "share_factor": 0.93},
    }
    qb = {"id": "2", "name": "C Passer", "pos": "QB", "team": "LA",
          "qb_matchup": {"opp": "SEA", "own_pts": 17.8, "sleeper_pts": 17.7, "dropbacks": 37.3, "sacks": 2.1,
                         "opp_factor": {"yds": 0.97}, "def_out": [], "def_gone": [{"name": "X", "now": "NYJ"}],
                         "notes": ["the spread moves his dropbacks by -0.1"]}}
    dst = {"id": "SEA", "name": "Seahawks", "pos": "DEF", "team": "SEA",
           "def_card": {"opp": "LA", "total": 10.3, "raw_total": 9.6, "components": {"sacks": 2.4, "int": 1.0},
                        "points": {"sack": 2.4, "pa": 2.5, "calibration": 0.77}, "pa_tiers": {"pts_allow_0": 0.01},
                        "notes": ["JAX allows x0.90: 2.1 sacks"], "opp_line": {"out": [], "ol_gone": []}}}
    return {
        "season": 2026, "week": 14, "players": [player, qb, dst],
        "model": {"seasons": [2026], "season_share": {"2026": 0.5}, "pass_att_coef": [22.3, 0.3],
                  "kicker": {"coef": [5.1, 0.1], "terms": ["intercept", "implied"]},
                  "defense": {"coef": [19.4], "terms": ["intercept"]},
                  "matrix": {"rows": 10, "choice": {"RB": "all"}, "own_switch": {"RB": True},
                             "importance": {"RB": {"design": "x", "factors": [{"label": "Team implied", "points_per_sd": 1.2}]}}}},
        "wrap": {"players": [{"id": "1", "actual": 9.0, "top_factors": [{"factor": "implied", "points": 0.3}]}]},
        "trades": {"chart": [{"id": "1", "value": 20.0, "why": "keeper points ×0.30 now = 8"}],
                   "engine": {"delta": 0.3}},
        "qb_changes": [{"team": "LA", "old": "B", "new": "C", "quality_delta": 0.1}],
        "waivers": {"second_look": [{"name": "Z", "usage_ros": 11.3, "blended_ros": 8.6,
                                     "note": "blended with the other factors (Sleeper 6.3): 8.6"}]},
    }


def keys_anywhere(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from keys_anywhere(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from keys_anywhere(v)


class PublicBoard(unittest.TestCase):
    def setUp(self):
        self.b = synthetic_board()
        self.out = display.public_board(self.b)
        self.text = json.dumps(self.out, ensure_ascii=False)

    def test_no_weight_keys_anywhere(self):
        keys = set(keys_anywhere(self.out))
        for k in ("factors", "top_factors", "coef", "intercept", "terms", "window_weights", "season_share",
                  "pass_att_coef", "share_factor", "points_per_sd", "importance", "vol_pts",
                  "own_pts", "quality", "pts_effect", "player_delta", "quality_delta", "raw_total", "pa_tiers"):
            self.assertNotIn(k, keys, k)

    def test_player_rows(self):
        p, qb, dst = self.out["players"]
        self.assertNotIn("matrix", p)
        self.assertEqual(p["exp_pts"], 12.3)
        self.assertEqual(p["healthy_pts"], 13.5, "the projection itself stays")
        for a in p["adjustments"]:
            self.assertNotIn("points", a)
            self.assertNotRegex(a.get("detail", ""), r"\d\s?(%|pts)")
        # Owner, 6 Dec 2026: the effect as a whole percent and a tone pass; the points never do.
        self.assertEqual([(a["pct"], a["tone"]) for a in p["adjustments"]],
                         [(6, "good"), (2, "meh"), (-13, "bad"), (-3, "bad")])
        self.assertEqual([a["detail"] for a in p["adjustments"]],
                         ["total 47.5, favoured by 3.5", "teammates out", "B in for C", "wind 13 mph"])
        self.assertEqual(p["adjustments"][3]["wind_dir_deg"], 90)
        self.assertEqual(p["qb"], {"starter": "C Passer", "new_qb": False})
        self.assertEqual(set(qb["qb_matchup"]), {"opp", "dropbacks", "sacks", "opp_factor", "def_out", "def_gone"})
        self.assertEqual(set(dst["def_card"]), {"opp", "components", "opp_line"})

    def test_model_and_other_sections(self):
        self.assertEqual(self.out["model"], {"seasons": [2026],
                                             "matrix": {"rows": 10, "choice": {"RB": "all"}, "own_switch": {"RB": True}}})
        self.assertEqual(self.out["wrap"]["players"][0], {"id": "1", "actual": 9.0})
        self.assertNotIn("why", self.out["trades"]["chart"][0])
        self.assertEqual(self.out["trades"]["engine"], {"delta": 0.3}, "the page's trade tools still run")
        self.assertNotIn("note", self.out["waivers"]["second_look"][0])
        self.assertNotIn("Sleeper", self.text)

    def test_team_score_is_published(self):
        """board.score (scripts/team_score.py) is the one team total every view prints: it reaches every
        published board unchanged (owner, 28 Dec 2026: "Is should be pulled from one source")."""
        score = {"me": 133.6, "them": 98.5, "left_me": ["Bates"], "left_them": [], "final": False}
        out = display.public_board({**self.b, "score": score})
        self.assertEqual(out["score"], score)

    def test_team_codes_still_shown_as_page(self):
        self.assertEqual(self.out["players"][0]["team"], "LAR")

    def test_in_process_board_untouched(self):
        self.assertIn("factors", self.b["players"][0]["matrix"])
        self.assertEqual(self.b["players"][0]["adjustments"][0]["pct"], 6.1)

    def test_written_team_board_is_public(self):
        with tempfile.TemporaryDirectory() as d:
            LB.write_board(self.b, 4, Path(d), Path(d) / "store")
            for f in (Path(d) / "4.json", Path(d) / "store" / "4.json"):
                text = f.read_text()
                self.assertNotIn('"factors"', text)
                self.assertNotIn('"points": 0.4', text)
                self.assertNotIn('"intercept"', text)


    def test_kept_last_good_board_is_cleaned(self):
        """A team's last good board from before the rule (factor tables inside) is published clean."""
        with tempfile.TemporaryDirectory() as d:
            store = Path(d) / "store"
            store.mkdir()
            (store / "4.json").write_text(json.dumps({**self.b, "generated_at": "2026-12-04T04:10:00Z"}))
            self.assertEqual(LB.last_good(4, Path(d) / "site", store), "2026-12-04T04:10:00Z")
            text = (Path(d) / "site" / "4.json").read_text()
            self.assertNotIn('"factors"', text)
            self.assertNotIn('"points"', text)
            self.assertIn("factors", (store / "4.json").read_text(), "the store copy is only read")


    def test_last_good_board_dropped_when_it_cannot_be_cleaned(self):
        """If the cleaned board can't be written, the old leaky file is removed, never deployed."""
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            site = Path(d) / "site"
            site.mkdir()
            (site / "4.json").write_text(json.dumps({**self.b, "generated_at": "2026-12-04T04:10:00Z"}))
            real = Path.write_text
            def fail(self_, *a, **k):
                if self_.name == "4.json":
                    raise OSError("disk full")
                return real(self_, *a, **k)
            with mock.patch.object(Path, "write_text", fail):
                self.assertIsNone(LB.last_good(4, site, None))
            self.assertFalse((site / "4.json").exists())

class ExpertsPrice(unittest.TestCase):
    """FantasyPros' terms bar republishing their numbers: a keeper row's `adp` field (scripts/adp.py attach) goes
    out with the round we derive and the line, never the ADP itself (owner, 29 Dec 2026; reports/research_keeper_adp.md)."""
    def test_no_fantasypros_number_published(self):
        import adp
        board = {"keepers": {"mine": [{"id": "a", "pos": "WR", "keep_round": 7, "cost_round": 7, "keepable": True},
                                      {"id": "b", "pos": "RB", "keep_round": 9, "cost_round": 9, "keepable": True}],
                             "league": [{"roster_id": 4, "best": [{"id": "b", "pos": "RB", "cost_round": 9,
                                                                   "round": 9}]}]},
                 "waivers": {"targets": [{"player_id": "c", "pos": "TE", "keeper": {"round": 10, "keepable": True}}]},
                 "draft": {"adp": {"updated": 1}, "picks": [{"id": "z", "adp": 12.5}]}}   # Sleeper's own ADP
        live = {"state": "ok", "as_of": "2027-02-14", "rows": {"a": 56.37, "b": 97.81, "c": 131.29}}
        adp.attach(board, live, teams=12, rounds=17)
        self.assertEqual(board["keepers"]["mine"][0]["adp"]["adp"], 56.37)     # the ledger's copy keeps it
        out = display.public_board(board)
        fields = []

        def walk(o, key=None):
            if isinstance(o, dict):
                if key == "adp" and "line" in o:
                    fields.append(o)
                for k, v in o.items():
                    walk(v, k)
            elif isinstance(o, list):
                for v in o:
                    walk(v, key)
        walk(out)
        self.assertEqual(len(fields), 4)
        text = json.dumps(fields)
        for n in ("56.37", "97.81", "131.29", "56.4", "97.8", "131.3", ": 56", ": 98", ": 131"):
            self.assertNotIn(n, text, n)
        for f in fields:
            self.assertNotIn("adp", f)
            self.assertTrue({"round", "cost_round", "gap", "as_of", "state", "line"} <= set(f))
        self.assertEqual(out["keepers"]["mine"][0]["adp"]["line"], "Experts: 5th-round price · costs a 7th")
        self.assertEqual(out["draft"]["picks"][0]["adp"], 12.5)        # another section's "adp" is untouched


class AdjustmentEffects(unittest.TestCase):
    """Owner, 6 Dec 2026: each adjustment shows its effect (% and a green/orange/red tone) and the
    teammates out by name; never its points, a factor's entry, a share or a weight."""
    def pub(self, a):
        return display.public_board({"players": [{"id": "1", "pos": "WR", "adjustments": [a]}]})["players"][0]["adjustments"][0]

    def test_tone_threshold(self):
        for pct, tone in ((3.0, "good"), (2.6, "good"), (2.4, "meh"), (0.0, "meh"), (-2.4, "meh"), (-2.6, "bad"), (-9, "bad")):
            a = self.pub({"label": "Matchup", "pct": pct, "points": 0.5, "detail": "opponent allows 1.10x average"})
            self.assertEqual(a["tone"], tone, pct)
            self.assertIsInstance(a["pct"], int)
            self.assertNotIn("points", a)

    def test_leaks_fail(self):
        """A leaked points, per-factor entry or share inside an adjustment or a named teammate is dropped."""
        a = self.pub({"label": "Injuries around him", "pct": 4.2, "points": 0.6, "detail": "+0.6 pts from teammates out",
                      "factors": [{"factor": "vacated", "points": 0.6}], "share": 0.31, "weight": 1.2,
                      "out": [{"name": "Parker Washington", "pos": "WR", "status": "Out", "share": 0.22, "tgt": 0.2,
                               "points": 0.4}, {"name": "B Back", "pos": "RB", "status": "IR 0.3 pts"}, {"pos": "TE"}],
                      "out_more": 2})
        self.assertEqual(set(a), {"label", "detail", "pct", "tone", "out", "out_more"})
        self.assertEqual(a["out"], [{"name": "Parker Washington", "pos": "WR", "status": "Out"},
                                    {"name": "B Back", "pos": "RB", "status": "IR"}])
        self.assertEqual(a["detail"], "teammates out")
        for x in a["out"]:
            for v in x.values():
                self.assertIsInstance(v, str)
                self.assertNotRegex(v, r"\d")

    def test_count_only_with_names_and_old_chip(self):
        self.assertNotIn("out_more", self.pub({"label": "Injuries around him", "pct": 1, "out_more": 3}))
        self.assertNotIn("out_more", self.pub({"label": "Injuries around him", "pct": 1, "out": [{"name": "A"}], "out_more": 0.4}))
        old = self.pub({"label": "Injuries around him", "detail": "+0.4 pts from teammates out"})
        self.assertEqual(old, {"label": "Injuries around him", "detail": "teammates out"}, "an old chip: no pct, no tone")

    def test_other_labels_keep_no_percent(self):
        self.assertEqual(self.pub({"label": "Something new", "pct": 9.0, "detail": "x"}), {"label": "Something new", "detail": "x"})


class Wiring(unittest.TestCase):
    def test_build_board_publishes_public_and_keeps_ledger_copy(self):
        src = (ROOT / "scripts" / "build_board.py").read_text()
        self.assertIn("out.write_text(json.dumps(public_board(board)", src)
        self.assertIn("LEDGER_BOARD).write_text(json.dumps(page_board(board)", src)
        self.assertIn("json.dumps(idx, indent=1)", src, "teams.json has no weights; names stay as typed")
        self.assertIn("json.dumps(public_board(board)", (ROOT / "scripts" / "league_boards.py").read_text())

    def test_ledger_reads_private_copy_never_deployed(self):
        yml = (ROOT / ".github" / "workflows" / "board.yml").read_text()
        self.assertIn("ledger.py update data/ledger_board.json", yml)
        site = yml[yml.index("Assemble site"):]
        site = site[:site.index("upload-pages-artifact")]
        self.assertNotIn("ledger_board", site)
        self.assertNotRegex(site, r"cp -r data/ |cp data/\* ")
        self.assertIn("data/ledger_board.json", (ROOT / ".gitignore").read_text())


class PageSource(unittest.TestCase):
    """index.html never reads a weight, even from an old cached board (offline; the browser smoke test
    checks the rendered text)."""
    html = (ROOT / "index.html").read_text()

    def test_no_weight_readers(self):
        for s in ("p.matrix", ".factors", "mx.importance", "points_per_sd", "Why ${", "a.points", "q.quality",
                  "q.pts_effect", "q.own_pts", "d.total", "pts.pa", "notesFold(", "whyrow", "p.experts", "x.dynasty",
                  "buy_low", "sell_high", "Built from"):
            self.assertFalse(s in self.html, s)

    def test_waivers_asterisk_reads_in_doubt(self):
        self.assertEqual(len(re.findall(r"/\^\(Questionable\|Doubtful\)\$/", self.html)), 1,
                         "only inDoubt's own fallback tests the listing")
        self.assertIn("x.in_doubt !== undefined ? x.in_doubt === true", self.html)

    def test_gone_line(self):
        self.assertIn("goneLine(q.def_gone, q.opp)", self.html)
        self.assertIn("goneLine(l.ol_gone, d.opp)", self.html)
        self.assertIn("goneLine(df.def_gone, d.team)", self.html)


if __name__ == "__main__":
    unittest.main()
