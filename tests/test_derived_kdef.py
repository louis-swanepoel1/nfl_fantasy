"""scripts/derived_kdef.py: the K/DEF priors' one switch (reports/research_kdef_priors.md). Off, every reader
gets today's very object and the numbers it feeds are unchanged; on, the value moves; a reader that is removed
fails here. Offline, synthetic, standard library.
    python -m unittest tests.test_derived_kdef -v
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import derived_kdef as DK  # noqa: E402
import kdef  # noqa: E402
import own_model as OM  # noqa: E402


def kick_rows():
    """Two kickers on KC over 2023-2025: the old seasons hold longer tries and more misses than the new ones."""
    out = {}
    for s in (2023, 2024, 2025):
        rows = []
        for w in range(1, 18):
            old = s < 2025 or w <= 8
            for pid, team in (("k1", "KC"), ("k2", "DEN")):
                rows.append({"position": "K", "season_type": "REG", "week": str(w), "player_id": pid, "team": team,
                             "fg_made_list": ("52;44" if old else "30;33;28") if pid == "k1" else "35;41;50",
                             "fg_missed_list": ("55;48" if old and w % 2 else "") if pid == "k1" else ("47" if w % 3 == 0 else ""),
                             "fg_blocked_list": ""})
        out[s] = rows
    return out


def ppa():
    kicks = OM.KickIndex(kick_rows())
    return OM.k_fields(kicks, "k1", "KC", 2025, 15, 24.0)["om_k_ppa"]


def sp(pid, team, depth=None):
    return {"player_id": pid, "full_name": pid, "position": "K", "team": team, "status": "Active",
            "injury_status": None, "depth_chart_order": depth}


def counted(week=6):
    players = {"a": sp("a", "KC"), "b": sp("b", "KC")}
    kicks = {"g-a": {3: "KC"}, "g-b": {4: "KC", 5: "KC"}}
    return kdef.team_kickers(players, week, kicks, lambda p: "g-" + p["player_id"])


class Switch(unittest.TestCase):
    def test_the_switch_is_off(self):
        self.assertIs(DK.ON, False)
        self.assertEqual(DK.state(), "")

    def test_off_hands_back_the_very_object(self):
        for name in list(DK.DERIVED) + ["not.a.constant"]:
            today = object()
            self.assertIs(DK.get(name, today), today)

    def test_on_hands_back_the_derived_value_and_keeps_an_unknown_name(self):
        today = object()
        with mock.patch.object(DK, "ON", True):
            for name, v in DK.DERIVED.items():
                self.assertEqual(DK.get(name, today), v)
            self.assertIs(DK.get("not.a.constant", today), today)
            self.assertIn("K_DECAY", DK.state())

    def test_every_derived_value_differs_from_todays(self):
        today = {"own_model.K_DECAY": OM.K_DECAY, "own_model.K_TEAM_GAMES": OM.K_TEAM_GAMES,
                 "kdef.RECENT_WEEKS": kdef.RECENT_WEEKS}
        self.assertEqual(set(today), set(DK.DERIVED))
        for name, v in DK.DERIVED.items():
            self.assertNotEqual(v, today[name], name)


class KickerField(unittest.TestCase):
    def test_off_the_field_is_todays(self):
        with mock.patch.object(DK, "get", lambda name, today: today):      # no switch at all
            want = ppa()
        self.assertEqual(ppa(), want)

    def test_each_reader_moves_the_field_as_its_constant_does(self):
        base = ppa()
        for name in ("own_model.K_DECAY", "own_model.K_TEAM_GAMES"):
            const, v = name.split(".")[1], DK.DERIVED[name]
            with mock.patch.object(OM, const, v):                           # the constant itself moved, switch off
                want = ppa()
            self.assertNotEqual(want, base, name)
            with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "DERIVED", {name: v}):
                self.assertEqual(ppa(), want, name)                         # a missing reader leaves `base`: fails

    def test_on_both_kicker_values_move_together(self):
        with mock.patch.object(OM, "K_DECAY", DK.DERIVED["own_model.K_DECAY"]), \
                mock.patch.object(OM, "K_TEAM_GAMES", DK.DERIVED["own_model.K_TEAM_GAMES"]):
            want = ppa()
        with mock.patch.object(DK, "ON", True):
            self.assertEqual(ppa(), want)
        self.assertNotEqual(ppa(), want)


class RecentWeeks(unittest.TestCase):
    def test_off_both_recent_kickers_count(self):
        self.assertEqual(counted(), {"a": "KC", "b": "KC"})
        self.assertTrue(kdef.recent_for({"g-a": {3: "KC"}}, "g-a", "KC", 6))

    def test_on_only_the_latest_to_kick_counts(self):
        with mock.patch.object(DK, "ON", True):
            self.assertEqual(counted(), {"b": "KC"})
            self.assertFalse(kdef.recent_for({"g-a": {5: "KC"}}, "g-a", "KC", 6))

    def test_the_window_follows_the_switch_value(self):
        with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "DERIVED", {"kdef.RECENT_WEEKS": 2}):
            self.assertEqual(counted(), {"b": "KC"})
            self.assertEqual(counted(week=5), {"a": "KC", "b": "KC"})

    def test_waivers_reads_the_same_switch(self):
        src = (ROOT / "scripts" / "waivers.py").read_text()
        self.assertEqual(src.count('kdef.DK.get("kdef.RECENT_WEEKS", kdef.RECENT_WEEKS)'), 1)
        self.assertNotIn("wk - kdef.RECENT_WEEKS", src)


class RowCacheKey(unittest.TestCase):
    def test_offline_row_caches_key_on_the_switch(self):
        for f in ("scripts/own_model_eval.py", "scripts/dev/stage11/run.py"):
            self.assertIn("derived_kdef.state()", (ROOT / f).read_text(), f)
        with mock.patch.object(DK, "ON", True):
            on = DK.state()
            with mock.patch.object(DK, "DERIVED", {**DK.DERIVED, "own_model.K_DECAY": 0.5}):
                self.assertNotEqual(DK.state(), on)

    def test_standard_library_only(self):
        src = (ROOT / "scripts" / "derived_kdef.py").read_text()
        self.assertNotIn("numpy", src)
        self.assertEqual([ln for ln in src.splitlines() if ln.startswith(("import ", "from ")) and "__future__" not in ln], [])


if __name__ == "__main__":
    unittest.main()
