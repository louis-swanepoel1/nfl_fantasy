"""derived_keyrole: the key-role constants' one switch (reports/research_key_role.md).

The tree has the switch on from 29 Dec 2026, serving only the two returns gates (owner, job 5: "Just these two
(Recommended)"); `test_switch_is_on_serving_only_the_two_gates` pins it. Off (patched): get() hands back today's very
object and every wired reader gives the same output as the code before the switch (get replaced by the identity). On:
each wired value moves its reader on a synthetic case; removing a wrap fails `test_on_moves_each_wired_reader`. The lam
in data/returns_params.json must be write_lam.py's fit on the committed event pack (`Lam`). Standard library only
(numpy hidden)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

sys.path.insert(0, str(ROOT / "tests"))

import derived_keyrole as DK  # noqa: E402
import fixtures  # noqa: E402
import model  # noqa: E402
import returns as R  # noqa: E402
import spikes  # noqa: E402

_CTX = []


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def _weights():
    """The role window's weights of a four-game receiver (group B: model.SHARE_WEIGHTS)."""
    if not _CTX:
        _CTX.append(model.Ctx(fixtures.inputs()))
    r = model.role(_CTX[0].cur, fixtures.GSIS["1"], "Ace Alpha", "AAA")
    return [r["weights"], round(r["share"], 9)]


def _team_base():
    """A team's recent carries, six games played (group B: model.TEAM_WINDOW)."""
    d = SimpleNamespace(team={("A", w): {"car": 10.0 * w, "att": 30.0 + w} for w in range(1, 7)})
    return [model.recent_team(d, "A", 7, "car"), model.recent_team(d, "A", 7, "att")]


def _nudge():
    """A soft defence, one game played: the nudge over today's cap (group B: rule 1's matchup cap)."""
    m = model.Matchups.__new__(model.Matchups)
    m.allowed = {("OPP", "WR"): {1: 20.0}, ("AVG", "WR"): {1: 10.0}}
    m.played, m._avg = {"OPP": {1}, "AVG": {1}}, {}
    return m.factor("OPP", "WR")


def _depth_flag():
    """A 3.5-point favourite: under today's 7, over the derived cut (group C: rule 2's depth flag)."""
    return model.volume_risk_spread(3.5)


def _team(backs, weeks, receivers=()):
    """A synthetic season: backs {gsis: (name, {week: carries of 20})}, receivers {gsis: (name, {week: targets of 30})}."""
    d = SimpleNamespace(team={("A", w): {"car": 20.0, "tgt": 30.0} for w in weeks}, by_team_week={}, rows={}, snap={},
                        _core={}, week=max(weeks) + 1)
    for kind, pos, group in (("carries", "RB", backs), ("targets", "WR", dict(receivers))):
        for g, (name, per) in group.items():
            for w, n in per.items():
                row = {"player_id": g, "player_display_name": name, "position": pos, "team": "A", "carries": 0, "targets": 0, kind: n}
                d.by_team_week.setdefault(("A", w), []).append(row)
                d.rows.setdefault(g, {})[w] = row
    return d


def _noise(star_carries, shares):
    """Rule 3 for a back whose team-mate 'Star' played Weeks 1-4 and missed Week 5: which of his games are noise."""
    d = _team({"st": ("Star", {w: star_carries for w in range(1, 5)}), "me": ("Me", {w: 20 * x for w, x in zip(range(1, 6), shares)})}, range(1, 6))
    games = [{"row": {"position": "RB"}, "healthy": True, "team_att": 30.0, "team": "A", "week": w, "carry_share": x}
             for w, x in zip(range(1, 6), shares)]
    model._mark_noise(d, games, "me", "A", 6, set())
    return [bool(g["noise"]) for g in games]


def _jump():
    """His carry share rose 0.15 with the lead back out: over today's 0.10, under the derived jump."""
    return _noise(10, [0.20, 0.20, 0.20, 0.20, 0.35])


def _rank():
    """The absent back's usual share (0.30) is 0.75 of his own (0.40): under today's 0.9, over the derived ratio."""
    return _noise(6, [0.40, 0.40, 0.40, 0.40, 0.75])


def _core_backs():
    """Two backs with four games each, one at half the carries, one at a fifth (group C: model.RB_CORE_SHARE)."""
    d = _team({"y": ("Y", {w: 10 for w in range(1, 5)}), "x": ("X", {w: 4 for w in range(1, 5)})}, range(1, 5))
    return sorted(model.core_backs(d, "A", 5).values())


