"""The blend's scorer: standard library only (the build has no numpy). Reads one export per position, written by
the weekly training job (scripts/train_blend.py), and turns feature rows into numbers.

    import blend_model as BM
    model = BM.load("data/models/blend_RB.json.gz", expect={"registry_hash": ..., "columns": [...]})
    BM.add_ranks(rows, ecr, "RB", now=build_time)        # RB/TE this week only; never shown, never stored
    out = model.score(rows)                               # {pid: {"median", "mean", "recipe", "members", ...}}
    nxt = model.score(next_rows, recipe="later")          # next week, a neutral game, rest of season

Recipes (the owner's decisions of 6 Dec 2026; reports/foundation_wirein.md):
  WR   this week and later: (L2 + M1) / 2 + shift.
  TE   this week: (champion + L2 + M1 + rank member) / 4 + shift; no usable weekly scrape: the rank-free recipe
       (champion + L2 + M1) / 3 + its own shift. Later weeks: the rank-free recipe.
  RB   this week: the context stacks over [champion, the season's members, rank member] + shift; no usable scrape:
       the rank-free stacks + their own shift. Later weeks: (champion + L2 + M1) / 3 + its own shift.
  median = max(number + shift, 0); mean = max(unshifted number + champion mean - champion median, 0).

Member kinds:
  linear       b + sum beta * clip((x or fill - mu) / sd, +-clip) [+ the player's intercept and slope], then the
               champion's median calibration if the export has one, floored at 0 (L2, L3, H1, H5)
  trees        LightGBM's trees as flat lists; a gap follows the split's missing direction (M1)
  champion     own_model's ridge (mean) and median coefficients on own_model.value of the legacy columns, then the
               QB-upgrade layer where own_model applies it
  credibility  A4: the base member + the player's credibility-weighted mean residual (Buhlmann, by experience band)
  rank         the weekly expert rank alone (a linear spline in log rank, the not-ranked flag, RB the backfield share)
Missing values: None, NaN and +-Infinity all read as missing. Store columns are rounded to float32 first, as the
training matrix held them; legacy columns (the champion) and rank columns are read at full precision.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
from array import array
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

FORMAT = 1
RANK_COLS = {"RB": ["ecr_wk_l", "ecr_wk_na", "om_rb_esh"], "TE": ["ecr_wk_l", "ecr_wk_na"], "WR": []}
RECIPES = ("this_week", "later")
ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "data" / "models"


class ExportMismatch(ValueError):
    """The export does not fit the rows or the code it would score (versions, columns, format)."""


def _num(v):
    """A usable float, else None (None, NaN, +-Infinity, text)."""
    if v is None or isinstance(v, bool):
        return None if v is None else float(v)
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _f32(vals):
    """Round a list of floats/None to float32 (the training matrix's precision), keeping None."""
    idx = [i for i, v in enumerate(vals) if v is not None]
    if idx:
        a = array("f", [vals[i] for i in idx])
        for j, i in enumerate(idx):
            vals[i] = a[j]
    return vals


def champion_version(pos, OM=None) -> str:
    """The champion code the export was fitted against: own_model's inputs and fit constants for the position and
    the QB-upgrade parameters. A change to any of them makes the champion member (and the stacks) stale."""
    if OM is None:
        import own_model as OM
    spec = {"fields": OM.FIELDS_VERSION, "features": list(OM.FEATURES[pos]), "ridge": OM.RIDGE.get(pos, 1.0),
            "mode": OM.FIT_MODE.get(pos), "lad": [OM.LAD_ITERS, OM.LAD_EPS], "calib": [OM.CALIB_MODE, list(OM.CALIB_EDGES),
                                                                                    OM.CALIB_MIN, pos in OM.CALIB_POS],
            "layer": pos in OM.QB_LAYER_POS, "params": OM.layer_params() if pos in OM.QB_LAYER_POS else None}
    return hashlib.sha256(json.dumps(spec, sort_keys=True, default=str).encode()).hexdigest()[:16]


# ----------------------------------------------------------------------------------------------- loading
def _read(src):
    if isinstance(src, dict):
        return src
    p = Path(src)
    raw = p.read_bytes()
    return json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)


def _member_cols(m):
    k = m["kind"]
    if k in ("linear", "trees"):
        out = [c[0] if isinstance(c, list) else c for c in m["cols"]]
        if m.get("player"):
            out.append(m["player"]["slope_col"][0])
        return out
    if k == "champion":
        return list(m["names"])
    if k == "credibility":
        return [m["band_col"]]
    return []


