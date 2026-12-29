"""scripts/derived_kdef.py: the K/DEF priors' one switch (reports/research_kdef_priors.md). Shipped ON with ten
entries (owner, 28 Dec 2026: "On, minus the two shaky ones (Recommended)"): team_state.SIGMA and kdef.RECENT_WEEKS
stand at today's value (Shipped). The reader classes run relative to the switch off (OffByDefault): off, every
reader gets today's very object and the numbers it feeds are unchanged; on, the value moves; a reader that is
removed fails here. Offline, synthetic, standard library.
    python -m unittest tests.test_derived_kdef -v
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import def_absences as DA  # noqa: E402
import def_components as DC  # noqa: E402
import derived_kdef as DK  # noqa: E402
import kdef  # noqa: E402
import own_model as OM  # noqa: E402
import team_state as TS  # noqa: E402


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


class OffByDefault(unittest.TestCase):
    """The switch held off inside each test (a test that wants it on patches ON True itself)."""

    def setUp(self):
        p = mock.patch.object(DK, "ON", False)
        p.start()
        self.addCleanup(p.stop)


SHIPPED = ("own_model.K_DECAY", "own_model.K_TEAM_GAMES", "own_model.NQ_VET_STARTS", "def_absences.CLIP",
           "def_absences.K_SHRINK", "def_components.TEAM_GAMES", "def_components.OL_WINDOW",
           "def_components.OL_MIN_PCT", "def_components.RIDGE", "def_components.K")


class Shipped(unittest.TestCase):
    """The committed state (owner, 28 Dec 2026): on, ten entries, SIGMA 13.0 and RECENT_WEEKS 3 as today."""

    def test_the_switch_is_on_with_ten_entries(self):
        self.assertIs(DK.ON, True)
        self.assertEqual(sorted(DK.DERIVED), sorted(SHIPPED))
        self.assertNotEqual(DK.state(), "")

    def test_sigma_and_recent_weeks_stand_at_todays_value(self):
        self.assertNotIn("team_state.SIGMA", DK.DERIVED)
        self.assertNotIn("kdef.RECENT_WEEKS", DK.DERIVED)
        self.assertEqual((TS.SIGMA, kdef.RECENT_WEEKS), (13.0, 3))
        self.assertIs(DK.get("team_state.SIGMA", TS.SIGMA), TS.SIGMA)
        self.assertIs(DK.get("kdef.RECENT_WEEKS", kdef.RECENT_WEEKS), kdef.RECENT_WEEKS)

    def test_shipped_odds_kickers_and_cache_key_are_todays(self):
        on = (odds(), counted(), TS._cache_key(2000))
        with mock.patch.object(DK, "ON", False):
            off = (odds(), counted(), TS._cache_key(2000))
        self.assertEqual(on, off)                                   # SIGMA back in DERIVED moves the odds and the key
        self.assertEqual(on[1], {"a": "KC", "b": "KC"})

    def test_shipped_moves_om_k_ppa_and_def_nq_late(self):
        on_k, on_d = ppa(), def_row(5)
        with mock.patch.object(DK, "ON", False):
            off_k, off_d = ppa(), def_row(5)
        self.assertNotEqual(on_k, off_k)
        self.assertEqual((off_d["def_nq_late"], on_d["def_nq_late"]), (1.0, 0.0))


class Switch(unittest.TestCase):
    def test_off_hands_back_the_very_object(self):
        with mock.patch.object(DK, "ON", False):
            self.assertEqual(DK.state(), "")
            for name in list(DK.DERIVED) + ["team_state.SIGMA", "kdef.RECENT_WEEKS", "not.a.constant"]:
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
                 "own_model.NQ_VET_STARTS": OM.NQ_VET_STARTS,
                 "def_absences.CLIP": DA.CLIP, "def_absences.K_SHRINK": DA.K_SHRINK,
                 **{"def_components." + c: getattr(DC, c) for c in DC_CONSTS}}
        self.assertEqual(set(today), set(DK.DERIVED))
        for name, v in DK.DERIVED.items():
            self.assertNotEqual(v, today[name], name)


class KickerField(OffByDefault):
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


class RecentWeeks(OffByDefault):
    def test_off_both_recent_kickers_count(self):
        self.assertEqual(counted(), {"a": "KC", "b": "KC"})
        self.assertTrue(kdef.recent_for({"g-a": {3: "KC"}}, "g-a", "KC", 6))

    def test_on_only_the_latest_to_kick_counts(self):
        with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "DERIVED", {"kdef.RECENT_WEEKS": 0}):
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


class _Hist:
    """The least own_model.def_fields reads: the opponent, the starter's career starts, new or not, his pick."""

    def __init__(self, starts, pick, new=True):
        self.opp, self.draft, self._s, self._new = {("KC", 2026, 5): "DEN"}, {"q": (2020, pick)}, starts, new

    def qb_index(self, qb, s, w):
        return {"starts": self._s}

    def new_starter(self, qb, team, s, w):
        return self._new


