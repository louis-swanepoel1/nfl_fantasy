"""Decision rules 1, 2 and 3 (CLAUDE.md "Decision rules"): code review finding BM-14.

Offline and synthetic. Each test fails when its rule is broken (mutation table in the Phase 6c report).
Already covered elsewhere (not repeated here):
  - the last-four-healthy window and its 4-3-2-1 weights: test_offline.Rules.test_rule1_window_is_last_four_healthy_weighted
  - the 75% season / 25% last-4 blend: test_offline.Rules.test_rule1_receiver_share_blends_the_whole_season
  - a third WR on an 8-point favourite flagged, the WR1 not: test_offline.Rules.test_rule2_third_receiver_on_big_favourite
  - an inflated game is noise, and not when the teammate is out again (_mark_noise):
    test_offline.DataPolicy.test_rule3_inflated_game_counts_when_the_teammate_is_out_again
    python -m unittest tests.test_rules_volume -v
"""
import random
import statistics
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import model  # noqa: E402
from model import Ctx, Data, Matchups, TeamModel, build_board, role  # noqa: E402

PAIRS = [("A", "B"), ("C", "D")]     # (home, away) every week


def schedule(season, weeks, spread=None, total=None):
    rows = []
    for wk in weeks:
        for home, away in PAIRS:
            rows.append({"game_id": f"{season}_{wk:02d}_{away}_{home}", "season": str(season), "week": str(wk),
                         "gameday": f"{season}-10-{wk:02d}", "gametime": "13:00", "weekday": "Sunday",
                         "home_team": home, "away_team": away, "home_score": "", "away_score": "",
                         "spread_line": "" if spread is None else str(spread),
                         "total_line": "" if total is None else str(total), "roof": "outdoors"})
    return rows


def opp_of(team):
    for h, a in PAIRS:
        if team == h:
            return a
        if team == a:
            return h


def stat(season, wk, pid, team, pos, targets, carries=0):
    return {"player_id": pid, "player_display_name": pid, "position": pos, "season": str(season), "week": str(wk),
            "season_type": "REG", "team": team, "opponent_team": opp_of(team), "targets": str(targets),
            "carries": str(carries), "receptions": "0", "receiving_yards": "0"}


def team_row(season, wk, team, att, tgt, car=25):
    return {"season": str(season), "week": str(wk), "season_type": "REG", "team": team,
            "attempts": str(att), "targets": str(tgt), "carries": str(car)}


def data(season, week, pw, tw, sched):
    return Data(season, week, pw, tw, [], [], sched)


# ---------------------------------------------------------------------------
# Rule 1: the matchup nudge
# ---------------------------------------------------------------------------
class MatchupNudge(unittest.TestCase):
    """Matchup only nudges: the opponent's targets allowed to the position over its last five games,
    against the league, half the ratio's distance from 1, capped at +/-10%."""

    def league(self, allowed):
        """allowed(defence, week) -> targets that defence gave up to WRs that week. Weeks 1-8 played."""
        pw, tw = [], []
        for wk in range(1, 9):
            for team in "ABCD":
                tg = allowed(opp_of(team), wk)          # this team's WR is targeted by what its opponent allows
                pw.append(stat(2026, wk, "WR_" + team, team, "WR", tg))
                tw.append(team_row(2026, wk, team, 35, max(tg, 30)))
        return Matchups(data(2026, 9, pw, tw, schedule(2026, range(1, 10))))

    def test_capped_at_ten_percent_either_way(self):
        hi = self.league(lambda d, w: 40 if d == "D" else 10)
        lo = self.league(lambda d, w: 0 if d == "D" else 10)
        self.assertEqual(hi.factor("D", "WR"), 1.1)
        self.assertEqual(lo.factor("D", "WR"), 0.9)

    def test_a_soft_matchup_is_half_the_ratio(self):
        m = self.league(lambda d, w: 11 if d == "D" else 10)
        avg = statistics.mean([11, 10, 10, 10])
        self.assertAlmostEqual(m.factor("D", "WR"), 1 + 0.5 * (11 / avg - 1), places=9)
        self.assertAlmostEqual(m.factor("A", "WR"), 1 + 0.5 * (10 / avg - 1), places=9)

    def test_only_the_last_five_games_count(self):
        """Moving a big game from D's defence to B's in Week 3 (six games back) leaves the league average
        alone, so D's factor must not move; in Week 4 (five back) it must."""
        def moved(week):
            return lambda d, w: (40 if d == "D" else 10) if w == week else 10
        def swapped(week):
            return lambda d, w: (40 if d == "B" else 10) if w == week else 10
        self.assertEqual(self.league(moved(3)).factor("D", "WR"), self.league(swapped(3)).factor("D", "WR"))
        self.assertNotEqual(self.league(moved(4)).factor("D", "WR"), self.league(swapped(4)).factor("D", "WR"))

    def test_another_position_is_neutral(self):
        m = self.league(lambda d, w: 40 if d == "D" else 10)
        self.assertEqual(m.factor("D", "TE"), 1.0)          # no TE targets in this league: no nudge


