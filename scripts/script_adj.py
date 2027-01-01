"""Game-script layer: a bounded multiplier on a projection (stdlib only).

    projection x (1 + sum of elasticity x factor), kept within 0.80-1.25

Factors, all known before kickoff and in the decision matrix's rows:
  li           log(team implied points / that week's average implied points)
  spread       team spread / 7 (+ = favoured; one unit = a touchdown)
  total        (game total - 44) / 7
  opp          opponent's points allowed to the position (x average) - 1
  fav_blowout  1 when favoured by 7+  (late leads: more runs, fewer throws)
  dog_blowout  1 when a 7+ underdog   (chasing: more throws)
  shootout     1 when the total is 50+ and the spread within 3.5

Elasticities are fitted offline (scripts/fit_script_adj.py, season-by-season
holdout, then an untouched confirmation season) and stored in
data/script_adj.json. A position's layer is applied only when it cut error by
more than 2 standard errors (clustered by team-game) and by 0.5%+ there.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "data" / "script_adj.json"
LOW, HIGH = 0.80, 1.25
SPECS = {
    "li": ["li"],
    "script": ["li", "spread", "total", "opp"],
    "script_x": ["li", "spread", "total", "opp", "fav_blowout", "dog_blowout", "shootout"],
}
LABELS = {"li": "Team implied vs week average", "spread": "Spread", "total": "Game total",
          "opp": "Opponent allowed to position", "fav_blowout": "Big favourite (7+)",
          "dog_blowout": "Big underdog (7+)", "shootout": "Shootout (total 50+, close spread)"}

_cache: dict | None = None


def features(li: float | None, spread: float | None, total: float | None, opp_allowed: float | None) -> dict:
    """Factors from a matrix row's columns: li, spread (+ = favoured), total
    (game total minus 44, as in matrix rows) and opp_allowed (x average)."""
    li, spread, total = li or 0.0, spread or 0.0, total or 0.0
    return {"li": li, "spread": spread / 7.0, "total": total / 7.0,
            "opp": (opp_allowed if opp_allowed is not None else 1.0) - 1.0,
            "fav_blowout": 1.0 if spread >= 7 else 0.0, "dog_blowout": 1.0 if spread <= -7 else 0.0,
            "shootout": 1.0 if total >= 6 and abs(spread) <= 3.5 else 0.0}


def multiplier(coef: dict, x: dict) -> tuple[float, dict]:
    parts = {k: b * x[k] for k, b in coef.items() if k in x}
    m = min(HIGH, max(LOW, 1.0 + sum(parts.values())))
    return m, parts


def load(path: Path | None = None) -> dict:
    global _cache
    path = path or TABLE        # read at call time (a private asset: scripts/assets.py; missing reads as no layer)
    if path == TABLE and _cache is not None:
        return _cache
    table = json.loads(path.read_text()) if path.exists() else {}
    if path == TABLE:
        _cache = table
    return table


def adjust(pos: str, base: float | None, li: float | None, spread: float | None, total: float | None,
           opp_allowed: float | None, design: str = "chosen", table: dict | None = None,
           force: bool = False) -> tuple[float, dict]:
    """(multiplier, parts in % per factor) for a projection `base`.

    Returns (1.0, {}) when the layer isn't applied for this position (it didn't
    clear the 2-SE holdout test) unless force=True, which shows what it would do."""
    t = (table if table is not None else load()).get("positions", {}).get(pos, {}).get(design)
    if not t or base is None or not (t.get("apply") or force):
        return 1.0, {}
    m, parts = multiplier(t["coef"], features(li, spread, total, opp_allowed))
    return m, {k: round(100 * v, 1) for k, v in parts.items() if abs(v) >= 0.0005}
