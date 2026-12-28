"""Champion and challengers: how our own model learns week to week.

Champion
    For every position, the live own_model (scripts/own_model.py: the inputs in
    own_model.FEATURES, the model data/own_switch.json serves). Owner's rule: the page runs
    on our own model, so the loop learns about the model the page publishes.

Challengers
    own_model with exactly ONE change: an input group added (a field the rows already carry,
    matrix.CHALLENGER_GROUPS), an input group removed (one of own_model's named groups), or
    one setting (ridge strength, the median offsets, plain team shares). A "control" with no
    change is scored too and must come out exactly 0.

    Champion, control and challengers are recomputed walk-forward on IDENTICAL rows: each week
    from models fitted only on earlier weeks, on the same training rows, by the same fit
    (Engine: own_model.fit for many input lists at once; tests check it matches own_model).
    So the paired statistic (stats.paired_diff, clustered by team-game) only ever compares two
    own_model variants on the same player-weeks.

Kept apart (never inside the paired statistic)
    benchmark  the decision matrix's design per position (reports/design_selection.json, the
               model that uses Sleeper's projection): its error on the same rows and its gap to
               the champion, as a column. Never a champion or a challenger.
    published  what the site actually showed before kickoff (prediction ledger) against what
               was scored: a scorecard of its own.

Promotion (CLAUDE.md "How a change is adopted", exactly)
    Rolling origin 2021-26 on identical rows. The rule is protocol.verdict, the one implementation
    (reached through own_model.adopt_verdict), first path that passes:
      2-SE path: pooled gain over 2 SE and >= 0.5% of the error;
      small-win path: the same with no size floor (reports/research_small_wins.md);
      sound-and-not-harmful path: a change with a stated reason it models something real,
                 pooled and targeted-rows z both >= -1;
      and on every path the season rule (protocol.RULE, owner 24 Dec 2026): a win or tie in 4 of
                 6 seasons, and no season, the current one included, clearly worse (z < -2); the
                 current season is one season, not a veto.
    Every verdict books the expected realised gain (measured x protocol.REALISED), and a
    promotion's text says it. Pooled z 1.5 to 2 with the seasons conditions met is "watch", never
    a promotion. A "remove a group" challenger re-checks an adopted change: it is promoted only
    when it clears the rule AND the adopted change no longer holds (protocol.still_holds: its
    pooled z, all seasons and this one, under 1); one bad season alone never removes.
    Seasons 2021 to last season come from the offline evidence run (`python scripts/challengers.py
    evidence`, numpy: own_model_eval's walk, written to EVIDENCE), the current season from this weekly loop (every
    graded week so far). The evidence file stores only the per-season comparisons and the
    targeted subset, never a verdict: the verdict (and whether the sound path is open, SOUND) is
    worked out from the registry at read time. The comparisons are keyed by model_key(): once
    own_model changes, old evidence is stale and nothing is promoted until it is re-run. The no-change control must
    score exactly 0 in both, or nothing at that position is promoted. At most one promotion per
    position (highest pooled z). Every decision is appended to LOG. own_model's inputs are code,
    so nothing is applied silently: `--apply` records the approved promotion in PROMOTIONS with
    the exact change to make in scripts/own_model.py.

Rows graded: played, points known, someone projected 3+ (calibrate.Data.graded, the set every
offline evaluation grades), so the weekly numbers and the 2021-26 evidence grade the same rows.

    python scripts/challengers.py [--week N] [--apply]        # weekly, live data
    python scripts/challengers.py evidence                    # offline, numpy: 2021-26 comparisons (EVIDENCE)
    python scripts/challengers.py offline --week N            # weekly loop on the cached rows
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matrix as M  # noqa: E402
import own_model as OM  # noqa: E402
import protocol as P  # noqa: E402
import stats as ST  # noqa: E402
from sources import ROOT  # noqa: E402

SE_THRESHOLD = P.SE_BAR        # pooled gain over this many SE (protocol.verdict): shown on the page
MIN_GAIN_PCT = 100 * P.MIN_PCT  # the "2-SE" label's 0.5% of the error (no floor on the small-win path)
AHEAD_SE = 1.0       # ahead by 1+ SE over the season so far: the "ahead" column (display, no weight)
RECENT_WEEKS = 4     # "last 4 weeks" column (display only)
GRADE_LEVEL = 3.0    # calibrate.Data.graded: someone projected 3+
POSITIONS = OM.POSITIONS
CHAMPION = "own_model"
CONTROL = "control"
LOG = ROOT / "reports" / "challenger_log.json"
EVIDENCE = ROOT / "reports" / "challenger_evidence.json"
PROMOTIONS = ROOT / "reports" / "challenger_promotions.json"


# ---------------------------------------------------------------------------
# Keys: a model change invalidates records and evidence
# ---------------------------------------------------------------------------
def _bytes(p: Path) -> bytes:
    try:
        return p.read_bytes()
    except OSError:
        return b"-"


def model_config() -> dict:
    """own_model's feature configuration: everything besides its code that shapes a prediction."""
    import model as MD
    return {"features": OM.FEATURES, "needs": sorted(OM.NEEDS), "defaults": OM.DEFAULTS,
            "fallback": OM.FALLBACK, "ridge": {p: OM.ridge(p) for p in OM.RIDGE}, "fit_mode": OM.FIT_MODE,
            "calib": [list(OM.CALIB_EDGES), list(OM.CALIB_POS), OM.CALIB_MIN, OM.CALIB_MODE,
                      OM.CALIB_ISO_BLOCK],
            "fields_version": OM.FIELDS_VERSION, "qb_layer_pos": list(OM.QB_LAYER_POS),
            "ramp": [MD.SEASON_SHARE, MD.RAMP_MAX, MD.RAMP_K, MD.RAMP_DECAY]}


def model_key() -> str:
    """The champion's identity: scripts/own_model.py, data/own_switch.json, own_model's feature
    configuration and the QB-layer parameters. Evidence is valid only for this key."""
    import qb_quality
    h = hashlib.sha1(json.dumps(model_config(), sort_keys=True, default=str).encode())
    for p in (Path(OM.__file__), OM.SWITCH, qb_quality.UPGRADE_PARAMS):
        h.update(_bytes(p))
    return h.hexdigest()[:12]


def records_key(reg: dict) -> str:
    """Changes whenever anything that shapes a week's records does: the champion (model_key), the
    challengers, this file, and the benchmark (matrix.py and the design selection)."""
    h = hashlib.sha1(json.dumps([model_key(), reg, GRADE_LEVEL], sort_keys=True, default=str).encode())
    for p in (Path(__file__), Path(M.__file__), M.SELECTION):
        h.update(_bytes(p))
    return h.hexdigest()[:12]


# ---------------------------------------------------------------------------
# Registry: the champion and its one-change challengers
# ---------------------------------------------------------------------------
def _grp(name: str) -> list[str]:
    return list(getattr(OM, name, []) or [])


def drop_groups() -> dict:
    """{name: {pos: inputs}}: own_model's named input groups, removable one at a time."""
    return {
        "expert_weekly": {p: _grp("_ECR_WK") for p in OM.SKILL},
        "expert_ros": {p: _grp("_ECR_ROS") for p in OM.SKILL},
        "expert_preseason": {p: _grp("_ECR_PRE") for p in OM.SKILL},
        "injury_news": {p: _grp("_NEWS_IN") for p in OM.SKILL},
        "backfield": {"RB": _grp("_RB_IN")},
        "breakouts": {"RB": _grp("_TR_RB"), "WR": _grp("_TR_WR"), "TE": _grp("_TR_TE")},
        "qb_quality_inputs": {"RB": _grp("_QB_IN")},
        "qb_volume": {"RB": ["om_qvol", "om_qcr"]},
        "matchup": {p: ["opp_allowed"] for p in OM.POSITIONS},
        "kicker_tries": {"K": _grp("_K_IN")},
        "new_qb_opponent": {"DEF": ["def_nq_late"]},
    }


