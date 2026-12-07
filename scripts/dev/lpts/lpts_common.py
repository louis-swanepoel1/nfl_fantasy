"""League-scoring points history: shared research helpers (offline). reports/research_league_points.md.

The league's scoring is read from a dated copy of Sleeper's `scoring_settings` (scoring_2026.json, fetched 7 Dec 2026
from /v1/league/{id}); the live build reads the same dict from the league object. Nothing here hard-codes a weight.

Per game, league points are `model.total_points(row, scoring, pos)` (the one existing function: matrix.py's opponent
allowance and `recent`, qb_context, returns_fit already use it). On nflverse weekly rows it differs from nflverse's
`fantasy_points_ppr` by: kick and punt return yards (kr_yd, pr_yd), 40+ yard plays (rec_40p, rush_40p), the 200-yard
bonuses, and sacks/pass bonuses on trick plays. Return TDs are in both (nflverse counts special_teams_tds x 6). Not in
nflverse weekly stats (left out, as total_points says): TD-length bonuses (rec_td_40p/50p, rush_td_40p/50p) and
special-teams forced fumbles / recoveries.

The Blend feature store's points columns are per-game means over windows of the same games (fsg/player.py decision
1: every S1 field shares the game set), so a league version of `p_fantasy_points_ppr_<w>` is the PPR mean plus the
scoring weights times the windowed means of the extra fields (`blend_league_cols`): exact for every linear term; the
200-yard bonuses (non-linear) are left out of the window version (2021-26: 0.12% of WR, 0.32% of RB league points; measured in the report).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

SCORING_FILE = HERE / "scoring_2026.json"
WINDOWS = ("l1", "l4", "s", "ps", "c", "h2", "h4")


def scoring() -> dict:
    return json.loads(SCORING_FILE.read_text())["scoring_settings"]


def league_points(r: dict, sc: dict, pos: str) -> float:
    """League points of one nflverse weekly row (the shared function)."""
    from model import total_points
    return total_points(_filled(r), sc, pos)


def return_points(r: dict, sc: dict) -> float:
    """Kick/punt return yards and return TDs on league scoring (model.return_points)."""
    from model import return_points as rp
    return rp(_filled(r), sc)


_NEED = ("receptions receiving_yards receiving_tds receiving_2pt_conversions rushing_yards rushing_tds "
         "rushing_2pt_conversions kickoff_return_yards punt_return_yards special_teams_tds passing_yards passing_tds "
         "passing_interceptions passing_2pt_conversions fumbles_lost_total").split()


def _filled(r):
    if all(k in r for k in _NEED):
        return r
    d = dict(r)
    for k in _NEED:
        d.setdefault(k, 0)
    return d


# ---- the Blend matrix (numpy) ----------------------------------------------------------------------------------
def _c(M, name):
    import numpy as np
    if name in M.ci:
        return M.X[:, M.ci[name]].astype(float)
    return np.full(M.n, np.nan)


def blend_league_cols(M, sc) -> dict:
    """{window: league points a game} for the matrix rows: p_fantasy_points_ppr_<w> + the linear extras."""
    import numpy as np
    out = {}
    for w in WINDOWS:
        base = _c(M, f"p_fantasy_points_ppr_{w}")
        extra = (sc.get("kr_yd", 0) * np.nan_to_num(_c(M, f"p_kickoff_return_yards_{w}"))
                 + sc.get("pr_yd", 0) * np.nan_to_num(_c(M, f"p_punt_return_yards_{w}"))
                 + sc.get("rec_40p", 0) * np.nan_to_num(_c(M, f"p_receiving_40_{w}"))
                 + sc.get("rush_40p", 0) * np.nan_to_num(_c(M, f"p_rushing_40_{w}")))
        out[w] = base + extra          # NaN where the PPR mean is unknown (no games in the window)
    return out


def blend_return_cols(M, sc) -> dict:
    """{window: return points a game} (kick/punt return yards and return TDs on league scoring)."""
    import numpy as np
    out = {}
    for w in WINDOWS:
        base = _c(M, f"p_fantasy_points_ppr_{w}")
        r = (sc.get("kr_yd", 0) * np.nan_to_num(_c(M, f"p_kickoff_return_yards_{w}"))
             + sc.get("pr_yd", 0) * np.nan_to_num(_c(M, f"p_punt_return_yards_{w}"))
             + sc.get("st_td", 0) * np.nan_to_num(_c(M, f"p_special_teams_tds_{w}")))
        out[w] = np.where(np.isnan(base), np.nan, r)
    return out


def ret_yards_s(M):
    """Return yards a game this season before the row (point-in-time store columns)."""
    import numpy as np
    return np.nan_to_num(_c(M, "p_kickoff_return_yards_s")) + np.nan_to_num(_c(M, "p_punt_return_yards_s"))


def bonus_plays(M):
    """40+ yard plays a game, this season and last (the bonus-heavy rows)."""
    import numpy as np
    s = np.nan_to_num(_c(M, "p_receiving_40_s")) + np.nan_to_num(_c(M, "p_rushing_40_s"))
    ps = np.nan_to_num(_c(M, "p_receiving_40_ps")) + np.nan_to_num(_c(M, "p_rushing_40_ps"))
    return np.maximum(s, ps)