def _core_receivers():
    """A receiver with a fifth of the targets in exactly three games (group C: model.CORE_MIN_GAMES)."""
    d = _team({}, range(1, 4), receivers={"r": ("R", {w: 6 for w in range(1, 4)})})
    return sorted(model.core_receivers(d, "A", 4).values())


def _games(snaps, shares, key="share"):
    return [{"played": True, "healthy": True, "snap": s, key: x} for s, x in zip(snaps, shares)]


def _snap(pos="WR"):
    """Last game's snap share 0.05 over the three before: under today's 0.15, over the derived cut."""
    c = {"pos": pos, "games": _games([0.60, 0.55, 0.55, 0.55], [0.10] * 4, "carry_share" if pos == "RB" else "share")}
    return [t["code"] for t in spikes.triggers(c)]


def _usage(pos):
    """Share of his last two games 0.05 over the earlier ones: under today's step at every position."""
    c = {"pos": pos, "games": _games([0.45] + [0.5] * 5, [0.25, 0.25, 0.20, 0.20, 0.20, 0.20], "carry_share" if pos == "RB" else "share")}
    return [t["code"] for t in spikes.triggers(c)]


def _lead(pos):
    """An absent player whose pre-absence share sits between the derived lead bar and today's."""
    share = {"RB": 0.20, "WR": 0.12, "TE": 0.08}[pos]
    k = R.opp(pos)
    return R.is_first_choice(pos, {"games": 3, k: share}, {f"with_{k}": None})


def _inflated(pos):
    """A fill-in whose share rose by less than today's bar and more than the derived one."""
    gain = {"RB": 0.05, "WR": 0.03, "TE": 0.03}[pos]
    k = R.opp(pos)
    return R.is_inflated(pos, {f"with_{k}": 0.10, f"during_{k}": 0.10 + gain})


READERS = {   # wired name -> the synthetic readings its wrap decides
    "spikes.SNAP_STEP": [lambda: _snap("WR"), lambda: _snap("RB"), lambda: _snap("TE")],
    "spikes.SHARE_STEP": [lambda: _usage("RB"), lambda: _usage("WR"), lambda: _usage("TE")],
    "returns.LEAD": [lambda: _lead("RB"), lambda: _lead("WR"), lambda: _lead("TE")],
    "returns.INFLATED": [lambda: _inflated("RB"), lambda: _inflated("WR"), lambda: _inflated("TE")],
    "model.SHARE_WEIGHTS": [_weights],
    "model.TEAM_WINDOW": [_team_base],
    "rule1.MATCHUP_CAP": [_nudge],
    "model.BIG_FAVOURITE": [_depth_flag],
    "model.RB_CORE_SHARE": [_core_backs],
    "model.CORE_MIN_GAMES": [_core_receivers],
    "model.RANK_RATIO": [_rank],
    "model.RB_INFLATED_JUMP": [_jump],
}
TODAY = {"spikes.SNAP_STEP": lambda: spikes.SNAP_STEP, "spikes.SHARE_STEP": lambda: spikes.SHARE_STEP,
         "returns.LEAD": lambda: R.LEAD, "returns.INFLATED": lambda: R.INFLATED,
         "model.SHARE_WEIGHTS": lambda: model.SHARE_WEIGHTS, "model.TEAM_WINDOW": lambda: model.TEAM_WINDOW,
         "rule1.MATCHUP_CAP": lambda: model.MATCHUP_CAP, "model.BIG_FAVOURITE": lambda: model.BIG_FAVOURITE,
         "model.RB_CORE_SHARE": lambda: model.RB_CORE_SHARE, "model.CORE_MIN_GAMES": lambda: model.CORE_MIN_GAMES,
         "model.RANK_RATIO": lambda: model.RANK_RATIO, "model.RB_INFLATED_JUMP": lambda: model.RB_INFLATED_JUMP}


def _read():
    return {n: [f() for f in fs] for n, fs in READERS.items()}