# Add groups with a stated reason that they model something real and measured: these may also
# take the sound-and-not-harmful path. The reason is the owner's call (CLAUDE.md: "a change that
# models something real and measured"), so none is set here; everything is 2-SE only until a
# reason is written in, e.g. {"qb_quality": "why it is real, and the report that measured it"}.
# A removal or a setting never takes the sound path.
SOUND: dict[str, str] = {}
# Settings: one change to how own_model is fitted.
SETTINGS = {
    "ridge_half": {"ridge": 0.5, "positions": POSITIONS, "change": "ridge penalty x0.5"},
    "ridge_double": {"ridge": 2.0, "positions": POSITIONS, "change": "ridge penalty x2"},
    "no_median_offsets": {"calib": False, "positions": tuple(OM.CALIB_POS), "change": "no median offsets"},
    "plain_team_shares": {"swap": True, "positions": OM.SKILL,
                          "change": "plain team shares instead of the teammate-out and QB-specific ones"},
}


def _plain(names: list[str]) -> list[str]:
    """The conditional / QB-specific context inputs swapped for the plain ones (own_model._CTX)."""
    plain = _grp("_CTX")
    swap = {}
    for alt in (_grp("_CTX_CQ"), _grp("_CTX_Q")):
        if len(alt) == len(plain):
            swap.update({a: b for a, b in zip(alt, plain) if a != b})
    out = []
    for n in names:
        n = swap.get(n, n)
        if n not in out:
            out.append(n)
    return out


def registry(switch: dict | None = None) -> dict:
    """{pos: {"champion": "own_model", "served": bool, "challengers": [{"id", "kind", "group",
    "change", "names", "ridge", "calib", "inputs", "sound"}]}}. `names` is the challenger's full
    input list: the champion's (own_model.FEATURES) with the one change."""
    switch = OM.load_switch() if switch is None else switch
    out = {}
    for pos in POSITIONS:
        base = list(OM.FEATURES.get(pos, []))
        if not base:
            continue
        ch = [{"id": CONTROL, "kind": "control", "group": None, "change": "no change (must score exactly 0)",
               "names": base, "ridge": 1.0, "calib": True, "inputs": [], "sound": None}]
        for grp, by_pos in drop_groups().items():
            inputs = [n for n in by_pos.get(pos, []) if n in base]
            if inputs and len(inputs) == len(by_pos[pos]) and len(inputs) < len(base):
                ch.append({"id": f"-{grp}", "kind": "drop", "group": grp, "change": f"remove {', '.join(inputs)}",
                           "names": [n for n in base if n not in inputs], "ridge": 1.0, "calib": True,
                           "inputs": inputs, "sound": None})
        for grp, g in M.CHALLENGER_GROUPS.items():
            if pos not in g["positions"]:
                continue
            inputs = [n for n in g["factors"] if n not in base]
            if inputs:
                ch.append({"id": f"+{grp}", "kind": "add", "group": grp, "change": f"add {', '.join(inputs)}",
                           "names": base + inputs, "ridge": 1.0, "calib": True, "inputs": inputs,
                           "sound": SOUND.get(grp)})
        for name, s in SETTINGS.items():
            if pos not in s["positions"]:
                continue
            names = _plain(base) if s.get("swap") else base
            if s.get("swap") and names == base:
                continue
            ch.append({"id": name, "kind": "setting", "group": name, "change": s["change"], "names": names,
                       "ridge": s.get("ridge", 1.0), "calib": s.get("calib", True),
                       "inputs": [n for n in names if n not in base], "sound": None})
        # The engine fits the mean (ridge from stored moments) + shift. At a position whose shown number
        # is the median fit (own_model.FIT_MODE) its champion is not the served model: results there
        # are research on inputs only, never "served" and never a promotion.
        mean_fit = OM.FIT_MODE.get(pos, "mean_shift") == "mean_shift"
        out[pos] = {"champion": CHAMPION, "served": bool(switch.get(pos)) and mean_fit, "comparable": mean_fit,
                    "challengers": ch}
    return out


def matrix_registry(choice: dict) -> dict:
    """The decision matrix's designs plus CHALLENGER_GROUPS (benchmark research only:
    scripts/arch_eval.py). Never the weekly loop's champion or challengers."""
    out = {}
    for pos in POSITIONS:
        champ = choice.get(pos, "all")
        have = set(champ.split("+")[1:])
        ch = []
        for grp, g in M.CHALLENGER_GROUPS.items():
            if pos not in g["positions"] or grp in have:
                continue
            ch.append({"id": f"{champ}+{grp}", "design": f"{champ}+{grp}", "kind": "variable", "group": grp})
        out[pos] = {"champion": champ, "challengers": ch}
    return out


# ---------------------------------------------------------------------------
# Engine: own_model.fit for many input lists at once (stdlib)
# ---------------------------------------------------------------------------
class _Moments:
    __slots__ = ("n", "sx", "sxx", "sy", "sxy")

    def __init__(self, k: int):
        self.n, self.sy = 0, 0.0
        self.sx, self.sxy = [0.0] * k, [0.0] * k
        self.sxx = [[0.0] * (k - i) for i in range(k)]   # upper triangle: sxx[i][j - i]

    def add(self, d: list[float], y: float) -> None:
        self.n += 1
        self.sy += y
        sx, sxy, sxx = self.sx, self.sxy, self.sxx
        for i, di in enumerate(d):
            if di:
                sx[i] += di
                sxy[i] += di * y
                sxx[i] = [a + di * dj for a, dj in zip(sxx[i], d[i:])]

    def merge(self, o: "_Moments") -> None:
        self.n += o.n
        self.sy += o.sy
        self.sx = [a + b for a, b in zip(self.sx, o.sx)]
        self.sxy = [a + b for a, b in zip(self.sxy, o.sxy)]
        self.sxx = [[a + b for a, b in zip(r, q)] for r, q in zip(self.sxx, o.sxx)]


def _solve(a: list[list[float]], b: list[float]) -> list[float] | None:
    """model.wls's Gauss-Jordan elimination, on the normal equations."""
    n = len(b)
    a = [row[:] for row in a]
    b = b[:]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[p][c]) < 1e-12:
            return None
        a[c], a[p], b[c], b[p] = a[p], a[c], b[p], b[c]
        for r in range(n):
            if r != c:
                f = a[r][c] / a[c][c]
                a[r] = [x - f * y for x, y in zip(a[r], a[c])]
                b[r] -= f * b[c]
    return [b[i] / a[i][i] for i in range(n)]


