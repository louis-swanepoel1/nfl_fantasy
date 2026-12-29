"""The evaluation protocol: rolling origin over every season (stdlib only).

Every rule that decides what the board uses lives here, so there is one place
to read or change it.

Rolling origin
    Every season Y from FIRST_SCORED (2021) to the current one is predicted
    walk-forward: each week from a model fitted only on earlier weeks. Anything
    chosen for Y (factors, design) is chosen ONLY on seasons before Y
    (`selection_seasons`). The current season is scored the same way, untouched
    by its own selection. 2020 is a warm-up: walked forward it has no earlier
    season to learn from, unlike every live board, so it is used only to select
    for 2021, when nothing else exists.

Selection (`choose`)
    Among the candidates, the one with the lowest error pooled over the
    selection seasons (each season equal weight: POOLING; the data-policy
    weights were tested too, reports/protocol.md), that is NOT beaten in a
    majority of those seasons. "Beaten" in a season means another candidate is
    more accurate there by more than TIE_SE standard errors (paired, clustered
    by team-game). If every candidate is beaten in a majority, the lowest pooled
    error wins.

Adoption (`adopt`, `verdict`): any change to what the board uses (a factor, a design, a
    role rule, a challenger) must, scored rolling-origin over ADOPT_SEASONS:
      1. win pooled by more than SE_BAR standard errors and by MIN_PCT of the error,
      2. win or tie (within TIE_SE) in at least seasons_needed(n) of the n seasons (4 of 6),
      3. the season check (season_guard): no season clearly worse (z < SEASON_BLOCK_Z), or exactly
         one, which is remembered, not a veto (owner, 25 Dec 2026; RULE): the change is adopted with
         a season guard naming that season and its z ("adopt with guard"). Two or more seasons
         clearly worse block; so does exactly one when it is the latest complete season (current - 1)
         and a cause is measured (a targeted subset named before scoring below SEASON_BLOCK_Z in that
         season and below -TIE_SE in the current season so far).
    The sound-and-not-harmful path (owner, 27 Nov) is looser: a stated reason, pooled and
    targeted-rows z >= SOUND_Z, and condition 3 only (no season count).
    The current season is one season, not a veto (owner, 24 Dec 2026: "2026 should not be the
    final call every time"; RULE): it is reported in every verdict ("current") and counts as
    one season in the season check, like any other. "no <current> rows" fails every path only when the
    current season is entirely absent from the scored frame (a broken frame).
    Pooled-only seasons (owner, 25 Dec 2026, longer history: "Widen; old seasons pooled only"; 26 Dec
    2026: "QB, K, DEF only"): the wide window scores QB, K and DEF from ADOPT_FROM (2013;
    seasons_for(pos, wide=True)) and RB, WR and TE on ADOPT_SEASONS exactly as today. A season before
    POOLED_ONLY_BEFORE (2021) counts in the pooled gain and SE only: never in the season check (so never
    a block, a season guard or a guard trigger, whatever its z) and never in the wins-or-ties count or
    seasons_needed. verdict(pooled_only=...) names them; with none, verdicts are today's.

The season check (`season_check`, `clearly_worse`, `season_guard`): THE one test of "a season
    clearly worse" (z < SEASON_BLOCK_Z); season_check lists (counts) them and season_guard turns the
    count into none / guard / blocked. verdict(), own_model.switch_verdict and returns_fit's
    week_verdict_detail / later_verdict_detail all read season_guard; no other copy of the cut exists.

Seeds (`DEFAULT_SEEDS`, `seed_merge`, `seed_spread`; owner, 27 Dec 2026: "Build both (Recommended)"): an arm
    that refits trees or boosted models registers 3 seeds (Registry.register(refits=True)); seed_merge folds
    the seeds into one per_season (the median-z seed plus every seed's z, `seed_z`), and a season blocks only
    when its z is below SEASON_BLOCK_Z on every seed. Single-seed input reads exactly as before.

The owner's rule: a design that is only Sleeper's number (raw_sleeper,
sleeper) is scored as the benchmark but never chosen (SLEEPER_ONLY).

Pre-registration (`Registry`, `registry_table`): "one variant per idea, named before the run,
every variant reported". A run registers each variant (idea, variant, spec, time, git commit) in
a JSON-lines file under reports/registry/ before any result exists, then records results against
it. One primary variant per idea; others are diagnostics, reported and never adopted. verdict()
given a registry_entry refuses anything but the idea's primary registered before its result.
"""
from __future__ import annotations

import datetime
import json
import math
import subprocess
from pathlib import Path

FIRST_SEASON = 2020
FIRST_SCORED = 2021
CURRENT = 2026
WARMUP = 2020
ADOPT_SEASONS = tuple(range(FIRST_SCORED, CURRENT + 1))   # 2021-2026
POOLED_ONLY_BEFORE = FIRST_SCORED   # wide window: a season before 2021 is pooled only (gain and SE; no check, no count)
ADOPT_FROM = {"QB": 2013, "K": 2013, "DEF": 2013, "RB": 2021, "WR": 2021, "TE": 2021}   # wide window, first scored


def seasons_for(pos: str | None = None, wide: bool = False) -> tuple:
    """A position's adoption seasons: ADOPT_SEASONS (today), or with wide its ADOPT_FROM season to CURRENT
    (QB, K, DEF 2013-26; RB, WR, TE 2021-26, today's; ALL / None / unknown: the earliest of ADOPT_FROM)."""
    if not wide:
        return ADOPT_SEASONS
    first = ADOPT_FROM.get(pos, min(ADOPT_FROM.values()))
    return tuple(range(first, CURRENT + 1))


def pooled_only_seasons(seasons) -> tuple:
    """The seasons of `seasons` that count in the pooled gain and SE only (before POOLED_ONLY_BEFORE)."""
    return tuple(s for s in seasons if s < POOLED_ONLY_BEFORE)


