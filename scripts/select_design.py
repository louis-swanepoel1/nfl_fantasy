"""Step 2 of choosing the decision matrix: the design per position.

Rolling origin (scripts/protocol.py). Every design in matrix.DESIGNS is
predicted walk-forward on every season 2020-2026 (each week fitted only on
earlier weeks; "helped" uses, in each season, the factors select_factors.py
chose on the seasons before it). For each season Y from 2021, the design per
position is chosen ONLY on seasons before Y (protocol.choose: lowest error
pooled, each season equal weight, and not beaten in a majority of them), then
scored on Y. The live board's design (2026) is chosen on 2021-2025, and a
change from the design in use must also clear protocol.adopt over 2021-2026.

A design that is only Sleeper's number (raw_sleeper, sleeper) is scored as the
benchmark but never chosen.

    python scripts/select_factors.py && python scripts/select_design.py   # ~15 minutes, numpy
Writes reports/design_selection.json (matrix.load_selection reads "choice"
and "helped") and the "designs" section of reports/protocol.json. The matrix is a
benchmark (owner's rule: the page runs on scripts/own_model.py); the weekly
champion/challenger loop grades own_model (scripts/challengers.py).

The design in use (the previous champion, which may be a "+group" design the old
challenger loop promoted) is walked like every candidate and replaced only through
protocol.adopt (`live_choice`). Every replacement is appended to the selection
file's "promotions" history, which is carried forward on each rewrite
(`carry_promotions`).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matrix as M  # noqa: E402
import protocol as P  # noqa: E402
from sources import ROOT  # noqa: E402

try:   # the walk is offline analysis (numpy); live_choice and carry_promotions are stdlib
    import numpy as np
    import calibrate as C  # noqa: E402
    import select_factors as SF  # noqa: E402
except ImportError:
    np = C = SF = None

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
SLEEPER_ONLY = P.SLEEPER_ONLY
CANDIDATES = [d for d in M.DESIGNS if d not in SLEEPER_ONLY]
SEASONS = list(range(P.FIRST_SEASON, P.CURRENT + 1))
TARGETS = list(range(P.FIRST_SCORED, P.CURRENT + 1))
PROTOCOL_OUT = ROOT / "reports" / "protocol.json"


def save_section(section: str, data, path: Path = PROTOCOL_OUT) -> None:
    out = json.loads(path.read_text()) if path.exists() else {}
    out[section] = data
    path.write_text(json.dumps(out, indent=1, default=str))


def _r(x, k=4):
    return None if x is None else round(float(x), k)


def rolling_choices(tab: dict, pooling: str | None = None) -> dict:
    """{Y: {pos: choose(...)}}: season Y's design chosen on the seasons before it."""
    out = {}
    for Y in TARGETS:
        out[Y] = {}
        for p in POSITIONS:
            sel = P.selection_seasons(Y, tab[p]["n"])
            out[Y][p] = P.choose(tab[p]["mae"], tab[p]["beats"], sel, CANDIDATES, Y, pooling)
    return out


def old_choices(tab_old: dict) -> dict:
    """The old protocol: lowest error on last season alone."""
    out = {}
    for Y in TARGETS:
        out[Y] = {}
        for p in POSITIONS:
            mae = tab_old[Y][p]["mae"]
            have = [d for d in CANDIDATES if mae.get(d, {}).get(Y - 1) is not None]
            out[Y][p] = min(have, key=lambda d: mae[d][Y - 1]) if have else "all"
    return out


def score_protocol(D, pred, bench, mask, label_b="protocol") -> dict:
    """Per season and position, plus pooled (equal weights over 2021-2026): gain of `pred` over `bench`."""
    out = {}
    for p in POSITIONS + ("ALL",):
        m = mask & ((D.pos == p) if p != "ALL" else True)
        per = C.by_season(D, bench, pred, m, TARGETS)
        out[p] = {"seasons": {Y: per[Y] for Y in TARGETS},
                  "pooled": P.pooled({Y: d for Y, d in per.items() if d.get("n")})}
    return out


