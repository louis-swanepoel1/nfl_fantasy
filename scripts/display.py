"""Display rules shared by every view (owner, 4 Dec 2026: "Change defense names to team name
excluding city, i.e. buccaneers. Also, in schedules there's LA. I need it to be LAR or LAC").

- `def_name`: a defence is shown by its nickname ("Buccaneers"), never "Tampa Bay Buccaneers".
  Sleeper's DEF objects carry first_name = city, last_name = nickname. Ids and keys are unchanged.
- `page_board`: the one choke point where a board is written for the page. nflverse codes the
  Rams "LA"; Sleeper and the owner say "LAR". Every team code on the page (dict keys, values,
  "@LA", "vs LA", "LA's line ...") reads LAR there. Internal codes and joins keep nflverse's "LA".
- `public_board`: what a published board (data/board.json, data/boards/*.json, data/teams.json, all
  public on GitHub Pages) may carry. Owner, 5 Dec 2026: "remove the "why 13.5 pts" etc from all
  locations. It basically gives our entire weighting system away. That should not be displayed
  anywhere in the app". It strips every weight, coefficient and per-factor contribution (factor
  tables, adjustment points, component internals) from a copy; an adjustment keeps only its effect
  as a whole percent and a tone (owner, 6 Dec 2026); the in-process board, and the
  private ledger copy the build writes beside it (`LEDGER_BOARD`), keep them for grading.
"""
from __future__ import annotations

import re

# nflverse code -> the code the page shows (Chargers are LAC in both sources).
PAGE_TEAM = {"LA": "LAR"}
_CODE = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(map(re.escape, PAGE_TEAM)) + r")(?![A-Za-z0-9])")


def def_name(sp: dict, pid: str = "") -> str:
    """A defence's shown name: its nickname (last_name), else first + last, else the id."""
    last = (sp.get("last_name") or "").strip()
    if last:
        return last
    return f"{sp.get('first_name', '') or ''} {sp.get('last_name', '') or ''}".strip() or pid


def page_team(code):
    """A team code as the page shows it ("LA" -> "LAR"); anything else unchanged."""
    return PAGE_TEAM.get(code, code) if isinstance(code, str) else code


def page_text(s: str) -> str:
    """Every standalone team code in a string, as the page shows it ("@LA" -> "@LAR")."""
    return _CODE.sub(lambda m: PAGE_TEAM[m.group(1)], s) if "LA" in s else s


# The full board for the prediction ledger, written beside data/board.json and never published.
LEDGER_BOARD = "ledger_board.json"

# Keys dropped wherever they appear: factor tables, coefficients and weights.
STRIP_ANY = frozenset({"factors", "top_factors", "coef", "coefs", "coefficients", "intercept", "terms",
                       "importance_by_factor", "window_weights", "season_share", "pass_att_coef", "share_factor",
                       "points_per_sd", "plan_n", "plan_boards", "derive_log", "derive_floor",
                       "next_week_recipe"})
# plan_n: the wide ledger's plan count only; derive_log, derive_floor: the derivation logging's board tables;
# next_week_recipe: which recipe made next week's numbers (blend_live next_week_switch), for the ledger only
# On a player row (a dict with "pos"): the factor table and the component models' internals.
# "block", "block_net": a block move's points (scripts/block_value.py); the page shows only its mark and bid.
STRIP_PLAYER = frozenset({"matrix", "vol_pts", "own_pts", "block", "block_net"})
# An adjustment chip keeps its label, its plain fact and its effect on this week's number as a whole
# percent with a tone (owner, 6 Dec 2026: "should have a colour for affect (green = good, red = bad,
# orange = meh?) and the affected %. That type of indicators are fine. The whole model and weighting
# just shouldn't show"), never its points, a factor's weight or a signed amount inside the text.
# "out": the teammates out behind "Injuries around him" (owner, 6 Dec 2026), each only as name,
# position and status words; "out_more": how many more there are.
ADJ_KEEP = ("label", "detail", "wind_dir_deg", "out", "out_more")
OUT_KEEP = ("name", "pos", "status")
# The groups whose percent is shown (model.ADJ_GROUPS), and the one tone threshold: "good" at +3% or
# more, "bad" at -3% or less, "meh" between.
ADJ_PCT_LABELS = frozenset({"Game script", "Matchup", "Injuries around him", "Weather", "QB change"})
TONE_PCT = 3


def adj_tone(pct: int) -> str:
    return "good" if pct >= TONE_PCT else "bad" if pct <= -TONE_PCT else "meh"
