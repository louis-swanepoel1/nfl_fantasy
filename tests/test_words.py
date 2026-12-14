"""No built text says "if active" or "if he plays" (owner's rule, 2 Dec 2026: one fact, one place, in
the fewest marks). The page marks a player in doubt with an asterisk on his number and one line
"72% to play · Questionable (Back)"; a text that needs his number if he plays says "12.1 healthy"
(model.healthy_words, the one helper), and a card leads with its decision.

Three guards: every string a text-writing module can emit (its string constants, f-string parts
included, docstrings left out); every text on a synthetic board with a starter in doubt; and the
writers' own lines.
"""
import ast
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import fixtures  # noqa: E402
import features  # noqa: E402
import model  # noqa: E402
import suggestions  # noqa: E402

BANNED = re.compile(r"\bif active\b|\bif he (?:plays|does|played)\b|\bif he(?:'s| is) active\b|\bif they play\b", re.I)
# Every module whose strings reach the board.
WRITERS = ("model", "suggestions", "future", "coming", "waivers", "returns", "wrap", "bid_value", "stakes",
           "spikes", "trades", "trade_tools", "matrix", "status", "delivery", "qb_changes", "caller_changes", "keepers", "league_sim")


def emitted(path: Path) -> list[tuple[int, str]]:
    """(line, text) of each string constant in a module, docstrings left out."""
    tree = ast.parse(path.read_text())
    docs = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body and \
                isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant):
            docs.add(id(n.body[0].value))
    return [(n.lineno, n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]


def texts(o, where="board"):
    if isinstance(o, str):
        yield where, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from texts(v, f"{where}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from texts(v, f"{where}[{i}]")


class NoIfActive(unittest.TestCase):
    def test_no_writer_can_emit_the_phrases(self):
        bad = []
        for mod in WRITERS:
            path = ROOT / "scripts" / f"{mod}.py"
            if path.exists():
                bad += [f"{mod}.py:{line}: {s[:70]}" for line, s in emitted(path) if BANNED.search(s)]
        self.assertEqual(bad, [])

    def test_the_guard_reads_f_strings_and_skips_docstrings(self):
        tmp = ROOT / "tests" / "_words_probe.py"
        tmp.write_text('def f(v):\n    """12.1 if active (a docstring)."""\n    return f"{v:.1f} if active"\n')
        try:
            found = [s for _, s in emitted(tmp) if BANNED.search(s)]
        finally:
            tmp.unlink()
        self.assertEqual(found, [" if active"])

    def test_no_text_on_a_built_board_says_them(self):
        inp = fixtures.inputs()
        b = model.build_board(inp)
        cards = [e["text"] for e in b["late_swap"]]          # a starter in doubt: his card says "14.0 healthy"
        self.assertTrue(cards and all(re.search(r"\d healthy\b", t) for t in cards), cards)
        self.assertEqual([f"{w}: {t[:80]}" for w, t in texts(b) if BANNED.search(t)], [])


class OneWord(unittest.TestCase):
    Q = {"name": "DeVonta Smith", "p_play": 0.72, "healthy_pts": 12.1, "exp_pts": 8.7, "injury": {"status": "Questionable"}}

    def test_the_if_plays_number_is_healthy_everywhere(self):
        self.assertEqual(model.healthy_words(12.1), "12.1 healthy")
        self.assertEqual(model.healthy_words(12), "12.0 healthy")
        self.assertEqual(model._odds(self.Q), "Smith 72% to play, 12.1 healthy")
        self.assertEqual(model._odds({**self.Q, "p_play": None}), "Smith 12.1 healthy")
        self.assertEqual(model._odds({**self.Q, "healthy_pts": None, "exp_pts": None}), "Smith 72% to play")

    def test_an_old_boards_swap_why_uses_the_same_words(self):
        nm = suggestions.short_names(["DeVonta Smith", "Travis Etienne"])
        why = suggestions._swap_why({"name": "DeVonta Smith"}, {"name": "Travis Etienne", "slot": "FLEX"}, self.Q, nm)
        self.assertEqual(why, "If Smith sits, swap in Etienne at FLEX. Smith 72% to play, 12.1 healthy.")
        bare = suggestions._swap_why({"name": "DeVonta Smith"}, {"name": "Travis Etienne", "slot": "FLEX"}, {}, nm)
        self.assertEqual(bare, "If Smith sits, swap in Etienne at FLEX.")


class WindDirection(unittest.TestCase):
    """Open-Meteo's wind_direction_10m (where the wind comes from) rides beside the speed, display only."""
    BODY = ('{"hourly": {"time": ["t0", "t1", "t2"], "wind_speed_10m": [5.0, 8.2, 11.0], "precipitation": [0, 0, 0.4],'
            ' "temperature_2m": [10, 0, -5], "wind_direction_10m": [10, 224.6, 359.7]}}')

    def test_the_request_asks_for_it(self):
        self.assertIn("wind_direction_10m", features.forecast_url(1.0, 2.0, "2026-12-06"))
        self.assertIn("wind_speed_10m", features.forecast_url(1.0, 2.0, "2026-12-06"))

    def test_the_kickoff_hour_is_read(self):
        from datetime import datetime, timezone
        fc = features.parse_forecast(self.BODY, datetime(2026, 12, 6, 1, 0, tzinfo=timezone.utc))
        self.assertEqual((fc["wind"], fc["wind_dir_deg"], fc["temp_f"]), (8.2, 225, 32.0))
        self.assertEqual(features.parse_forecast(self.BODY, datetime(2026, 12, 6, 2, tzinfo=timezone.utc))["wind_dir_deg"], 0)

    def test_a_response_without_it_has_no_direction(self):
        from datetime import datetime, timezone
        body = self.BODY.replace(', "wind_direction_10m": [10, 224.6, 359.7]', "")
        self.assertIsNone(features.parse_forecast(body, datetime(2026, 12, 6, 1, tzinfo=timezone.utc))["wind_dir_deg"])

    def test_game_weather_carries_it_and_other_sources_have_none(self):
        from datetime import datetime, timezone
        g = {"roof": "outdoors", "stadium_id": "X", "gameday": "2026-12-06", "gametime": "13:00"}
        ko = features.kickoff_utc(g)
        features._FORECASTS[("X", ko)] = features.parse_forecast(self.BODY, datetime(2026, 12, 6, 1, tzinfo=timezone.utc))
        try:
            wx = features.game_weather(g, live=True)
        finally:
            features._FORECASTS.pop(("X", ko), None)
        self.assertEqual((wx["wind"], wx["wind_dir_deg"]), (8.2, 225))
        self.assertTrue(wx["source"].startswith("Open-Meteo forecast"))     # "(after kickoff)" once it has passed
        self.assertIsNone(features.game_weather({**g, "wind": 9}, live=True).get("wind_dir_deg"))      # nflverse: speed only
        self.assertIsNone(features.game_weather({"roof": "dome"}, live=True).get("wind_dir_deg"))

    def test_the_weather_adjustment_carries_it(self):
        factors = [{"factor": "wind", "label": "Wind (mph)", "value": 8.2, "points": -0.4}]
        adj = model.adjustments(factors, 10.0, {"wind": 8.2, "wind_dir_deg": 225})
        self.assertEqual([(a["label"], a["detail"], a.get("wind_dir_deg")) for a in adj], [("Weather", "wind 8 mph", 225)])
        plain = model.adjustments(factors, 10.0, {"wind": 8.2})
        self.assertNotIn("wind_dir_deg", plain[0])


if __name__ == "__main__":
    unittest.main()