def _pooled_only(pooled_only) -> tuple:
    """pooled_only as a sorted tuple; a season from POOLED_ONLY_BEFORE on is refused (ValueError): only an
    older season may sit outside the season check and the count, so no caller can hide a 2021+ season."""
    po = tuple(sorted(set(pooled_only or ())))
    late = [s for s in po if s >= POOLED_ONLY_BEFORE]
    if late:
        raise ValueError(f"pooled-only seasons must be before {POOLED_ONLY_BEFORE}: {late}")
    return po

SE_BAR = 2.0         # pooled gain must exceed this many standard errors (strict and small-win paths)
MIN_PCT = 0.005      # the strict "2-SE" label also needs 0.5% of the error; the small-win path has no floor
SOUND_Z = -1.0       # sound path: pooled and targeted-rows z at least this, and no season clearly worse (no count)
WATCH_Z = 1.5        # watch list: pooled z from here to SE_BAR with the season count and check met; never adopted
HOLD_Z = 1.0         # keep or remove: an adopted change stays while its pooled z is at least this
PATH_STRICT, PATH_SMALL, PATH_SOUND = "2-SE", "small win", "sound"
# Honest booking: expected realised gain = measured pooled gain x the share that showed up in
# later seasons (reports/research_small_wins.md, "The replay": per season held / measured when passed).
REALISED = {
    PATH_STRICT: 0.69,   # bar A: +0.742% a season held against +1.07% measured
    PATH_SMALL: 0.15,    # "only B adds": +0.051% against +0.33% (CLAUDE.md's "about a fifth")
    PATH_SOUND: 0.16,    # bar S, the sound path's numbers alone: +0.011% against +0.07%; the judgement
                         # that a change models something real could not be replayed
}                        # a verdict that adopts nothing is booked at the small-win share
PROMOTION_CHARS = 140    # a promotion line, expected realised gain included, fits in this
TIE_SE = 1.0         # within this many SE of zero counts as a tie
MIN_SEASONS = 4      # wins or ties in at least 4 of the 6 seasons (seasons_needed(6))
SEASON_SHARE = (2, 3)  # 2-SE and small-win paths: wins or ties in ceil(2n/3) of n seasons: 4/6, 4/5, 3/4, 2/3, 2/2, 1/1
SEASON_BLOCK_Z = -2.0  # a season below this z is "clearly worse" (the current one included): one is remembered
# by a season guard, two or more block every path (season_guard)
DEFAULT_SEEDS = 3      # an arm that refits trees or boosted models runs this many seeds (owner, 27 Dec 2026:
# "Build both (Recommended)"; reports/harness_review.md R4): a season blocks only when EVERY seed's z is below
# SEASON_BLOCK_Z (seed_merge, season_check); deterministic arms (Base, linear) run one and register none
RULE = "season-guard-r3-2026-12-25"   # the season rule verdict() applies: one season clearly worse is remembered,
# not a veto (owner, 25 Dec 2026, reports/one_season_blocks.md section 2). Lines recorded before keep their own
# rule: "season-equal-r2-2026-12-24" (any one season blocked; sound path without the count, 24 Dec) and
# "season-equal-2026-12-24"
POOLING = "equal"    # "equal" (each season the same weight) or "policy" (each past season 0.7 of the next)
POLICY_DECAY = 0.7

SLEEPER_ONLY = {"raw_sleeper", "sleeper"}
TOL = 0.002          # factor selection: dropping a factor must cost >= this many points of MAE


def selection_seasons(Y: int, available=None) -> list[int]:
    """Seasons whose results may choose anything for season Y: every scored
    season before Y (2021 on), or the 2020 warm-up when there is none."""
    avail = set(available) if available is not None else set(range(FIRST_SEASON, CURRENT + 1))
    sel = [s for s in range(FIRST_SCORED, Y) if s in avail]
    if not sel and WARMUP < Y and WARMUP in avail:
        sel = [WARMUP]
    return sel


def season_weights(seasons, Y: int | None = None, pooling: str | None = None) -> dict[int, float]:
    """Weights that sum to 1. "equal": every season the same. "policy": the
    data policy's past-season decay, each season 0.7 of the one after it."""
    seasons = list(seasons)
    if not seasons:
        return {}
    pooling = pooling or POOLING
    if pooling == "equal":
        return {s: 1.0 / len(seasons) for s in seasons}
    top = (Y - 1) if Y is not None else max(seasons)
    raw = {s: POLICY_DECAY ** (top - s) for s in seasons}
    tot = sum(raw.values())
    return {s: v / tot for s, v in raw.items()}


def pooled(per_season: dict, weights: dict | None = None) -> dict:
    """Pool per-season paired comparisons ({season: {gain, se, mae_a, mae_b, n}};
    gain + = B better). Seasons share no team-games, so they are independent:
    gain = sum w*g, se = sqrt(sum w^2 se^2)."""
    rows = {s: d for s, d in per_season.items() if d and d.get("n")}
    if weights is None:
        weights = season_weights(rows)
    rows = {s: d for s, d in rows.items() if weights.get(s)}
    if not rows:
        return {"gain": 0.0, "se": None, "z": None, "pct": None, "mae_a": None, "mae_b": None, "n": 0, "seasons": 0}
    tw = sum(weights[s] for s in rows)
    w = {s: weights[s] / tw for s in rows}
    gain = sum(w[s] * d["gain"] for s, d in rows.items())
    mae_a = sum(w[s] * d["mae_a"] for s, d in rows.items())
    mae_b = sum(w[s] * d["mae_b"] for s, d in rows.items())
    if any(d.get("se") is None for d in rows.values()):
        se = None
    else:
        se = math.sqrt(sum((w[s] * d["se"]) ** 2 for s, d in rows.items()))
    if se is None:
        z = None
    elif se == 0:
        z = 0.0 if gain == 0 else None
    else:
        z = gain / se
    return {"gain": round(gain, 4), "se": None if se is None else round(se, 4),
            "z": None if z is None else round(z, 2), "pct": round(gain / mae_a, 4) if mae_a else None,
            "mae_a": round(mae_a, 4), "mae_b": round(mae_b, 4), "n": sum(d["n"] for d in rows.values()),
            "seasons": len(rows)}