def def_row(starts, pick=180, new=True):
    return OM.def_fields(_Hist(starts, pick, new), "KC", 2026, 5, "q")


class NewStarterTier(OffByDefault):
    CASES = [(0, 180), (0, None), (1, 180), (5, 180), (15, 180), (16, 180), (40, 250), (0, 20), (3, 20), (3, 80)]

    def test_off_the_def_fields_are_todays(self):
        with mock.patch.object(DK, "get", lambda name, today: today):      # no switch at all
            want = [def_row(s, p) for s, p in self.CASES]
        self.assertEqual([def_row(s, p) for s, p in self.CASES], want)
        self.assertEqual(def_row(5)["def_nq_late"], 1.0)                    # under 16 starts, a late pick: late today
        self.assertEqual(def_row(16)["def_nq_late"], 0.0)

    def test_on_only_a_starter_with_no_career_start_is_late(self):
        with mock.patch.object(DK, "ON", True):
            self.assertEqual(def_row(0)["def_nq_late"], 1.0)
            self.assertEqual(def_row(0, None)["def_nq_late"], 1.0)
            self.assertEqual(def_row(1)["def_nq_late"], 0.0)
            self.assertEqual(def_row(5)["def_nq_late"], 0.0)
            self.assertEqual(def_row(0, 20), {**def_row(0, 20), "def_nq_late": 0.0, "def_nq_r1": 1.0})
            self.assertEqual(def_row(3, 20)["def_nq_r1"], 0.0)              # a first-rounder with a start is a veteran

    def test_the_reader_follows_the_switch_value_as_the_constant_does(self):
        for v in (1, 4, 24):
            with mock.patch.object(OM, "NQ_VET_STARTS", v):                 # the constant itself moved, switch off
                want = [def_row(s, p) for s, p in self.CASES]
            with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "DERIVED", {"own_model.NQ_VET_STARTS": v}):
                self.assertEqual([def_row(s, p) for s, p in self.CASES], want, v)
        self.assertNotEqual(want, [def_row(s, p) for s, p in self.CASES])  # 24 is not today's: a missing reader fails

    def test_not_new_is_never_late(self):
        with mock.patch.object(DK, "ON", True):
            self.assertEqual(def_row(0, new=False)["def_nq_late"], 0.0)


EFFECTS = {"effects": {k: {"rush": -0.8, "cov": 0.9} for k in DA.OUTCOMES}}
STATE = {"d_rush": 0.2, "d_cov": 0.0}          # 1 - 0.8 x 0.2 = 0.84: inside today's clip, outside the derived one


def window_rate(den="att"):
    outc = {(2025, w, "KC"): {"opp": "DEN", "yds": 250.0, "att": 30.0, "sack": 4.0, "db": 34.0} for w in range(1, 9)}
    idx = {"def": {"KC": [(2025, w, (2025, w, "KC")) for w in range(1, 9)]}, "off": {}}
    return DA._window_rate(outc, idx, "KC", 2025, 9, "def", "yds" if den == "att" else "sack", den, 7.0 if den == "att" else 0.065)