# ---------------------------------------------------------------------------
# Rule 1: expected targets = share x projected team targets (x the nudge)
# ---------------------------------------------------------------------------
class ExpectedTargets(unittest.TestCase):
    def test_targets_are_share_times_team_targets_times_matchup(self):
        ctx = Ctx(fixtures.inputs())
        for pid in ("1", "3", "4", "6"):
            prof = ctx.profile(pid, ctx.inp.sleeper_players[pid])
            x = ctx.skill_week(prof, fixtures.WEEK)
            proj = ctx.tm.project(prof["team"], fixtures.WEEK)
            opp = ctx.cur.games[(prof["team"], fixtures.WEEK)]["opp"]
            mf = ctx.matchups.factor(opp, prof["pos"])
            self.assertAlmostEqual(x["exp_targets"], prof["role"]["share"] * proj["tgt"] * mf, places=9, msg=pid)
            self.assertEqual(x["team_pass_att"], proj["att"])
            self.assertEqual(x["matchup"], mf)

    def test_team_targets_follow_projected_pass_attempts(self):
        """Team targets = projected pass attempts x the team's targets per attempt over its last five games."""
        ctx = Ctx(fixtures.inputs())
        d = ctx.cur
        for team in fixtures.TEAMS:
            p = ctx.tm.project(team, fixtures.WEEK)
            recent = [d.team[(team, w)] for w in range(fixtures.WEEK - 1, 0, -1) if (team, w) in d.team][:5]
            ratio = sum(t["tgt"] for t in recent) / sum(t["att"] for t in recent)
            self.assertAlmostEqual(p["tgt"], p["att"] * ratio, places=9, msg=team)

    def test_more_pass_attempts_more_targets(self):
        ctx = Ctx(fixtures.inputs())
        prof = ctx.profile("1", ctx.inp.sleeper_players["1"])
        base = ctx.skill_week(prof, fixtures.WEEK)["exp_targets"]
        with mock.patch.object(ctx.tm, "coef", {**ctx.tm.coef, "att": [5.0, 1.0, 0.0, 0.0]}):
            more = ctx.skill_week(prof, fixtures.WEEK)["exp_targets"]
        self.assertGreater(more, base)


# ---------------------------------------------------------------------------
# Rule 2: pass attempts from the spread and total
# ---------------------------------------------------------------------------
class FakeSeason(SimpleNamespace):
    def lines(self, team, week):
        g = self.games.get((team, week))
        return (g["spread"], g["total"], False) if g else (None, None, False)


def synthetic_seasons(slope_spread=-0.5, slope_total=0.2, seed=3):
    """Pass attempts that truly fall 0.5 a point of spread: the fit must find it."""
    rnd = random.Random(seed)
    out = []
    for season in (2025, 2026):
        team, games = {}, {}
        for t in "ABCDEFGH":
            for wk in range(1, 15):
                spread = rnd.choice([-10, -7, -3, -1, 1, 3, 7, 10])
                total = rnd.choice([38, 41, 44, 47, 50])
                games[(t, wk)] = {"spread": float(spread), "total": float(total), "opp": "X"}
                prev = [team[(t, w)]["att"] for w in range(wk - 1, 0, -1)][:5]
                base = statistics.mean(prev) if prev else 34.0
                att = 0.5 * base + 17 + slope_spread * spread + slope_total * (total - 44)
                team[(t, wk)] = {"att": att, "tgt": 0.9 * att, "car": 25.0}
        out.append(FakeSeason(season=season, week=15 if season == 2026 else 99, team=team, games=games))
    return out