class Tree(unittest.TestCase):
    def test_switch_is_on_serving_only_the_two_gates(self):
        """Owner, 29 Dec 2026 (job 5): "Just these two (Recommended)": on, serving returns.LEAD and returns.INFLATED."""
        self.assertIs(DK.ON, True)
        self.assertEqual(DK.SERVED, ("returns.LEAD", "returns.INFLATED"))
        self.assertEqual(DK.state(), repr(sorted((n, DK.DERIVED[n]) for n in DK.SERVED)))
        self.assertEqual(DK.get("returns.LEAD", R.LEAD), {"RB": 0.10, "WR": 0.10, "TE": 0.04})
        self.assertEqual(DK.get("returns.INFLATED", R.INFLATED), {"RB": 0.0125, "WR": 0.00625, "TE": 0.0125})


class Lam(unittest.TestCase):
    @needs_assets("data/returns_params.json")
    def test_file_lam_is_the_fit_on_the_committed_pack(self):
        """data/returns_params.json 'lam' = returns_fit.fit_lam on the events the two gates choose (write_lam.py), at
        the file's own current season and before week: a stale file or pack fails here."""
        import json
        sys.path.insert(0, str(ROOT / "scripts" / "dev" / "keyrole"))
        import write_lam
        params = json.loads((ROOT / "data" / "returns_params.json").read_text())
        self.assertEqual(params["lam"], write_lam.fit(params=params))
        text = (ROOT / "data" / "returns_params.json").read_text()
        self.assertEqual(write_lam.replaced(text, params["lam"]), text)


@mock.patch.object(DK, "ON", False)
class Off(unittest.TestCase):
    def test_off_state_is_empty(self):
        self.assertEqual(DK.state(), "")

    def test_off_returns_the_very_object(self):
        for name, today in TODAY.items():
            self.assertIs(DK.get(name, today()), today())
        marker = object()
        self.assertIs(DK.get("no.such.name", marker), marker)

    def test_off_is_identical_to_no_switch(self):
        with mock.patch.object(DK, "get", lambda name, today: today):
            plain = _read()
        self.assertEqual(_read(), plain)
        self.assertEqual(plain["spikes.SNAP_STEP"], [[], [], []])
        self.assertEqual(plain["spikes.SHARE_STEP"], [[], [], []])
        self.assertEqual(plain["returns.LEAD"], [False] * 3)
        self.assertEqual(plain["returns.INFLATED"], [False] * 3)
        self.assertEqual(plain["model.SHARE_WEIGHTS"][0][0], [4, 3 * model.NOISE_WEIGHT, 2, 1])
        self.assertEqual(plain["model.TEAM_WINDOW"], [[40.0, 34.0]])
        self.assertEqual(plain["rule1.MATCHUP_CAP"], [1.1])
        self.assertEqual(plain["model.BIG_FAVOURITE"], [False])
        self.assertEqual(plain["model.RB_CORE_SHARE"], [["Y"]])
        self.assertEqual(plain["model.CORE_MIN_GAMES"], [["R"]])
        self.assertEqual(plain["model.RANK_RATIO"], [[False] * 5])
        self.assertEqual(plain["model.RB_INFLATED_JUMP"], [[False] * 4 + [True]])

    def test_todays_depth_flag_cut_is_the_old_comparison(self):
        # the old line: spread is None or spread < BIG_FAVOURITE -> no flag
        for spread in (None, -3.0, 0.0, 6.5, 7.0, 7.5, 14.0):
            self.assertIs(model.volume_risk_spread(spread), not (spread is None or spread < model.BIG_FAVOURITE))

    def test_todays_cap_is_the_old_literal_to_the_bit(self):
        self.assertEqual((1 - model.MATCHUP_CAP, 1 + model.MATCHUP_CAP), (0.9, 1.1))
        self.assertIs(model.share_weights(), model.SHARE_WEIGHTS)
        self.assertEqual((model.team_window(), model.matchup_cap()), (5, 0.10))

    def test_no_bare_reader_is_left_in_model(self):
        src = (ROOT / "scripts" / "model.py").read_text()
        for bare in ("[:TEAM_WINDOW]", "zip(SHARE_WEIGHTS", "max(0.9, min(1.1", "< BIG_FAVOURITE",
                     ">= CORE_MIN_GAMES", ">= RB_CORE_SHARE", "RANK_RATIO * mine", '"carry_share", RB_INFLATED_JUMP'):
            self.assertNotIn(bare, src, f"{bare}: a reader that skips the switch")
        self.assertEqual(src.count("[:team_window()]"), 3)


