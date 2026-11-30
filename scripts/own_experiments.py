"""Config-driven own-model experiments: data/experiments.json -> one short table per position.

Pure-python parts (config parsing, verdicts, table, full-check log) need no numpy; the runner
(run_variants / full_check) imports numpy and the evaluation harness lazily.

    python scripts/own_model_exp.py run [names...]     # quick check, rolling origin 2021-26
    python scripts/own_model_exp.py full [names...]    # full check: rows rebuilt, every view, BACKLOG log
"""
from __future__ import annotations

import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import own_model as OM  # noqa: E402
from sources import ROOT  # noqa: E402

CONFIG = ROOT / "data" / "experiments.json"
LATEST = ROOT / "reports" / "experiments_latest.json"
BACKLOG = ROOT / "BACKLOG.md"
SKILL = ("RB", "WR", "TE")
TARGETS_OK = {None, "qb_change", "teammate_out", "returner", "new_team", "changed", "sleeper_gap", "backup"}
# target "backup": rows not listed first on the depth chart (depth1 0), grading only
CHANGE_KEYS = {"add", "remove", "replace", "settings", "override", "post", "fit"}
# fit options (own_model_eval.fit_np): calibration edges, offsets by a 0/1 tier column, seasons of
# offset rows, no offset above a projection, a ridge multiplier
FIT_KEYS = {"calib_edges", "calib_tier", "calib_back", "calib_max", "ridge_mult"}
SLEEPER_GAP = 3.0   # target "sleeper_gap": rows where Sleeper is 3+ above the control (grading only)
VARIANT_KEYS = {"name", "positions", "hypothesis", "sound", "target", "status", "change"}
OVERRIDES = {"rule3"}
POSTS = {"qb_layer", "qb_layer_te"}
INPUT_CHANGES = ("add", "remove", "replace", "settings", "override", "fit")   # change what the model reads
BAR_Z = (2.0, OM.SOUND_Z)      # the 2-SE bar and the sound-path bar


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
def parse_config(obj: dict, known_inputs=None) -> list[dict]:
    """Validate and default the variants. known_inputs: optional set of valid own_model input names."""
    out, seen = [], set()
    for i, v in enumerate(obj.get("variants", [])):
        name = v.get("name")
        if not name or not re.fullmatch(r"[A-Za-z0-9_.+-]+", name):
            raise ValueError(f"variant {i}: missing or odd name {name!r}")
        if name in seen:
            raise ValueError(f"duplicate variant {name}")
        seen.add(name)
        extra = set(v) - VARIANT_KEYS
        if extra:
            raise ValueError(f"{name}: unknown keys {sorted(extra)}")
        ch = v.get("change") or {}
        if not ch:
            raise ValueError(f"{name}: empty change")
        bad = set(ch) - CHANGE_KEYS
        if bad:
            raise ValueError(f"{name}: unknown change keys {sorted(bad)}")
        if ch.get("override") and ch["override"] not in OVERRIDES:
            raise ValueError(f"{name}: unknown override {ch['override']}")
        if ch.get("post") and ch["post"] not in POSTS:
            raise ValueError(f"{name}: unknown post {ch['post']}")
        badf = set(ch.get("fit") or {}) - FIT_KEYS
        if badf:
            raise ValueError(f"{name}: unknown fit options {sorted(badf)}")
        pos = tuple(v.get("positions") or SKILL)
        if not set(pos) <= set(SKILL):
            raise ValueError(f"{name}: positions must be within {SKILL}")
        if v.get("target") not in TARGETS_OK:
            raise ValueError(f"{name}: unknown target {v.get('target')}")
        if v.get("target") == "changed" and not ch.get("override"):
            raise ValueError(f"{name}: target 'changed' needs an override")
        if known_inputs is not None:
            used = list(ch.get("add", [])) + list(ch.get("remove", [])) + [x for kv in (ch.get("replace") or {}).items() for x in kv]
            miss = [n for n in used if n not in known_inputs]
            if miss:
                raise ValueError(f"{name}: unknown inputs {miss}")
        out.append({"name": name, "positions": pos, "hypothesis": v.get("hypothesis", ""), "sound": v.get("sound"),
                    "target": v.get("target"), "status": v.get("status", "pending"),
                    "change": {"add": list(ch.get("add", [])), "remove": list(ch.get("remove", [])),
                               "replace": dict(ch.get("replace") or {}), "settings": dict(ch.get("settings") or {}),
                               "override": ch.get("override"), "post": ch.get("post"),
                               "fit": dict(ch.get("fit") or {})}})
    return out