class TeamVolume(unittest.TestCase):
    def project_at(self, tm, spread, total=44.0):
        d = tm.cur
        d.games[("A", d.week)] = {"spread": spread, "total": total, "opp": "B"}
        return tm.project("A", d.week)["att"]

    def test_fit_learns_that_favourites_throw_less(self):
        tm = TeamModel(synthetic_seasons(), 2026)
        self.assertGreater(tm.fit_n["att"], 40)
        self.assertAlmostEqual(tm.coef["att"][2], -0.5, places=6)     # spread coefficient recovered
        self.assertAlmostEqual(tm.coef["att"][3], 0.2, places=6)      # total coefficient recovered
        atts = [self.project_at(tm, s) for s in (-10.0, -3.0, 0.0, 3.0, 7.0, 14.0)]
        self.assertEqual(atts, sorted(atts, reverse=True))
        self.assertGreater(atts[0] - atts[-1], 10)                    # 24 points of spread: 12 attempts
        self.assertGreater(self.project_at(tm, 0.0, 52.0), self.project_at(tm, 0.0, 40.0))   # shootouts throw more

    def test_without_a_fit_the_fallback_still_throws_less_as_favourite(self):
        seasons = synthetic_seasons()
        for d in seasons:      # two weeks a team: too few rows to fit
            d.team = {k: v for k, v in d.team.items() if k[1] <= 2}
        tm = TeamModel(seasons, 2026)
        self.assertEqual(tm.fit_n["att"], 0)
        tm.cur.week = 3
        atts = [self.project_at(tm, s) for s in (-7.0, 0.0, 7.0, 14.0)]
        self.assertEqual(atts, sorted(atts, reverse=True))
        self.assertGreater(atts[0], atts[-1])

    def test_spread_reaches_the_receivers(self):
        """A bigger favourite: fewer projected targets for the same receiver."""
        inp = fixtures.inputs()
        ctx = Ctx(inp)
        prof = ctx.profile("1", inp.sleeper_players["1"])
        g = ctx.cur.games[("AAA", fixtures.WEEK)]
        out = []
        for spread in (-7.0, 0.0, 8.0, 14.0):
            with mock.patch.dict(g, {"spread": spread}):
                out.append(ctx.skill_week(prof, fixtures.WEEK)["exp_targets"])
        self.assertEqual(out, sorted(out, reverse=True))
        self.assertGreater(out[0], out[-1])


# ---------------------------------------------------------------------------
# Rule 2: a third WR or second TE on a 7+ favourite
# ---------------------------------------------------------------------------
def board_with(spread="8", trey_te=False):
    inp = fixtures.inputs()
    for g in inp.schedule:
        if g["season"] == "2026" and g["week"] == str(fixtures.WEEK) and g["home_team"] == "AAA":
            g["spread_line"] = spread
    if trey_te:
        inp.sleeper_players["3"]["position"] = "TE"
        for r in inp.player_weeks:
            if r["player_id"] == fixtures.GSIS["3"]:
                r["position"] = "TE"
    b = build_board(inp)
    return {p["id"]: p for p in b["players"]}


def codes(p):
    return [f["code"] for f in p["flags"]]


class BigFavouriteFlag(unittest.TestCase):
    def test_seven_points_is_a_big_favourite(self):
        p = board_with("7")
        self.assertIn("volume_risk", codes(p["3"]))
        self.assertIn("7-point favourite", next(f["text"] for f in p["3"]["flags"] if f["code"] == "volume_risk"))

    def test_under_seven_is_not(self):
        p = board_with("6.5")
        self.assertNotIn("volume_risk", codes(p["3"]))

    def test_the_second_wr_is_not_flagged(self):
        p = board_with("10")
        self.assertEqual(p["2"]["depth_rank"], 2)
        self.assertNotIn("volume_risk", codes(p["2"]))
        self.assertNotIn("volume_risk", codes(p["1"]))

    def test_the_underdog_is_not_flagged(self):
        p = board_with("-8")                   # AAA now the 8-point underdog
        self.assertNotIn("volume_risk", codes(p["3"]))

    def test_a_second_te_is_flagged_the_first_is_not(self):
        p = board_with("8", trey_te=True)
        self.assertEqual(p["3"]["pos"], "TE")
        self.assertEqual(p["3"]["depth_rank"], 2)
        self.assertIn("volume_risk", codes(p["3"]))
        self.assertIn("second TE", next(f["text"] for f in p["3"]["flags"] if f["code"] == "volume_risk"))
        self.assertNotIn("volume_risk", codes(p["4"]))
        p = board_with("6", trey_te=True)
        self.assertNotIn("volume_risk", codes(p["3"]))