def _z(d: dict | None) -> float | None:
    if not d or not d.get("n"):
        return None
    if d.get("z") is not None:
        return d["z"]
    if d.get("se") == 0:
        return 0.0 if d.get("gain") == 0 else None
    return None


def wins_or_ties(d: dict | None) -> bool:
    """B is better in this season, or within TIE_SE standard errors of A."""
    z = _z(d)
    return z is not None and z >= -TIE_SE


def seasons_needed(n: int) -> int:
    """Seasons won or tied that a change needs out of n scored: ceil(2n/3) (4 of 6)."""
    a, b = SEASON_SHARE
    return -(-a * int(n) // b) if n > 0 else 0


def clearly_worse(z) -> bool:
    """THE season cut: a season's z below SEASON_BLOCK_Z (exactly the cut does not block; None never does)."""
    return z is not None and z < SEASON_BLOCK_Z


def season_check(per_season: dict, pooled_only=()) -> list[dict]:
    """THE season check (one method): the seasons clearly worse, [{season, z, gain}], sorted; [] when
    none. per_season: {season: paired comparison ({gain, se, z, n})} or {season: plain z (or None)}.
    A comparison with rows, a negative gain and no computable z (se 0) also blocks; a plain None, or a
    season without rows, is no evidence and never blocks. verdict(), own_model.switch_verdict and
    returns_fit.week_verdict / later_verdict all read this. pooled_only: seasons never returned, whatever
    their z (the wide window's seasons before POOLED_ONLY_BEFORE), so season_guard never sees them."""
    out = []
    skip = set(_pooled_only(pooled_only))
    for s, d in sorted((per_season or {}).items(), key=lambda kv: kv[0]):
        if s in skip:
            continue
        if isinstance(d, dict):
            if not d.get("n"):
                continue
            z, gain = _z(d), d.get("gain")
            # Seeds (DEFAULT_SEEDS, seed_merge): a comparison carrying `seed_z` with 2+ values (every seed's z)
            # is clearly worse only when EVERY seed's z is below SEASON_BLOCK_Z; its row then carries seed_z.
            # Without seed_z (or with one value) the check below is exactly the single-seed one.
            sz = d.get("seed_z")
            if sz is not None and len(sz) >= 2:
                if all(clearly_worse(x) for x in sz):
                    out.append({"season": s, "z": z, "gain": gain, "seed_z": list(sz)})
                continue
            if clearly_worse(z) or (z is None and gain is not None and gain < 0):
                out.append({"season": s, "z": z, "gain": gain})
        elif clearly_worse(d):
            out.append({"season": s, "z": d, "gain": None})
    return out


def cause_measured(cause, season, current: int = CURRENT) -> bool:
    """A cause is measured for a season clearly worse when a targeted subset NAMED BEFORE SCORING is
    also below SEASON_BLOCK_Z in that season AND below -TIE_SE in the current season so far. cause:
    that subset's {season: z or paired comparison}; None (no subset named) measures nothing."""
    if not cause:
        return False
    get = lambda s: cause.get(s, cause.get(str(s)))  # noqa: E731
    zs, zc = (_z(x) if isinstance(x, dict) else x for x in (get(season), get(current)))
    return zs is not None and zs < SEASON_BLOCK_Z and zc is not None and zc < -TIE_SE


def season_guard(blocks: list[dict], current: int = CURRENT, cause: dict | None = None) -> dict:
    """THE season rule (RULE, owner 25 Dec 2026) on season_check's list: one season clearly worse is
    remembered, not a veto. Returns {"state", "guard", "fails"}:
      no season below the cut     state "none",    guard None,            fails []
      exactly one                 state "guard",   guard {season, z},     fails []   (adopt with guard)
      two or more                 state "blocked", guard None,            fails [one reason per season]
      exactly one, the latest complete season (current - 1), with cause_measured: state "blocked".
    The caller adopts with the guard only when every other condition of its path is met."""
    blocks = list(blocks or [])
    if not blocks:
        return {"state": "none", "guard": None, "fails": []}
    if len(blocks) >= 2:
        return {"state": "blocked", "guard": None, "fails": [season_block_reason(b) for b in blocks]}
    b = blocks[0]
    if int(b["season"]) == current - 1 and cause_measured(cause, b["season"], current):
        return {"state": "blocked", "guard": None,
                "fails": [season_block_reason(b) + ", the latest complete season, with a measured cause"]}
    return {"state": "guard", "guard": {"season": b["season"], "z": b["z"]}, "fails": []}


def season_block_reason(b: dict) -> str:
    """The words for one season the check blocks."""
    return f"{b['season']} clearly worse ({seed_spread(b)}, below {SEASON_BLOCK_Z:g})"


def seed_merge(by_seed: dict) -> dict:
    """Several seeds of one retrained comparison as one per_season: {seed: per_season} -> per_season.
    Each season is the comparison of the median-z seed (the middle of the sorted z; the lower middle for
    an even count) plus `seed_z`, every seed's z, sorted. A season missing from a seed, without rows or
    without a computable z contributes no z. pooled(), wins_or_ties(), season_check() and verdict() read
    the result as an ordinary per_season; season_check blocks such a season only on every seed."""
    seasons = sorted({s for ps in (by_seed or {}).values() for s in (ps or {})})
    out = {}
    for s in seasons:
        have = [(sd, (ps or {}).get(s)) for sd, ps in (by_seed or {}).items()]
        have = [(sd, d) for sd, d in have if isinstance(d, dict) and d.get("n")]
        if not have:
            continue
        scored = sorted(((_z(d), d) for _, d in have if _z(d) is not None), key=lambda t: t[0])
        if scored:
            mid = scored[(len(scored) - 1) // 2][1]
        else:
            mid = have[0][1]
        out[s] = dict(mid, seed_z=[z for z, _ in scored])
    return out


def _fmt_z(x) -> str:
    return str(round(x, 2)) if isinstance(x, (int, float)) else str(x)


def seed_spread(d: dict) -> str:
    """A season's z with its seed spread: 'z -1.0 (seeds -2.3 to -1.0, 3)' with 2+ seed z's, 'z -1.0'
    without (the single-seed text, unchanged)."""
    z = d.get("z") if d.get("z") is not None or not d.get("n") else _z(d)
    sz = d.get("seed_z") or []
    if len(sz) < 2:
        return f"z {z}"
    return f"z {z} (seeds {_fmt_z(min(sz))} to {_fmt_z(max(sz))}, {len(sz)})"


def season_line(per_season: dict) -> list[str]:
    """One line per season with rows, oldest first: '2025: gain +0.012, z -1.0 (seeds -2.3 to -1.0, 3)'.
    The report helper for a season-by-season table; the seed spread sits beside each z (seed_spread)."""
    out = []
    for s, d in sorted((per_season or {}).items(), key=lambda kv: kv[0]):
        if not isinstance(d, dict) or not d.get("n"):
            continue
        g = d.get("gain")
        gtxt = "gain None" if g is None else f"gain {g:+.4f}"
        out.append(f"{s}: {gtxt}, {seed_spread(d)}")
    return out


def season_blocks(have: dict) -> list[dict]:
    """Seasons clearly worse among comparisons with rows (kept name; season_check is the method)."""
    return season_check(have)


_ABSENT = object()   # verdict() called without a registry entry: the rule unchanged


def _conditions(per_season: dict, current: int, seasons, pooling: str | None, cause: dict | None = None,
                pooled_only=()) -> dict:
    """The measured conditions the paths read: pooled gain; the season count (count_fails: 2-SE and
    small-win paths only); the season check (season_guard: one season clearly worse is a guard, not a
    fail) plus the current season's absence (block_fails: every path, the sound one included).
    season_fails = count_fails + block_fails (kept for the old readers). The current season counts as
    one season; only its absence from the frame fails on its own. strict_fails: the count and every
    season clearly worse (the watch list reads it, as before the guard). pooled_only: seasons in `have`
    and the pooled gain and SE only; removed before the season check and the count (never in blocks, the
    guard, block_fails, strict_fails, k or need)."""
    po = set(_pooled_only(pooled_only))
    have = {s: per_season.get(s) for s in seasons if per_season.get(s) and per_season[s].get("n")}
    p = pooled(have, season_weights(have, current + 1, pooling))
    z_fail = size_fail = None
    if p["z"] is None or p["z"] <= SE_BAR:
        z_fail = f"pooled gain not above {SE_BAR:g} SE (z {p['z']})"
    if p["pct"] is None or p["pct"] < MIN_PCT:
        size_fail = (f"pooled gain under {100 * MIN_PCT:g}% of the error "
                     f"({None if p['pct'] is None else round(100 * p['pct'], 2)}%)")
    counted = [s for s in seasons if s not in po]
    k = sum(1 for s in have if s not in po and wins_or_ties(have[s]))
    need = seasons_needed(len(counted))
    count_fails = [f"wins or ties in {k} of {len(counted)} seasons (needs {need})"] if k < need else []
    blocks = season_check(have, po)
    guard = season_guard(blocks, current, cause)
    block_fails = list(guard["fails"])
    strict = count_fails + [season_block_reason(b) for b in blocks]
    cur = per_season.get(current)
    if not cur or not cur.get("n"):
        block_fails.append(f"no {current} rows")    # the current season absent from the frame: broken
        strict.append(f"no {current} rows")
        cur_out = None
    else:
        cur_out = {"season": current, "gain": cur["gain"], "z": _z(cur), "pct": cur.get("pct"), "n": cur["n"]}
    return {"have": have, "pooled": p, "k": k, "z_fail": z_fail, "size_fail": size_fail,
            "count_fails": count_fails, "block_fails": block_fails, "season_fails": count_fails + block_fails,
            "need": need, "blocks": blocks, "current": cur_out, "guard": guard, "strict_fails": strict}


def verdict(per_season: dict, subset: dict | None = None, sound: str | None = None, current: int = CURRENT,
            seasons=ADOPT_SEASONS, pooling: str | None = None, registry_entry=_ABSENT,
            cause: dict | None = None, pooled_only=None) -> dict:
    """THE adoption rule (CLAUDE.md "How a change is adopted"): the one implementation. adopt(),
    own_model.adopt_verdict and the challengers loop all call it.
    per_season: {season: paired comparison of A and the change B on identical rows, gain + = B better}.
    subset: the same comparison pooled over the rows the change targets ({gain, se, z, n}).
    sound: the stated reason the change models something real (None or blank: the sound path is closed).
    Paths, first that passes. Every path needs the season check (RULE, season_guard) and the current
    season present in the frame (it counts as one season, never a veto): no season at z <
    SEASON_BLOCK_Z, or exactly one, remembered by a guard (adopt True, verdict "adopt with guard",
    guard {season, z}); two or more block, and so does exactly one that is the latest complete season
    (current - 1) when `cause` is measured (cause_measured: cause = the per-season z of a targeted
    subset named before scoring; None: no cause measured). The 2-SE and small-win paths also need the season count:
    wins or ties in seasons_needed(n) of the n seasons (4 of 6). The sound path has no count.
      "2-SE"       pooled gain over SE_BAR SE and MIN_PCT of the error, the count, the check;
      "small win"  pooled gain over SE_BAR SE, no size floor, the count, the check;
      "sound"      a stated reason, pooled and targeted-rows z both >= SOUND_Z, the check (no count).
    "watch" (never an adoption) needs the count and no season clearly worse at all (as before the guard).
    Returns {"adopt", "path", "two_se" (why the strict path failed), "small_win" (why the small-win
    path failed), "reasons" (why the sound path failed), "watch", "expected_realised",
    "realised_factor", "pooled", "wins_or_ties", "seasons", "subset", "sound", "season_block"
    (seasons that block: [{season, z, gain}]), "seasons_needed", "current" ({season, gain, z, pct,
    n} or None), "rule" (RULE), "season_count_ok" (the count met; the sound path does not read it),
    "verdict" ("adopt", "adopt with guard" or "not adopted"), "guard" ({season, z} when adopted with a
    guard, else None), "season_guard" (season_guard's state: "none", "guard" or "blocked")}.
    registry_entry: optional, Registry.entry(idea, variant) (None there, an unregistered variant,
    refuses). pooled_only: seasons (of `seasons`) in the pooled gain and SE only, never in the season
    check, a guard, a guard trigger or the count (the wide window: pooled_only_seasons(seasons_for(pos,
    wide=True))); a season from POOLED_ONLY_BEFORE on raises ValueError; None or empty = today's verdict exactly; "pooled_only" in the result lists the ones
    with rows. Given, the change adopts only when it is
    the idea's pre-registered primary variant, registered before its result (else adopt False, path
    None, "registry" says why). Absent: the rule above unchanged, "registry" None."""
    po = _pooled_only(pooled_only)
    c = _conditions(per_season, current, seasons, pooling, cause, po)
    p = c["pooled"]
    small = [r for r in [c["z_fail"]] if r] + c["season_fails"]
    two = [r for r in (c["z_fail"], c["size_fail"]) if r] + c["season_fails"]
    out = {"adopt": False, "path": None, "two_se": two, "small_win": small, "reasons": [],
           "pooled": p, "wins_or_ties": c["k"], "subset": subset, "sound": sound,
           "seasons": {s: {"gain": d["gain"], "se": d.get("se"), "z": _z(d), "pct": d.get("pct"), "n": d["n"]}
                       for s, d in sorted(c["have"].items())},
           "season_block": c["blocks"], "seasons_needed": c["need"], "current": c["current"], "rule": RULE,
           "pooled_only": [s for s in po if s in c["have"]]}
    if not two:
        out.update(adopt=True, path=PATH_STRICT)
    elif not small:
        out.update(adopt=True, path=PATH_SMALL)
    else:
        reasons = []
        if not isinstance(sound, str) or not sound.strip():     # an empty or blank reason is no reason
            sound = out["sound"] = None
            reasons.append("no sound-path reason given")
        pz = p.get("z")
        if pz is None or pz < SOUND_Z:
            reasons.append(f"pooled worse beyond noise (z {pz})")
        if subset is not None and subset.get("n"):
            sz = subset.get("z")
            if sz is None or sz < SOUND_Z:
                reasons.append(f"worse on the rows it targets (z {sz}, n {subset['n']})")
        elif subset is not None and sound:
            reasons.append("no rows in the subset it targets")
        reasons += c["block_fails"]                              # the check, never the count
        out["reasons"] = reasons
        if not reasons:
            out.update(adopt=True, path=PATH_SOUND)
    # Seeds: per_season from seed_merge blocks a season only on every seed (season_check); "seasons" then
    # carries each season's seed_z, and a registry_entry with `seeds` N and a scored season with fewer than
    # N seed z's adds "seeds": {registered, run} (information only, never a refusal).
    for s, d in c["have"].items():
        if len(d.get("seed_z") or ()) >= 2:
            out["seasons"][s]["seed_z"] = list(d["seed_z"])
    out["registry"] = None
    if registry_entry is not _ABSENT:
        why = registry_refusal(registry_entry)
        if why:
            out.update(adopt=False, path=None, registry=why)
        want = registry_entry.get("seeds") if isinstance(registry_entry, dict) else None
        if want:
            ran = [len(d.get("seed_z") or ()) or 1 for d in c["have"].values()]
            if ran and min(ran) < int(want):     # informational: fewer seeds ran than registered; never refuses
                out["seeds"] = {"registered": int(want), "run": min(ran)}
    out["season_count_ok"] = not c["count_fails"]
    out["season_guard"] = c["guard"]["state"]
    out["guard"] = c["guard"]["guard"] if out["adopt"] else None
    out["verdict"] = ("adopt with guard" if out["guard"] else "adopt") if out["adopt"] else "not adopted"
    # Watch list: the season count and check hold (no season clearly worse) and the pooled gain is WATCH_Z
    # to SE_BAR SE. Never an adoption.
    out["watch"] = bool(not out["adopt"] and not c["strict_fails"] and p["z"] is not None
                        and WATCH_Z <= p["z"] <= SE_BAR)
    f = REALISED.get(out["path"], REALISED[PATH_SMALL])
    out["realised_factor"] = f
    out["expected_realised"] = None if p["pct"] is None else round(p["pct"] * f, 5)
    return out


NOT_PRIMARY = "not the pre-registered primary variant"
REGISTRY_DIR = Path(__file__).resolve().parent.parent / "reports" / "registry"


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="microseconds")


def _commit() -> str | None:
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10,
                           cwd=Path(__file__).resolve().parent)
        return r.stdout.strip() or None if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def registry_refusal(entry) -> str | None:
    """Why a registry entry may not be adopted (None: it may). Adoptable only when it is the idea's
    primary, has a registration time, and that time is not after its result's."""
    if not isinstance(entry, dict) or not entry.get("registered_at"):
        return f"{NOT_PRIMARY} (no registration)"
    if entry.get("primary") is not True:
        return f"{NOT_PRIMARY} (diagnostic variant)"
    if entry.get("result_at") and entry["result_at"] < entry["registered_at"]:
        return f"{NOT_PRIMARY} (registered after its result)"
    return None