class Engine:
    """Every fit own_model.fit would make, from weighted moments kept once: per position, the
    union of the inputs its champion and challengers use; per season (per week in the season being
    walked) and per pattern of own_model.NEEDS inputs present. A fit for any input list sums the
    groups it may train on, applies own_model's ramp weights, standardisation and ridge penalty,
    and hands the stored rows of this season and last to own_model.calibrate_model, the function
    own_model.fit calibrates with (tests/test_challengers.py checks they agree in every mode). Moments are shifted by each
    input's first value, so a constant input has exactly zero spread."""

    def __init__(self, season: int, current: int, union: dict[str, list[str]]):
        self.season, self.current = season, current
        self.union = {p: list(dict.fromkeys(ns)) for p, ns in union.items()}
        self.index = {p: {n: i for i, n in enumerate(ns)} for p, ns in self.union.items()}
        self.needs = {p: [n for n in ns if n in OM.NEEDS] for p, ns in self.union.items()}
        self.shift: dict[str, list[float]] = {}
        self.groups: dict[tuple, _Moments] = {}
        self.calib_rows: dict[str, list[tuple]] = defaultdict(list)
        self.weeks: dict[tuple, set] = defaultdict(set)   # (pos, pattern) -> this season's weeks
        self._agg: dict[tuple, list] = {}
        self._fits: dict[tuple, dict] = {}

    def add(self, rows: list[dict]) -> None:
        for r in rows:
            pos = r.get("pos")
            if pos not in self.union or not r.get("played") or r.get("actual") is None:
                continue
            s = int(r["season"])
            if s > self.season:
                continue
            c = OM.clean_row(r)
            x = [OM.value(c, n) for n in self.union[pos]]
            sh = self.shift.setdefault(pos, list(x))
            pattern = frozenset(n for n in self.needs[pos] if c.get(n) is not None)
            wk = int(r["week"]) if s == self.season else 0
            key = (pos, pattern, s, wk)
            g = self.groups.get(key)
            if g is None:
                g = self.groups[key] = _Moments(len(x))
            y = float(r["actual"])
            g.add([a - b for a, b in zip(x, sh)], y)
            if s == self.current:
                self.weeks[(pos, pattern)].add(int(r["week"]))
            if s >= self.current - 1:
                self.calib_rows[pos].append((s, wk, pattern, x, y))
        self._agg.clear()
        self._fits.clear()

    def _seasons(self, pos: str, need: frozenset, week: int) -> list[tuple[int, _Moments]]:
        key = (pos, need, week)
        if key not in self._agg:
            by = {}
            for (p, pat, s, wk), g in self.groups.items():
                if p != pos or not need <= pat or (s == self.season and wk >= week):
                    continue
                if s not in by:
                    by[s] = _Moments(len(self.union[pos]))
                by[s].merge(g)
            self._agg[key] = sorted(by.items())
        return self._agg[key]

    def fit(self, pos: str, names: list[str], week: int, ridge: float = 1.0, calib: bool = True) -> dict:
        """own_model.fit(rows before `week`, pos, current, names), ridge x `ridge`, and own_model's median
        calibration (own_model.calibrate_model, the live CALIB_MODE) if `calib`."""
        key = (pos, tuple(names), week, ridge, calib and OM.CALIB_MODE)
        if key in self._fits:
            return self._fits[key]
        from model import ramp_share
        need = frozenset(n for n in names if n in OM.NEEDS)
        seasons = self._seasons(pos, need, week)
        n_all = sum(g.n for _, g in seasons)
        m = {}
        if n_all >= 30:
            cur_weeks = len({wk for (p, pat), wks in self.weeks.items() if p == pos and need <= pat
                             for wk in wks if self.current != self.season or wk < week})
            idx = [self.index[pos][n] for n in names]
            k = len(idx)
            sh = [self.shift[pos][i] for i in idx]
            wts = [(ramp_share(s, self.current, cur_weeks) / g.n, g) for s, g in seasons]
            tw = sum(w * g.n for w, g in wts)
            sx, sy, sxy = [0.0] * k, 0.0, [0.0] * k
            sxx = [[0.0] * k for _ in range(k)]
            for w, g in wts:
                if not w:
                    continue
                sy += w * g.sy
                for a, i in enumerate(idx):
                    sx[a] += w * g.sx[i]
                    sxy[a] += w * g.sxy[i]
                    for b in range(a, k):
                        j = idx[b]
                        v = g.sxx[i][j - i] if j >= i else g.sxx[j][i - j]
                        sxx[a][b] += w * v
            if tw > 0:
                mean = [v / tw for v in sx]
                mu = [s0 + v for s0, v in zip(sh, mean)]
                sd = [math.sqrt(max(sxx[a][a] / tw - mean[a] ** 2, 0.0)) or 1.0 for a in range(k)]
                lam = OM.ridge(pos) * ridge * tw / n_all
                A = [[0.0] * (k + 1) for _ in range(k + 1)]
                A[0][0] = tw
                bvec = [sy] + [(sxy[a] - mean[a] * sy) / sd[a] for a in range(k)]
                for a in range(k):
                    for b in range(a, k):
                        v = (sxx[a][b] - tw * mean[a] * mean[b]) / (sd[a] * sd[b])
                        A[a + 1][b + 1] = A[b + 1][a + 1] = v
                    A[a + 1][a + 1] += lam
                beta = _solve(A, bvec)
                if beta is not None:
                    m = {"pos": pos, "names": list(names), "mu": mu, "sd": sd, "beta": beta, "n": n_all,
                         "offsets": {}}
                    if calib and pos in OM.CALIB_POS:
                        keep = [(x, y) for s, wk, pat, x, y in self.calib_rows[pos]
                                if need <= pat and not (s == self.season and wk >= week)]
                        OM.calibrate_model(m, [OM._ridge(m, [x[i] for i in idx]) for x, _ in keep],
                                           [y for _, y in keep])
        self._fits[key] = m
        return m


class Variant:
    """One input list, predicted as own_model.OwnModels does: the model with its NEEDS inputs for a
    row that has them all, else (or when that model can't be fitted) the model without them."""

    def __init__(self, engine: Engine, week: int, names_by_pos: dict, ridge: dict | None = None,
                 calib: dict | None = None):
        self.e, self.week, self.names = engine, week, names_by_pos
        self.ridge, self.calib = ridge or {}, calib or {}

    def model_for(self, r: dict) -> dict:
        pos = r.get("pos")
        names = self.names.get(pos) or []
        if not names:
            return {}
        rd, cb = self.ridge.get(pos, 1.0), self.calib.get(pos, True)
        # own_model.uses_ranks: every NEEDS input present and, at RB/WR, a fresh scrape (the freshness gate)
        m = self.e.fit(pos, names, self.week, rd, cb) if OM.uses_ranks(r, names) else {}
        return m or self.e.fit(pos, [n for n in names if n not in OM.NEEDS], self.week, rd, cb)

    def predict(self, r: dict) -> float | None:
        c = OM.clean_row(r)
        return OM.predict(self.model_for(c), c)[0]


def union_inputs(reg: dict) -> dict:
    return {pos: list(dict.fromkeys(n for c in info["challengers"] for n in c["names"])) for pos, info in reg.items()}


# ---------------------------------------------------------------------------
# Walk-forward records
# ---------------------------------------------------------------------------
def game_keys(schedule: list[dict], season: int) -> dict:
    out = {}
    for g in schedule:
        if str(g.get("season")) == str(season) and g.get("game_type", "REG") == "REG":
            key = ST.game_cluster(season, int(g["week"]), g["home_team"], g["away_team"])
            out[(int(g["week"]), g["home_team"])] = out[(int(g["week"]), g["away_team"])] = key
    return out


def _lvl(v) -> float:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 0.0
    return 0.0 if math.isnan(v) else v


def graded(r: dict) -> bool:
    """calibrate.Data.graded: he played, his points are known and someone projected 3+ (the set every
    offline evaluation grades; it selects rows, it is never an input)."""
    if not r.get("played") or r.get("actual") is None:
        return False
    return max(_lvl(r.get("sleeper")), _lvl(M.base_value(r)), _lvl(r.get("recent"))) >= GRADE_LEVEL


def _ensure(U, rows: list[dict], warnings: list | None) -> None:
    """own_model's fields on rows packed before they existed (as matrix._live_models does)."""
    try:
        id_map = getattr(U, "id_map", {}) or {}
        OM.ensure_fields(rows, OM.history_for(U), lambda r: r.get("gsis") or id_map.get(r.get("sleeper_id") or ""))
    except Exception as e:  # noqa: BLE001  (the rows keep the fields they have)
        if warnings is not None:
            warnings.append(f"own_model fields not refilled: {type(e).__name__}: {e}")


def walk(U, season: int, weeks: list[int], reg: dict, ledger_dir=None, rows_fn=None, train_fn=None,
         warnings: list | None = None) -> list[dict]:
    """One record per graded player-week: {"week", "pos", "actual", "champion", "cluster",
    "sleeper_id", "pred": {challenger id: value}, "bench": matrix design or None}. Every number is
    recomputed walk-forward; the ledger is never read here (see published_scorecard)."""
    rows_fn = rows_fn or M.cached_rows
    train_fn = train_fn or M.training_rows
    current = getattr(U, "current", season)
    games = game_keys(U.schedule, season)
    key = records_key(reg)
    champ = {pos: list(OM.FEATURES.get(pos, [])) for pos in reg}
    out, engine, train, have, bench = [], None, [], None, None
    choice, helped = M.load_selection()
    for w in sorted(weeks):
        # A graded week's records never change (each week is predicted from earlier weeks only),
        # so they're cached: the weekly build fits only the new week.
        path = U.f.cache_dir / f"challenger_own_{season}_{w:02d}_{key}.json"
        try:
            out.extend(json.loads(path.read_text()))
            continue
        except (OSError, ValueError):
            pass
        if engine is None:
            train = list(train_fn(U, season, w))
            _ensure(U, train, warnings)
            engine = Engine(season, current, union_inputs(reg))
            engine.add(train)
        else:
            for x in range(have, w):
                more = list(rows_fn(U, season, x))
                _ensure(U, more, warnings)
                engine.add(more)
                train.extend(more)
        have = w
        try:
            bench = M.Models(train, current, helped)
        except Exception as e:  # noqa: BLE001  (the benchmark column is left empty)
            bench = None
            if warnings is not None:
                warnings.append(f"benchmark not fitted: {type(e).__name__}: {e}")
        champion = Variant(engine, w, champ)
        variants = {pos: {c["id"]: Variant(engine, w, {pos: c["names"]}, {pos: c["ridge"]}, {pos: c["calib"]})
                          for c in info["challengers"]} for pos, info in reg.items()}
        week_rows = list(rows_fn(U, season, w))
        _ensure(U, week_rows, warnings)
        start = len(out)
        for r in week_rows:
            pos = r.get("pos")
            if pos not in reg or not graded(r):
                continue
            v = champion.predict(r)
            if v is None:
                continue
            b = None
            if bench is not None:
                try:
                    bv, bc, _ = bench.predict(r, choice.get(pos, "all"))
                    b = None if bv is None else M._layers(r, bv, bc)[0]
                except Exception:  # noqa: BLE001  (benchmark only)
                    b = None
            out.append({"week": w, "pos": pos, "actual": r["actual"], "champion": v, "sleeper_id": r.get("sleeper_id"),
                        "cluster": games.get((w, r.get("team"))) or ST.game_cluster(season, w, r.get("team")),
                        "pred": {cid: vr.predict(r) for cid, vr in variants[pos].items()}, "bench": b})
        try:
            path.write_text(json.dumps(out[start:]))
        except OSError:
            pass
    return out