def load_config(path: Path = CONFIG, known_inputs=None) -> list[dict]:
    return parse_config(json.loads(Path(path).read_text()), known_inputs)


def select(variants: list[dict], names: list[str] | None) -> list[dict]:
    if names:
        by = {v["name"]: v for v in variants}
        miss = [n for n in names if n not in by]
        if miss:
            raise SystemExit(f"unknown variants {miss}; have {sorted(by)}")
        return [by[n] for n in names]
    return [v for v in variants if v["status"] == "pending"]


def changes_inputs(v: dict) -> bool:
    """True when the variant changes the inputs or the rows (CLAUDE.md: full check before adopting)."""
    return any(v["change"][k] for k in INPUT_CHANGES)


def names_fn(v: dict):
    """pos -> input list for the variant (own_model.FEATURES with remove, replace, add)."""
    ch = v["change"]

    def fn(p):
        ns = list(OM.FEATURES[p])
        if p not in v["positions"]:
            return ns
        ns = [ch["replace"].get(n, n) for n in ns if n not in ch["remove"]]
        return ns + [n for n in ch["add"] if n not in ns]
    return fn


# ---------------------------------------------------------------------------
# Verdict and table (pure)
# ---------------------------------------------------------------------------
def _pz(d):
    d = d or {}
    return {"pct": d.get("pct"), "z": d.get("z")}


def judge_position(seasons: dict, subset: dict | None, sound: str | None, v: dict | None = None,
                   current: int | None = None) -> dict:
    """One position: own_model.adopt_verdict (both paths) plus the table cells and the full-check flag.
    seasons: {season: paired comparison, B = the variant}; subset: pooled comparison on the targeted rows.
    A result is flagged "full check needed" when it would be adopted by a variant that changes
    inputs/rows, or when any z is within 1 of a bar (pooled 2 and -1, 2026 -1 and 0, targeted -1)."""
    import protocol as P
    current = current or P.CURRENT
    ver = OM.adopt_verdict(seasons, subset, sound, current)
    cur = seasons.get(current)
    cells = {"pooled": _pz(ver["pooled"]), "cur": {"pct": (cur or {}).get("pct"), "z": P._z(cur)},
             "sub": {**_pz(subset), "n": (subset or {}).get("n")}}
    near = []
    for label, z, bars in (("pooled", cells["pooled"]["z"], BAR_Z), ("2026", cells["cur"]["z"], (OM.SOUND_Z, 0.0)),
                           ("targeted", cells["sub"]["z"], (OM.SOUND_Z,))):
        if z is not None and any(abs(z - b) <= 1.0 for b in bars):
            near.append(label)
    why = []
    if ver["adopt"] and v is not None and changes_inputs(v):
        why.append("changes inputs/rows")
    if near:
        why.append("z within 1 of a bar: " + ", ".join(near))
    return {"adopt": ver["adopt"], "path": ver["path"], "reasons": ver["reasons"] or ver["two_se"],
            "wins_or_ties": ver["wins_or_ties"], **cells, "full_check": bool(why), "full_check_why": why}


def _cell(c: dict | None) -> str:
    if not c or c.get("pct") is None:
        return "-"
    z = c.get("z")
    return f"{100 * c['pct']:+.2f}% ({'-' if z is None else f'{z:+.1f}'})"


