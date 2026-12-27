"""Waiver tiers, weeks in my lineup and good stashes (owner, 16 Dec 2026: "can't be go for it when they wouldn't
start for me. Then they're just the top add. Triage it, best add, go for it, all in ... a small bar with blocks and
coloured green if he'd play that week for me ... Good stash should also be a category ... max 5 good stashes").
Offline, synthetic."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import go_for_it as G  # noqa: E402
import good_stash as S  # noqa: E402
import waivers  # noqa: E402

LEAGUE = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"] + ["BN"] * 4
PRICES = {"RB": {"median": 20, "bid": 37, "chase": 50, "n": 40, "basis": "first"},
          "WR/TE": {"median": 7, "bid": 14, "chase": 25, "n": 70, "basis": "first"}}


def pool(pos, n, top=30.0):
    return [(f"{pos}{i}", pos, top - i * 0.5) for i in range(1, n + 1)]


def imp(cls, weeks, suggested=7, value=12.0):
    return {"class": cls, "suggested": suggested, "value_dollars": value, "verdict": "bid to win",
            "why": f"x. Worth ${value:.0f} · market $6 · bid ${suggested} (over 75% of similar wins).",
            "weeks": [{"week": w, "starts": s} for w, s in weeks]}


class Tiers(unittest.TestCase):
    def run_rows(self, rows, market=None):
        vals = pool("RB", 30) + pool("WR", 40)
        mv = {pid: {"value": v} for pid, _, v in vals}
        sps = {pid: {"position": pos, "team": "MIA"} for pid, pos, _ in vals}
        ctx = SimpleNamespace(matrix_values=mv, live_values=lambda pid, team: (mv.get(pid), mv.get(pid), None))
        inp = SimpleNamespace(league={"roster_positions": LEAGUE, "settings": {"playoff_week_start": 15,
                                                                             "playoff_teams": 6}},
                              waiver={"history": []}, sleeper_players=sps, season=2026, week=15, warnings=[])
        cands = [{"id": r["player_id"], "name": r["player_id"], "pos": "RB", "team": "MIA", "games": [],
                  "mates_out": [], "availability": {"status": "waivers"}, "week": 15} for r in rows]
        with mock.patch.object(waivers, "go_for_it_history", return_value=({}, PRICES)), \
                mock.patch.object(waivers, "go_for_it_market", return_value=market or {}):
            out = waivers.go_for_it_rows(ctx, inp, cands, rows, 200.0, 12)
        return out, {r["player_id"]: r for r in rows}

    def test_a_go_for_it_candidate_who_wouldnt_start_for_me_is_a_best_add(self):
        rows = [{"player_id": "RB3", "importance": imp("bench", [(15, False), (16, False), (17, False)]),
                 "bid": {"suggested": 2}},
                {"player_id": "RB4", "importance": imp("starter now", [(15, True), (16, False), (17, True)]),
                 "bid": {"suggested": 7}}]
        out, by = self.run_rows(rows)
        self.assertEqual([g["player_id"] for g in out], ["RB4"])
        self.assertEqual(by["RB3"]["tier"], "best_add")
        self.assertNotIn("go_for_it", by["RB3"])
        self.assertEqual(by["RB3"]["bid"]["suggested"], 2)               # his bid untouched
        self.assertEqual(by["RB4"]["tier"], "go_for_it")
        self.assertEqual(by["RB4"]["bid"]["suggested"], 37)               # the price to win, as before
        for g in out:
            self.assertNotIn("wouldn't start", g["bid_text"])

    def test_a_later_starter_is_go_for_it_on_his_ordinary_bid(self):
        rows = [{"player_id": "RB4", "importance": imp("starter soon", [(15, False), (16, True), (17, True)]),
                 "bid": {"suggested": 7}}]
        out, by = self.run_rows(rows)
        self.assertEqual(out[0]["bid_text"], "Starts for you from Week 16; bid $7")
        self.assertEqual(by["RB4"]["bid"]["suggested"], 7)                # never raised for a later week
        self.assertEqual(by["RB4"]["tier"], "go_for_it")

    def test_tiers_are_exclusive_and_no_tier_comes_from_a_price(self):
        # Owner, 16 Dec 2026: "Name it, show the record (Recommended)": the price-based all_in tier is gone; a Go for
        # it row whose price to win and "if others chase" pass the All in record's mark stays go_for_it.
        rec = {"n": 5, "m": 1, "since": 2023, "over": 40}
        rows = [{"player_id": "RB3", "importance": imp("bench", [(15, False)]), "bid": {"suggested": 1}},
                {"player_id": "RB4", "importance": imp("starter now", [(15, True)]), "bid": {"suggested": 7}}]
        out, by = self.run_rows(rows, {"all_in": rec})
        self.assertGreater(max(PRICES["RB"]["bid"], PRICES["RB"]["chase"]), rec["over"])
        self.assertEqual(by["RB4"]["tier"], "go_for_it")
        self.assertEqual(out[0]["tier"], "go_for_it")
        self.assertIsNotNone(out[0]["all_in"])                            # the All in? record stays
        self.assertEqual(by["RB3"]["tier"], "best_add")
        self.assertEqual(G.TIERS, ("best_add", "go_for_it"))
        for r in by.values():
            self.assertIn(r["tier"], G.TIERS)

    def test_weeks_in_lineup_is_rule_8s_test(self):
        i = imp("starter soon", [(16, True), (17, False)])
        got = waivers.weeks_in_lineup(i, 15, 17)
        self.assertEqual(got, [{"week": 15, "in": False}, {"week": 16, "in": True}, {"week": 17, "in": False}])
        self.assertEqual(waivers.weeks_in_lineup({"class": "starter now"}, 15, 16),
                         [{"week": 15, "in": True}, {"week": 16, "in": False}])
        self.assertEqual(waivers.weeks_in_lineup(None, 16, 17), [{"week": 16, "in": False}, {"week": 17, "in": False}])
        rows = [{"player_id": "RB4", "importance": i, "bid": {"suggested": 7}}]
        out, by = self.run_rows(rows)
        self.assertEqual(by["RB4"]["weeks_in_lineup"], got)
        self.assertEqual(out[0]["weeks_in_lineup"], got)

    def test_last_week_from_settings(self):
        inp = SimpleNamespace(league={"settings": {"playoff_week_start": 15, "playoff_teams": 6}})
        self.assertEqual(waivers.last_week(inp), 17)
        inp = SimpleNamespace(league={"settings": {"playoff_week_start": 14, "playoff_teams": 4}})
        self.assertEqual(waivers.last_week(inp), 15)
        self.assertEqual(waivers.last_week(SimpleNamespace(league={})), 17)


def P(pid, pos, team, dc_pos, order, name=None):
    return {"id": pid, "name": name or f"First {pid}", "pos": pos, "team": team, "dc_pos": dc_pos, "dc_order": order}


COUNTS = G.starter_counts(LEAGUE, 12)
MISS = {"RB": 0.08, "WR": 0.08, "TE": 0.08}


def values(extra=None):
    v = {}
    for pos, n, top in (("RB", 30, 22.0), ("WR", 40, 20.0), ("TE", 14, 14.0)):
        for i in range(1, n + 1):
            v[f"x{pos}{i}"] = {"value": top - i * 0.4, "healthy": top - i * 0.4, "p_play": 1.0}
    v.update(extra or {})
    return v


class Stashes(unittest.TestCase):
    def league(self, n_teams=7, share=0.6):
        players, shares, vals = [], {}, {}
        for i in range(n_teams):
            t = f"T{i}"
            lead, back = P(f"L{i}", "RB", t, "RB", 1, f"Lead Back{i}"), P(f"B{i}", "RB", t, "RB", 2)
            third = P(f"C{i}", "RB", t, "RB", 3)
            players += [lead, back, third]
            shares[t] = {lead["id"]: (0.05, share), back["id"]: (0.02, 0.2), third["id"]: (0.0, 0.05)}
            vals[lead["id"]] = {"value": 25.0 + i, "healthy": 25.0 + i, "p_play": 1.0}
            vals[back["id"]] = {"value": 6.0, "healthy": 6.0, "p_play": 1.0}
            vals[third["id"]] = {"value": 2.0, "healthy": 2.0, "p_play": 1.0}
        for k in values():
            players.append({"id": k, "name": k, "pos": k[1:3], "team": "ZZ", "dc_pos": None, "dc_order": None})
        return players, shares, values(vals)

    def test_caps_at_five_ranked_by_if_starter_times_miss(self):
        players, shares, vals = self.league()
        rows = S.find(players, shares, vals, COUNTS, set(), MISS)
        self.assertEqual(len(rows), S.MAX_ROWS)
        self.assertEqual([r["id"] for r in rows], ["B6", "B5", "B4", "B3", "B2"])
        r = rows[0]
        # the fallback reads the derived RB share, 0.99 (owner, 23 Dec 2026: "Switch on"): 0.99 x 31
        self.assertEqual((r["behind"], r["pos"], r["team"], r["if_starter"]), ("Back6", "RB", "T6", 30.7))
        self.assertEqual(r["reason"], "Back6's backup, if he sits")      # the number is the row's own (owner, 24 Dec)
        self.assertLessEqual(max(len(x["reason"]) for x in rows), 140)

    def test_the_lead_is_named_by_short_names_and_the_number_stated_once(self):
        """Good stashes' line (owner, 24 Dec 2026): "<Lead>'s backup, if he sits", the number only as the row's big
        number; the lead named by suggestions.short_names over the card's names, so a stash who shares his lead's
        surname never reads as his own backup, two leads sharing a surname are told apart, and a suffix ("Jr.")
        is no surname. Synthetic rows; break: name the lead by last name alone and this fails."""
        rows = S.name_leads([
            {"name": "Brian Robinson Jr.", "_lead": "Bijan Robinson"},       # stash and lead share the surname
            {"name": "Kenneth Walker III", "_lead": "Malik Washington"},     # two leads share a surname
            {"name": "Tyler Allgeier", "_lead": "Parker Washington"},
            {"name": "Zach Charbonnet", "_lead": "Travis Etienne Jr."},      # a suffix: "Etienne"
            {"name": "Odd One", "_lead": None}])
        self.assertEqual([r["behind"] for r in rows],
                         ["Bijan Robinson", "Malik Washington", "Parker Washington", "Etienne", "the starter"])
        self.assertEqual(rows[0]["reason"], "Bijan Robinson's backup, if he sits")
        self.assertEqual(rows[3]["reason"], "Etienne's backup, if he sits")
        for r in rows:
            self.assertNotIn("_lead", r)
            self.assertNotRegex(r["reason"], r"\d")                         # no number in the line
            self.assertLessEqual(len(r["reason"]), S.SAY_MAX)
        one = S.name_leads([{"name": "Zach Charbonnet", "_lead": "Kenneth Walker III"}])[0]
        self.assertEqual(one["reason"], "Walker's backup, if he sits")

    def test_wr_and_te_read_their_own_derived_share(self):
        """The fallback 'if he sits' by position (derived_r6 INHERIT on: WR 0.64, TE 0.33; off: today's 0.7), and the
        warning's words follow it. Break: read the RB share at every position and this fails."""
        import derived_r6
        players = [P("LW", "WR", "TW", "LWR", 1, "Lead Wide"), P("BW", "WR", "TW", "LWR", 2),
                   P("LT", "TE", "TT", "TE", 1, "Lead Tight"), P("BT", "TE", "TT", "TE", 2)]
        shares = {"TW": {"LW": (0.30, 0.0), "BW": (0.05, 0.0)}, "TT": {"LT": (0.25, 0.0), "BT": (0.03, 0.0)}}
        vals = {"LW": {"value": 20.0, "healthy": 20.0, "p_play": 1.0}, "BW": {"value": 3.0, "healthy": 3.0, "p_play": 1.0},
                "LT": {"value": 32.0, "healthy": 32.0, "p_play": 1.0}, "BT": {"value": 2.0, "healthy": 2.0, "p_play": 1.0}}
        for k in values():
            players.append({"id": k, "name": k, "pos": k[1:3], "team": "ZZ", "dc_pos": None, "dc_order": None})
        rows = {r["id"]: r for r in S.find(players, shares, values(vals), COUNTS, set(), MISS)}
        self.assertEqual((rows["BW"]["behind"], rows["BW"]["if_starter"]), ("Wide", 12.8))       # 0.64 x 20
        self.assertEqual((rows["BT"]["behind"], rows["BT"]["if_starter"]), ("Tight", 10.6))      # 0.33 x 32
        self.assertEqual(S.inherit_words(), "RB 99%, WR 64%, TE 33%")
        with mock.patch.object(derived_r6, "ON", frozenset()):
            rows = {r["id"]: r for r in S.find(players, shares, values(vals), COUNTS, set(), MISS)}
            self.assertEqual((rows["BW"]["if_starter"], rows["BT"]["if_starter"]), (14.0, 22.4))  # today's 0.7
            self.assertEqual(S.inherit_words(), "0.7")

    def test_rostered_players_are_never_stashes(self):
        players, shares, vals = self.league(3)
        rows = S.find(players, shares, vals, COUNTS, {"B0", "B2"}, MISS)
        self.assertEqual([r["id"] for r in rows], ["B1"])

    def test_the_share_bar(self):
        """Break: drop the share bar (KEY_SHARE) and a 30% back's backup becomes a stash; this fails."""
        players, shares, vals = self.league(3, share=0.30)
        self.assertEqual(S.find(players, shares, vals, COUNTS, set(), MISS), [])
        players, shares, vals = self.league(3, share=0.40)
        self.assertEqual(len(S.find(players, shares, vals, COUNTS, set(), MISS)), 3)

    def test_only_the_direct_backup(self):
        players, shares, vals = self.league(1)
        ids = [r["id"] for r in S.find(players, shares, vals, COUNTS, set(), MISS)]
        self.assertEqual(ids, ["B0"])                                     # never the third back
        lead = P("W1", "WR", "T9", "LWR", 1)
        self.assertTrue(S.is_backup(lead, P("W2", "WR", "T9", "LWR", 2)))
        self.assertFalse(S.is_backup(lead, P("W3", "WR", "T9", "RWR", 2)))   # another receiver spot
        self.assertFalse(S.is_backup(lead, P("W4", "WR", "T8", "LWR", 2)))   # another team
        self.assertFalse(S.is_backup(lead, P("T1", "TE", "T9", "LWR", 2)))   # another position
        self.assertFalse(S.is_backup(lead, P("W5", "WR", "T9", "LWR", None)))  # no depth order
        bare = {**lead, "dc_pos": None}
        self.assertTrue(S.is_backup(bare, P("W6", "WR", "T9", None, 2)))

    def test_he_must_rank_a_starter_with_the_job(self):
        players, shares, vals = self.league(1)
        vals["L0"] = {"value": 8.0, "healthy": 8.0, "p_play": 1.0}       # 0.7 x 8 = 5.6: far outside RB24
        self.assertEqual(S.find(players, shares, vals, COUNTS, set(), MISS), [])

    def test_a_lead_already_out_is_no_stash_and_doubt_raises_the_chance(self):
        players, shares, vals = self.league(2)
        vals["L1"] = {**vals["L1"], "p_play": 0.0}
        self.assertEqual([r["id"] for r in S.find(players, shares, vals, COUNTS, set(), MISS)], ["B0"])
        players, shares, vals = self.league(2)
        vals["L0"] = {**vals["L0"], "p_play": 0.6}
        rows = S.find(players, shares, vals, COUNTS, set(), MISS)
        self.assertEqual(rows[0]["id"], "B0")
        self.assertEqual(rows[0]["miss"], 0.4)

    def test_the_lead_sitting_never_lowers_his_number(self):
        """Review, 16 Dec 2026: 0.7 x the lead's healthy number can fall under the backup's own number (a committee
        back); "if he sits" is then his own number. Break: drop the floor and this row reads 8.4 and goes."""
        players, shares, vals = self.league(1)
        vals["L0"] = {"value": 12.0, "healthy": 12.0, "p_play": 1.0}
        vals["B0"] = {"value": 20.0, "healthy": 20.0, "p_play": 1.0}
        rows = S.find(players, shares, vals, COUNTS, set(), MISS)
        self.assertEqual([(r["id"], r["if_starter"]) for r in rows], [("B0", 20.0)])

    def test_backup_by_recent_usage_over_the_depth_chart(self):
        """Owner, 16 Dec 2026: a depth-chart RB3 who out-carried the RB2 over the last 4 is the backup. Break: pick
        by depth order alone and B0 (RB2) is listed; this fails."""
        players, shares, vals = self.league(1)
        vals["C0"] = {"value": 6.0, "healthy": 6.0, "p_play": 1.0}
        by = {p["id"]: p for p in players}
        by["B0"]["usage"] = {"car": 12, "tgt": 3, "snap": 0.2}
        by["C0"]["usage"] = {"car": 30, "tgt": 5, "snap": 0.3}
        self.assertEqual([r["id"] for r in S.find(players, shares, vals, COUNTS, set(), MISS)], ["C0"])
        self.assertEqual(S.backup(by["L0"], players, shares, vals)["id"], "C0")
        # the usage pick rostered: no stash (never falls through to the depth chart's man)
        self.assertEqual(S.find(players, shares, vals, COUNTS, {"C0"}, MISS), [])

    def test_missing_usage_falls_back_to_the_depth_chart(self):
        players, shares, vals = self.league(1)
        by = {p["id"]: p for p in players}
        self.assertEqual(S.backup(by["L0"], players, shares, vals)["id"], "B0")      # no usage at all
        by["B0"]["usage"] = by["C0"]["usage"] = {"car": 0, "tgt": 0, "snap": None}
        self.assertEqual(S.backup(by["L0"], players, shares, vals)["id"], "B0")      # nil usage reads as none

    def test_usage_ties_break_on_depth_then_id_and_wr_reads_targets(self):
        players, shares, vals = self.league(1)
        by = {p["id"]: p for p in players}
        by["B0"]["usage"] = by["C0"]["usage"] = {"car": 10, "tgt": 2, "snap": 0.25}
        for order in (players, list(reversed(players))):
            self.assertEqual(S.backup(by["L0"], order, shares, vals)["id"], "B0")
        lead = P("W1", "WR", "T9", "LWR", 1)
        a, b = P("W2", "WR", "T9", "LWR", 2), P("W3", "WR", "T9", "RWR", 3)
        a["usage"], b["usage"] = {"car": 9, "tgt": 4, "snap": 0.5}, {"car": 0, "tgt": 11, "snap": 0.4}
        sh = {"T9": {"W1": (0.3, 0.0)}}
        self.assertEqual(S.backup(lead, [lead, a, b], sh, {})["id"], "W3")          # targets, not carries
        b["usage"] = {"car": 0, "tgt": 4, "snap": 0.6}
        self.assertEqual(S.backup(lead, [lead, a, b], sh, {})["id"], "W2")          # level targets: the chart stays
        del a["dc_order"]
        self.assertEqual(S.backup(lead, [lead, a, b], sh, {})["id"], "W3")          # no chart man: snap share

    def test_ruled_out_or_key_role_teammates_are_skipped(self):
        players, shares, vals = self.league(1)
        by = {p["id"]: p for p in players}
        by["B0"]["usage"] = {"car": 30, "tgt": 5, "snap": 0.4}
        by["C0"]["usage"] = {"car": 8, "tgt": 1, "snap": 0.1}
        vals["C0"] = {"value": 6.0, "healthy": 6.0, "p_play": 1.0}
        by["B0"]["out"] = True
        self.assertEqual(S.backup(by["L0"], players, shares, vals)["id"], "C0")      # Sleeper status out
        by["B0"]["out"] = False
        vals["B0"] = {**vals["B0"], "p_play": 0.0}
        self.assertEqual(S.backup(by["L0"], players, shares, vals)["id"], "C0")      # chance 0
        vals["B0"] = {**vals["B0"], "p_play": 1.0}
        shares["T0"]["B0"] = (0.02, 0.45)
        self.assertEqual(S.backup(by["L0"], players, shares, vals)["id"], "C0")      # a lead himself
        by["C0"]["out"] = True
        by["B0"]["out"] = True
        self.assertIsNone(S.backup(by["L0"], players, shares, vals))

    def test_stash_usage_reads_the_last_four_team_games(self):
        def row(g, name, w, car, tgt):
            return {"player_id": g, "player_display_name": name, "week": w, "carries": car, "targets": tgt}
        team = {("TB", w): {"tgt": 30, "car": 25} for w in (1, 2, 3, 4, 5, 6) if w != 4}   # week 4 a bye
        btw = {("TB", w): [row("g1", "Sean Back", w, 5, 1), row("g2", "Josh Back", w, 2, 1)] for w in (1, 2, 3, 5, 6)}
        btw[("TB", 6)].append(row("g3", "New Guy", 6, 3, 0))
        snap = {("seanback", "TB", w): 0.4 for w in (2, 3, 5, 6)}
        snap.update({("joshback", "TB", 6): 0.2})
        d = SimpleNamespace(team=team, by_team_week=btw, snap=snap)
        u = waivers.stash_usage(d, "TB", 7)                       # weeks 6, 5, 3, 2
        self.assertEqual(u["g1"], {"car": 20.0, "tgt": 4.0, "snap": 0.4})
        self.assertEqual(u["g2"], {"car": 8.0, "tgt": 4.0, "snap": 0.05})
        self.assertEqual(u["g3"]["car"], 3.0)
        self.assertIsNone(waivers.stash_usage(SimpleNamespace(team=team, by_team_week=btw, snap={}), "TB", 7)["g1"]["snap"])

    def test_with_without_sits_value_wins_where_it_ran(self):
        players, shares, vals = self.league(1)
        rows = S.find(players, shares, vals, COUNTS, set(), MISS, sits={("B0", "L0"): 16.4})
        self.assertEqual(rows[0]["if_starter"], 16.4)
        # the floor at his own number and the starter cut still apply to the sits value
        vals["B0"] = {"value": 17.0, "healthy": 17.0, "p_play": 1.0}
        rows = S.find(players, shares, vals, COUNTS, set(), MISS, sits={("B0", "L0"): 16.4})
        self.assertEqual(rows[0]["if_starter"], 17.0)
        players, shares, vals = self.league(1)
        self.assertEqual(S.find(players, shares, vals, COUNTS, set(), MISS, sits={("B0", "L0"): 3.0}), [])

    def test_sits_used_when_present_else_the_07_fallback(self):
        """Break: ignore sits (always the fallback x lead) and B0 reads 24.8 not 19.0; break the fallback and B1
        goes. The fallback is the derived RB share, 0.99 (owner, 23 Dec 2026; 0.7 with derived_r6 off)."""
        players, shares, vals = self.league(2)
        rows = {r["id"]: r["if_starter"] for r in S.find(players, shares, vals, COUNTS, set(), MISS,
                                                         sits={("B0", "L0"): 19.0})}
        self.assertEqual(rows, {"B0": 19.0, "B1": round(0.99 * 26.0, 1)})
        with mock.patch.object(S.derived_r6, "ON", frozenset()):
            rows = {r["id"]: r["if_starter"] for r in S.find(players, shares, vals, COUNTS, set(), MISS,
                                                             sits={("B0", "L0"): 19.0})}
            self.assertEqual(rows, {"B0": 19.0, "B1": round(0.7 * 26.0, 1)})


class DepthFix(unittest.TestCase):
    """Owner, 16 Dec 2026: usage overrides Sleeper's depth chart only on a clear margin (2x and 6+ more)."""
    def setUp(self):
        self.players, self.shares, self.vals = Stashes().league(1)
        self.by = {p["id"]: p for p in self.players}

    def pick(self, b0, c0, players=None):
        self.by["B0"]["usage"] = {"car": b0, "tgt": 0, "snap": 0.2}
        self.by["C0"]["usage"] = {"car": c0, "tgt": 0, "snap": 0.3}
        return S.backup(self.by["L0"], players or self.players, self.shares, self.vals)["id"]

    def test_thin_usage_keeps_the_depth_chart(self):
        """Break: drop the margin (pick by usage alone) and the 5-to-3 back is named; this fails."""
        self.assertEqual(self.pick(3, 5), "B0")
        self.assertEqual(self.pick(6, 11), "B0")      # +5: under the 6-touch margin
        self.assertEqual(self.pick(7, 13), "B0")      # +6 but under 2x
        self.assertEqual(self.pick(0, 5), "B0")       # 5 from nothing: under the margin

    def test_clear_usage_overrides(self):
        self.assertEqual(self.pick(6, 12), "C0")      # exactly 2x and +6
        self.assertEqual(self.pick(0, 6), "C0")
        self.assertEqual(self.pick(10, 30), "C0")
        self.assertTrue(S.clearly_more("WR", {"tgt": 12}, {"tgt": 6}))
        self.assertFalse(S.clearly_more("WR", {"tgt": 12, "car": 20}, {"tgt": 7}))   # WR/TE count targets only

    def test_deterministic_over_input_order(self):
        for b0, c0 in ((3, 5), (6, 12)):
            self.assertEqual(self.pick(b0, c0), self.pick(b0, c0, list(reversed(self.players))))


class StashSits(unittest.TestCase):
    """'If he sits' from with / without for every lead whose backup is a free agent (owner, 16 Dec 2026)."""
    def league(self, n=3):
        players, shares, vals = Stashes().league(n)
        for p in players:
            p["gsis"] = "g" + p["id"]
        return players, shares, vals

    def test_pairs_free_agent_backups_skip_done_and_cap(self):
        players, shares, vals = self.league(3)
        pairs = S.sits_pairs(players, shares, vals, {"B1"}, have={("B0", "L0")})
        self.assertEqual([(lead["id"], c["id"]) for lead, c in pairs], [("L2", "B2")])   # B1 rostered, B0 done
        pairs = S.sits_pairs(players, shares, vals, set(), cap=2)
        self.assertEqual([lead["id"] for lead, _ in pairs], ["L2", "L1"])               # biggest lead first
        self.assertEqual(pairs, S.sits_pairs(list(reversed(players)), shares, vals, set(), cap=2))

    def test_run_sits_one_lead_a_team_a_round_and_forces_out(self):
        players, shares, vals = self.league(2)
        lead2 = P("M0", "WR", "T0", "LWR", 1)
        w2 = P("N0", "WR", "T0", "LWR", 2)
        lead2["gsis"], w2["gsis"] = "gM0", "gN0"
        by = {p["id"]: p for p in players}
        pairs = [(by["L0"], by["B0"]), (lead2, w2), (by["L1"], by["B1"])]
        calls = []

        def run(force, only):
            calls.append((dict(force), set(only)))
            return {sid: {"healthy": 15.0 + len(calls), "value": 1.0} for sid in only}
        got = S.run_sits(run, pairs)
        self.assertEqual(calls, [({"gL0": "Out", "gL1": "Out"}, {"B0", "B1"}), ({"gM0": "Out"}, {"N0"})])
        self.assertEqual(got, {("B0", "L0"): 16.0, ("B1", "L1"): 16.0, ("N0", "M0"): 17.0})
        self.assertEqual(S.run_sits(lambda f, o: {}, pairs), {})                      # nothing back: fallback
        # the whole team runs with the backup (live check, 16 Dec 2026: a backup run alone read 33.3 behind a
        # 19-point lead; with his team 8.8). Break: drop team_ids and this fails.
        calls.clear()
        S.run_sits(run, pairs[:1], {"T0": {"L0", "B0", "C0", "Q0"}, "T1": {"L1"}})
        self.assertEqual(calls, [({"gL0": "Out"}, {"L0", "B0", "C0", "Q0"})])

    def test_team_news_build_reuses_the_full_builds_pass(self):
        """FAST_BUILD=1 reads the pass the last full build saved for the week; none saved: {} (0.7 fallback).
        Break: drop the read and a team-news build reruns the 46 s pass (or returns nothing)."""
        import os
        import tempfile
        from pathlib import Path
        from unittest import mock
        import waivers as W
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "stash_sits_2026_15.json"
            W.write_stash_sits(path, {("B0", "L0"): 12.5, ("B1", "L1"): 9.0})
            self.assertEqual(W.read_stash_sits(path), {("B0", "L0"): 12.5, ("B1", "L1"): 9.0})
            self.assertEqual(W.read_stash_sits(Path(d) / "missing.json"), {})
            with mock.patch.dict(os.environ, {"FAST_BUILD": "1"}), \
                    mock.patch.object(W, "stash_sits_cache", lambda s, w: path), \
                    mock.patch("good_stash.run_sits", side_effect=AssertionError("pass rerun")):
                players, shares, vals = self.league(2)
                inp = mock.Mock(matrix=object(), week=15, season=2026, sleeper_players={}, warnings=[])
                ctx = mock.Mock()
                with mock.patch("model.shared", lambda c, k, f: f()):
                    got = W.stash_sits(ctx, inp, players, shares, vals, set(), set())
            self.assertEqual(got, {("B0", "L0"): 12.5, ("B1", "L1"): 9.0})

    def test_stash_sits_never_moves_anyones_number(self):
        """A side path: the build's values and ctx.matrix_values are byte-identical after it runs."""
        import copy
        import json
        players, shares, vals = self.league(2)
        ctx = SimpleNamespace(matrix_values=vals)
        inp = SimpleNamespace(matrix=object(), season=2026, week=15, sleeper_players={}, warnings=[])
        before = json.dumps(copy.deepcopy(vals), sort_keys=True)

        inp.sleeper_players = {"B0": {"team": "T0", "position": "RB"}, "Q0": {"team": "T0", "position": "QB"},
                               "K0": {"team": "T0", "position": "K"}}
        seen = []

        def fake_live(U, season, week, sps, only=None, force=None):
            seen.append(set(only))
            out = {sid: dict(vals.get(sid) or {}) for sid in only}
            for v in out.values():
                v["healthy"] = 14.0
            return out, {}
        with mock.patch("matrix.live", side_effect=fake_live):
            got = waivers.stash_sits(ctx, inp, players, shares, vals, set(), frozenset())
            again = waivers.stash_sits(ctx, inp, players, shares, vals, set(), frozenset())
        self.assertEqual(got, {("B0", "L0"): 14.0, ("B1", "L1"): 14.0})
        self.assertIs(got, again)                                                       # once a build
        self.assertEqual(len(seen), 1)
        self.assertTrue({"B0", "Q0"} <= seen[0] and "K0" not in seen[0])               # his team's QB/RB/WR/TE
        self.assertEqual(json.dumps(vals, sort_keys=True), before)
        self.assertIs(ctx.matrix_values, vals)
        with mock.patch("matrix.live", side_effect=RuntimeError("boom")):
            self.assertEqual(waivers.stash_sits(SimpleNamespace(), inp, players, shares, vals, set(), frozenset()), {})
        self.assertTrue(inp.warnings)
        self.assertEqual(waivers.stash_sits(ctx, SimpleNamespace(matrix=None), players, shares, vals, set(), ()), {})

    def test_every_board_shares_one_pass(self):
        """The forced-Out pairs read the league's rosters, never the board team's own recent drops (owned), so
        all 12 boards build the same pairs and share one pass (review 16 Dec 2026). Break: pass `owned` and the
        second board's rostered set differs."""
        seen = []
        ctx = SimpleNamespace(cur=SimpleNamespace(gsis_for=lambda sp: None), matrix_values={}, __dict__={})
        inp = SimpleNamespace(week=15, sleeper_players={}, league={"roster_positions": ["RB"]},
                              waiver={"rosters": [{"players": ["A"], "reserve": ["R"]}, {"players": ["B"]}]})
        with mock.patch.object(waivers, "stash_sits", side_effect=lambda *a: seen.append(set(a[5])) or {}):
            waivers.good_stashes(ctx, inp, {"A", "R", "B"}, 2)
            waivers.good_stashes(ctx, inp, {"A", "R", "B", "DROPPED"}, 2)      # this board dropped a player
        self.assertEqual(seen, [{"A", "R", "B"}, {"A", "R", "B"}])


if __name__ == "__main__":
    unittest.main()