class AbsenceMultipliers(OffByDefault):
    def test_off_the_card_numbers_are_todays(self):
        with mock.patch.object(DK, "get", lambda name, today: today):
            want = (DA.multipliers(STATE, EFFECTS), window_rate("att"), window_rate("db"))
        self.assertEqual((DA.multipliers(STATE, EFFECTS), window_rate("att"), window_rate("db")), want)
        self.assertEqual(DA.multipliers(STATE, EFFECTS)["sack"], 0.84)
        self.assertEqual(DA.multipliers(None, EFFECTS), {k: 1.0 for k in DA.OUTCOMES})

    def test_on_the_clip_narrows(self):
        with mock.patch.object(DK, "ON", True):
            m = DA.multipliers(STATE, EFFECTS)
            self.assertEqual(set(m.values()), {DK.DERIVED["def_absences.CLIP"][0]})
            self.assertEqual(DA.multipliers({"d_rush": 0.0, "d_cov": 0.5}, EFFECTS)["td"], DK.DERIVED["def_absences.CLIP"][1])
        with mock.patch.object(DA, "CLIP", DK.DERIVED["def_absences.CLIP"]):   # as the constant itself would
            self.assertEqual(DA.multipliers(STATE, EFFECTS), m)

    def test_on_the_attempt_shrink_moves_and_the_dropback_one_stands(self):
        att, db = window_rate("att"), window_rate("db")
        with mock.patch.object(DA, "K_SHRINK", DK.DERIVED["def_absences.K_SHRINK"]):
            want = window_rate("att")
        with mock.patch.object(DK, "ON", True):
            self.assertEqual(window_rate("att"), want)
            self.assertNotEqual(want, att)                                  # a missing reader leaves `att`: fails
            self.assertEqual(window_rate("db"), db)
        self.assertLess(abs(want - 7.0), abs(att - 7.0))                    # more league evidence: nearer the league


DC_CONSTS = ("TEAM_GAMES", "OL_WINDOW", "OL_MIN_PCT", "RIDGE", "K")


def comp_projection():
    """def_components' own DEF number, counts and features for one synthetic team-game (the card's inputs)."""
    import test_def_components as TDC
    hist = TDC.history(TDC.league())
    rows = DC.training_rows(hist, (2024, 2025))
    team = sorted(t for (s, w, t) in hist.games if (s, w) == (2025, 8))[0]
    return DC.DefComponents(rows, TDC.SCORING, 2025, 8).project(hist, team, 2025, 8)


def line(hist_weeks=range(1, 13)):
    """A bare History: one team's games and its line's snap shares. `a` always plays, `b` plays 60% of the snaps,
    `c` started weeks 3-8 and has not played in the last four."""
    h = DC.History.__new__(DC.History)
    h.team_games = {"KC": [(2025, w) for w in range(1, 18)] + [(2026, w) for w in hist_weeks]}
    h.ol_snaps = {(2026, w, "KC"): {"a": 0.95, "b": 0.6, **({"c": 1.0} if 3 <= w <= 8 else {})} for w in hist_weeks}
    return h


def starters():
    return [n for n, _ in line().ol_starters("KC", 2026, 13)]