class On(unittest.TestCase):
    def test_wired_names_are_derived_and_differ_from_today(self):
        for name, today in TODAY.items():
            self.assertIn(name, DK.DERIVED)
            self.assertNotEqual(DK.DERIVED[name], today())
        for name in DK.WIRED:
            self.assertIn(name, READERS)
        self.assertEqual(sorted(DK.WIRED), sorted(READERS))

    def test_on_moves_each_wired_reader(self):
        with mock.patch.object(DK, "ON", False):
            off = _read()
        for name in READERS:
            with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "DERIVED", {name: DK.DERIVED[name]}), \
                    mock.patch.object(DK, "HELD", ()):       # the wrap must reach its reader once a held name is released
                on = _read()
                self.assertNotEqual(DK.state(), "")
            for other in READERS:
                if other == name:
                    for a, b in zip(off[name], on[name]):
                        self.assertNotEqual(a, b, f"{name}: the wrap does not reach its reader")
                else:
                    self.assertEqual(off[other], on[other], f"{name} moved {other}")

    def test_on_serves_only_the_two_returns_gates(self):
        """Owner, 29 Dec 2026 (job 5): "Just these two (Recommended)". ON alone must serve returns.LEAD and
        returns.INFLATED and nothing else: group B (key_role.joint_all failed with it in), the spike cuts, the depth
        flag, group C and the unwired own_model values all keep today's value."""
        self.assertEqual(DK.SERVED, ("returns.LEAD", "returns.INFLATED"))
        self.assertEqual(sorted(DK.HELD), sorted(n for n in DK.DERIVED if n not in DK.SERVED))
        for name in ("spikes.SNAP_STEP", "spikes.SHARE_STEP", "model.BIG_FAVOURITE", "model.SHARE_WEIGHTS",
                     "model.TEAM_WINDOW", "rule1.MATCHUP_CAP", "model.RB_CORE_SHARE", "model.RANK_RATIO",
                     "model.RB_INFLATED_JUMP", "model.CORE_MIN_GAMES", "own_model.KAL_RATIOS", "own_model.USAGE_HL"):
            self.assertIn(name, DK.HELD)
        with mock.patch.object(DK, "ON", False):
            off = _read()
        with mock.patch.object(DK, "ON", True):
            on = _read()
            state = DK.state()
            for name in DK.DERIVED:
                today = object()
                if name in DK.SERVED:
                    self.assertEqual(DK.get(name, today), DK.DERIVED[name], f"{name}: the gate is off with the switch on")
                    self.assertIn(repr(name), state)
                else:
                    self.assertIs(DK.get(name, today), today, f"{name} is held but served with the switch on")
                    self.assertNotIn(repr(name), state)
            for name in DK.WIRED:
                if name in DK.SERVED:
                    self.assertNotEqual(off[name], on[name], f"{name}: the gate does not reach its reader")
                else:
                    self.assertEqual(off[name], on[name], f"{name} is held but moved with the switch on")
            self.assertEqual(R.is_first_choice("RB", {"games": 3, R.opp("RB"): 0.20}, {f"with_{R.opp('RB')}": None}), True)

    def test_on_values(self):
        with mock.patch.object(DK, "ON", True), mock.patch.object(DK, "HELD", ()):
            self.assertEqual(_snap("WR"), ["snap"])
            self.assertEqual(_usage("RB"), ["usage"])
            self.assertTrue(_lead("TE") and _inflated("WR"))
            self.assertEqual(DK.get("returns.LEAD", R.LEAD), DK.DERIVED["returns.LEAD"])
            self.assertEqual(_weights()[0], [1.0, 1.2 * model.NOISE_WEIGHT, 1.2 ** 2, 1.2 ** 3])
            self.assertEqual(_team_base(), [60.0, 36.0])
            self.assertEqual(_nudge(), 1.0)
            self.assertIs(_depth_flag(), True)
            self.assertIs(model.volume_risk_spread(0.5), False)
            self.assertEqual(_core_backs(), ["X", "Y"])
            self.assertEqual(_core_receivers(), [])
            self.assertEqual(_rank(), [False] * 4 + [True])
            self.assertEqual(_jump(), [False] * 5)

    def test_not_wired_names_have_no_reader(self):
        for name in DK.DERIVED:
            if name not in DK.WIRED:
                self.assertTrue(name.startswith("own_model."), name)
        for f in ("own_model.py", "blend_model.py"):
            self.assertNotIn("derived_keyrole", (ROOT / "scripts" / f).read_text())


if __name__ == "__main__":
    unittest.main()