def load(src, expect=None):
    """An export as a Blend. expect (all optional): registry_hash, store_manifest, champion_version ("current" =
    computed from own_model now), columns (the column names the caller's rows are built from), pos. Any mismatch
    raises ExportMismatch: the build must then say so and fall back, never score silently."""
    exp = _read(src)
    if exp.get("format") != FORMAT:
        raise ExportMismatch(f"export format {exp.get('format')!r}, scorer format {FORMAT}")
    pos = exp.get("pos")
    if pos not in RANK_COLS:
        raise ExportMismatch(f"unknown position {pos!r}")
    have = set(exp.get("columns") or [])
    for name, m in exp["members"].items():
        miss = [c for c in _member_cols(m) if c not in have]
        if miss:
            raise ExportMismatch(f"member {name} reads columns not in the export's list: {miss[:5]}")
    for rname in RECIPES:
        r = exp["recipes"].get(rname)
        if r is None:
            raise ExportMismatch(f"recipe {rname} missing")
        for spec in (r.values() if "kind" not in r else [r]):
            bad = [n for n in spec["members"] if n not in exp["members"]]
            if bad:
                raise ExportMismatch(f"recipe {rname} names members the export lacks: {bad}")
    expect = expect or {}
    if expect.get("pos") and expect["pos"] != pos:
        raise ExportMismatch(f"export is {pos}, expected {expect['pos']}")
    for k in ("registry_hash", "store_manifest"):
        if expect.get(k) is not None and expect[k] != exp.get(k):
            raise ExportMismatch(f"{k}: export {exp.get(k)!r}, now {expect[k]!r}")
    cv = expect.get("champion_version")
    if cv is not None:
        cv = champion_version(pos) if cv == "current" else cv
        if cv != exp.get("champion_version"):
            raise ExportMismatch(f"champion_version: export {exp.get('champion_version')!r}, now {cv!r}")
    if expect.get("columns") is not None:
        avail = set(expect["columns"])
        miss = sorted(have - avail)
        if miss:
            raise ExportMismatch(f"{len(miss)} export columns are not in the rows' column list: {miss[:5]}")
    return Blend(exp)


# ----------------------------------------------------------------------------------------------- members
def _calibrated(cal, v):
    """engines.shift_apply for one number: floor, the median calibration's offset, floor."""
    v = v if v > 0.0 else 0.0
    if not cal:
        return v
    off = _calib_value(cal, v) - v
    if off != 0:
        v = v + off
        return v if v > 0.0 else 0.0
    return v


def _calib_value(cal, v):
    """own_model.calib_value (step and knot modes), on the export's JSON form."""
    if cal.get("mode", "step") == "step":
        b = sum(1 for e in cal.get("edges", (3, 5, 7, 9, 12, 15, 20)) if v >= e)
        return v + (cal.get("offsets") or {}).get(str(b), 0.0)
    ks = cal.get("knots") or []
    if not ks:
        return v
    if v <= ks[0][0]:
        return v + ks[0][1] - ks[0][0]
    if v >= ks[-1][0]:
        return v + ks[-1][1] - ks[-1][0]
    lo, hi = 0, len(ks)
    while lo < hi:                      # bisect_right on the knots' x
        mid = (lo + hi) // 2
        if v < ks[mid][0]:
            hi = mid
        else:
            lo = mid + 1
    (x0, y0), (x1, y1) = ks[lo - 1], ks[lo]
    return y0 + (y1 - y0) * (v - x0) / (x1 - x0)


def score_linear(m, x, pid=None):
    v = m["b"]
    clip = m["clip"]
    for c, fill, mu, sd, beta in m["cols"]:
        xv = x.get(c)
        z = ((fill if xv is None else xv) - mu) / sd
        v += beta * (clip if z > clip else -clip if z < -clip else z)
    pl = m.get("player")
    if pl:
        c, mu, sd = pl["slope_col"]
        xv = x.get(c)
        xs = 0.0 if xv is None else (xv - mu) / sd
        v += pl["intercept"].get(pid, 0.0) + pl["slope"].get(pid, 0.0) * xs
    return _calibrated(m.get("calib"), v)


def score_trees(m, x):
    xs = [x.get(c) for c in m["cols"]]
    v = m["init"]
    for t in m["trees"]:
        n = t[0]
        while n[0] >= 0:
            xv = xs[n[0]]
            if xv is None:
                left = n[2] if n[2] is not None else 0.0 <= n[1]
            else:
                left = xv <= n[1]
            n = t[n[3] if left else n[4]]
        v += n[1]
    return v if v > 0.0 else 0.0


def score_champion(m, row, pos):
    """(median, mean) of the champion from the legacy columns at full precision."""
    import own_model as OM
    r = dict(row, pos=pos)
    vals = [OM.value(r, n) for n in m["names"]]
    out = []
    for beta, cal in ((m["beta"], m.get("calib")), (m["beta_mean"], None)):
        v = beta[0]
        for x, mu, sd, b in zip(vals, m["mu"], m["sd"], beta[1:]):
            v += b * (x - mu) / sd
        v = v if v > 0.0 else 0.0
        if cal:
            off = _calib_value(cal, v) - v
            if off != 0:
                v = max(v + off, 0.0)
        if m.get("qb_layer"):
            import qb_quality as Q
            v *= Q.qb_upgrade_adj(pos, v, r, OM.layer_params())[0]
        out.append(v)
    return out[0], out[1]