class Registry:
    """Pre-registration for one research run: a JSON-lines file (one per run, path from the caller,
    normally under REGISTRY_DIR). register() before running, record() after; both append a line.
    Rules: exactly one primary per idea (a second raises), a variant is registered once, a result
    for an unregistered variant raises. Diagnostic variants (primary=False) must be registered too
    and are never adoptable (registry_refusal)."""

    def __init__(self, path):
        self.path = Path(path)
        self._reg: dict[tuple[str, str], dict] = {}
        self._res: dict[tuple[str, str], dict] = {}
        if self.path.exists():                       # a resumed run keeps its registrations
            for line in self.path.read_text().splitlines():
                if line.strip():
                    e = json.loads(line)
                    (self._reg if e.get("kind") == "register" else self._res)[(e["idea"], e["variant"])] = e

    def _append(self, e: dict):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps(e, default=str, sort_keys=True) + "\n")

    def primary(self, idea: str) -> str | None:
        return next((v for (i, v), e in self._reg.items() if i == idea and e["primary"]), None)

    def register(self, idea: str, variant: str, spec: str, primary: bool = True, seeds: int | None = None,
                 refits: bool = False) -> dict:
        """refits=True: the arm refits trees or boosted models, so it runs DEFAULT_SEEDS seeds unless
        `seeds` says otherwise. `seeds` is written on the line only when set; a deterministic arm
        (refits False, seeds None) writes the line exactly as before. seeds < 1 raises."""
        idea, variant = str(idea), str(variant)
        if seeds is None and refits:
            seeds = DEFAULT_SEEDS
        if seeds is not None:
            if isinstance(seeds, bool) or int(seeds) != seeds or int(seeds) < 1:
                raise ValueError(f"seeds must be a whole number of at least 1, not {seeds!r}")
            seeds = int(seeds)
        if (idea, variant) in self._reg:
            raise ValueError(f"{idea!r} / {variant!r} is already registered")
        if primary and self.primary(idea) is not None:
            raise ValueError(f"idea {idea!r} already has a primary variant ({self.primary(idea)!r}); "
                             f"register {variant!r} with primary=False (a diagnostic, never adopted)")
        e = {"kind": "register", "idea": idea, "variant": variant, "spec": str(spec), "primary": bool(primary),
             "at": _now(), "commit": _commit()}
        if seeds is not None:
            e["seeds"] = seeds
        self._append(e)
        self._reg[(idea, variant)] = e
        return e

    def record(self, idea: str, variant: str, result) -> dict:
        key = (str(idea), str(variant))
        if key not in self._reg:
            raise KeyError(f"{key[0]!r} / {key[1]!r} was not registered before its result")
        e = {"kind": "result", "idea": key[0], "variant": key[1], "primary": self._reg[key]["primary"],
             "registered_at": self._reg[key]["at"], "at": _now(), "result": result}
        self._append(e)
        self._res[key] = e
        return e

    def entry(self, idea: str, variant: str) -> dict | None:
        """The registration with its result: what verdict(registry_entry=...) reads."""
        r = self._reg.get((str(idea), str(variant)))
        if r is None:
            return None
        res = self._res.get((str(idea), str(variant)))
        return {"idea": r["idea"], "variant": r["variant"], "spec": r["spec"], "primary": r["primary"],
                "registered_at": r["at"], "commit": r.get("commit"), "seeds": r.get("seeds"),
                "result": None if res is None else res["result"], "result_at": None if res is None else res["at"]}

    def entries(self) -> list[dict]:
        return [self.entry(i, v) for (i, v) in self._reg]


