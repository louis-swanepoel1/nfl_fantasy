"""Key-teammate cut rows (scripts/dev/keyshare/rows.py): synthetic rows only, offline, standard library."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "keyshare"))
import rows as K  # noqa: E402


def row(g, pos, played=True, status=None, actual=10.0, name=None):
    return {"gsis": g, "pos": pos, "played": played, "status": status, "actual": actual, "name": name or g}


class AbsentTest(unittest.TestCase):
    def test_expected_out_lead_with_no_row_is_absent(self):
        shares = {"lead": (0.0, 0.55), "b2": (0.0, 0.30), "b3": (0.0, 0.10)}
        rs = [row("b2", "RB"), row("b3", "RB")]
        ab = K.absent_mates(rs, shares, "RB", pos_of={"lead": "RB"}, prev_ids={"lead"})
        self.assertEqual([(a["gsis"], a["cls"], a["first"]) for a in ab], [("lead", "no_row", True)])

    def test_no_row_player_who_played_for_team_is_not_absent(self):
        shares = {"lead": (0.0, 0.55)}
        ab = K.absent_mates([], shares, "RB", pos_of={"lead": "RB"}, played_ids={"lead"})
        self.assertEqual(ab, [])

    def test_out_row_and_doubtful_are_known(self):
        shares = {"a": (0.30, 0.0), "b": (0.12, 0.0)}
        rs = [row("a", "WR", played=False, status="Out"), row("b", "TE", played=False, status="Doubtful")]
        ab = K.absent_mates(rs, shares, "REC")
        self.assertEqual([(a["gsis"], a["cls"]) for a in ab], [("a", "out_row"), ("b", "out_row")])

    def test_questionable_dnp_not_known_but_in_s_any(self):
        shares = {"q": (0.25, 0.0), "o": (0.08, 0.0), "c": (0.02, 0.0)}
        rs = [row("q", "WR", played=False, status="Questionable"), row("o", "WR", played=False, status="Out"),
              row("c", "WR", actual=12.0)]
        tws, _ = K.team_week(2024, 5, "X", rs, shares, {"c": 5.0}, {"WR": 9.0})
        t = tws[0]
        self.assertEqual(t["s_known"], 0.08)
        self.assertEqual(t["s_any"], 0.25)
        self.assertEqual(t["n_absent"], 1)
        self.assertEqual({a["gsis"]: a["cls"] for a in t["absent"]}, {"q": "dnp_row", "o": "out_row"})

    def test_roster_annotation_never_changes_class(self):
        shares = {"q": (0.25, 0.0), "c": (0.02, 0.0)}
        rs = [row("q", "WR", played=False, status=None), row("c", "WR")]
        tws, _ = K.team_week(2020, 3, "X", rs, shares, {"c": 5.0}, {"WR": 9.0}, roster={"q": "RES"})
        a = tws[0]["absent"][0]
        self.assertEqual((a["cls"], a["roster"], tws[0]["s_known"]), ("dnp_row", "RES", 0.0))

    def test_share_floor_and_group(self):
        shares = {"lo": (0.04, 0.0), "rb": (0.30, 0.0)}   # a back's targets never enter REC
        rs = [row("lo", "WR", played=False, status="Out"), row("rb", "RB", played=False, status="Out")]
        self.assertEqual(K.absent_mates(rs, shares, "REC"), [])


class CandidateTest(unittest.TestCase):
    def setUp(self):
        self.shares = {"lead": (0.0, 0.60), "b2": (0.0, 0.25), "b3": (0.0, 0.08), "b4": (0.0, 0.05),
                       "b5": (0.0, 0.0)}
        self.rs = [row("lead", "RB", played=False, status="Out"), row("b2", "RB"), row("b3", "RB"),
                   row("b4", "RB"), row("b5", "RB")]
        self.our = {"b2": 12.0, "b3": 6.0, "b4": 7.0, "b5": 3.0}

    def test_absent_lead_never_takes_a_seat(self):
        ab = K.absent_mates(self.rs, self.shares, "RB")
        cs = K.candidates(self.rs, self.shares, "RB", ab, self.our)
        # seats: b2 (1), b3 (2); lead is absent, so b4 and b5 are the candidates, not b3
        self.assertEqual(sorted(c["gsis"] for c in cs), ["b4", "b5"])
        self.assertEqual({c["gsis"]: c["share_rank"] for c in cs}, {"b4": 3, "b5": 4})
        self.assertEqual([c["gsis"] for c in cs], ["b4", "b5"])        # by our number
        self.assertEqual([c["rank_by_our"] for c in cs], [1, 2])

    def test_lead_present_holds_a_seat(self):
        rs = [dict(r, played=True, status=None) if r["gsis"] == "lead" else r for r in self.rs]
        our = dict(self.our, lead=15.0)
        cs = K.candidates(rs, self.shares, "RB", K.absent_mates(rs, self.shares, "RB"), our)
        self.assertEqual(sorted(c["gsis"] for c in cs), ["b3", "b4", "b5"])

    def test_questionable_dnp_holds_a_seat(self):
        rs = [r if r["gsis"] != "lead" else dict(r, status="Questionable") for r in self.rs]
        ab = K.absent_mates(rs, self.shares, "RB")
        cs = K.candidates(rs, self.shares, "RB", ab, self.our)
        self.assertEqual(sorted(c["gsis"] for c in cs), ["b3", "b4", "b5"])

    def test_no_number_or_did_not_play_dropped(self):
        rs = self.rs + [row("b6", "RB", played=False), row("b7", "RB")]
        cs = K.candidates(rs, self.shares, "RB", K.absent_mates(rs, self.shares, "RB"), self.our)
        self.assertNotIn("b6", [c["gsis"] for c in cs])   # did not play
        self.assertNotIn("b7", [c["gsis"] for c in cs])   # no champ number

    def test_top_n_three_recut(self):
        ab = K.absent_mates(self.rs, self.shares, "RB")
        cs3 = K.candidates(self.rs, self.shares, "RB", ab, self.our, top_n=3)
        self.assertEqual([c["gsis"] for c in cs3], ["b5"])

    def test_breaking_top2_rule_fails(self):
        """Deliberately breaking the rule (the absent lead allowed a seat) must change the answer."""
        ab = K.absent_mates(self.rs, self.shares, "RB")
        broken = [dict(a, cls="dnp_row") for a in ab]      # lead no longer treated as known out
        good = sorted(c["gsis"] for c in K.candidates(self.rs, self.shares, "RB", ab, self.our))
        bad = sorted(c["gsis"] for c in K.candidates(self.rs, self.shares, "RB", broken, self.our))
        self.assertNotEqual(good, bad)


class HitBarTest(unittest.TestCase):
    def test_bars_use_24th_and_12th(self):
        rs = ([row(f"r{i}", "RB", actual=float(i)) for i in range(1, 31)]
              + [row(f"w{i}", "WR", actual=float(i)) for i in range(1, 41)]
              + [row(f"t{i}", "TE", actual=float(i)) for i in range(1, 21)]
              + [row("n", "RB", actual=None), row("q", "QB", actual=99.0)])
        self.assertEqual(K.hit_bars(rs), {"RB": 7.0, "WR": 17.0, "TE": 9.0})

    def test_bar_none_when_too_few(self):
        self.assertEqual(K.hit_bars([row("t", "TE", actual=5.0)])["TE"], None)

    def test_hit_flag(self):
        shares = {"a": (0.30, 0.0), "b": (0.20, 0.0), "c": (0.10, 0.0), "d": (0.0, 0.0)}
        rs = [row("a", "WR"), row("b", "WR"), row("c", "TE", actual=9.0), row("d", "WR", actual=8.9)]
        _, cs = K.team_week(2023, 3, "X", rs, shares, {"c": 4.0, "d": 4.0}, {"WR": 9.0, "TE": 9.0})
        self.assertEqual({c["gsis"]: c["hit"] for c in cs}, {"c": 1, "d": 0})


if __name__ == "__main__":
    unittest.main()