def score_credibility(m, x, pid, base):
    if base is None:
        return None
    y = x.get(m["band_col"])
    y = m["band_fill"] if y is None else y
    lo, hi = m["band_edges"]
    band = 0 if y <= lo else 1 if y <= hi else 2
    k = m["k"].get(str(band))
    st = m["state"].get(pid)
    if k is None or not st or not st[1]:
        return base
    sw, sn = st
    v = base + sn / (sn + k[0]) * (sw / sn - k[1])
    return v if v > 0.0 else 0.0


def rank_basis(m, row):
    """[log rank, the spline's hinges, not ranked, (backfield share)] or None with no usable weekly scrape."""
    lr = _num(row.get("ecr_wk_l"))
    if lr is None:
        return None
    b = [lr] + [max(lr - k, 0.0) for k in m["knots"]] + [_num(row.get("ecr_wk_na"))]
    if m.get("esh"):
        b.append(_num(row.get("om_rb_esh")))
    return b


def score_rank(m, row):
    b = rank_basis(m, row)
    if b is None:
        return None
    v = m["b"]
    clip = m["clip"]
    for xv, (c, fill, mu, sd, beta) in zip(b, m["cols"]):
        z = ((fill if xv is None else xv) - mu) / sd
        v += beta * (clip if z > clip else -clip if z < -clip else z)
    return v if v > 0.0 else 0.0


# ----------------------------------------------------------------------------------------------- recipes
def _split(rule, row, members):
    import own_model as OM
    if rule == "lead":
        return OM.value(row, "om_lead") >= 0.5
    if rule == "early":
        return OM.value(row, "om_g") < 4
    if rule == "low":
        c = members.get("champ")
        return (0.0 if c is None else c) < 6.0
    raise ExportMismatch(f"unknown split {rule!r}")


def apply_spec(spec, members, row):
    """The unshifted number of one recipe spec, or None when a member is missing."""
    vals = [members.get(n) for n in spec["members"]]
    if any(v is None for v in vals):
        return None
    if spec["kind"] == "mean":
        return sum(vals) / len(vals)
    if spec["kind"] == "stack":
        parts = []
        for rule, (wt, wf) in zip(spec["splits"], spec["weights"]):
            w = wt if _split(rule, row, members) else wf
            parts.append(sum(a * b for a, b in zip(w, vals)))
        return sum(parts) / len(parts)
    raise ExportMismatch(f"unknown recipe kind {spec['kind']!r}")


class Blend:
    def __init__(self, exp):
        self.exp = exp
        self.pos = exp["pos"]
        self.members = exp["members"]
        self.recipes = exp["recipes"]
        self.store_cols = sorted({c for n, m in self.members.items() if m["kind"] in ("linear", "trees", "credibility")
                                  for c in _member_cols(m)})

    def member_numbers(self, row, champ=None):
        """{member: number or None} for one row. champ: an optional (median, mean) to use as the champion (the
        board's own numbers); else the export's champion."""
        pid = str(row.get("pid"))
        vals = _f32([_num(row.get(c)) for c in self.store_cols])
        x = dict(zip(self.store_cols, vals))
        out = {}
        cm = None
        order = sorted(self.members, key=lambda n: self.members[n]["kind"] == "credibility")
        for n in order:
            m = self.members[n]
            k = m["kind"]
            if k == "linear":
                out[n] = score_linear(m, x, pid)
            elif k == "trees":
                out[n] = score_trees(m, x)
            elif k == "champion":
                out[n], cm = champ if champ is not None else score_champion(m, row, self.pos)
            elif k == "credibility":
                out[n] = score_credibility(m, x, pid, out.get(m["base"]))
            elif k == "rank":
                out[n] = score_rank(m, row)
            else:
                raise ExportMismatch(f"unknown member kind {k!r}")
        return out, cm

    def _recipe(self, name, members, row):
        r = self.recipes[name]
        if "kind" in r:
            spec, which = r, "plain"
        elif members.get("R3m") is not None:
            spec, which = r["ranked"], "ranked"
        else:
            spec, which = r["unranked"], "unranked"
        v = apply_spec(spec, members, row)
        return spec, which, v

    def score_row(self, row, recipe="this_week", champ=None, series=False):
        mem, cm = self.member_numbers(row, champ)
        gap = None if cm is None or mem.get("champ") is None else cm - mem["champ"]
        out = {"members": mem, "champ_mean": cm}
        for name in RECIPES:
            spec, which, v = self._recipe(name, mem, row)
            res = {"recipe": which, "unshifted": v, "median": None, "mean": None}
            if v is not None:
                res["median"] = max(v + spec["shift"], 0.0)
                res["mean"] = max(v + gap, 0.0) if gap is not None else None
            out[name] = res
        top = out[recipe]
        out.update(median=top["median"], mean=top["mean"], unshifted=top["unshifted"], recipe=top["recipe"])
        if series:
            ser = {}
            for name in RECIPES:
                r = self.recipes[name]
                for spec in (r.values() if "kind" not in r else [r]):
                    v = apply_spec(spec, mem, row)
                    if v is not None:
                        ser[spec["series"]] = v
                        ser[spec["series"] + "+s"] = max(v + spec["shift"], 0.0)
            out["series"] = ser
        return out

    def score(self, rows, recipe="this_week", champ=None, series=True):
        """{pid: score_row(...)} for a list of row dicts (each with a `pid`). champ: {pid: (median, mean)}."""
        if recipe not in RECIPES:
            raise ValueError(f"recipe must be one of {RECIPES}")
        champ = champ or {}
        return {str(r.get("pid")): self.score_row(r, recipe, champ.get(str(r.get("pid"))), series) for r in rows}