def _result_cell(res) -> str:
    if res is None:
        return "not run"
    if isinstance(res, dict) and "summary" in res:
        res = res["summary"]
    txt = res if isinstance(res, str) else json.dumps(res, default=str, separators=(",", ":"))
    return txt.replace("|", "/").replace("\n", " ")


def registry_table(path) -> str:
    """Every registered variant of a run, in registration order, with its result or "not run"."""
    rows = Registry(path).entries()
    out = ["| Idea | Variant | Role | Spec | Registered | Result |", "|---|---|---|---|---|---|"]
    for e in rows:
        out.append("| " + " | ".join(str(x).replace("|", "/") for x in (
            e["idea"], e["variant"], ("primary" if e["primary"] else "diagnostic")
            + (f", {e['seeds']} seeds" if e.get("seeds") else ""), e["spec"],
            e["registered_at"][:19], _result_cell(e["result"]))) + " |")
    return "\n".join(out)


def adopt(per_season: dict, current: int = CURRENT, seasons=ADOPT_SEASONS, pooling: str | None = None) -> dict:
    """The strict 2-SE path alone, for reporting: {"adopt": the strict path passed, "reasons": why
    not, ...}, read from verdict(). "path" says what the whole rule gives without a stated reason
    ("2-SE", "small win" or None); "small_win", "watch" and "expected_realised" as in verdict()."""
    v = verdict(per_season, None, None, current, seasons, pooling)
    return {"adopt": v["path"] == PATH_STRICT, "reasons": v["two_se"], "pooled": v["pooled"],
            "wins_or_ties": v["wins_or_ties"], "seasons": v["seasons"], "path": v["path"],
            "small_win": v["path"] == PATH_SMALL, "watch": v["watch"],
            "expected_realised": v["expected_realised"], "realised_factor": v["realised_factor"],
            "season_block": v["season_block"], "seasons_needed": v["seasons_needed"], "current": v["current"],
            "rule": v["rule"], "guard": v["guard"] if v["path"] == PATH_STRICT else None}