# ---------------------------------------------------------------------------
# Shadow challengers: graded on live weeks, never promoted, never on the page's numbers
# ---------------------------------------------------------------------------
# Owner, 4 Dec 2026: "Test first. This will be incorporated eventually. Maybe next season." The WR player
# effect (own_model.Residuals.effect, reports/research_player_effect.md) is graded here against the
# SERVED champion (own_model.OwnModels: the median fit at WR, before any player effect), not the
# mean-fit engine above. own_model.PLAYER_EFFECT stays off: nothing here feeds a board number.
#   pe30_lt8  the pre-registered banded rule (reports/registry/player_effect_banded.json): the effect only
#             where the champion's shown number is under 8.0; prior: reports/research_player_effect_banded.json
#   pe30      the effect on every WR row (owner intends it for all WRs eventually);
#             prior: reports/research_player_effect.json cells.WR
# Each is also graded on the champion's 8+ rows and under-8 rows separately (SHADOW_BAND).
SHADOW = (
    {"id": "pe30_lt8", "pos": "WR", "cut": 8.0,
     "change": "player effect (pe30) on WR rows the champion projects under 8.0",
     "evidence": ("research_player_effect_banded.json", ("variants", "pe30_lt8"))},
    {"id": "pe30", "pos": "WR", "cut": None,
     "change": "player effect (pe30) on every WR row",
     "evidence": ("research_player_effect.json", ("cells", "WR"))},
)
SHADOW_BAND = 8.0
# Weeks the shadow walk may fit on one build (each is a WR median fit, ~1 minute): the first catch-up is
# spread over several full builds so no build job nears its timeout; a team-news build (FAST_BUILD=1)
# fits none. Weeks are walked in order, so the graded weeks are always a complete prefix and the rest
# are listed as pending.
SHADOW_MAX_NEW_WEEKS = 2
SHADOW_NOTE = ("shadow only (owner, 4 Dec 2026: \"Test first. This will be incorporated eventually. Maybe "
               "next season.\"): never promoted; own_model.PLAYER_EFFECT stays off")
SHADOW_RESEARCH = ROOT / "reports" / "research_player_effect.json"


def shadow_value(champion: float | None, effect: float, cut: float | None) -> float | None:
    """The challenger's shown number: max(champion + effect, 0), only under `cut` (None: every row)."""
    if champion is None:
        return None
    if cut is not None and champion >= cut:
        return champion
    return max(champion + effect, 0.0)


def shadow_key() -> str:
    """The served champion's identity for the shadow walk's per-week cache."""
    h = hashlib.sha1(json.dumps([model_key(), OM.pe_cfg("WR"), GRADE_LEVEL, "shadow1"]).encode())
    h.update(_bytes(Path(__file__)))
    return h.hexdigest()[:12]


def shadow_models(train: list[dict], current: int, positions=("WR",), live_dir=None, own_dir=None):
    """own_model.OwnModels for the shadow walk. Its median fits are kept in their own folder (own_dir,
    default .cache/shadow_median) and NEVER written to the live cache (live_dir): a fast team-news build
    serves the latest earlier week's fit it finds there (OwnModels._median), so a fit written by this
    walk would change board numbers. A live fit of the same training set is copied in and reused when
    its key still matches (OwnModels re-checks it)."""
    import shutil
    from sources import CACHE
    live = Path(live_dir or CACHE)
    own = Path(own_dir or live / "shadow_median")
    own.mkdir(parents=True, exist_ok=True)
    om = OM.OwnModels(train, current, cache_dir=own)
    for pos in positions:
        for f in live.glob(f"own_median_{current}_{om.weeks:02d}_{pos}_*.json"):
            if not (own / f.name).exists():
                try:
                    shutil.copyfile(f, own / f.name)
                except OSError:
                    pass
    return om


def shadow_walk(U, season: int, weeks: list[int], rows_fn=None, train_fn=None, warnings: list | None = None,
                positions=("WR",), models_fn=None, max_new: int | None = None, status: dict | None = None) -> list[dict]:
    """One record per graded row of `positions`: {"week", "pos", "actual", "champion", "cluster",
    "sleeper_id", "key"}, champion = the SERVED own_model's shown number before the player effect,
    walk-forward (week w from rows before w only: own_model.OwnModels, as matrix._live_models; its median
    fits are shared with the live build's cache). Cached per week (a graded week never changes)."""
    rows_fn = rows_fn or M.cached_rows
    train_fn = train_fn or M.training_rows
    current = getattr(U, "current", season)
    id_map = getattr(U, "id_map", {}) or {}
    key_of = lambda r: r.get("gsis") or id_map.get(r.get("sleeper_id") or "") or None  # noqa: E731
    if models_fn is None:
        def models_fn(train):
            return shadow_models(train, current, positions)
    games = game_keys(U.schedule, season)
    skey = shadow_key()
    if max_new is None:
        import os
        max_new = 0 if os.environ.get("FAST_BUILD") == "1" else SHADOW_MAX_NEW_WEEKS
    out, train, have, new = [], None, None, 0
    status = {} if status is None else status
    status.update(walked=[], pending=[])
    for w in sorted(weeks):
        path = U.f.cache_dir / f"challenger_shadow_{season}_{w:02d}_{skey}.json"
        try:
            out.extend(json.loads(path.read_text()))
            status["walked"].append(w)
            continue
        except (OSError, ValueError):
            pass
        if new >= max_new:
            status["pending"] = [x for x in sorted(weeks) if x >= w]
            break
        new += 1
        status["walked"].append(w)
        if train is None:
            train = list(train_fn(U, season, w))
            _ensure(U, train, warnings)
        else:
            for x in range(have, w):
                more = list(rows_fn(U, season, x))
                _ensure(U, more, warnings)
                train.extend(more)
        have = w
        om = models_fn(train)
        week_rows = list(rows_fn(U, season, w))
        _ensure(U, week_rows, warnings)
        recs = []
        for r in week_rows:
            pos = r.get("pos")
            if pos not in positions or not graded(r):
                continue
            c = OM.clean_row(r)
            v = OM.predict(om.model_for(c), c)[0]      # before own_model.player_effect, whatever its switch
            if v is None:
                continue
            recs.append({"week": w, "pos": pos, "actual": r["actual"], "champion": v, "key": key_of(r),
                         "sleeper_id": r.get("sleeper_id"),
                         "cluster": games.get((w, r.get("team"))) or ST.game_cluster(season, w, r.get("team"))})
        out.extend(recs)
        try:
            path.write_text(json.dumps(recs))
        except OSError:
            pass
    return out