# ---------------------------------------------------------------------------
# Rule 3: one game is noise (half weight), unless the teammate is out again
# ---------------------------------------------------------------------------
class NoiseByReason(unittest.TestCase):
    """Rule 3 by reason was tested and dropped (reports/research_noise_reason.md): a 45+ pass game
    stays at half weight; the trailing-share helper stays for the research script."""

    def backs(self, att3=46):
        pw, tw = [], []
        for wk in range(1, 5):
            pw.append(stat(2026, wk, "RB1", "A", "RB", 3, carries=15))
            tw.append(team_row(2026, wk, "A", att3 if wk == 3 else 34, 30))
            for t in "BCD":
                tw.append(team_row(2026, wk, t, 34, 30))
        return data(2026, 5, pw, tw, schedule(2026, range(1, 6)))

    def test_a_big_pass_game_is_the_half_weight_rule(self):
        self.assertEqual(role(self.backs(), "RB1", "RB1", "A", out_now=set())["weights"],
                         [4, 3 * model.NOISE_WEIGHT, 2, 1])

    def test_trailing_share_from_play_by_play(self):
        import noise_reason as N
        rows = ([{"posteam": "A", "week": "3", "pass_attempt": "1", "sack": "0", "two_point_attempt": "0",
                  "score_differential": "-10"}] * 3
                + [{"posteam": "A", "week": "3", "pass_attempt": "1", "sack": "0", "two_point_attempt": "0",
                    "score_differential": "-8"}]
                + [{"posteam": "A", "week": "3", "pass_attempt": "1", "sack": "1", "two_point_attempt": "0",
                    "score_differential": "-14"},
                   {"posteam": "A", "week": "3", "pass_attempt": "0", "sack": "0", "two_point_attempt": "0",
                    "score_differential": "-14"},
                   {"posteam": "A", "week": "3", "pass_attempt": "1", "sack": "0", "two_point_attempt": "0",
                    "score_differential": "NA"}])
        self.assertEqual(N.trail_counts(rows), {("A", 3): [4, 3]})
        self.assertEqual(N.model_table({2026: N.shares(N.trail_counts(rows))}), {(2026, "A", 3): 0.75})


class NoiseByOwnUsage(unittest.TestCase):
    """Rule 3 by his own usage (model.NOISE_OWN_USAGE_POS, off; reports/research_noise_by_usage.md):
    a 45+ pass game counts fully when his own share in it is at or above his usual share."""

    def wrs(self, tgt3, mate_out_wk=None):
        """WR2 sees 6 of 30 targets a game; Week 3 is a 46-pass game where he sees tgt3 of 40."""
        pw, tw = [], []
        for wk in range(1, 5):
            if wk != mate_out_wk:
                pw.append(stat(2026, wk, "WR1", "A", "WR", 9))
            pw.append(stat(2026, wk, "WR2", "A", "WR", tgt3 if wk == 3 else 6))
            pw.append(stat(2026, wk, "WR3", "A", "WR", 5))
            tw.append(team_row(2026, wk, "A", 46 if wk == 3 else 34, 40 if wk == 3 else 30))
            for t in "BCD":
                tw.append(team_row(2026, wk, t, 34, 30))
        return data(2026, 5, pw, tw, schedule(2026, range(1, 6)))

    def weights(self, d, pid="WR2"):
        return role(d, pid, pid, "A", out_now=set())["weights"]

    def test_off_by_default_changes_nothing(self):
        self.assertEqual(model.NOISE_OWN_USAGE_POS, ())
        r = role(self.wrs(14), "WR2", "WR2", "A", out_now=set())
        self.assertEqual(r["weights"], [4, 3 * model.NOISE_WEIGHT, 2, 1])
        self.assertFalse(any("own_usage_high" in g for g in r["games"]))

    def test_on_a_high_share_45_pass_game_counts_fully(self):
        with mock.patch.object(model, "NOISE_OWN_USAGE_POS", ("WR",)):
            self.assertEqual(self.weights(self.wrs(14)), [4, 3, 2, 1])            # 14/40 over his usual 6/30
            self.assertEqual(self.weights(self.wrs(8)), [4, 3, 2, 1])             # 8/40 = his usual 6/30: counts
            self.assertEqual(self.weights(self.wrs(6)), [4, 3 * model.NOISE_WEIGHT, 2, 1])   # 6/40 under it: half

    def test_on_only_for_the_listed_position(self):
        with mock.patch.object(model, "NOISE_OWN_USAGE_POS", ("RB",)):
            self.assertEqual(self.weights(self.wrs(14)), [4, 3 * model.NOISE_WEIGHT, 2, 1])

    def test_on_an_inflated_role_stays_half(self):
        d = self.wrs(14, mate_out_wk=3)       # 45+ passes and WR1 out: two reasons, the teammate's absence rules
        with mock.patch.object(model, "NOISE_OWN_USAGE_POS", ("WR",)):
            r = role(d, "WR2", "WR2", "A", out_now=set())
        self.assertEqual(len(next(g for g in r["games"] if g["week"] == 3)["noise"]), 2)
        self.assertEqual(r["weights"], [4, 3 * model.NOISE_WEIGHT, 2, 1])

    def test_on_needs_two_other_games(self):
        d = self.wrs(14)
        with mock.patch.object(model, "NOISE_OWN_USAGE_POS", ("WR",)):
            self.assertEqual(role(d, "WR2", "WR2", "A", before=4, out_now=set())["weights"][0], 4)   # Weeks 1-2: two
        games = [g for g in role(d, "WR2", "WR2", "A", before=4, out_now=set())["games"] if g["week"] >= 2]
        with mock.patch.object(model, "NOISE_OWN_USAGE_POS", ("WR",)):
            model._mark_noise(d, games, "WR2", "A", 4, set())                 # Weeks 2-3 only: one other game
        self.assertNotIn("own_usage_high", next(g for g in games if g["week"] == 3))