def reverse(per_season: dict) -> dict:
    """The same comparisons read the other way (B against A): a "remove it" test becomes the
    evidence for the change it would remove."""
    out = {}
    for s, d in (per_season or {}).items():
        if not d:
            continue
        r = dict(d, gain=-d["gain"], mae_a=d.get("mae_b"), mae_b=d.get("mae_a"))
        if d.get("z") is not None:
            r["z"] = -d["z"]
        if d.get("mae_b"):
            r["pct"] = -d["gain"] / d["mae_b"]
        elif d.get("pct") is not None:
            r["pct"] = -d["pct"]
        out[s] = r
    return out


def still_holds(seasons_with_new_data: dict, seasons=None, pooling: str | None = None) -> bool:
    """Keep or remove an adopted change: it stays while its pooled z over every season, the new
    data included, is HOLD_Z or more. One bad season alone never removes it (only the pooled z is
    read). No rows: nothing to judge, so it stays."""
    have = {s: d for s, d in (seasons_with_new_data or {}).items()
            if d and d.get("n") and (seasons is None or s in seasons)}
    z = pooled(have, season_weights(have, pooling=pooling) if have else None)["z"]
    return z is None or z >= HOLD_Z


def promotion_text(pos: str, change: str, v: dict) -> str:
    """The line that announces a promotion: the path and the expected realised gain (never the
    measured one alone), within PROMOTION_CHARS characters."""
    er, pct = v.get("expected_realised"), (v.get("pooled") or {}).get("pct")
    book = "" if er is None else f": expect {100 * er:+.2f}% of the error a season" + \
        ("" if pct is None else f" (measured {100 * pct:+.2f}%)")
    tail = f" ({v.get('path')} path){book}."
    head = f"{pos}: {change}"
    room = PROMOTION_CHARS - len(tail)
    if len(head) > room:
        head = head[:max(room - 1, 0)].rstrip(" ,;") + "…"
    return (head + tail)[:PROMOTION_CHARS]


