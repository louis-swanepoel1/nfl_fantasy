"""Pre-register the shortlisted nflverse candidates (owner, 2 Dec 2026: each own-built indicator is tested as an
addition and as a replacement for the general stat it refines). Run once, BEFORE any residual is read. Two ideas
per candidate, one primary each, for a LATER build round; no results are recorded here.

    python3 scripts/dev/nflverse_unused/register_candidates.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "nflverse_unused_20270102.jsonl"

COMMON = (" SOURCE: nflverse play by play (release pbp, play_by_play_<season>.csv.gz), seasons 2020-26, regular and "
          "post-season games. LAG: only games whose (season, week) is before the row's (season, week); a game of the "
          "row's own week is never read. WINDOW GAMES must be in the row's season or the season before. Unknown (nan) "
          "where the window is empty or the stated minimum is not met. Fixed before any residual was read; built by "
          "scripts/dev/nflverse_unused/build_indicators.py. ")

# candidate -> (target position, formula, general stat g it refines (frame column), served number, refits)
CANDS = {
    "xyac_te": ("TE",
                "x = S / (n + 10), over the player's last 8 games with at least one catch that has an expected-YAC "
                "value: S = sum over his completed catches (complete_pass = 1, receiver_player_id = him, "
                "xyac_mean_yardage present) of (yards_after_catch - xyac_mean_yardage); n = those catches.",
                "om_ppg", True),
    "neutral_tsh_wr": ("WR",
                       "x = T_player / T_team, over the player's last 6 games in which he was targeted or carried "
                       "the ball: targets = pass_attempt = 1 with a receiver_player_id, not a two-point try, on plays "
                       "with 0.20 <= vegas_wp <= 0.80 (the offence's spread-adjusted win probability); T_team = all "
                       "such targets by the team he played for in each of those games. Unknown when T_team < 20.",
                       "om_tsh", True),
    "tdprob_rb": ("RB",
                  "x = W_player / W_team, over the player's last 4 games in which he was targeted or carried the "
                  "ball: W = sum of td_prob (chance the next score is a touchdown for the offence, at the snap) over "
                  "touches = rush_attempt = 1 with a rusher_player_id, or pass_attempt = 1 with a receiver_player_id; "
                  "no two-point tries, kneels or spikes; W_team = the same sum over every touch of the team he played "
                  "for in each of those games. Unknown when W_team = 0.",
                  "rz", True),
    "k_stall": ("K",
                "x = D / G, over the last 8 games of the row's team: D = its offensive drives (game_id, posteam, "
                "fixed_drive) with drive_inside20 = 1 on any play and fixed_drive_result other than 'Touchdown'; "
                "G = those games. Unknown with fewer than 4 games. Team-week value joined by the row's team.",
                "implied", False),
    "def_havoc": ("DEF",
                  "x = H / P, over the last 8 games of the row's team on defence (defteam): P = scrimmage plays "
                  "(play_type pass or run, no two-point tries, kneels or spikes); H = those plays with "
                  "tackled_for_loss = 1 or qb_hit = 1 or sack = 1 or fumble_forced = 1 or interception = 1 or a "
                  "pass_defense_1_player_id. Unknown with fewer than 4 games. Team-week value joined by the row's team.",
                  "recent", False),
    "qb_air_epa": ("QB",
                   "x = A / (n + 100), over the player's last 8 games with at least one pass: A = sum of air_epa over "
                   "his pass attempts (pass_attempt = 1, passer_player_id = him, air_epa present, no two-point tries "
                   "or spikes); n = those attempts.",
                   "om_ppg", False),
}


def served(pos):
    return ("a Blend input at %s (the served number is the Blend)" % pos if pos in ("RB", "WR", "TE")
            else "an own_model (Base) input at %s (the served number is own_model)" % pos)


def main():
    reg = protocol.Registry(REG)
    n = 0
    for c, (pos, formula, g, refits) in CANDS.items():
        seeds = (" The build refits the Blend's trees: 3 seeds (protocol.DEFAULT_SEEDS), merged with "
                 "protocol.seed_merge, seed spread beside each season's z; a season blocks only below z -2 on "
                 "every seed." if refits else " Deterministic fit (no trees refitted): one run, no seeds.")
        test = (" TEST (later build round, not this screen): miss size (MAE vs actual fantasy points, league "
                "scoring) on rolling origin 2021-26, identical rows, paired SEs clustered by team-game, through "
                "protocol.verdict with protocol.season_check; pooled and season by season, 2026 as one season among "
                "six; pick-right on close pairs (protocol.pick_right, close pairs set once from the control) beside "
                "it; event subsets and the player-season view (own_views). Control = today's served number, which "
                "scores exactly 0.")
        head = "Indicator nfu_%s, target position %s. FORMULA: %s" % (c, pos, formula)
        reg.register("nfu_%s__add" % c, "add",
                     head + COMMON + "ARM 'add': x joins as one extra input, " + served(pos) +
                     "; every existing input stays." + test + seeds, primary=True, refits=refits)
        reg.register("nfu_%s__replace" % c, "replace",
                     head + COMMON + "ARM 'replace': x takes the place of the general stat it refines, g = frame "
                     "column '" + g + "', as " + served(pos) + "; g is removed, every other input stays." + test +
                     seeds, primary=True, refits=refits)
        n += 2
    print("registered", n, "primaries for", len(CANDS), "candidates")


if __name__ == "__main__":
    main()
