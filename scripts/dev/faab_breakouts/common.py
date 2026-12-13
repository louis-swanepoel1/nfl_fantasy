"""Shared loaders and the candidate triggers (research only)."""
from __future__ import annotations
import gzip, json
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"
KEY_SHARE = {"RB": 0.40, "WR": 0.20, "TE": 0.20}      # spikes.KEY_SHARE
BIG_GAME = 10.0        # last game this many points over that week's startable cut (RB24 / WR36 / TE12)
USABLE = {"RB": 24, "WR": 36, "TE": 12}                # a start in a 12-team league (as scripts/research_q_backup.py)
TOP = 3                # our value's rank among free agents at his position


def panel():
    P = json.loads(gzip.decompress((OUT / "panel.json.gz").read_bytes()))
    return P, {(x["s"], x["w"], x["sid"]): x for x in P}


def rank_within(rows, flag, field="rk"):
    """rank on val among rows where flag(x), per (season, week, pos) -> x[field]."""
    g = defaultdict(list)
    for x in rows:
        if flag(x):
            g[(x["s"], x["w"], x["pos"])].append(x)
    for v in g.values():
        for i, x in enumerate(sorted(v, key=lambda x: -(x["val"] or 0))):
            x[field] = i + 1


def signs(x, rank_field="rk") -> set:
    """Every candidate trigger that fires on a panel row (all known before the week's games).
      snap, usage, mate_out   the Waivers page's gamble signs today (spikes.triggers)
      role    his last game was his first starter's workload of the season (none in the 3 before)
      big     his last game was BIG_GAME+ points over the startable cut
      heir    a key teammate (spikes.KEY_SHARE of the carries / targets) is out and our model rates him
              the best of his team's backs expected to play (receivers: the best of its free agents)
      heir_long   ... and that teammate is on a reserve list (out for weeks)
      starter our value this week ranks as a league starter at his position among ALL players (RB top 24,
              WR top 36, TE top 12; x["lr"], set by rank_within over every row)
      topN    our value this week ranks N-th or better among free agents at his position
    """
    t = set(x["trig"]) - {"new_qb"}
    if x["lg_role"] and x["pre_role_n"] == 0:
        t.add("role")
    if (x["lg_cut"] if x["lg_cut"] is not None else -99) >= BIG_GAME:
        t.add("big")
    if x["mate_share"] >= KEY_SHARE[x["pos"]] and (x.get("tm_rank") == 1 if x["pos"] == "RB" else x.get("tm_fa_rank") == 1):
        t.add("heir")
        if x.get("mate_long"):
            t.add("heir_long")
    if (x.get("lr") or 999) <= USABLE[x["pos"]]:
        t.add("starter")
    r = x.get(rank_field) or 999
    for n in (1, 2, 3, 5):
        if r <= n:
            t.add(f"top{n}")
    if t & {"snap", "usage", "mate_out"}:
        t.add("spike")
    if t & {"role", "heir", "big"}:
        t.add("reason")
    if t & {"role", "heir", "big", "snap", "usage"}:
        t.add("reason+")
    return t
