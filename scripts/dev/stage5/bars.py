"""Stage 5 of reports/constants_inventory.md: the K/DEF move bars (scripts/waivers.py).

STREAM_GAIN 1.5 (this-week edge worth a stream), PIVOT_GAIN 0.75 (rest-of-season edge a week worth a
switch), PIVOT_SHARE_CAP 0.4 (a K/DEF bid's largest share of FAAB). Research only (numpy; never
imported at runtime).

    python scripts/dev/stage5/bars.py register            # before any score
    python scripts/dev/stage5/bars.py prep  <scratch>     # the Base model's K and DEF numbers, walk-forward 2021-26
    python scripts/dev/stage5/bars.py score <scratch>     # curves, bars, nested picks -> <scratch>/stage5.json
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "stage5_kdef_bars.jsonl"
IDEA = "kdef_bars"
POS = ("K", "DEF")
SEASONS = list(range(2021, 2027))
LEAGUE_SEASONS = [2023, 2024, 2025, 2026]
LAST_2026 = 15                       # graded weeks of 2026 in the cache (Week 16 is under way on 22 Dec)
BARS = [round(0.25 * i, 2) for i in range(0, 17)]          # 0 to 4 points
TODAY = {"stream": 1.5, "pivot": 0.75}
MOVE_MIN = 0.5                       # waivers.MIN_GAIN: the page's "worth a move" bar
BINS = [(-99, 0), (0, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 3.0), (3.0, 99)]
# FAAB in points, the bid rule's own scale (bid_value.dollars_per_point): $250 over the season's weighted
# weeks (14 regular + 3 playoff weeks x 1.5 x 0.5 = 16.25) / PTS_PER_START 6.0 = $2.56 a point.
DOLLARS_PER_POINT = 250 / 16.25 / 6.0
# reports/research_rival_demand.md §1: median uncontested winning bid (K $1, DEF $2; DEF $3 at the main run).
CLAIM_DOLLARS = {"K": 1.0, "DEF": 2.0}


def register():
    r = protocol.Registry(REG)
    r.register(IDEA, "stream_bar", primary=True, spec=(
        "STREAM_GAIN. Rows: the Base model's K and DEF numbers, rolling origin 2021-26 (own_model_eval.walk), and "
        "the points scored. Primary sample, this league 2023-26: for each team and week 2+, the incumbent is the K "
        "(DEF) on its roster in the week before's matchup (the better projected if two), the candidate the best "
        "projected K (DEF) on no roster that week before; edge = candidate - incumbent on our numbers, realised = "
        "the same on points scored; an incumbent with no game or no number is a hole, left out. Second sample, "
        "2021-26 (no league needed): the 12 K (DEF) with the most points a game to date are 'rostered', each "
        "compared with the best projected of the rest. Curve: mean realised by edge bin and a straight line "
        "realised = a + b x edge on edges >= 0, SEs by bootstrap over season-weeks. The bar is the grid value "
        "(0 to 4 by 0.25) that maximises the sum over moves made (edge >= bar) of (realised - cost), cost read "
        "three ways and all reported: 0, the 0.5-point move bar, and the FAAB price (median uncontested bid / "
        "$2.56 a point). Primary reading: cost 0.5, K and DEF each. Nested: each season scored at the bar the "
        "other seasons chose (leave one season out; walk-forward beside it). A new value needs the nested bar to "
        "beat 1.5 by over 2 SE pooled, in at least 3 of 4 league seasons, not worse on 2026; else 1.5 is "
        "'confirmed' (inside 1 SE of the best) or 'no evidence either way'."))
    r.register(IDEA + "_switch", "pivot_bar", primary=True, spec=(
        "PIVOT_GAIN. The live rest-of-season K/DEF number (kdef_ros_live: the K/DEF model's later weeks on each "
        "game's line) cannot be replayed point-in-time from the cache, so two stand-ins are registered and "
        "named as such: (a) point-in-time: the mean of our last 4 walk-forward weekly numbers up to this week; "
        "(b) an upper bound: the mean of our own later-week numbers, each made the week of its game. Edge a week "
        "= candidate - incumbent; realised = mean points a week over the weeks left to 17 (a week his team "
        "played and he did not counts 0). Same samples, grid (0 to 4 by 0.25), costs (a claim's cost spread over "
        "the weeks left) and nested rule as the stream bar. Because the number is a stand-in, this run can "
        "confirm or report 'not derivable'; it cannot adopt a new value."))
    r.register(IDEA, "share_cap", primary=False, spec=(
        "PIVOT_SHARE_CAP 0.4: this league's K/DEF claims 2023-26 (won and failed), each bid as a share of the "
        "bidder's FAAB left before it; how often any bid reached 20/30/40/50%. Descriptive only."))
    r.register(IDEA, "curve", primary=False, spec="Every grid value's net points against today's bar, paired SE.")
    r.register(IDEA, "slope_by_season", primary=False, spec="The line's slope by season and position.")
    print("registered", REG)


def prep(scratch: Path):
    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    C.LAST_WEEK[2026] = LAST_2026
    rows = E.augmented_rows(print)
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    pred = E.walk(D, cols, lambda p: OM.FEATURES[p], positions=POS)
    out = []
    for i, r in enumerate(rows):
        if r["pos"] not in POS or r["season"] < 2021:
            continue
        p = pred[i]
        out.append({"s": r["season"], "w": r["week"], "pos": r["pos"], "team": r["team"],
                    "id": str(r.get("sleeper_id") or ""), "name": r.get("name"), "played": bool(r.get("played")),
                    "actual": r.get("actual"), "pred": None if math.isnan(p) else round(float(p), 3),
                    "sleeper": r.get("sleeper"), "p_play": r.get("p_play")})
    (scratch / "kdef_rows.json").write_text(json.dumps(out))
    got = defaultdict(int)
    for r in out:
        got[(r["s"], r["pos"], r["pred"] is not None)] += 1
    print(sorted(got.items()))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    elif cmd == "prep":
        prep(Path(sys.argv[2]))
    else:
        import bars_score  # noqa: E402  (same folder)
        getattr(bars_score, cmd)(Path(sys.argv[2]))          # score | extras | record