def render_table(pos: str, rows: list[tuple[str, dict]]) -> str:
    """rows: [(variant name, judge_position result)] -> one compact table."""
    head = ("variant", "pooled % (z)", "2026 % (z)", "targeted % (z)", "adopt")
    body = []
    for name, r in rows:
        verdict = (r["path"] or "no") if r["adopt"] else "no"
        if r["full_check"]:
            verdict += " | full check needed"
        sub = _cell(r["sub"]) + (f" n{r['sub']['n']}" if r["sub"].get("n") else "")
        body.append((name, _cell(r["pooled"]), _cell(r["cur"]), sub, verdict))
    w = [max(len(str(x[i])) for x in [head] + body) for i in range(5)]

    def fmt(x):
        return " | ".join(str(c).ljust(w[i]) for i, c in enumerate(x)).rstrip()
    return "\n".join([f"[{pos}]", fmt(head), "-+-".join("-" * k for k in w)] + [fmt(b) for b in body])


def render_all(results: dict) -> str:
    """results: {variant: {"positions": {pos: judge_position result}}} -> one table per position."""
    out = []
    for p in SKILL:
        rows = [(n, r["positions"][p]) for n, r in results.items() if p in r["positions"]]
        if rows:
            out.append(render_table(p, rows))
    return "\n\n".join(out)


def log_full_check(backlog: str, entries: list[dict], date: str) -> str:
    """Append rows to the '#### Full checks' table in BACKLOG section 2 (created before '## 3.')."""
    rows = [f"| {date} | {e['name']} | {e['pooled']} | {e['cur']} | {e['sub']} | {e['views']} | {e['result']} |"
            for e in entries]
    lines = backlog.split("\n")
    start = next((k for k, x in enumerate(lines) if x.startswith("#### Full checks")), None)
    if start is not None:
        last = start
        for k in range(start + 1, len(lines)):
            if lines[k].startswith("|"):
                last = k
            elif lines[k].strip() and last > start:
                break
        return "\n".join(lines[:last + 1] + rows + lines[last + 1:])
    hdr = ["#### Full checks (`own_model_exp.py full`)", "",
           "| date | variant | pooled | 2026 | targeted | views | result |", "|---|---|---|---|---|---|---|"]
    block = "\n".join(hdr + rows) + "\n\n"
    m = re.search(r"^## 3\.", backlog, re.M)
    return backlog[:m.start()] + block + backlog[m.start():] if m else backlog.rstrip("\n") + "\n\n" + block


# ---------------------------------------------------------------------------
# Runner (numpy)
# ---------------------------------------------------------------------------
def _lab(log=print):
    import own_model_exp2 as X2
    return X2.Lab(log)


def evaluate(lab, v: dict, with_views: bool = False) -> dict:
    """Walk one variant and judge it per position against the control (lab.R.base)."""
    import own_model_exp as X
    import own_model_exp2 as X2
    ch = v["change"]
    ov, mask = {}, None
    if ch["settings"]:
        ov.update(X.refields(lab.R, **ch["settings"]))
    if ch["override"] == "rule3":
        o3, changed = X2.rule3_override(lab)
        ov.update(o3)
        mask = changed
    post = X2.layer_post(lab, force_te=(ch["post"] == "qb_layer_te")) if ch["post"] else None
    pred = lab.walk(names_fn(v), override=ov or None, post=post, positions=v["positions"], opts=ch["fit"] or None)
    a = lab.R.base
    if v["target"] in lab.ev:
        mask = lab.ev[v["target"]]
    elif v["target"] == "backup":
        mask = lab.cols.col("depth1") == 0
    elif v["target"] == "sleeper_gap":   # Sleeper's projection only selects rows to grade; never fitted
        import numpy as np
        mask = np.nan_to_num(lab.D.sleeper - a, nan=-99.0) >= SLEEPER_GAP
    tab = lab.tab(a, pred, positions=SKILL)
    out = {}
    for p in SKILL + ("ALL",):
        sp = lab.subset(a, pred, mask, p) if mask is not None else None
        j = judge_position(tab[p]["seasons"], sp, v["sound"], v)
        j["seasons"] = {Y: {"pct": d.get("pct"), "z": d.get("z")} for Y, d in tab[p]["seasons"].items()}
        out[p] = j
    res = {"positions": {p: out[p] for p in v["positions"]}, "all": out["ALL"], "change": v["change"],
           "hypothesis": v["hypothesis"], "target": v["target"]}
    if with_views:
        res["events"], res["player_season"] = lab.views(a, pred)
        res["weeks_current"] = week_by_week(lab, a, pred)
    return res


