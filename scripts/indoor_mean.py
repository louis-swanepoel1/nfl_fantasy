"""The indoor mean lift (reports/research_indoor_mean.md; registry reports/registry/indoor_mean.jsonl, primary
indoor_mean_mult): this week's MEAN (mean_pts, the number sums read: team totals, win odds, ranges, league odds) of a
player in the target set T whose game is indoors, raised by (1 + g). Standard library only.

Behind data/indoor_mean_switch.json (only JSON true is on; shipped OFF: switching on is the owner's). The factor is
data/indoor_mean.json, written offline by `python scripts/research_indoor_mean.py params`.

The rule, applied at one place (model.indoor_mean_values, after the model blend and the teammate mix, on
ctx.matrix_values, so the blend's mean and own_model's fallback mean both pass through it):
- this week only (never next week, later weeks or a neutral game);
- the median (healthy_pts, exp_pts, the value) never moves: only "mean";
- only a player at a T position and role (RB: lead or other back, om_lead >= 0.5 is the lead) whose game's roof is
  one the params list for live use: a fixed dome. A retractable roof's "closed" is known only as played (T2), so a
  blank, open, closed or unknown roof gets no lift;
- never a kicked-off player: his number before kickoff stays (ledger.pregame, ctx.pregame_values);
- any doubt (file missing or unreadable, a fit for another season or fitted on this week or later, a g outside the
  clip) = no lift, and while the switch is on a plain line for inp.warnings.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SWITCH_PATH = ROOT / "data" / "indoor_mean_switch.json"
PARAMS_PATH = ROOT / "data" / "indoor_mean.json"
WARN = "Indoor mean lift off this build ({why}): team totals and win odds use the unlifted mean."
KEY = "indoor_mean"          # the g applied, on the value (and p["matrix"], the ledger entry): never on the page


def switch_on(path: Path | None = None) -> bool:
    """Only JSON true is on; a missing or broken file is off."""
    try:
        return json.loads(Path(path or SWITCH_PATH).read_text()).get("on") is True
    except (OSError, ValueError, AttributeError):
        return False


def load(season: int, week: int, path: Path | None = None) -> tuple[dict | None, str | None]:
    """(params, None) when the exported factor may serve this season and week, else (None, why)."""
    try:
        prm = json.loads(Path(path or PARAMS_PATH).read_text())
    except OSError:
        return None, "no parameters file"
    except ValueError:
        return None, "parameters file unreadable"
    try:
        g, clip = float(prm["g"]), float(prm["clip"])
        fit = prm["fit"]
        for_season, s_fit, w_fit = int(fit["for_season"]), int(fit["season"]), int(fit["through_week"])
        roles, roofs = list(prm["target_roles"]), list(prm["live_roofs"])
    except (KeyError, TypeError, ValueError):
        return None, "parameters file incomplete"
    if not (0 < clip <= 0.15) or abs(g) > clip + 1e-12 or g != g:
        return None, "factor outside its clip"
    if int(season) != for_season:
        return None, f"fitted for {for_season}, not {season}"
    if int(season) == s_fit and int(week) <= w_fit:
        return None, f"fitted on Week {w_fit}, this is Week {week}"
    if not roles or not roofs:
        return None, "parameters file incomplete"
    return prm, None


def role_of(pos: str | None, lead: float | None) -> str | None:
    """The gate's role: lead / other_rb for an RB (None when the RB's lead flag is unknown), else wr or te."""
    if pos == "RB":
        return None if lead is None else ("lead" if lead >= 0.5 else "other_rb")
    return (pos or "").lower() or None


def applies(prm: dict, pos: str | None, lead: float | None, roof: str | None) -> bool:
    """True when this player's mean takes the lift: a T role and a roof listed for live use."""
    if not prm or (roof or "").strip().lower() not in prm.get("live_roofs", ()):
        return False
    roles = set(prm.get("target_roles") or ())
    if pos == "RB" and {"lead", "other_rb"} <= roles:
        return True                                   # every RB is in T: the lead flag is not needed
    return role_of(pos, lead) in roles


def lift(mean: float, prm: dict) -> float:
    """mean x (1 + g), g clipped as registered, floored at 0."""
    clip = float(prm["clip"])
    g = max(-clip, min(clip, float(prm["g"])))
    return max(float(mean) * (1.0 + g), 0.0)


def lead_of(value: dict) -> float | None:
    """om_lead from a value's factor table ([{"factor", "label", "value", "points"}]) when it carries one, else None."""
    for f in value.get("factors") or ():
        if isinstance(f, dict) and f.get("factor") == "om_lead":
            x = f.get("value")
            return float(x) if isinstance(x, (int, float)) else None
    return None


def apply_values(values: dict, prm: dict, who: dict) -> tuple[dict, int]:
    """A new {sid: value} with "mean" lifted where the rule applies. who: {sid: (pos, roof, locked)}. Lifted values
    are copies carrying KEY = g; every other value is the same object. Returns (values, count lifted)."""
    out, n = dict(values), 0
    for sid, v in values.items():
        w = who.get(sid)
        if not w or not isinstance(v, dict) or v.get(KEY) is not None:
            continue
        pos, roof, locked = w
        if locked or not applies(prm, pos, lead_of(v), roof):
            continue
        base = v.get("mean", v.get("healthy"))
        if not isinstance(base, (int, float)):
            continue
        out[sid] = {**v, "mean": lift(base, prm), KEY: round(float(prm["g"]), 6)}
        n += 1
    return out, n