# His quarterback's rating and its effect in points; the QB card's component internals and the
# sentences that walk through its arithmetic; the DEF card's per-component points and totals.
STRIP_QB = frozenset({"quality", "pts_effect", "player_delta", "good_pct", "basis"})
STRIP_QB_CARD = frozenset({"own_pts", "sleeper_pts", "notes"})
STRIP_DEF_CARD = frozenset({"total", "raw_total", "points", "pa_tiers", "notes"})


# A signed amount in points or percent inside an adjustment's detail ("-0.1 pts from teammates out",
# "QB downgrade −13%: ..."): the factor's contribution, so it goes; the plain fact stays.
_AMOUNT = re.compile(r"[+−-]?\d+(?:\.\d+)?\s?(?:%|pts?\b)(?:\s+from\b)?\s*")


def _plain_out(lst) -> list:
    """The named teammates: strings only (a name, a position, a status word), no share or weight."""
    out = []
    for x in lst if isinstance(lst, list) else []:
        if isinstance(x, dict):
            e = {k: _AMOUNT.sub("", x[k]).strip() for k in OUT_KEEP if isinstance(x.get(k), str)}
            if e.get("name"):
                out.append(e)
    return out


def _plain_adj(a: dict) -> dict:
    out = {k: a[k] for k in ADJ_KEEP if k in a}
    if "out" in out:
        out["out"] = _plain_out(out["out"])
        if not out["out"]:
            out.pop("out")
    if "out_more" in out and not (type(out["out_more"]) is int and out["out_more"] > 0 and "out" in out):
        out.pop("out_more")
    pct = a.get("pct")
    if a.get("label") in ADJ_PCT_LABELS and isinstance(pct, (int, float)) and not isinstance(pct, bool) and pct == pct:
        out["pct"] = int(round(pct))
        out["tone"] = adj_tone(out["pct"])
    d = out.get("detail")
    if isinstance(d, str):
        head, sep, tail = d.partition(": ")
        if sep and _AMOUNT.search(head):
            d = tail
        out["detail"] = re.sub(r"\s{2,}", " ", _AMOUNT.sub("", d)).strip(" ,;:")
    return out


def _strip(obj, parent_key=None):
    if isinstance(obj, list):
        if parent_key == "adjustments":
            return [_plain_adj(a) if isinstance(a, dict) else a for a in obj]
        return [_strip(v, parent_key) for v in obj]
    if not isinstance(obj, dict):
        return obj
    drop = set(STRIP_ANY)
    if "pos" in obj:
        drop |= STRIP_PLAYER
    if parent_key == "qb":
        drop |= STRIP_QB
    elif parent_key == "qb_matchup":
        drop |= STRIP_QB_CARD
    elif parent_key == "def_card":
        drop |= STRIP_DEF_CARD
    elif parent_key == "model":
        drop |= {"kicker", "defense"}          # coefficient tables of the K and DEF fits
    elif parent_key == "matrix":
        drop |= {"importance", "base"}         # model.matrix: points per SD of each factor
    elif parent_key == "chart":
        drop |= {"why"}                        # trade chart rows: "keeper points x0.30 now ..."
    elif parent_key == "qb_changes":
        drop |= {"quality_delta"}
    elif parent_key == "second_look":
        drop |= {"note"}                       # "blended with the other factors (...): 8.6"
    elif parent_key == "adp" and "line" in obj and "cost_round" in obj:
        drop |= {"adp"}                        # a keeper row's experts' price: FantasyPros' number stays private
    elif parent_key == "challengers":          # the wrap's challenger table: "remove ecr_wk_l, ..." names inputs
        return _drop_key({k: _strip(v, k) for k, v in obj.items() if k not in drop}, "change")
    return {k: _strip(v, k) for k, v in obj.items() if k not in drop}


def _drop_key(obj, key):
    """obj with `key` removed at every depth (the challenger rows' raw input lists: the page shows the
    challenger's group name, never the inputs)."""
    if isinstance(obj, list):
        return [_drop_key(v, key) for v in obj]
    if isinstance(obj, dict):
        return {k: _drop_key(v, key) for k, v in obj.items() if k != key}
    return obj


def public_board(board):
    """A copy of a board fit to publish: no weights or factor contributions, team codes as shown."""
    return page_board(_strip(board))


def page_board(obj):
    """A copy of a board with every team code (keys and strings) as the page shows it."""
    if isinstance(obj, dict):
        return {(page_text(k) if isinstance(k, str) else k): page_board(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [page_board(v) for v in obj]
    if isinstance(obj, str):
        return page_text(obj)
    return obj
