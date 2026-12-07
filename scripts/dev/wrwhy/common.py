"""wrwhy research (McConkey over Douglas, owner 7 Dec 2026): shared helpers. Offline; numpy for the history parts.

reports/research_mcconkey_douglas.md. Nothing here is imported by live code.

Column families: every WR store column is put in one concept (what it measures) and one window (how far back it
looks), by name, so a member's number can be decomposed by "target share, short window" vs "talent, career" etc.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts", ROOT / "scripts" / "dev", ROOT / "scripts" / "dev" / "bakeoff",
          ROOT / "scripts" / "dev" / "blendfix2"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

SCRATCH = ROOT / ".cache" / "blend" / "wrwhy"

# window by suffix (the store's naming: _l1 last game, _l4 last 4, _h2/_h4 healthy last 2/4, _s season, _c career,
# _ps prior season); om_ columns by their own meaning
WINDOWS = [("short", re.compile(r"_(l1|l4|h2|h4)(_|$)|_l1$|_l4$|_last|om_l2$|om_ewp|om_ewt|om_ewc|om_hot|om_dev2|form")),
           ("season", re.compile(r"_s(_|$)|om_ppg$|om_g$|om_tsh|om_csh|om_xtgt|om_xpts|om_xcar|om_ntd|om_td$")),
           ("prior", re.compile(r"_ps(_|$)|ppg_prev")),
           ("career", re.compile(r"_c(_|$)|om_shr|om_yrs|p_exp$|career"))]

CONCEPTS = [
    ("qb", re.compile(r"qb|^q_|_q$|qvol|newqb|qcr|qstarts|passer")),
    ("lines", re.compile(r"implied|spread|total|^li$|_li$|t_g_li|g_shootout|_wp$|dog7|fav7|g_spread|imp_")),
    ("weather", re.compile(r"wind|temp|precip|dome|roof|w15")),
    ("availability", re.compile(r"^a_|_rep_|hurt|om_back|om_miss|nw_|qd_x|injur|status")),
    ("talent_static", re.compile(r"draft|om_pick|p_age|om_rookie|rookie|p_cmb|p_exp$|om_yrs|ht$|wt$|dyn")),
    ("efficiency", re.compile(r"eff|catch_rate|ypr|ypt|adot|yac|drop|_diff_|brk|sep|cushion|ngs|yprr|rec_yards_gained_exp|yards_after")),
    ("points", re.compile(r"fantasy_points(?!_exp)|om_ppg|ppg|om_ntd|om_td|om_shr|om_hot|om_dev|om_ew|om_l2$|_td_|touchdown")),
    ("usage", re.compile(r"tgt|target|air_yards|xfp|ep_|snap|route|share|wopr|opp|carr|car_|rec_attempt|receptions|om_lead|xpts|xtgt|om_g$|depth|room|vacat|mate")),
    ("opponent", re.compile(r"^o_|^d_|opp")),
    ("team", re.compile(r"^t_|^om_t_|pace|pass_rate|play")),
]


def window(c: str) -> str:
    for n, rx in WINDOWS:
        if rx.search(c):
            return n
    return "none"


def concept(c: str) -> str:
    if c.startswith("o_"):
        return "opponent"
    for n, rx in CONCEPTS:
        if rx.search(c):
            return n
    return "other"


def family(c: str) -> str:
    k = concept(c)
    if k in ("usage", "points", "efficiency"):
        return f"{k}:{window(c)}"
    return k