def shadow_residuals(records: list[dict], season: int, pack: "OM.Residuals | None", pos: str = "WR"):
    """(own_model.Residuals, provenance). Residual = actual - the served champion's walk-forward number,
    graded rows. Last season: the pack (own_model.PE_PACK) when made under today's model, else none.
    This season: the shadow walk's own records, every graded week, so they are as current as the wrap
    (the pack stops at its `through` week). Point in time is Residuals.effect's: only games strictly
    before the row's week."""
    resid = defaultdict(list)
    usable = pack is not None and pack.usable(pos)
    for k, games in ((pack.resid.get(pos) or {}).items() if usable else ()):
        for s, w, x in games:
            if s == season - 1:
                resid[k].append((s, w, x))
    for r in records:
        if r["pos"] == pos and r.get("key"):
            resid[r["key"]].append((season, int(r["week"]), float(r["actual"]) - float(r["champion"])))
    # the walk against the pack on the weeks both cover: the same definition, so they should agree
    diff = None
    if usable and pack.through and pack.through[0] == season:
        mine = {(r["key"], int(r["week"])): float(r["actual"]) - float(r["champion"])
                for r in records if r["pos"] == pos and r.get("key")}
        d = [abs(x - mine[(k, w)]) for k, games in (pack.resid.get(pos) or {}).items()
             for s, w, x in games if s == season and (k, w) in mine]
        diff = {"rows": len(d), "max_abs": round(max(d), 3) if d else None,
                "mean_abs": round(sum(d) / len(d), 4) if d else None}
    weeks = sorted({int(r["week"]) for r in records if r["pos"] == pos})
    prov = {"last_season": "pack" if usable else ("pack made under another model: none" if pack else "no pack: none"),
            "pack_through": list(pack.through) if pack and pack.through else None,
            "this_season": "shadow walk (refreshed every wrap)",
            "this_season_through": [season, weeks[-1]] if weeks else None,
            "walk_vs_pack": diff}
    return OM.Residuals({pos: dict(resid)}, cfg=None), prov


def shadow_evidence(c: dict, key: str | None = None) -> dict | None:
    """The offline 2021-26 prior for shadow challenger c, in the evidence file's format (fed to
    evidence_for like every challenger's), or None when it was made under another champion (the research
    file's "champion": WR inputs, fit mode, CALIB_MODE, FIELDS_VERSION) or is missing."""
    try:
        meta = json.loads(SHADOW_RESEARCH.read_text()).get("champion") or {}
        doc = json.loads((ROOT / "reports" / c["evidence"][0]).read_text())
    except (OSError, ValueError):
        return None
    pos = c["pos"]
    if (meta.get("features", {}).get(pos) != OM.FEATURES.get(pos) or meta.get("fit_mode", {}).get(pos) != OM.FIT_MODE.get(pos)
            or meta.get("calib_mode") != OM.CALIB_MODE or meta.get("fields_version") != OM.FIELDS_VERSION):
        return None
    ent = doc
    for k in c["evidence"][1]:
        ent = (ent or {}).get(k)
    if not ent or not ent.get("seasons"):
        return None
    key = key or model_key()
    ev = {"model_key": key, "control": {pos: True},
          "comparisons": {f"{pos}|{c['id']}": evidence_entry(ent["seasons"], None)}}
    return evidence_for(ev, pos, c["id"], key)


def shadow_score(records: list[dict], residuals, season: int, through_week: int, evidence: dict | None = None,
                 shadow=SHADOW) -> dict:
    """Pure: each shadow challenger against the served champion on the identical graded rows: the season,
    the last 4 weeks, the champion's under-8 and 8+ rows, the verdict it WOULD get (protocol.verdict with
    its 2021-26 prior) and why it is not promoted. evidence: {id: shadow_evidence()}."""
    recent = set(range(through_week - RECENT_WEEKS + 1, through_week + 1))
    out = {}
    for c in shadow:
        pos = c["pos"]
        rows = []
        for r in records:
            if r["pos"] != pos:
                continue
            e, _ = residuals.effect(pos, r.get("key"), season, int(r["week"]))
            rows.append({**r, "pred": {CONTROL: r["champion"], c["id"]: shadow_value(r["champion"], e, c["cut"])}})
        ctl = control_ok(rows)
        cur = compare(rows, c["id"])
        v = verdict((evidence or {}).get(c["id"]), cur, None, season)
        lo = [r for r in rows if r["champion"] < SHADOW_BAND]
        hi = [r for r in rows if r["champion"] >= SHADOW_BAND]
        out[c["id"]] = {
            "pos": pos, "change": c["change"], "cut": c["cut"], "control_ok": ctl, "n": len(rows),
            "season": _stat(rows, c["id"]), "last4": _stat([r for r in rows if r["week"] in recent], c["id"]),
            "bands": {f"under {SHADOW_BAND:g}": _stat(lo, c["id"]), f"{SHADOW_BAND:g}+": _stat(hi, c["id"])},
            "rows_moved": sum(1 for r in rows if r["pred"][c["id"]] != r["champion"]),
            "max_abs_diff_at_or_above_cut": (max((abs(r["pred"][c["id"]] - r["champion"]) for r in rows
                                                  if r["champion"] >= c["cut"]), default=0.0)
                                             if c["cut"] is not None else None),
            "would_pass": bool(v["adopt"]) and ctl is not False, "would_path": v["path"],
            "pooled": v.get("pooled") or {}, "expected_realised": v.get("expected_realised"),
            "eligible": False, "promote": None, "reasons": [SHADOW_NOTE] + list(v["reasons"])}
    return out


def shadow_run(U, season: int, through_week: int, rows_fn=None, train_fn=None, warnings: list | None = None,
               models_fn=None) -> dict:
    """The wrap's shadow section: walk, residuals, score."""
    st: dict = {}
    recs = shadow_walk(U, season, list(range(2, through_week + 1)), rows_fn, train_fn, warnings, models_fn=models_fn,
                       status=st)
    res, prov = shadow_residuals(recs, season, OM.Residuals.load())
    prov["weeks_pending"] = st.get("pending") or []
    if prov["weeks_pending"]:
        prov["note"] = (f"graded to Week {max(st['walked']) if st.get('walked') else 1}; Weeks "
                        f"{', '.join(map(str, prov['weeks_pending']))} are walked on the next full builds")
    key = model_key()
    ev = {c["id"]: shadow_evidence(c, key) for c in SHADOW}
    scored = shadow_score(recs, res, season, through_week, ev)
    for cid, e in ev.items():
        if e is None:
            scored[cid]["reasons"].append("no 2021-26 prior for today's champion (re-run research_player_effect.py)")
    return {"note": SHADOW_NOTE, "champion": "own_model as served (median fit at WR), before any player effect",
            "residuals": prov, "challengers": scored}


# ---------------------------------------------------------------------------
# Published scorecard (kept separate)
# ---------------------------------------------------------------------------
def published_healthy(ledger_dir, season: int, week: int) -> dict:
    """{sleeper id: healthy projection the board published before kickoff}."""
    if not ledger_dir:
        return {}
    import ledger
    return {pid: e["healthy_pts"] for pid, e in ledger.pregame_entries(ledger_dir, season, week).items()
            if e.get("healthy_pts") is not None}


def published_scorecard(records: list[dict], ledger_dir, season: int) -> dict:
    """What the site showed before kickoff against what was scored, on the graded rows the ledger
    has: per position n, error, bias (actual - published), and the recomputed champion's error on
    the same rows. A scorecard of its own: never inside the paired statistic."""
    if not ledger_dir:
        return {"available": False}
    pub = {}
    by = defaultdict(list)
    for r in records:
        if r["week"] not in pub:
            try:
                pub[r["week"]] = published_healthy(ledger_dir, season, r["week"])
            except Exception:  # noqa: BLE001
                pub[r["week"]] = {}
        v = pub[r["week"]].get(r.get("sleeper_id"))
        if v is not None:
            by[r["pos"]].append((float(v), r["champion"], r["actual"]))
    out = {"available": True, "weeks": sorted(w for w, p in pub.items() if p)}
    for pos, xs in by.items():
        n = len(xs)
        out[pos] = {"n": n, "mae_published": round(sum(abs(v - a) for v, _, a in xs) / n, 3),
                    "bias": round(sum(a - v for v, _, a in xs) / n, 3),
                    "mae_champion_recomputed": round(sum(abs(c - a) for _, c, a in xs) / n, 3)}
    return out