class DefComponentsReaders(OffByDefault):
    def test_off_the_card_inputs_are_todays(self):
        with mock.patch.object(DK, "get", lambda name, today: today):      # no switch at all
            want, st, win = comp_projection(), starters(), line().team_window("KC", 2026, 13)
        self.assertEqual(comp_projection(), want)
        self.assertEqual((starters(), line().team_window("KC", 2026, 13)), (st, win))
        self.assertEqual((st, len(win)), (["a", "b"], DC.TEAM_GAMES))

    def test_each_reader_moves_the_card_as_its_constant_does(self):
        base = comp_projection()
        for c in ("TEAM_GAMES", "RIDGE", "K"):
            name = "def_components." + c
            with mock.patch.object(DC, c, DK.DERIVED[name]):                # the constant itself moved, switch off
                want = comp_projection()
            self.assertNotEqual(want["total"], base["total"], c)
            with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "DERIVED", {name: DK.DERIVED[name]}):
                self.assertEqual(comp_projection(), want, c)                # a missing reader leaves `base`: fails

    def test_the_window_and_the_line_follow_the_switch(self):
        h = line()
        with mock.patch.object(DK, "ON", True):
            self.assertEqual(len(h.team_window("KC", 2026, 13)), DK.DERIVED["def_components.TEAM_GAMES"])
            self.assertEqual(len(h.team_window("KC", 2026, 13, 3)), 3)      # a caller's own n is kept
            self.assertEqual(starters(), ["a", "c"])                        # 10 games back: c started six; b under 90%
        with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "DERIVED", {"def_components.OL_WINDOW": 10}):
            self.assertEqual(sorted(starters()), ["a", "b", "c"])
        with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "DERIVED", {"def_components.OL_MIN_PCT": 0.9}):
            self.assertEqual(starters(), ["a"])

    def test_every_pseudo_count_goes_through_the_reader(self):
        src = (ROOT / "scripts" / "def_components.py").read_text()
        self.assertNotIn('K["', src)
        self.assertEqual(set(DK.DERIVED["def_components.K"]), set(DC.K))
        with mock.patch.object(DK, "ON", True):
            for k, v in DC.K.items():
                self.assertAlmostEqual(DC._k(k) / v, 5.657, places=3)
        self.assertEqual(DC._k("qb_sack"), DC.K["qb_sack"])


def season_rows(season=2025, weeks=10, played=6):
    """A synthetic season: 32 teams, a rotating schedule, the first `played` weeks scored."""
    rows, t = [], TS.TEAMS
    for w in range(1, weeks + 1):
        order = t[:1] + t[1 + w % 31:] + t[1:1 + w % 31]
        for i in range(16):
            h, a = order[i], order[31 - i]
            done = w <= played
            rows.append({"season": str(season), "game_type": "REG", "week": str(w), "home_team": h, "away_team": a,
                         "home_score": str(17 + (i * 7 + w * 3) % 21) if done else "",
                         "away_score": str(13 + (i * 5 + w * 11) % 24) if done else "",
                         "spread_line": str(((i * 3 + w) % 13) - 6)})
    return rows


class _U:
    schedule = season_rows()


def odds():
    got = TS.team_state(_U, 2025, 7, sims=80, cache=False, epa=False)
    return [got[t]["playoff_prob"] for t in TS.TEAMS]


class TeamState(OffByDefault):
    def test_off_the_simulation_reads_todays_sigma(self):
        seen = []
        real = TS.simulate
        with mock.patch.object(TS, "simulate", lambda *a, **k: seen.append(k.get("sigma")) or real(*a, **k)):
            off = odds()
            with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "DERIVED", {"team_state.SIGMA": 10.0}):
                on = odds()
        self.assertIs(seen[0], TS.SIGMA)                      # the very object
        self.assertEqual(seen[1], 10.0)
        games = TS.season_games(_U.schedule, 2025)
        r = TS.fit_ratings([g for g in games if g["week"] < 7], TS.preseason_prior(_U.schedule, 2025))
        plain = real(games, 7, r, sims=80, seed=2025 * 100 + 7)["teams"]
        self.assertEqual(off, [round(plain[t]["playoff_prob"], 4) for t in TS.TEAMS])   # off: as before the switch
        self.assertNotEqual(on, off)                          # on: the odds move

    def test_cached_states_key_on_the_switch(self):
        off = TS._cache_key(2000)
        self.assertEqual(off, "-".join(str(x) for x in (2000, TS.HFA, TS.SIGMA, TS.LAMBDA, TS.PRIOR_KEEP, TS.BLEND,
                                                         TS.MARGIN_CAP, TS.TAU, TS.TAU_EARLY, 2)))
        with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "DERIVED", {"team_state.SIGMA": 10.0}):
            self.assertNotEqual(TS._cache_key(2000), off)
            self.assertIn("10.0", TS._cache_key(2000))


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