def choose(mae: dict, beats: dict, seasons, candidates, Y: int | None = None, pooling: str | None = None) -> dict:
    """The selection rule.
    mae[design][season] = mean absolute error on that season's common rows;
    beats[(a, b)][season] = paired comparison of a and b (gain + = b better).
    Only `candidates` can be chosen (never a Sleeper-only design)."""
    seasons = [s for s in seasons if all(mae.get(d, {}).get(s) is not None for d in candidates)]
    cands = [d for d in candidates if d not in SLEEPER_ONLY]
    if not seasons or not cands:
        return {"choice": cands[0] if cands else None, "pooled": {}, "beaten": {}, "seasons": seasons}
    w = season_weights(seasons, Y, pooling)
    pool = {d: sum(w[s] * mae[d][s] for s in seasons) for d in cands}
    beaten = {}
    for d in cands:
        k = 0
        for s in seasons:
            if any((_z(beats.get((d, c), {}).get(s)) or 0) > TIE_SE for c in cands if c != d):
                k += 1
        beaten[d] = k
    order = sorted(cands, key=lambda d: (pool[d], cands.index(d)))
    ok = [d for d in order if beaten[d] <= len(seasons) / 2]
    pick = ok[0] if ok else order[0]
    return {"choice": pick, "pooled": {d: round(v, 4) for d, v in pool.items()}, "beaten": beaten,
            "seasons": seasons, "weights": {s: round(v, 3) for s, v in w.items()},
            "fallback": not ok}


def keep_factor(helps_by_season: dict, seasons, Y: int | None = None, pooling: str | None = None) -> dict:
    """Factor selection for season Y: keep a factor when dropping it costs at least
    TOL points of MAE pooled over the selection seasons, and dropping it doesn't
    help in a majority of them."""
    seasons = [s for s in seasons if helps_by_season.get(s) is not None]
    if not seasons:
        return {"keep": False, "helps_by": None, "seasons_hurt": 0, "seasons": []}
    w = season_weights(seasons, Y, pooling)
    h = sum(w[s] * helps_by_season[s] for s in seasons)
    hurt = sum(1 for s in seasons if helps_by_season[s] < 0)
    return {"keep": h >= TOL and hurt <= len(seasons) / 2, "helps_by": round(h, 4), "seasons_hurt": hurt,
            "seasons": seasons}


# ---------------------------------------------------------------------------------------------------------
# Pick-right on close pairs: ONE shared scorer (owner, 29 Dec 2026: "One version + re-check (Recommended)").
# The close pairs are set once, from the CONTROL's numbers, and every arm is scored on that identical set.
# A figure from per-arm close sets (each arm's own numbers choosing its pairs) is not evidence: an arm that
# squeezes its numbers together pulls easy pairs into its own close set and shows a gain it did not make
# (reports/derivation_protocol.md section 7).
PICK_RIGHT_BOOT = 200
PICK_RIGHT_SEED = 20261229


def _pick_group(r):
    return (r.get("season"), r["week"], r["pos"])


def _pick_cluster(r):
    if r.get("team") is not None:
        return (r.get("season"), r["week"], r["team"])
    return (r.get("season"), r["game"])


def _pairs(rows, field, close):
    """The pairs of one group: every (i, j) of row indices whose `field` numbers differ and lie within `close`
    (|a - b| <= close, exactly as pairwise.hit_rate; None: no band), the lower number first.
    pick_right calls it ONCE per group, with the CONTROL's field ("c"), for every arm."""
    import bisect
    order = sorted(range(len(rows)), key=lambda i: rows[i][field])
    v = [rows[i][field] for i in order]
    n = len(v)
    out = []
    for i in range(n):
        c = v[i]
        lo = bisect.bisect_right(v, c, i + 1)
        if close is None:
            hi = n
        else:
            hi = bisect.bisect_right(v, c + close, lo)
            while hi < n and v[hi] - c <= close:
                hi += 1
            while hi > lo and v[hi - 1] - c > close:
                hi -= 1
        oi = order[i]
        out.extend((oi, order[j]) for j in range(lo, hi))
    return out