class HalfWeight(unittest.TestCase):
    def test_a_45_pass_game_counts_half_in_the_window(self):
        ctx = Ctx(fixtures.inputs())                 # AAA threw 46 in Week 3
        r = role(ctx.cur, fixtures.GSIS["1"], "Ace Alpha", "AAA")
        self.assertEqual([g["week"] for g in r["window"]], [4, 3, 2, 1])
        self.assertEqual(r["weights"], [4, 3 * model.NOISE_WEIGHT, 2, 1])
        self.assertEqual(model.NOISE_WEIGHT, 0.5)

    def test_45_exactly_is_noise_44_is_not(self):
        for att, noisy in ((45, True), (44, False)):
            with mock.patch.dict(fixtures.TEAM_ATT, {"AAA": [34, 36, att, 35]}):
                ctx = Ctx(fixtures.inputs())
            r = role(ctx.cur, fixtures.GSIS["1"], "Ace Alpha", "AAA")
            self.assertEqual(r["weights"][1], 1.5 if noisy else 3, att)

    def inflated(self):
        """WR1 (core, 9 targets) misses Week 5; WR2's targets jump from 6 to 12 that week."""
        pw, tw = [], []
        for wk in range(1, 6):
            if wk < 5:
                pw.append(stat(2026, wk, "WR1", "A", "WR", 9))
            pw.append(stat(2026, wk, "WR2", "A", "WR", 12 if wk == 5 else 6))
            pw.append(stat(2026, wk, "WR3", "A", "WR", 5))
            tw.append(team_row(2026, wk, "A", 34, 30))
            for t in "BCD":
                tw.append(team_row(2026, wk, t, 34, 30))
        return data(2026, 6, pw, tw, schedule(2026, range(1, 7)))

    def test_an_inflated_role_counts_half(self):
        r = role(self.inflated(), "WR2", "WR2", "A", out_now=set())        # WR1 expected back
        self.assertEqual([g["week"] for g in r["window"]], [5, 4, 3, 2])
        self.assertEqual(r["weights"], [4 * model.NOISE_WEIGHT, 3, 2, 1])
        self.assertTrue(r["excluded"] and r["excluded"][0]["week"] == 5)

    def test_it_counts_fully_when_the_teammate_is_out_again(self):
        back = role(self.inflated(), "WR2", "WR2", "A", out_now=set())
        again = role(self.inflated(), "WR2", "WR2", "A", out_now={"WR1"})
        self.assertEqual(again["weights"], [4, 3, 2, 1])
        self.assertEqual([c["week"] for c in again["counted"]], [5])
        self.assertGreater(again["share"], back["share"])                  # the bigger role counts more

    def test_a_teammate_gone_for_good_counts_as_out(self):
        """Traded or released this season: model.out_now_from_statuses puts him in out_now, so the games
        his absence inflated count fully (synthetic ids)."""
        d = self.inflated()
        inp = SimpleNamespace(injury_source="sleeper", id_map={"s1": "WR1", "s2": "WR2"},
                              sleeper_players={"s1": {"team": "B"}, "s2": {"team": "A"}}, injuries=[], week=6)
        out = model.out_now_from_statuses(inp, d)
        self.assertEqual(out, {"WR1"})
        self.assertEqual(role(d, "WR2", "WR2", "A", out_now=out)["weights"], [4, 3, 2, 1])


if __name__ == "__main__":
    unittest.main()