# ---------------------------------------------------------------------------
# Statistics and the rule
# ---------------------------------------------------------------------------
def _pairs(rows: list[dict], cid: str) -> list[dict]:
    return [r for r in rows if r["pred"].get(cid) is not None]


def compare(rows: list[dict], cid: str) -> dict:
    """calibrate.compare's format (gain + = challenger better), champion vs challenger on the rows
    both predicted: what protocol.adopt and own_model.adopt_verdict read per season."""
    rows = _pairs(rows, cid)
    if not rows:
        return {"n": 0}
    d = ST.paired_diff([r["champion"] - r["actual"] for r in rows], [r["pred"][cid] - r["actual"] for r in rows],
                       [r["cluster"] for r in rows])
    return {"n": d["n"], "mae_a": round(d["loss_a"], 4), "mae_b": round(d["loss_b"], 4),
            "gain": round(d["mean"], 4), "se": None if d["se"] is None else round(d["se"], 4),
            "z": None if d["z"] is None else round(d["z"], 2),
            "pct": round(d["mean"] / d["loss_a"], 4) if d["loss_a"] else None}


def _stat(rows: list[dict], cid: str) -> dict | None:
    """Season-so-far display numbers (% of the champion's error)."""
    c = compare(rows, cid)
    if not c.get("n"):
        return None
    mae = c["mae_a"]
    return {"n": c["n"], "gain": c["gain"], "gain_pct": round(100 * c["gain"] / mae, 2) if mae else 0.0,
            "se_pct": round(100 * c["se"] / mae, 2) if (mae and c["se"] is not None) else None,
            "z": c["z"], "mae_champion": round(mae, 3), "mae_challenger": round(c["mae_b"], 3)}


def control_ok(rows: list[dict]) -> bool | None:
    """The no-change control scores exactly 0 (gain 0, se 0) on every row it shares with the
    champion, and predicts every row the champion does. None: no rows."""
    if not rows:
        return None
    if any(r["pred"].get(CONTROL) != r["champion"] for r in rows):
        return False
    d = ST.paired_diff([r["champion"] - r["actual"] for r in rows], [r["pred"][CONTROL] - r["actual"] for r in rows],
                       [r["cluster"] for r in rows])
    return d["mean"] == 0.0 and d["se"] == 0.0


def load_evidence(path: Path = EVIDENCE) -> dict:
    """The offline run's section ({} when it hasn't been run)."""
    try:
        return json.loads(path.read_text()) or {}
    except (OSError, ValueError):
        return {}


def evidence_for(evidence: dict | None, pos: str, cid: str, key: str | None = None) -> dict | None:
    """The 2021-26 evidence for this challenger of THIS champion (model_key), else None."""
    ev = evidence or {}
    if ev.get("model_key") != (key or model_key()):
        return None
    if (ev.get("control") or {}).get(pos) is not True:
        return None
    # "verdicts" is the name files written before 2 Dec 2026 used; only the comparisons are read
    entry = ((ev.get("comparisons") or ev.get("verdicts")) or {}).get(f"{pos}|{cid}")
    return evidence_entry(entry.get("seasons"), entry.get("subset")) if entry else None


EVIDENCE_FIELDS = ("seasons", "subset")


def evidence_entry(seasons: dict | None, subset: dict | None) -> dict:
    """What the evidence file stores per challenger: the per-season comparisons and the targeted
    subset, never a verdict (adopt / path / sound). The verdict is worked out at read time from
    the registry (SOUND), so a stated or withdrawn reason never leaves a stale verdict behind."""
    return {"seasons": seasons or {}, "subset": subset}


def _seasons(d: dict) -> dict:
    return {int(k): v for k, v in (d or {}).items()}


def verdict(ev: dict | None, current_season: dict | None, sound: str | None, season: int,
            kind: str | None = None) -> dict:
    """CLAUDE.md's adoption rule on 2021 to last season (evidence) plus the current season (the
    weekly loop's graded weeks; the evidence's own when the loop has none): own_model.adopt_verdict,
    i.e. protocol.verdict (2-SE, small win, or the sound path when a reason is stated).
    kind "drop" (a removal of an adopted group) is also a keep-or-remove re-check: "holds" is
    protocol.still_holds on the adopted change (these comparisons reversed), and while it holds
    the removal is not promoted."""
    if not ev:
        return {"adopt": False, "path": None, "pooled": {}, "watch": False, "expected_realised": None, "reasons":
                ["no 2021-26 evidence for the current own_model (run: python scripts/challengers.py evidence)"]}
    per = {y: d for y, d in _seasons(ev.get("seasons")).items() if y != season}
    cur = current_season if current_season and current_season.get("n") else _seasons(ev.get("seasons")).get(season)
    if cur:
        per[season] = cur
    v = OM.adopt_verdict(per, subset=ev.get("subset"), sound=sound, current=season)
    reasons = []
    if not v["adopt"]:
        reasons = [f"small-win path: {r}" for r in v["small_win"]]
        reasons += ([f"sound path: {r}" for r in v["reasons"]] if sound else
                    ["sound path: closed (no stated reason that it models something real)"])
    out = {"adopt": v["adopt"], "path": v["path"], "pooled": v["pooled"], "wins_or_ties": v["wins_or_ties"],
           "watch": v["watch"], "expected_realised": v["expected_realised"],
           "realised_factor": v["realised_factor"], "reasons": reasons,
           "guard": v.get("guard")}       # adopted with one season remembered (protocol.season_guard): needs its guard entry
    if kind == "drop":
        was = P.reverse(per)                       # the adopted change against the model without it
        out["holds"] = P.still_holds(was)
        out["adopted_z"] = P.pooled({s: d for s, d in was.items() if d.get("n")})["z"]
        if out["holds"] and v["adopt"]:
            out.update(adopt=False, path=None)
            out["reasons"] = [f"the adopted change still holds (pooled z {out['adopted_z']}, kept at {P.HOLD_Z:g}+)"]
    return out


def decide(stats_by_challenger: dict, control: bool | None, evidence: dict | None = None,
           sound: dict | None = None, season: int = P.CURRENT, kinds: dict | None = None) -> tuple[str | None, list[dict]]:
    """(promoted challenger id or None, per-challenger verdicts). Pure: the rule.
    stats_by_challenger: {id: {"current": this season's compare()}}; evidence: {id: offline
    evidence}; sound: {id: stated reason or None}; control: control_ok() for this position;
    kinds: {id: the challenger's kind} ("drop" is re-checked by keep-or-remove, verdict())."""
    out = []
    for cid, st in stats_by_challenger.items():
        if cid == CONTROL:
            continue
        v = verdict((evidence or {}).get(cid), st.get("current"), (sound or {}).get(cid), season,
                    (kinds or {}).get(cid))
        reasons = list(v["reasons"])
        if control is False:
            reasons.insert(0, "the no-change control did not score exactly 0: the comparison is broken")
        out.append({"id": cid, "eligible": not reasons, "reasons": reasons, "path": v["path"] if not reasons else None,
                    "pooled": v.get("pooled") or {}, "pooled_watch": bool(v.get("watch")) and control is not False,
                    "expected_realised": v.get("expected_realised"), "guard": v.get("guard") if not reasons else None,
                    **{k: v[k] for k in ("holds", "adopted_z") if k in v}})
    ok = [v for v in out if v["eligible"]]
    best = max(ok, key=lambda v: v["pooled"].get("z") or 0.0)["id"] if ok else None
    return best, out


def ahead(season_stats: dict) -> bool:
    """Ahead of the champion by AHEAD_SE+ standard errors over the season so far: a display
    column with no weight. The watch list is the rule's own (protocol.verdict "watch")."""
    return (season_stats.get("z") or 0) >= AHEAD_SE and (season_stats.get("gain_pct") or 0) > 0


def _bench(rows: list[dict]) -> dict:
    """The matrix design's error on the champion's rows and the champion's gain over it (+ = own_model
    better), paired and clustered: a benchmark column, outside the rule."""
    rows = [r for r in rows if r.get("bench") is not None]
    if not rows:
        return {"n": 0}
    d = ST.paired_diff([r["bench"] - r["actual"] for r in rows], [r["champion"] - r["actual"] for r in rows],
                       [r["cluster"] for r in rows])
    return {"n": d["n"], "mae_matrix": round(d["loss_a"], 3), "mae_champion": round(d["loss_b"], 3),
            "champion_gain_pct": round(100 * d["mean"] / d["loss_a"], 2) if d["loss_a"] else None,
            "z": None if d["z"] is None else round(d["z"], 2)}