def week_by_week(lab, a, b) -> dict:
    """Gain of b over a each graded week of the current season (RB/WR/TE pooled)."""
    import numpy as np
    import protocol as P
    D = lab.D
    m = D.graded & (D.season == P.CURRENT) & np.isin(D.pos, SKILL) & ~np.isnan(a) & ~np.isnan(b)
    out = {}
    for w in sorted(set(D.week[m].tolist())):
        k = m & (D.week == w)
        ea, eb = np.abs(a[k] - D.actual[k]).mean(), np.abs(b[k] - D.actual[k]).mean()
        out[int(w)] = {"n": int(k.sum()), "gain": round(float(ea - eb), 4), "pct": round(float((ea - eb) / ea), 4)}
    return out


def control_check(lab) -> bool:
    """The no-change control must score exactly 0 +- 0."""
    a = lab.R.base
    tab = lab.tab(a, a.copy(), positions=SKILL)
    return all(not (tab[p]["pooled"].get("pct") or 0) and not (tab[p]["pooled"].get("z") or 0) for p in SKILL)


def _save(results: dict, kind: str):
    import own_model_eval as E
    old = json.loads(LATEST.read_text()) if LATEST.exists() else {}
    old.update({n: {**r, "kind": kind, "date": datetime.date.today().isoformat()} for n, r in results.items()})
    LATEST.write_text(json.dumps(E._clean(old), indent=1, default=str))


def run_variants(names: list[str] | None, log=print) -> dict:
    vs = select(load_config(), names)
    if not vs:
        log("no pending variants (name one to re-run it)")
        return {}
    lab = _lab(lambda *a: None)
    ok = control_check(lab)
    results = {v["name"]: evaluate(lab, v) for v in vs}
    _save(results, "quick")
    log(render_all(results))
    log(f"control 0 +- 0: {'ok' if ok else 'FAILED, nothing is comparable'}; full numbers: {LATEST.relative_to(ROOT)}")
    return results


def full_check(names: list[str] | None, keep_cache: bool = False, log=print) -> dict:
    import own_model_eval as E
    vs = select(load_config(), names)
    if not vs:
        log("no pending variants (name one to re-run it)")
        return {}
    cache = E.CACHE / "own_model_rows.json.gz"
    if not keep_cache and cache.exists():
        cache.unlink()        # rows rebuilt from raw data: om_* fields recomputed for every week
        log("rebuilding rows (cache dropped)")
    lab = _lab(lambda *a: None)
    ok = control_check(lab)
    results, entries = {}, []
    for v in vs:
        r = evaluate(lab, v, with_views=True)
        results[v["name"]] = r
        ev = " ".join(f"{k} {r['events'][k]['ALL'].get('z')}" for k in r["events"])
        ps = r["player_season"]
        views = (f"weeks {len(r['weeks_current'])}; events z: {ev}; "
                 f"late over {ps['over']['late_z']} under {ps['under']['late_z']}")
        won = [p for p, d in r["positions"].items() if d["adopt"]]
        cat = lambda key: " / ".join(f"{p} {_cell(d[key])}" for p, d in r["positions"].items())  # noqa: E731
        entries.append({"name": v["name"], "pooled": cat("pooled"), "cur": cat("cur"), "sub": cat("sub"),
                        "views": views, "result": ("adopt " + ",".join(won)) if won else "no"})
    _save(results, "full")
    BACKLOG.write_text(log_full_check(BACKLOG.read_text(), entries, datetime.date.today().isoformat()))
    log(render_all(results))
    log(f"control 0 +- 0: {'ok' if ok else 'FAILED'}; logged in BACKLOG.md section 2; numbers: {LATEST.relative_to(ROOT)}")
    return results