# ----------------------------------------------------------------------------------------------- ranks
def game_date(row):
    """The game's date (ET) as YYYY-MM-DD: the row's `gameday`, else its kickoff in UTC less 5 hours (every NFL
    kickoff falls on the same Eastern date that way, daylight time or not)."""
    gd = row.get("gameday")
    if gd:
        return str(gd)[:10]
    ko = row.get("kickoff_utc")
    if not ko:
        return None
    t = datetime.fromisoformat(str(ko).replace("Z", "+00:00"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return (t.astimezone(timezone.utc) - timedelta(hours=5)).date().isoformat()


def rank_before(row, now=None):
    """The date a scrape must be strictly before: the game's date, or the build's own date if earlier (a scrape
    dated today may not be published yet)."""
    gd = game_date(row)
    if gd is None:
        return None
    if now is not None:
        if isinstance(now, str):
            now = datetime.fromisoformat(now.replace("Z", "+00:00"))
        nd = (now.astimezone(timezone.utc) if now.tzinfo else now).date().isoformat()
        return min(gd, nd)
    return gd


def add_ranks(rows, ecr, pos, now=None, key=None, max_age_days=None):
    """Adds the rank member's inputs (ecr_wk_l, ecr_wk_na, ecr_wk_inv; RB om_rb_esh) to each row in place, from
    `ecr` (scripts/ecr_hist.ECR or anything with its `features`): the latest weekly scrape dated strictly before the
    game's date (and before the build's date), within ecr_hist.MAX_AGE. No usable scrape: None, and the blend takes
    the rank-free recipe for that row. key(row) -> the ECR key (default the row's pid). These values feed the model
    only; they are never stored with the features or shown.
    max_age_days: optional freshness gate (not part of the tested recipe; off by default): a scrape dated more than
    this many days before the game counts as no usable scrape, so the row takes the rank-free recipe."""
    key = key or (lambda r: r.get("pid"))
    for r in rows:
        for c in ("ecr_wk_l", "ecr_wk_na", "ecr_wk_inv", "om_rb_esh"):
            r[c] = None
        before = rank_before(r, now) if ecr is not None else None
        if before is None or pos not in ("RB", "TE"):
            continue
        k = key(r)
        if max_age_days is not None:
            d = ecr.scrape("wk", pos, before)
            gd = game_date(r)
            if d is None or (datetime.fromisoformat(gd) - datetime.fromisoformat(d)).days > max_age_days:
                continue
        f = ecr.features(None if k is None else str(k), pos, int(r.get("season") or before[:4]), before, 0.0)
        for c in ("ecr_wk_l", "ecr_wk_na", "ecr_wk_inv"):
            r[c] = f.get(c)
    if pos == "RB":
        teams = defaultdict(list)
        for r in rows:
            if r.get("ecr_wk_l") is not None:
                teams[(r.get("season"), r.get("week"), r.get("team"))].append(r)
        for mates in teams.values():
            inv = [(m.get("ecr_wk_inv") or 0.0) * (1.0 - (m.get("ecr_wk_na") or 0.0)) for m in mates]
            tot = sum(inv)
            for m, v in zip(mates, inv):
                m["om_rb_esh"] = v / tot if tot > 0 else 0.0
    return rows


def model_path(pos, root=None):
    return Path(root or MODELS) / f"blend_{pos}.json.gz"


__all__ = ["ExportMismatch", "load", "add_ranks", "champion_version", "Blend", "model_path", "game_date",
           "rank_before", "RANK_COLS", "FORMAT"]
