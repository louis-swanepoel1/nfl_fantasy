"""Season weighting, question 2a: Base training rows for seasons before 2020 (research only; nothing live reads this).

The SAME row code as the 2020+ training rows, run in-process on an earlier season range:
  1. matrix.week_rows (the factor row of every projectable player for a season-week, point-in-time),
  2. the pack format of matrix.pack (PACK_KEYS, floats to 3 places, None dropped; `gsis` kept so a player with no
     Sleeper id still gets his own-model fields),
  3. own_model.add_fields with own_model_eval.history_from_cache (the History the walk-forward harness uses for the
     2020+ rows), reaching back to the first season built.
Nothing in matrix.py, own_model.py or sources.py is edited. This process only sets module attributes:
  sources/matrix/team_state FIRST_SEASON and qb_avail.FIRST = the first season; own_model_eval.SEASONS/CACHE;
  features.sleeper_week_proj -> {} (no Sleeper projection in any row); the Fetcher never refetches a file that
  exists; play-by-play is read from one local .csv.gz per season instead of five downloads.

Files: everything under .cache/seasonwt/ (raw/ = downloads and copies of the shared cache's raw files, never the
shared files themselves; work_<tag>/ = symlinks to raw/ plus this run's derived caches; rows_<Y>.json.gz = output).

    python scripts/dev/seasonwt/build_rows.py fetch 2012-2019
    python scripts/dev/seasonwt/build_rows.py build 2019 --first 2012          # rows_2019.json.gz
    python scripts/dev/seasonwt/build_rows.py parity 2021 --weeks 3,9,15 [--upto 2026]   # vs data/training/rows_2021.json.gz
    python scripts/dev/seasonwt/build_rows.py leak 2019:9 2016:5 2013:14       # truncated-data rebuild, field by field
    python scripts/dev/seasonwt/build_rows.py profile                          # rows, actual share, missing share
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import os
import shutil
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import sources  # noqa: E402

SHARED = ROOT / ".cache"
BASE = SHARED / "seasonwt"
RAW = BASE / "raw"
COST = BASE / "cost.json"
NFLV = sources.NFLVERSE
XFP = "https://github.com/ffverse/ffopportunity/releases/download/latest-data/ep_weekly_{s}.csv"
SEASON_FILES = (("stats_player_week_{s}.csv", NFLV + "/stats_player/stats_player_week_{s}.csv"),
                ("stats_team_week_{s}.csv", NFLV + "/stats_team/stats_team_week_{s}.csv"),
                ("snap_counts_{s}.csv", NFLV + "/snap_counts/snap_counts_{s}.csv"),
                ("injuries_{s}.csv", NFLV + "/injuries/injuries_{s}.csv"),
                ("roster_weekly_{s}.csv", NFLV + "/weekly_rosters/roster_weekly_{s}.csv"),
                ("depth_charts_{s}.csv", NFLV + "/depth_charts/depth_charts_{s}.csv"),
                ("advstats_week_rush_{s}.csv", NFLV + "/pfr_advstats/advstats_week_rush_{s}.csv"),
                ("advstats_week_rec_{s}.csv", NFLV + "/pfr_advstats/advstats_week_rec_{s}.csv"),
                ("ep_weekly_{s}.csv", XFP),
                ("play_by_play_{s}.csv.gz", NFLV + "/pbp/play_by_play_{s}.csv.gz"))
ONCE = (("games.csv", sources.SCHEDULE_URL), ("db_playerids.csv", sources.ID_MAP_URL))
DERIVED = ("pbp_agg_{s}.json", "qbproj_pbp_{s}.json", "qbq_pbp_{s}.json", "qbctx_pbp_{s}.json", "team_pbp_{s}.json")
RESULT_COLS = ("away_score", "home_score", "result", "total", "overtime")   # games.csv: known only after the game


def log(*a):
    print(*a, flush=True)


def _cost(key: str, **kw):
    got = json.loads(COST.read_text()) if COST.exists() else {}
    d = got.setdefault(key, {})
    for k, v in kw.items():
        d[k] = round(d.get(k, 0) + v, 3) if isinstance(v, (int, float)) else v
    COST.write_text(json.dumps(got, indent=1, sort_keys=True))


def _stats_name(s: int, w: int) -> str:
    return f"sleeper_root_stats_nfl_{s}_{w}_season_type_regular.json"


def weeks_of(s: int) -> range:
    return range(2, 18 if s <= 2020 else 19)


def fetch(seasons) -> None:
    """raw/: a copy of the shared cache's file when it has one (never a link: a refetch would write through it),
    else a download. A 404 (the source does not reach that season) is recorded, not an error."""
    RAW.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((ROOT / "config.json").read_text())
    lg = f"sleeper_league_{cfg['league_id']}.json"
    if not (RAW / lg).exists():
        shutil.copy2(SHARED / lg, RAW / lg)
    todo = [(n, u, None) for n, u in ONCE]
    for s in seasons:
        todo += [(n.format(s=s), u.format(s=s), s) for n, u in SEASON_FILES]
        todo += [(_stats_name(s, w), f"https://api.sleeper.app/stats/nfl/{s}/{w}?season_type=regular", s)
                 for w in weeks_of(s)]
    for name, url, s in todo:
        dst = RAW / name
        if dst.exists() or (RAW / (name + ".404")).exists():
            continue
        t = time.time()
        if (SHARED / name).exists():
            shutil.copy2(SHARED / name, dst)
            continue
        try:
            body, _ = sources._get(url)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            (RAW / (name + ".404")).write_text(url)
            log("404", name)
            continue
        dst.write_bytes(body)
        if s:
            _cost(f"raw_{s}", download_mb=len(body) / 1e6, download_min=(time.time() - t) / 60)
        log(f"got {name} {len(body) / 1e6:.1f} MB {time.time() - t:.0f}s")


def workdir(tag: str, seasons, trunc: tuple | None = None) -> Path:
    """work_<tag>/: links to raw/ and (2020+, untruncated) copies of the shared per-season play-by-play summaries.
    trunc = (season, week): that season's files are rewritten without anything from week `week` on (the injury
    report and depth chart of the week itself stay: both are published before kickoff), and the schedule loses that
    week's and later results."""
    W = BASE / f"work_{tag}"
    W.mkdir(parents=True, exist_ok=True)
    fetch(seasons)
    names = [n for n, _ in ONCE] + [p.name for p in RAW.glob("sleeper_league_*.json")]
    for s in seasons:
        names += [n.format(s=s) for n, _ in SEASON_FILES] + [_stats_name(s, w) for w in weeks_of(s)]
    for n in names:
        if (RAW / n).exists() and not (W / n).exists() and not (W / n).is_symlink():
            os.symlink(RAW / n, W / n)
    if trunc is None:
        for s in seasons:
            for d in DERIVED:
                n = d.format(s=s)
                if (SHARED / n).exists() and not (W / n).exists():
                    shutil.copy2(SHARED / n, W / n)
                    os.utime(W / n)
        return W
    ts, tw = trunc

    def rewrite(name, keep, opener=open, blank=None):
        p = W / name
        if not p.is_symlink():
            return                       # already rewritten, or the source has no such season
        src = p.resolve()
        p.unlink()
        with opener(src, "rt", newline="") as fi, opener(p, "wt", newline="") as fo:
            rd = csv.DictReader(fi)
            wr = csv.DictWriter(fo, rd.fieldnames)
            wr.writeheader()
            for r in rd:
                if blank and blank(r):
                    r = {**r, **{c: "" for c in RESULT_COLS if c in r}}
                elif not keep(r):
                    continue
                wr.writerow(r)

    def wk(r):
        try:
            return int(float(r.get("week") or 0))
        except ValueError:
            return 0
    before, upto = (lambda r: wk(r) < tw), (lambda r: wk(r) <= tw)
    for n in ("stats_player_week", "stats_team_week", "snap_counts", "roster_weekly", "advstats_week_rush",
              "advstats_week_rec", "ep_weekly"):
        rewrite(f"{n}_{ts}.csv", before)
    rewrite(f"injuries_{ts}.csv", upto)
    rewrite(f"depth_charts_{ts}.csv", upto)
    rewrite(f"play_by_play_{ts}.csv.gz", before, opener=gzip.open)
    rewrite("games.csv", lambda r: True,
            blank=lambda r: int(r["season"]) > ts or (int(r["season"]) == ts and int(r["week"]) >= tw))
    for w in weeks_of(ts):                 # the week's own stat line stays: `actual` only, never compared
        if w > tw and (W / _stats_name(ts, w)).is_symlink():
            (W / _stats_name(ts, w)).unlink()
            (W / _stats_name(ts, w)).write_text("[]")
    return W