def pick_right(rows, control: str, arms, close=_ABSENT, by: str | None = "season",
               boot: int = PICK_RIGHT_BOOT, seed: int = PICK_RIGHT_SEED, group=None, cluster=None,
               pts: str = "pts") -> dict:
    """THE pick-right ("close calls right") comparison: the one implementation (owner, 29 Dec 2026).

    rows: iterable of mappings with "season", "week", "pos", "pts" (actual fantasy points), a team-game
        ("team", read as the team-game (season, week, team); without "team", "game" read as (season, game))
        and one number per name in [control] + arms. `group(row)` overrides the pair group (default
        (season, week, pos); e.g. a FLEX pool); `cluster(row)` overrides the team-game.
    Rows missing the control number, any arm's number or pts are dropped for every arm alike (identical rows).
    Pairs: every pair of rows in one group whose CONTROL numbers differ and lie within `close` points
        (close left out: pairwise.CLOSE, 3.0; close=None: every pair whose control numbers differ). The set is built
        ONCE (`_pairs` on the control's field) and the control and every arm are scored on it with
        pairwise.hit. A pair whose two arm numbers are equal scores 0.5 for that arm (a coin), so the set
        never shrinks per arm: every arm's n equals the control's pair count. Rows are sorted on a stable
        key first, so input order never changes the answer.
    by: the field whose values are the seasons (default "season"; None: all rows as one block, key "all").
    SE: team-game clustered bootstrap within each block: the block's team-games are resampled with
        replacement and a pair weighs the product of its two rows' team-game multiplicities (pairs are first
        summed into (team-game, team-game) cells, then the cells are reweighted per draw). The draws are
        seeded (random.Random(seed)), shared by every arm, deterministic. boot=0: se and z None.
    Returns {"pairs": total pairs, "control_hit": the control's hit rate, "close": the band,
             "arms": {arm: {"pooled": pooled(seasons), "pairs": total pairs,
                            "seasons": {season: {"gain": arm hit - control hit (+ = arm better), "se", "z",
                                                 "n": pairs, "hit_a": control hit rate, "hit_b": arm hit
                                                 rate, "mae_a": 1 - hit_a, "mae_b": 1 - hit_b}}}}}
    so each arm's "seasons" feeds pooled() and verdict() directly (pooled rounds gain to 4 decimals; its z
    is computed before rounding)."""
    import operator
    import random
    import statistics
    import pairwise
    if close is _ABSENT:
        close = pairwise.CLOSE
    arms = list(arms)
    names = [control] + arms
    group = group or _pick_group
    cluster = cluster or _pick_cluster
    blocks: dict = {}
    for r in rows:
        vals = [r.get(f) for f in names]
        p = r.get(pts)
        if p is None or any(x is None for x in vals):
            continue
        b = r.get(by) if by else "all"
        rec = {"c": float(vals[0]), "p": float(p), "a": tuple(float(x) for x in vals[1:]), "k": cluster(r)}
        rec.update(("a%d" % k, x) for k, x in enumerate(rec["a"]))
        blocks.setdefault(b, {}).setdefault(group(r), []).append(rec)
    hit = pairwise.hit
    out_arms = {a: {"seasons": {}, "pairs": 0} for a in arms}
    tot_pairs, tot_hits = 0, 0.0
    rng = random.Random(seed)
    na = len(arms)
    for b in sorted(blocks, key=repr):
        cl_index: dict = {}
        cells: dict = {}
        n_b, hc_b = 0, 0.0
        for g in sorted(blocks[b], key=repr):
            rs = sorted(blocks[b][g], key=lambda x: (x["c"], x["p"], x["a"], repr(x["k"])))
            ks = [cl_index.setdefault(x["k"], len(cl_index)) for x in rs]
            P = [x["p"] for x in rs]
            C = [x["c"] for x in rs]
            A = [[x["a"][k] for x in rs] for k in range(na)]
            for i, j in _pairs(rs, "c", close):
                pi, pj = P[i], P[j]
                hc = hit(C[i], C[j], pi, pj)
                ki, kj = ks[i], ks[j]
                key = (ki, kj) if ki <= kj else (kj, ki)
                cell = cells.get(key)
                if cell is None:
                    cell = cells[key] = [0] + [0.0] * na
                cell[0] += 1
                hc_b += hc
                for k in range(na):
                    ak = A[k]
                    h = hit(ak[i], ak[j], pi, pj)
                    cell[k + 1] += (0.5 if h is None else h) - hc
        n_b = sum(c[0] for c in cells.values())
        tot_pairs += n_b
        tot_hits += hc_b
        keys = sorted(cells)
        ia = [k[0] for k in keys]
        ib = [k[1] for k in keys]
        cnt = [cells[k][0] for k in keys]
        dif = [[cells[k][a + 1] for k in keys] for a in range(na)]
        draws = [[] for _ in range(na)]
        ncl = len(cl_index)
        for _ in range(boot if n_b else 0):
            m = [0] * ncl
            for _ in range(ncl):
                m[rng.randrange(ncl)] += 1
            w = [m[x] * m[y] for x, y in zip(ia, ib)]
            wn = sum(map(operator.mul, w, cnt))
            if not wn:
                continue
            for a in range(na):
                draws[a].append(sum(map(operator.mul, w, dif[a])) / wn)
        if not n_b:
            continue
        hit_a = hc_b / n_b
        for a, name in enumerate(arms):
            gain = sum(dif[a]) / n_b
            se = statistics.stdev(draws[a]) if len(draws[a]) > 1 else None
            if se is None:
                z = None
            elif se == 0:
                z = 0.0 if gain == 0 else None
            else:
                z = gain / se
            hit_b = hit_a + gain
            out_arms[name]["seasons"][b] = {"gain": gain, "se": se, "z": z, "n": n_b, "hit_a": hit_a,
                                            "hit_b": hit_b, "mae_a": 1 - hit_a, "mae_b": 1 - hit_b}
            out_arms[name]["pairs"] += n_b
    for name in arms:
        out_arms[name]["pooled"] = pooled(out_arms[name]["seasons"])
    return {"pairs": tot_pairs, "control_hit": (tot_hits / tot_pairs) if tot_pairs else None,
            "close": close, "arms": out_arms}