def score(records: list[dict], reg: dict, through_week: int, evidence: dict | None = None,
          season: int = P.CURRENT, key: str | None = None) -> dict:
    """Pure: tables and decisions from walk() records. `evidence`: load_evidence()."""
    recent = set(range(through_week - RECENT_WEEKS + 1, through_week + 1))
    key = key or model_key()
    out = {}
    for pos, info in reg.items():
        rows = [r for r in records if r["pos"] == pos]
        weeks = sorted({r["week"] for r in rows})
        ctl = control_ok(rows)
        stats, ev, snd, kinds = {}, {}, {}, {}
        for c in info["challengers"]:
            if c["id"] == CONTROL:
                continue
            s = _stat(rows, c["id"])
            if s:
                stats[c["id"]] = {"season": s, "last4": _stat([r for r in rows if r["week"] in recent], c["id"]),
                                  "current": compare(rows, c["id"])}
            ev[c["id"]] = evidence_for(evidence, pos, c["id"], key)
            snd[c["id"]] = c.get("sound")
            kinds[c["id"]] = c.get("kind")
        best, verdicts = decide(stats, ctl, ev, snd, season, kinds)
        byid = {v["id"]: v for v in verdicts}
        n = len(rows)
        out[pos] = {"champion": info["champion"], "served": info.get("served"), "graded_weeks": len(weeks),
                    "promote": best if info.get("comparable", True) else None,
                    "comparable": info.get("comparable", True), "control_ok": ctl,
                    "champion_error": {"n": n, "mae": round(sum(abs(r["champion"] - r["actual"]) for r in rows) / n, 3)
                                       if n else None},
                    "benchmark": _bench(rows),
                    "challengers": [{**{k: c[k] for k in ("id", "kind", "group", "change", "sound")},
                                     **{k: v for k, v in stats[c["id"]].items() if k != "current"},
                                     **byid[c["id"]]}
                                    for c in info["challengers"] if c["id"] in stats]}
    return out


# ---------------------------------------------------------------------------
# Log and promotions
# ---------------------------------------------------------------------------
def append_log(result: dict, season: int, week: int, path: Path = LOG) -> int:
    """Append one decision per position for (season, week); a repeat run of the same week adds
    nothing (the log is append-only and idempotent). Returns the number of entries added."""
    log = json.loads(path.read_text()) if path.exists() else []
    seen = {(e["season"], e["week"], e["pos"]) for e in log}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    added = 0
    key = model_key()
    for pos, r in result.items():
        if (season, week, pos) in seen:
            continue
        best = next((c for c in r["challengers"] if c["id"] == r["promote"]), None)
        top = best or max(r["challengers"], key=lambda c: (c.get("season") or {}).get("z") or -99, default=None)
        log.append({"season": season, "week": week, "pos": pos, "logged_at": now, "champion": r["champion"],
                    "model_key": key, "decision": "promote" if best else "keep",
                    "challenger": top["id"] if top else None, "change": (top or {}).get("change"),
                    "path": (best or {}).get("path"), "season_stats": (top or {}).get("season"),
                    "last4_stats": (top or {}).get("last4"), "reasons": (top or {}).get("reasons", []),
                    "graded_weeks": r["graded_weeks"], "control_ok": r.get("control_ok"),
                    "expected_realised": (best or {}).get("expected_realised"),
                    "rule": "CLAUDE.md adoption: 2-SE, small win or sound-and-not-harmful, rolling origin 2021-26"})
        added += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(log, indent=1))
    return added


def apply_promotions(result: dict, season: int, week: int, path: Path = PROMOTIONS) -> list[dict]:
    """CLI only (--apply): record each promotion as approved, with the exact change to make in
    scripts/own_model.py (own_model's inputs are code: nothing changes the model silently).
    The history is append-only; the same (season, week, position) is recorded once."""
    hist = json.loads(path.read_text()) if path.exists() else []
    seen = {(e["season"], e["week"], e["pos"]) for e in hist}
    done = []
    for pos, r in result.items():
        if not r["promote"] or (season, week, pos) in seen:
            continue
        c = next(c for c in r["challengers"] if c["id"] == r["promote"])
        done.append({"season": season, "week": week, "pos": pos, "from": r["champion"], "to": c["id"],
                     "change": c.get("change"), "path": c.get("path"),
                     "expected_realised": c.get("expected_realised"), "model_key": model_key(),
                     "status": f"approved: in scripts/own_model.py, FEATURES['{pos}'] / settings: {c.get('change')}"})
    if done:
        path.write_text(json.dumps(hist + done, indent=1))
    return done


def run(U, season: int, through_week: int, ledger_dir=None, log: bool = True, apply: bool = False,
        log_path: Path = LOG, rows_fn=None, train_fn=None) -> dict:
    """Score every challenger on weeks 2..through_week; log decisions; optionally record promotions.
    The wrap (scripts/wrap.py) calls this and shows "table", "promotions" and "champions"."""
    reg = registry()
    warnings: list[str] = []
    records = walk(U, season, list(range(2, through_week + 1)), reg, ledger_dir, rows_fn, train_fn, warnings)
    result = score(records, reg, through_week, evidence=load_evidence(), season=season)
    if log:
        append_log(result, season, through_week, log_path)
    applied = apply_promotions(result, season, through_week) if apply else []
    table = []
    for pos, r in result.items():
        for c in r["challengers"]:
            s, l4 = c.get("season") or {}, c.get("last4") or {}
            table.append({"pos": pos, "champion": r["champion"], "challenger": c["id"], "change": c.get("change"),
                          "kind": c["kind"], "gain_pct": s.get("gain_pct"), "se_pct": s.get("se_pct"),
                          "z": s.get("z"), "last4_gain_pct": l4.get("gain_pct"), "n": s.get("n"),
                          "eligible": c["eligible"], "path": c.get("path"),
                          "watch": bool(c.get("pooled_watch")), "ahead": ahead(s),
                          "expected_realised_pct": None if c.get("expected_realised") is None
                          else round(100 * c["expected_realised"], 3),
                          **{k: c[k] for k in ("holds", "adopted_z") if k in c},
                          "pooled_pct": None if (c.get("pooled") or {}).get("pct") is None else round(100 * c["pooled"]["pct"], 2),
                          "pooled_z": (c.get("pooled") or {}).get("z"), "reasons": c["reasons"]})
    table.sort(key=lambda x: (POSITIONS.index(x["pos"]), -(x["z"] if x["z"] is not None else -99)))
    shadow = None
    try:  # shadow challengers (SHADOW): their own rows in the table, never in promotions or the log
        shadow = shadow_run(U, season, through_week, rows_fn, train_fn, warnings)
        for cid, c in shadow["challengers"].items():
            s, l4 = c.get("season") or {}, c.get("last4") or {}
            table.append({"pos": c["pos"], "champion": CHAMPION, "challenger": cid, "change": c["change"],
                          "kind": "shadow", "shadow": True, "gain_pct": s.get("gain_pct"), "se_pct": s.get("se_pct"),
                          "z": s.get("z"), "last4_gain_pct": l4.get("gain_pct"), "n": s.get("n"),
                          "eligible": False, "path": None, "watch": False, "ahead": ahead(s),
                          "would_pass": c["would_pass"], "would_path": c["would_path"],
                          "bands": {b: None if not st else {k: st[k] for k in ("n", "gain_pct", "se_pct", "z")}
                                    for b, st in c["bands"].items()},
                          "pooled_pct": None if (c.get("pooled") or {}).get("pct") is None
                          else round(100 * c["pooled"]["pct"], 2),
                          "pooled_z": (c.get("pooled") or {}).get("z"), "reasons": c["reasons"]})
    except Exception as e:  # noqa: BLE001  (the main loop stands without it)
        warnings.append(f"shadow challengers not scored: {type(e).__name__}: {e}")
    choice = M.load_selection()[0]
    return {"season": season, "week": through_week, "model_key": model_key(),
            "rule": {"se_threshold": SE_THRESHOLD, "watch_z": P.WATCH_Z, "hold_z": P.HOLD_Z, "ahead_se": AHEAD_SE,
                     "min_gain_pct": MIN_GAIN_PCT, "realised": P.REALISED,
                     "recent_weeks": RECENT_WEEKS, "min_seasons": P.MIN_SEASONS, "sound_z": P.SOUND_Z,
                     "season_block_z": P.SEASON_BLOCK_Z, "season_rule": P.RULE,
                     "paths": "2-SE, small win or sound-and-not-harmful, rolling origin 2021-26 on identical rows (CLAUDE.md)"},
            "champions": {p: r["champion"] for p, r in result.items()},
            "served": {p: r.get("served") for p, r in result.items()},
            "graded_weeks": {p: r["graded_weeks"] for p, r in result.items()},
            "champion_error": {p: r["champion_error"] for p, r in result.items()},
            "control_ok": {p: r["control_ok"] for p, r in result.items()},
            "benchmark": {p: {"design": choice.get(p, "all"), **r["benchmark"]} for p, r in result.items()},
            "published": published_scorecard(records, ledger_dir, season),
            "promotions": [{"pos": p, "from": r["champion"], "to": r["promote"], "change": c.get("change"),
                            "path": c.get("path"), "expected_realised": c.get("expected_realised"),
                            "text": P.promotion_text(p, c.get("change") or r["promote"], c)}
                           for p, r in result.items() if r["promote"]
                           for c in r["challengers"] if c["id"] == r["promote"]],
            "applied": applied, "warnings": warnings, "table": table, "shadow": shadow}