def build(D, fsel: dict, previous: dict, log=print) -> dict:
    t = time.time()
    fixed = [d for d in M.DESIGNS if d != "helped"]
    preds = C.walk_seasons(D, {d: C.design_fn(d) for d in fixed}, SEASONS)
    roll = {**{s: {} for s in SEASONS}, **fsel["rolling"]}
    roll_pol = {**{s: {} for s in SEASONS}, **fsel["rolling_policy"]}
    preds["helped"] = C.walk_seasons(D, lambda s: {"helped": C.design_fn("helped", roll[s])}, SEASONS)["helped"]
    pol = dict(preds)
    pol["helped"] = C.walk_seasons(D, lambda s: {"helped": C.design_fn("helped", roll_pol[s])}, SEASONS)["helped"]
    log(f"designs walked ({time.time() - t:.0f}s)")
    tab = C.design_tables(D, preds, SEASONS, M.DESIGNS)
    tab_pol = C.design_tables(D, pol, SEASONS, M.DESIGNS)
    # Old protocol: factors and design chosen on last season alone.
    tab_old, old_helped = {}, np.full(D.n, np.nan)
    for Y in TARGETS:
        h = C.walk_seasons(D, {"h": C.design_fn("helped", fsel["last_season_only"].get(Y, {}))}, [Y - 1, Y])["h"]
        pr = dict(preds, helped=h)
        tab_old[Y] = C.design_tables(D, pr, [Y - 1], M.DESIGNS)
        k = D.season == Y
        old_helped[k] = h[k]
    log(f"old protocol walked ({time.time() - t:.0f}s)")

    rc = rolling_choices(tab)
    rc_pol = rolling_choices(tab_pol, "policy")
    oc = old_choices(tab_old)
    proto = C.splice(D, preds, {Y: {p: rc[Y][p]["choice"] for p in POSITIONS} for Y in TARGETS})
    proto_pol = C.splice(D, pol, {Y: {p: rc_pol[Y][p]["choice"] for p in POSITIONS} for Y in TARGETS})
    old_preds = dict(preds, helped=old_helped)
    old = C.splice(D, old_preds, {Y: oc[Y] for Y in TARGETS})
    sleeper = preds["raw_sleeper"]
    own_best = C.splice(D, preds, {Y: {p: min(("own", "own_split"),
                                               key=lambda d: rc[Y][p]["pooled"].get(d, 9e9)) for p in POSITIONS}
                                   for Y in TARGETS})
    mask = (D.graded & np.isin(D.season, TARGETS) & ~np.isnan(proto) & ~np.isnan(old) & ~np.isnan(sleeper)
            & ~np.isnan(proto_pol))
    scores = {"protocol_vs_sleeper": score_protocol(D, proto, sleeper, mask),
              "protocol_vs_last_season_only": score_protocol(D, proto, old, mask),
              "policy_pooling_vs_equal": score_protocol(D, proto_pol, proto, mask),
              "own_vs_sleeper": score_protocol(D, own_best, sleeper, mask & ~np.isnan(own_best)),
              "last_season_only_vs_sleeper": score_protocol(D, old, sleeper, mask)}

    # Live: chosen on 2021-2025; a change from the design in use must clear the adoption rule.
    # The design in use is walked too, even a "+group" design the old challenger loop promoted
    # (MX-8): it is compared through the adoption rule, never replaced unseen.
    live = rc[P.CURRENT]
    extra = sorted({d for d in previous.values() if d and d not in preds})
    for d in extra:
        try:
            preds[d] = C.walk_seasons(D, {d: C.design_fn(d)}, SEASONS)[d]
        except Exception as e:  # noqa: BLE001  (an unknown design: live_choice says so)
            log(f"previous design {d} can't be walked: {type(e).__name__}: {e}")
    walked = [d for d in extra if d in preds]
    prev_tab = C.design_tables(D, preds, SEASONS, list(M.DESIGNS) + walked) if walked else tab

    def verdict_fn(p, prev, new):
        if prev not in preds:
            return None
        return P.adopt({s: d for s, d in prev_tab[p]["beats"][(prev, new)].items() if s in TARGETS})

    choice, adoption = live_choice({p: live[p]["choice"] for p in POSITIONS}, previous, verdict_fn)
    log(f"live: selected {({p: live[p]['choice'] for p in POSITIONS})}, in use {choice}")

    # 2026, untouched by its own selection: the board's accuracy note.
    confirm = {}
    for p in POSITIONS:
        m = tab[p]["mask"] & (D.season == P.CURRENT)
        if not m.any():
            continue
        for d in M.DESIGNS:
            confirm.setdefault(d, {})[p] = {"n": int(m.sum()), "mae": _r(np.abs(preds[d][m] - D.actual[m]).mean(), 3)}
        confirm.setdefault("chosen", {})[p] = (confirm.get(choice[p]) or {}).get(p) or {
            "n": int(m.sum()), "mae": _r(np.abs(preds[choice[p]][m] - D.actual[m]).mean(), 3)}
        confirm.setdefault("sleeper", {})[p] = confirm["raw_sleeper"][p]
        confirm.setdefault("old", {})[p] = confirm["raw_model"][p]

    def table(tb):
        return {p: {"n": {s: tb[p]["n"].get(s) for s in SEASONS},
                    "mae": {d: {s: _r(v) for s, v in tb[p]["mae"][d].items()} for d in M.DESIGNS},
                    "vs_sleeper": {d: {s: tb[p]["beats"][("raw_sleeper", d)].get(s) for s in SEASONS}
                                   for d in M.DESIGNS if d != "raw_sleeper"}}
                for p in POSITIONS}

    out = {
        "protocol": ("rolling origin: each season 2021-2026 predicted walk-forward, its factors and designs chosen "
                     "only on seasons before it (scripts/protocol.py)"),
        "selection_season": f"{P.selection_seasons(P.CURRENT)[0]}-{P.selection_seasons(P.CURRENT)[-1]}",
        "selection_seasons": P.selection_seasons(P.CURRENT),
        "confirm_season": P.CURRENT, "confirm_weeks": f"2-{C.proto_weeks(P.CURRENT)[-1]}",
        "pooling": P.POOLING,
        "choice": choice, "selected": {p: live[p]["choice"] for p in POSITIONS}, "previous": previous,
        "adoption": adoption,
        "helped": {k: {"keep": v["keep"], "helps_by": v.get("helps_by"), "seasons_hurt": v.get("seasons_hurt")}
                   for k, v in fsel["factors"].items()},
        "rule": ("Sleeper-only designs (raw_sleeper, sleeper) are scored as the benchmark but never chosen. "
                 "Choice for season Y: lowest MAE pooled over the seasons before Y (equal weights), not beaten "
                 "(by >1 SE) in a majority of them. A change from the design in use must win pooled over 2021-2026 "
                 "by >2 SE and >=0.5%, win or tie in 4+ of 6 seasons, with no season (2026 included) clearly worse (z < -2)."),
        "selection": {p: {"pooled_mae": live[p]["pooled"], "beaten_in": live[p]["beaten"]} for p in POSITIONS},
        "rolling": {Y: {p: rc[Y][p]["choice"] for p in POSITIONS} for Y in TARGETS},
        "rolling_policy": {Y: {p: rc_pol[Y][p]["choice"] for p in POSITIONS} for Y in TARGETS},
        "last_season_only": oc,
        "confirm": confirm,
        "seasons": table(tab),
        "scores": scores,
    }
    log(f"done ({time.time() - t:.0f}s)")
    return out