class Builder:
    """One Universe on first..upto, as `matrix.py build` makes for 2020..current."""

    def __init__(self, W: Path, first: int, upto: int):
        import matrix, features, team_state, qb_avail, protocol, own_model_eval as E   # noqa: E401
        import qb_proj, qb_quality, qb_context
        self.W, self.first, self.upto, self.M, self.E = W, first, upto, matrix, E
        sources.FIRST_SEASON = matrix.FIRST_SEASON = team_state.FIRST_SEASON = first
        qb_avail.FIRST = first
        protocol.FIRST_SEASON = first            # own_model_eval.history_from_cache's schedule filter
        E.SEASONS, E.CACHE = list(range(first, upto + 1)), W
        features.sleeper_week_proj = lambda *a, **k: {}      # no Sleeper projection, any season

        def local_pbp(url):
            name = url.rsplit("/", 1)[-1]
            if name.startswith("play_by_play_") and name.endswith(".csv") and (W / (name + ".gz")).exists():
                return W / (name + ".gz")
            return None
        real_get, real_open = sources._get, urllib.request.urlopen

        def get(url, *a, **k):
            p = local_pbp(url)
            return (gzip.decompress(p.read_bytes()), {}) if p else real_get(url, *a, **k)

        def urlopen(req, *a, **k):
            p = local_pbp(getattr(req, "full_url", req))
            return gzip.open(p, "rb") if p else real_open(req, *a, **k)
        for mod in (sources, features, qb_proj, qb_quality, qb_context, team_state):
            if hasattr(mod, "_get"):
                mod._get = get
        urllib.request.urlopen = urlopen

        class Frozen(sources.Fetcher):          # a file that exists is final: nothing here is refetched
            def _csv(self, label, url, max_age=0, **kw):
                return super()._csv(label, url, max_age=float("inf"), **kw)

            def sleeper_root_cached(self, path, max_age):
                return super().sleeper_root_cached(path, float("inf"))
        matrix.use_numpy()
        cfg = json.loads((ROOT / "config.json").read_text())
        league = json.loads((W / f"sleeper_league_{cfg['league_id']}.json").read_text())
        t = time.time()
        self.U = matrix.Universe(Frozen(W), upto, league)
        self.hist = None
        log(f"universe {first}-{upto} loaded ({time.time() - t:.0f}s)")

    def week(self, s: int, w: int) -> list[dict]:
        """Pack-format rows of one week with the own-model fields added as own_model_eval.augmented_rows adds them."""
        M, OM = self.M, __import__("own_model")
        raw = M.week_rows(self.U, s, w)
        keys = set(M.PACK_KEYS) | {"gsis"}
        drop = set(OM.NEW_FIELDS) | {OM.FIELDS_VERSION_ROW}
        rows = [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()
                 if k in keys and v is not None and k not in drop and not k.startswith("om_")
                 and not OM.is_sleeper_field(k)} for r in raw]
        if self.hist is None:
            self.hist = self.E.history_from_cache()
            self.ids = self.E.sleeper_to_gsis()
        OM.add_fields(rows, self.hist, lambda r: r.get("gsis") or self.ids.get(r.get("sleeper_id") or ""))
        return rows

    def season(self, s: int, weeks=None) -> list[dict]:
        out = []
        for w in (weeks or weeks_of(s)):
            t = time.time()
            rows = self.week(s, w)
            out += rows
            log(f"{s} W{w}: {len(rows)} rows ({time.time() - t:.0f}s)")
        return out