# ---------------------------------------------------------------------------
# Offline: 2021-26 evidence (numpy) and the weekly loop on cached rows
# ---------------------------------------------------------------------------
def build_evidence(log=print, positions=POSITIONS) -> dict:
    """Every challenger of the live own_model, rolling-origin 2021-26 on identical rows against the
    champion (own_model_eval.walk: own_model.fit vectorised), per season in calibrate.compare's
    format, plus the rows each change touches (its inputs nonzero) for the sound path."""
    import time
    import numpy as np
    import calibrate as C
    import own_model_eval as E
    t = time.time()
    rows = E.augmented_rows(log)
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    reg = registry()
    base = E.walk(D, cols, lambda p: OM.FEATURES[p], positions=tuple(p for p in positions if p in reg))
    log(f"champion walked ({time.time() - t:.0f}s)")
    out = {"model_key": model_key(), "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "seasons": E.TARGETS, "weeks_current": C.proto_weeks(P.CURRENT), "control": {}, "comparisons": {},
           "champion_mae": {}}
    for pos in positions:
        if pos not in reg:
            continue
        for c in reg[pos]["challengers"]:
            names = c["names"]
            pred = E.walk(D, cols, lambda p, ns=names: ns, positions=(pos,),
                          ridge={pos: OM.ridge(pos) * c["ridge"]}, calib=c["calib"])
            tab = E.by_pos_season(D, base, pred, positions=(pos,))[pos]
            if c["id"] == CONTROL:
                ok = all(d.get("gain") == 0 and d.get("se") in (0, 0.0) for d in tab["seasons"].values()) \
                    and bool(tab["seasons"])
                out["control"][pos] = ok
                out["champion_mae"][pos] = tab["pooled"].get("mae_a")
                log(f"{pos} control: {'exactly 0' if ok else 'NOT 0'}")
                continue
            subset = None
            if c["inputs"]:
                touch = np.zeros(D.n, bool)
                for n in c["inputs"]:
                    touch |= cols.col(n) != 0
                subset = E.by_pos_season(D, base, pred, positions=(pos,), mask=touch)[pos]["pooled"]
            seasons = {int(y): d for y, d in tab["seasons"].items()}
            v = OM.adopt_verdict(seasons, subset=subset, sound=c.get("sound"))
            out["comparisons"][f"{pos}|{c['id']}"] = evidence_entry(seasons, subset)
            pl = v["pooled"]
            log(f"{pos} {c['id']:<22} pooled {100 * (pl.get('pct') or 0):+.2f}% z {pl.get('z')} "
                f"({v['wins_or_ties']}/6) -> {v['path'] or 'no'} ({time.time() - t:.0f}s)")
    return out


def save_evidence(ev: dict, path: Path = EVIDENCE) -> None:
    path.write_text(json.dumps(ev, indent=1, default=str))


def offline_universe(cache_dir: Path):
    """A stand-in for matrix.Universe from the cached rows (no network): rows_fn/train_fn read the
    cached weekly rows, own_model's fields come from the cached nflverse files."""
    import csv
    from types import SimpleNamespace
    import own_model_eval as E
    from sources import CACHE
    with (CACHE / "games.csv").open(newline="") as fh:
        sched = [g for g in csv.DictReader(fh) if g["game_type"] == "REG" and int(g["season"]) >= P.FIRST_SEASON]
    by = defaultdict(list)
    for r in E.augmented_rows():
        by[(r["season"], r["week"])].append(r)
    U = SimpleNamespace(f=SimpleNamespace(cache_dir=Path(cache_dir)), schedule=sched, current=P.CURRENT,
                        id_map=E.sleeper_to_gsis())
    U._own_history = E.history_from_cache()

    def rows_fn(U_, s, w):
        if (s, w) not in by:
            p = CACHE / f"matrix_rows_{s}_{w:02d}.json"
            by[(s, w)] = json.loads(p.read_text()) if p.exists() else []
        return by[(s, w)]

    def train_fn(U_, s, w):
        for x in range(2, w):   # this season's weeks past the packed ones, from the cache
            rows_fn(U_, s, x)
        return [r for (y, x), rs in sorted(by.items()) if y < s or (y == s and x < w) for r in rs]
    return U, rows_fn, train_fn


def print_table(res: dict) -> None:
    for p in res["champions"]:
        ce, b = res["champion_error"][p], res["benchmark"][p]
        print(f"{p}: own_model error {ce['mae']} (n {ce['n']}), control {'0' if res['control_ok'][p] else 'NOT 0'}; "
              f"matrix ({b['design']}) {b.get('mae_matrix')} -> own_model {b.get('champion_gain_pct')}% better z {b.get('z')}")
    for x in res["table"]:
        print(f"  {x['pos']:<3} {x['challenger']:<22} {x['gain_pct']:+.2f}% ± {x['se_pct']} z {x['z']} | last 4 "
              f"{x['last4_gain_pct']} | {'PROMOTE (' + x['path'] + ')' if x['eligible'] else '; '.join(x['reasons'][:2])}")
    print("promotions:", res["promotions"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", default="weekly", choices=("weekly", "evidence", "offline"))
    ap.add_argument("--week", type=int, default=None, help="last graded week (default: last finished)")
    ap.add_argument("--apply", action="store_true", help="record promotions as approved (PROMOTIONS)")
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--ledger", default=None)
    ap.add_argument("--cache-dir", default=None, help="offline: where the weekly records are cached")
    args = ap.parse_args()
    if args.mode == "evidence":
        ev = build_evidence()
        save_evidence(ev)
        print(f"wrote {EVIDENCE} for model {ev['model_key']}")
        return
    if args.mode == "offline":
        from sources import CACHE
        U, rows_fn, train_fn = offline_universe(Path(args.cache_dir) if args.cache_dir else CACHE)
        res = run(U, P.CURRENT, args.week or 12, ledger_dir=args.ledger, log=False, rows_fn=rows_fn,
                  train_fn=train_fn)
        print_table(res)
        out = Path(args.cache_dir or CACHE) / f"challengers_offline_{P.CURRENT}_w{(args.week or 12):02d}.json"
        out.write_text(json.dumps(res, indent=1, default=str))
        print(f"wrote {out}")
        return
    from sources import Fetcher
    M.use_numpy()
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, int(league["season"]), league)
    week = args.week
    if week is None:
        from build_board import last_finished_week
        week = last_finished_week(U.schedule, datetime.now(timezone.utc))
    res = run(U, U.current, week, ledger_dir=args.ledger, log=not args.no_log, apply=args.apply)
    print_table(res)
    (ROOT / "reports" / f"challengers_{U.current}_w{week:02d}.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