# ---------------------------------------------------------------------------
# The design in use and its history (stdlib: tests run without numpy)
# ---------------------------------------------------------------------------
def live_choice(selected: dict, previous: dict, verdict_fn) -> tuple[dict, dict]:
    """(design in use per position, adoption record per position that changed or was asked to).
    `selected`: the rolling choice for the current season; `previous`: the design in use;
    verdict_fn(pos, prev, new) -> protocol.adopt verdict of prev -> new, or None when the design in
    use can't be scored (it no longer exists). A change replaces the design in use only through
    the adoption rule; a design in use that can't be scored is replaced, and the record says why."""
    choice, adoption = {}, {}
    for p, new in selected.items():
        prev = previous.get(p)
        if prev is None or prev == new:
            choice[p] = new
            continue
        v = verdict_fn(p, prev, new)
        if v is None:
            adoption[p] = {"from": prev, "to": new, "adopt": True,
                           "reasons": [f"the design in use ({prev}) can't be scored any more"]}
            choice[p] = new
            continue
        adoption[p] = {"from": prev, "to": new, **v}
        choice[p] = new if v["adopt"] else prev
    return choice, adoption


def carry_promotions(old_sel: dict, adoption: dict, when: str) -> list[dict]:
    """The selection file's promotion history, carried forward (MX-8): everything already recorded
    (the challenger loop's and earlier runs'), plus each replacement this run adopted."""
    hist = list((old_sel or {}).get("promotions") or [])
    for p, a in sorted(adoption.items()):
        if a.get("adopt") and a.get("from") != a.get("to"):
            hist.append({"date": when, "pos": p, "from": a["from"], "to": a["to"], "by": "select_design.py",
                         "rule": "protocol.adopt over 2021-2026", "reasons": a.get("reasons") or []})
    return hist


def main():
    ap = argparse.ArgumentParser()
    ap.parse_args()
    t = time.time()
    D = C.Data(C.load_rows(), C.opponents())
    print(f"{D.n} rows ({time.time() - t:.0f}s)", flush=True)
    fsel = SF.load()
    old_sel = json.loads(M.SELECTION.read_text()) if M.SELECTION.exists() else {}
    previous, _ = M.load_selection()
    previous = {p: previous[p] for p in POSITIONS if p in previous}
    out = build(D, fsel, previous, log=lambda m: print(m, flush=True))
    sel = {k: v for k, v in out.items() if k not in ("scores",)}
    sel["promotions"] = carry_promotions(old_sel, out["adoption"], time.strftime("%Y-%m-%d"))
    M.SELECTION.write_text(json.dumps(sel, indent=1, default=str))
    save_section("designs", {k: out[k] for k in ("protocol", "pooling", "choice", "selected", "previous", "adoption",
                                                 "rolling", "rolling_policy", "last_season_only", "scores")})
    for p in POSITIONS:
        sc = out["scores"]["protocol_vs_sleeper"][p]
        print(f"{p}: in use {out['choice'][p]} (selected {out['selected'][p]}, was {previous.get(p)}) | vs Sleeper "
              + " ".join(f"{Y}:{(d or {}).get('pct')}" for Y, d in sc["seasons"].items())
              + f" pooled {sc['pooled']['pct']} z {sc['pooled']['z']}")


if __name__ == "__main__":
    main()