def write_rows(s: int, rows: list[dict]) -> Path:
    p = BASE / f"rows_{s}.json.gz"
    p.write_bytes(gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), 6))
    return p


def load(p: Path) -> list[dict]:
    return json.loads(gzip.decompress(Path(p).read_bytes()))


def _same(a, b, tol=0.0011) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return abs(a - b) <= tol
    return a == b


def compare(mine: list[dict], ref: list[dict], skip=()) -> dict:
    """Field by field on the rows both have (season, week, pos, Sleeper id or gsis). Sleeper fields ignored."""
    import own_model as OM

    def key(r):
        return (r["season"], r["week"], r["pos"], r.get("sleeper_id") or r.get("gsis"))
    A, B = {key(r): r for r in mine}, {key(r): r for r in ref}
    shared = sorted(set(A) & set(B), key=str)
    n = eq = 0
    diff, ex = Counter(), {}
    seen, bypos = Counter(), defaultdict(Counter)
    for k in shared:
        a, b = A[k], B[k]
        for f in sorted(set(a) | set(b)):
            if OM.is_sleeper_field(f) or f in skip or f == "gsis":
                continue
            n += 1
            seen[f] += 1
            if _same(a.get(f), b.get(f)):
                eq += 1
            else:
                diff[f] += 1
                bypos[f][k[2]] += 1
                ex.setdefault(f, [k[1], k[2], a.get("name") or b.get("name"), a.get(f), b.get(f)])
    return {"rows_mine": len(A), "rows_ref": len(B), "rows_shared": len(shared),
            "only_mine": len(set(A) - set(B)), "only_ref": len(set(B) - set(A)),
            "only_ref_by_pos": dict(Counter(k[2] for k in set(B) - set(A))),
            "only_mine_by_pos": dict(Counter(k[2] for k in set(A) - set(B))),
            "fields_compared": n, "fields_equal": eq, "share_equal": round(eq / n, 6) if n else None,
            "differs": {f: {"rows": c, "of": seen[f], "by_pos": dict(bypos[f]), "example_week_pos_name_mine_ref": ex[f]}
                        for f, c in diff.most_common()}}


def profile(rows: list[dict]) -> dict:
    import own_model as OM
    out = {}
    by = defaultdict(list)
    for r in rows:
        by[r["pos"]].append(r)
    for pos, rs in sorted(by.items()):
        names = [n for n in OM.FEATURES[pos] if n not in OM.NEEDS]
        act = [r["actual"] for r in rs if r.get("actual") is not None and r.get("played")]
        out[pos] = {"rows": len(rs), "with_actual": round(sum(r.get("actual") is not None for r in rs) / len(rs), 3),
                    "played": round(sum(bool(r.get("played")) for r in rs) / len(rs), 3),
                    "mean_actual_played": round(sum(act) / len(act), 2) if act else None,
                    "no_sleeper_id": round(sum(not r.get("sleeper_id") for r in rs) / len(rs), 3),
                    "wind_default": round(sum(r.get("wind_src") == "default" for r in rs) / len(rs), 3),
                    "missing": {n: round(sum(r.get(n) is None for r in rs) / len(rs), 3) for n in names
                                if any(r.get(n) is None for r in rs)},
                    "zero": {n: round(sum(r.get(n) == 0 for r in rs) / len(rs), 3)
                             for n in ("yac", "broken", "drops", "xfp", "snap4", "depth1", "wind", "coach", "qb_start",
                                       "om_ppg_prev", "om_pick", "nw_r_inj", "model") if n in names}}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch", "build", "parity", "leak", "leakone", "profile"])
    ap.add_argument("what", nargs="*")
    ap.add_argument("--first", type=int, default=2012)
    ap.add_argument("--weeks", default="")
    ap.add_argument("--upto", type=int, default=0)
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    def span(x):
        lo, _, hi = x.partition("-")
        return list(range(int(lo), int(hi or lo) + 1))
    if a.cmd == "fetch":
        fetch([s for x in a.what for s in span(x)])
    elif a.cmd == "build":
        # One process per season, its Universe ending at that season (current = the row's season): the season
        # weights inside the row code (coach lean: model.season_share(s, current); the QB index) are then the ones a
        # build in that season used, and no season of the range falls outside the seven the share table holds.
        seasons = sorted(s for x in a.what for s in span(x))
        if len(seasons) > 1:
            import subprocess
            for s in seasons:
                subprocess.run([sys.executable, __file__, "build", str(s), "--first", str(a.first)], check=True)
            return
        for s in seasons:
            t = time.time()
            b = Builder(workdir(f"F{a.first}", range(a.first, s + 1)), a.first, s)
            rows = b.season(s)
            p = write_rows(s, rows)
            _cost(f"rows_{s}", build_min=(time.time() - t) / 60, rows=len(rows), first=a.first,
                  file_mb=p.stat().st_size / 1e6)
            log(f"wrote {p} ({len(rows)} rows, {(time.time() - t) / 60:.1f} min)")
    elif a.cmd == "parity":
        s = int(a.what[0])
        weeks = [int(w) for w in a.weeks.split(",")] if a.weeks else list(weeks_of(s))
        upto = a.upto or s       # --upto 2026: the Universe the packed file was built on (current = 2026)
        b = Builder(workdir("F2020", range(2020, upto + 1)), 2020, upto)
        mine = b.season(s, weeks)
        ref = [r for r in load(ROOT / "data" / "training" / f"rows_{s}.json.gz") if r["week"] in weeks]
        res = {"season": s, "weeks": weeks, "universe": [2020, upto], "packed": compare(mine, ref, skip=set(__import__("own_model").NEW_FIELDS)
                                                              | {"om_fv", "wind_src", "om_opp_x_imp", "snap_pending"})}
        # The shared cache's own build of the same weeks (matrix.cached_rows, `matrix.py build`), where it has them:
        # the committed pack is older than the row code in some fields, the cache is the row code as it stands.
        import matrix as M
        fresh = []
        for w in weeks:
            cp = SHARED / f"matrix_rows_{s}_{w:02d}.json"
            if cp.exists():
                res.setdefault("cache_built", {})[str(w)] = time.strftime("%Y-%m-%d", time.gmtime(cp.stat().st_mtime))
                fresh += [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()
                           if (k in M.PACK_KEYS or k == "gsis") and v is not None} for r in json.loads(cp.read_text())]
        if fresh:
            res["cached_build"] = compare(mine, fresh, skip=set(__import__("own_model").NEW_FIELDS)
                                          | {"om_fv", "om_opp_x_imp", "snap_pending"})
        aug = SHARED / "own_model_rows.json.gz"
        if aug.exists():      # the harness's rows with the own-model fields (own_model_eval.augmented_rows)
            got = [r for r in load(aug)["rows"] if r["season"] == s and r["week"] in weeks]
            res["own_fields"] = compare(mine, got)
        Path(a.out or BASE / f"parity_{s}_upto{upto}.json").write_text(json.dumps(res, indent=1))
        log(json.dumps({k: ({x: y for x, y in v.items() if x != "differs"} if isinstance(v, dict) and "differs" in v else v) for k, v in res.items()}))
    elif a.cmd == "leakone":            # one Universe per process: module caches keyed by id(U) must not be shared
        s, w = (int(v) for v in a.what[0].split(":"))
        first, cut = max(s - 1, 2012), a.what[1] == "cut"
        W = workdir(f"leak{s}_{w}" if cut else f"leak{s}_full", range(first, s + 1), trunc=(s, w) if cut else None)
        (BASE / f"leak_{s}_{w}_{a.what[1]}.json").write_text(json.dumps(Builder(W, first, s).week(s, w)))
    elif a.cmd == "leak":
        # The week's rows twice: on the full files, and on files with everything from that week on removed (the
        # week's own injury report and depth chart kept: both are published before kickoff; results blanked in the
        # schedule). Any field that differs read something from the week itself or later.
        import subprocess
        out = []
        for x in a.what:
            s, w = (int(v) for v in x.split(":"))
            for kind in ("full", "cut"):
                subprocess.run([sys.executable, __file__, "leakone", x, kind], check=True, stdout=subprocess.DEVNULL)
            cut, full = (json.loads((BASE / f"leak_{s}_{w}_{k}.json").read_text()) for k in ("cut", "full"))
            c = compare(cut, full, skip={"actual", "played"})
            out.append({"season": s, "week": w, "universe_first": max(s - 1, 2012), **c})
            log(json.dumps({k: v for k, v in out[-1].items() if k != "differs"}), list(c["differs"]))
        Path(a.out or BASE / "leak.json").write_text(json.dumps(out, indent=1))
    else:
        res = {}
        for p in sorted(BASE.glob("rows_*.json.gz")):
            res[p.name[5:9]] = profile(load(p))
        res["2021_packed_with_own_fields"] = profile(
            [r for r in load(SHARED / "own_model_rows.json.gz")["rows"] if r["season"] == 2021])
        Path(a.out or BASE / "profile.json").write_text(json.dumps(res, indent=1))
        log(json.dumps({k: {p: {x: v[x] for x in ("rows", "with_actual", "mean_actual_played")}
                            for p, v in d.items()} for k, d in res.items()}))


if __name__ == "__main__":
    main()
