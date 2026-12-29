#!/usr/bin/env python3
"""train_weekly.py: the blend's weekly training sequence, one command (.github/workflows/train_blend.yml).

    python scripts/dev/train_weekly.py run [--season S --week W] [--force] [--steps a,b] [--report FILE]
    python scripts/dev/train_weekly.py week                    # prints "S W": the last graded week (games.csv)
    python scripts/dev/train_weekly.py preflight DIR [--season S --week W] [--force]   # todo/season/week (stdlib)
    python scripts/dev/train_weekly.py restore-store DIR       # the data branch's stores -> .cache
    python scripts/dev/train_weekly.py save-store DIR          # .cache -> the data branch's stores (+ data/models)
    python scripts/dev/train_weekly.py guard-eval [--id ID --season S --week W --on-wf F --off-wf F --out DIR]
                                                               # the season guard's pairs and state (stdlib),
                                                               # in season_guard's format (watch / flag)
    python scripts/dev/train_weekly.py guard-line --season S --week W   # the line-estimate guard (frame kind):
                                                               # feed, frame, pairs, state (numpy children)
    python scripts/dev/train_weekly.py line-params --season S --week W [--branch DIR]   # yearly params re-export
    python scripts/dev/train_weekly.py line-params-overlay FILE   # data/line_estimate_params.json <- a later season's
    python scripts/dev/train_weekly.py overlay DIR/models [--season S --week W]  # data/models <- the branch's
                                                               # exports where newer and accepted by the live loader

W is the last graded week (every regular-season game of week W has a result); the job fits the exports as of
week W + 1, the ones the live build reads that week. Steps, each in its own process (wall time and peak memory
recorded per step, reports/foundation_training_job.md):

    refresh     the current season's sources the facts loader reads, downloaded again (nflverse stats, snaps,
                injuries, rosters, depth charts, PFR, Next Gen Stats, xFP, play-by-play, FTN, schedule, ids, QBR,
                play callers; Sleeper's stat lines for weeks 1..W, the labels). A failed download fails the job (a
                404 for a file nflverse has not published is skipped). Files are replaced atomically.
                Then: every `matrix_rows_<S>_<ww>.json` for weeks 2..W must be in the cache (the board builds
                write them; the champion's rows are made from them) and the stats must reach week W.
    store       features_store build 2020-S, every group, one facts load: parts still fresh are skipped. Each week
                that rewrites season S's parts and every season's legacy part (the legacy hash folds in the current
                season's row files up to LAST_WEEK, so it moves every week); with no store (an evicted cache) it
                builds everything
    labels      fs_facts.write_labels([S]), plus any earlier season whose label table is missing
    matrices    dev/bakeoff/data.build(pos, out=.cache/blend/mat) for RB, WR, TE
    extend      train_blend extend POS S w --root .cache/blend/mat, for every week w <= W not yet in the keyed
                walk-forward file (.cache/blend/wf), in order (one week normally; more after missed runs)
    current     train_blend current S W+1 --root .cache/blend/mat  (writes data/models/blend_<pos>/)
    verify      each new export as of (S, W + 1) through the live loader itself (blend_live.load_models for a week
                W + 1 build: position, format, member hashes, build week, champion_version)

calibrate.LAST_WEEK. The champion's row universe (scripts/fsg/champ.py) reads calibrate.py's LAST_WEEK from its
source text. Each step process pins it to {S: W} in memory (`pin_last_week`: the text any reader sees, as if the
constant had been edited by hand), and checks that the champion's Config sees it. No file is edited.

Preflight (`preflight`, standard library, before the libraries and caches): the graded week, the season window
(graded weeks 2..16: the league's last week is 17), the data branch's walk-forward store (its input design, and
the rank member's series at every position with one: RB, TE and, from Dec 2026, WR) and the season's frozen
choices and RB family picks. A missing store or an unset season fails at once with the fix; nothing to fit or up to
date exits 0 with todo=false, and the workflow skips every later step. `run` repeats the store and season checks
before its first step.

Nothing is committed here: the workflow commits data/models and the stores only after `run` exits 0, so a failed or
partial run never publishes a half-written export. Exit 0 with "up to date" (and no step run) when the exports are
already as of (S, W + 1) and the walk-forward file covers W, unless --force.

Offline numpy/scipy/scikit-learn/LightGBM (requirements-train.txt); the network for `refresh`."""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
CACHE = ROOT / ".cache"
MAT = CACHE / "blend" / "mat"
WF = CACHE / "blend" / "wf"
MODELS = ROOT / "data" / "models"
POSITIONS = ("RB", "WR", "TE")
FIRST = 2020
STEPS = ("refresh", "store", "labels", "matrices", "extend", "current", "verify")
# The last week an export serves: the league's last fantasy week (playoffs end in Week 17; model.LAST_REG_WEEK).
# A fit as of week 18 serves nothing, so the last graded week that trains is 16.
LAST_FIT_WEEK = 17
SEED = ("seed the blend-train branch first (reports/foundation_training_job.md, first run, step 1: "
        "`train_weekly.py save-store` from a checkout with the walk-forward store)")
CHOSEN = ("L2", "M1", "L3", "L1", "H5")     # train_blend.CHOSEN: the members whose grid point a season freezes

# The stores that must survive between weekly runs, kept on the data branch (never only in an Actions cache, which
# is evicted after 7 days unused or when the repository passes 10 GB): (path under .cache, path on the branch, the
# files of a folder). wf: the keyed walk-forward series (losing it means refitting every week from the bake-off's
# units); fstore lb/bm: the label and benchmark tables (past seasons' are never rebuilt here: the benchmarks carry
# the bake-off's champion and matrix columns); bakeoff/champ.json.gz: the champion's walk-forward numbers the matrices
# read; bakeoff/E3/RB_2026_final.npz: RB's family picks per season (train_blend.picks); defrates_pbp_<season>.json:
# each season's defensive-rate aggregate of play-by-play (fs_facts_game reads it while it covers the weeks needed),
# frozen so a lost cache doesn't rebuild history from nflverse's republished play-by-play (every 2023 game's
# aggregate differs between the Dec 2 and Dec 6 files: reports/foundation_training_job.md). About 10 MB in all.
STORES = (("blend/wf", "wf", ("*.json.gz",)),
          ("fstore", "fstore", ("lb_*.jsonl.gz", "bm_*.jsonl.gz")),
          (".", "facts", ("defrates_pbp_*.json",)),
          ("bakeoff/champ.json.gz", "bakeoff/champ.json.gz", None),
          ("bakeoff/E3/RB_2026_final.npz", "bakeoff/E3/RB_2026_final.npz", None))

for _p in (SCRIPTS, SCRIPTS / "dev", SCRIPTS / "dev" / "bakeoff", SCRIPTS / "dev" / "bakeoff" / "ranks"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------------------------------------- the graded week
def graded_week(games_csv: Path, season: int | None = None) -> tuple[int, int]:
    """(season, last week whose regular-season games all have a result). The season defaults to the latest one with
    a finished regular-season game."""
    by = {}
    with games_csv.open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g.get("game_type") != "REG":
                continue
            s, w = int(g["season"]), int(g["week"])
            done = (g.get("result") or g.get("home_score") or "").strip() != ""
            by.setdefault(s, {}).setdefault(w, []).append(done)
    if season is None:
        played = [s for s, ws in by.items() if any(any(v) for v in ws.values())]
        if not played:
            raise SystemExit(f"{games_csv}: no finished regular-season game")
        season = max(played)
    last = 0
    for w in sorted(by.get(season, {})):
        if all(by[season][w]):
            last = w
        else:
            break
    return season, last


# ---------------------------------------------------------------------------------------------- LAST_WEEK pin
def pin_last_week(season: int, week: int) -> None:
    """calibrate.py's LAST_WEEK as {season: week} for every reader of its source text in this process (champ.py
    reads it with ast through Path.read_text, at import and in each Config). Call it before anything imports the
    champion's module; `check_pinned` confirms it after the step."""
    import ast
    from pathlib import Path as _P
    target = (SCRIPTS / "calibrate.py").resolve()
    orig = getattr(_P.read_text, "_pinned", None) or _P.read_text

    def read_text(self, *a, **k):
        text = orig(self, *a, **k)
        try:
            same = self.name == "calibrate.py" and self.resolve() == target
        except OSError:
            same = False
        if same:
            text, n = re.subn(r"^LAST_WEEK\s*=.*$", f"LAST_WEEK = {{{int(season)}: {int(week)}}}", text, count=1,
                              flags=re.M)
            if n != 1:
                raise RuntimeError("calibrate.py has no LAST_WEEK line to pin")
        return text
    read_text._pinned = orig
    _P.read_text = read_text
    seen = [ast.literal_eval(n.value) for n in ast.parse(target.read_text()).body
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "LAST_WEEK"]
    if seen != [{int(season): int(week)}]:
        raise RuntimeError(f"LAST_WEEK pin failed: {seen}")
    if "calibrate" in sys.modules:
        sys.modules["calibrate"].LAST_WEEK = {int(season): int(week)}


def unpin() -> None:
    """Undo pin_last_week (tests)."""
    from pathlib import Path as _P
    orig = getattr(_P.read_text, "_pinned", None)
    if orig is not None:
        _P.read_text = orig


def check_pinned(season: int, week: int) -> list[str]:
    """The champion's module copies loaded in this process, each confirmed to see the pinned LAST_WEEK."""
    seen = []
    for name in ("fsg_champ", "champ"):
        m = sys.modules.get(name)
        if m is None:
            continue
        got = m.Config().last_week
        if got.get(int(season)) != int(week):
            raise RuntimeError(f"LAST_WEEK pin not seen by {name}: {got}")
        seen.append(name)
    return seen


# ---------------------------------------------------------------------------------------------- refresh
def refresh_list(season: int, week: int) -> list[tuple[str, str, bool]]:
    """[(cache file name, url, required)] for the current season's sources. `required` False: a 404 (not
    published yet) is skipped."""
    import fs_facts as FF
    import fs_facts_game as FG
    import fs_facts_pbp as FP
    import fs_facts_scheme as FSC
    from sources import NFLVERSE
    s = int(season)
    out = [
        (f"stats_player_week_{s}.csv", f"{NFLVERSE}/stats_player/stats_player_week_{s}.csv", True),
        (f"stats_team_week_{s}.csv", f"{NFLVERSE}/stats_team/stats_team_week_{s}.csv", True),
        (f"snap_counts_{s}.csv", f"{NFLVERSE}/snap_counts/snap_counts_{s}.csv", True),
        (f"injuries_{s}.csv", f"{NFLVERSE}/injuries/injuries_{s}.csv", True),
        (f"roster_weekly_{s}.csv", f"{NFLVERSE}/weekly_rosters/roster_weekly_{s}.csv", True),
        (f"depth_charts_{s}.csv", f"{NFLVERSE}/depth_charts/depth_charts_{s}.csv", True),
        (f"ep_weekly_{s}.csv", FF.XFP_URL.format(season=s), False),
        (f"play_by_play_{s}.csv.gz", FP.PBP_URL.format(season=s), True),
        (f"ftn_charting_{s}.csv", FSC.FTN_URL.format(season=s), False),
        (f"pbp_participation_{s}.csv", FSC.PART_URL.format(season=s), False),
        ("games.csv", FF.GAMES_URL, True),
        ("db_playerids.csv", FF.IDMAP_URL, True),
        ("all_playcallers.csv", FSC.CALLERS_URL, False),
        (FG.QBR_FILE, FG.QBR_URL, False),
    ]
    out += [(f"advstats_week_{k}_{s}.csv", f"{NFLVERSE}/pfr_advstats/advstats_week_{k}_{s}.csv", False)
            for k in ("pass", "rush", "rec", "def")]
    out += [(f"ngs_{k}.csv.gz", FF.NGS_URL.format(kind=k), False) for k in ("passing", "rushing", "receiving")]
    return out


def _atomic_write(path: Path, body: bytes) -> None:
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(body)
    os.replace(tmp, path)


def refresh(season: int, week: int, cache: Path = CACHE) -> dict:
    """Downloads the current season's sources again (refresh_list) and Sleeper's stat lines for weeks 1..week.
    Raises on any failure of a required file; returns {"files", "mb", "skipped"}."""
    import urllib.error
    from sources import SLEEPER, Fetcher, _get, iso, _now
    cache.mkdir(parents=True, exist_ok=True)
    n, mb, skipped = 0, 0.0, []
    for name, url, required in refresh_list(season, week):
        try:
            body, headers = _get(url)
        except urllib.error.HTTPError as e:
            if e.code == 404 and not required:
                skipped.append(name)
                continue
            raise RuntimeError(f"refresh {name}: {e}") from e
        except Exception as e:  # noqa: BLE001  (no network, a timeout: the job fails, the cached copy stays)
            raise RuntimeError(f"refresh {name}: {type(e).__name__}: {e}") from e
        if not body:
            raise RuntimeError(f"refresh {name}: empty body")
        if name.startswith("play_by_play_") and (cache / "pbp_raw" / name).exists():
            (cache / "pbp_raw" / name).unlink()          # the facts loader reads the newest copy; keep one
        _atomic_write(cache / name, body)
        if not name.endswith(".gz"):
            (cache / (name + ".meta.json")).write_text(json.dumps({"fetched_at": iso(_now()),
                                                                   "last_modified": headers.get("Last-Modified")}))
        n += 1
        mb += len(body) / 1e6
    f = Fetcher(cache)
    for w in range(1, int(week) + 1):
        path = f"/stats/nfl/{int(season)}/{w}?season_type=regular"
        body, _ = _get(SLEEPER.rsplit("/v1", 1)[0] + path)
        recs = json.loads(body)
        if not recs:
            raise RuntimeError(f"Sleeper has no stat lines for {season} week {w}")
        _atomic_write(f.root_cache_file(path), body)
        n += 1
        mb += len(body) / 1e6
    return {"files": n, "mb": round(mb, 1), "skipped": skipped}


def fresh_games(cache: Path = CACHE) -> Path:
    """games.csv downloaded again (the graded week is read from it before anything else runs)."""
    import fs_facts as FF
    from sources import _get
    body, _ = _get(FF.GAMES_URL)
    cache.mkdir(parents=True, exist_ok=True)
    _atomic_write(cache / "games.csv", body)
    return cache / "games.csv"


def check_inputs(season: int, week: int, cache: Path = CACHE) -> None:
    """The champion's row files for weeks 2..week, and nflverse's stats through week (else not graded yet)."""
    miss = [w for w in range(2, int(week) + 1) if not (cache / f"matrix_rows_{season}_{w:02d}.json").exists()]
    if miss:
        raise SystemExit(f"matrix_rows_{season}_WW.json missing for weeks {miss}: the board builds write them; "
                         f"restore the board's data cache (or build that week's board) first")
    last = 0
    with (cache / f"stats_player_week_{season}.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("season_type", "REG") == "REG" and str(r.get("season")) == str(season):
                last = max(last, int(r["week"]))
    if last < int(week):
        raise SystemExit(f"nflverse's player stats reach {season} week {last}, not week {week}: not graded yet; "
                         f"re-run later")


# ---------------------------------------------------------------------------------------------- state
def wf_weeks(pos: str, season: int, wf_dir: Path | None = None) -> set[int]:
    import gzip
    f = Path(wf_dir or WF) / f"{pos}.json.gz"
    if not f.exists():
        return set()
    st = json.loads(gzip.decompress(f.read_bytes()))
    return {int(k.split("|")[1]) for k in st.get("weeks", {}) if int(k.split("|")[0]) == int(season)}


def export_week(pos: str, models: Path | None = None):
    f = Path(models or MODELS) / f"blend_{pos}" / "export.json"
    if not f.exists():
        return None
    d = json.loads(f.read_text())
    return int(d["season"]), int(d["week"])


def _wf_state(pos: str, wf_dir: Path | None = None) -> dict | None:
    import gzip
    f = Path(wf_dir or WF) / f"{pos}.json.gz"
    return json.loads(gzip.decompress(f.read_bytes())) if f.exists() else None


def todo_weeks(pos: str, season: int, week: int, wf_dir: Path | None = None) -> list[int]:
    """The weeks 2..week the keyed walk-forward file lacks, from the first gap on (extend's order). Raises
    SystemExit, naming the fix, when there is no store (seed or restore it) or the season was never set up (its
    frozen tuning choices are missing: a new season needs its tuning run and family picks first)."""
    st = _wf_state(pos, wf_dir)
    f = Path(wf_dir or WF) / f"{pos}.json.gz"
    if st is None:
        raise SystemExit(f"{f}: no walk-forward store: {SEED}, or restore it (restore-store)")
    s = str(int(season))
    unset = [n for n in CHOSEN if s not in st.get("params", {}).get(n, {})]
    if unset:
        raise SystemExit(f"{f}: season {s} isn't set up (no frozen {', '.join(unset)} choice): a new season needs "
                         f"its tuning units and RB family picks, then `train_blend.py freeze` "
                         f"(reports/foundation_training_job.md, new season); nothing to train until then")
    have = {int(k.split("|")[1]) for k in st.get("weeks", {}) if k.split("|")[0] == s}
    missing = [x for x in range(2, int(week) + 1) if x not in have]
    return list(range(min(missing), int(week) + 1)) if missing else []


def _npy_text(raw: bytes) -> str:
    """A 0-d unicode .npy array's text (standard library: the preflight runs before the libraries install)."""
    import ast
    if raw[:6] != b"\x93NUMPY":
        raise ValueError("not an .npy file")
    n, off = (int.from_bytes(raw[8:10], "little"), 10) if raw[6] == 1 else (int.from_bytes(raw[8:12], "little"), 12)
    head = ast.literal_eval(raw[off:off + n].decode("latin1"))
    if not str(head["descr"]).lstrip("<|=").startswith("U") or head["shape"] != ():
        raise ValueError(f"not a 0-d unicode array: {head}")
    return raw[off + n:].decode("utf-32-le").rstrip("\x00")


def family_pick_seasons(npz: Path) -> set[int]:
    """The seasons RB's E3 family picks cover (train_blend.picks reads the same meta), standard library."""
    import zipfile
    with zipfile.ZipFile(npz) as z:
        meta = json.loads(_npy_text(z.read("meta.npy")))
    return {int(k) for k in meta["members"]}


def check_wf_inputs(pos: str, wf_dir: Path | None = None) -> None:
    """The walk-forward file must have been fitted with the position's extra input columns (blend_model.INPUT_EXTRA:
    its "inputs" tag, and every week entry's: blend_model.wf_input_problem). Raises SystemExit naming the fix otherwise: extending it would mix two
    input designs in the shift and the stacks (train_blend.extend refuses too)."""
    import blend_model as BM
    st = _wf_state(pos, wf_dir)
    if st is None:
        return
    why = BM.wf_input_problem(st, pos)
    if why:
        f = Path(wf_dir or WF) / f"{pos}.json.gz"
        raise SystemExit(f"{f}: {why}: rebuild it from scratch "
                         f"({BM.rebuild_tool(pos)}) and save it to the "
                         f"training branch")


def check_wf_ranks(pos: str, wf_dir: Path | None = None) -> None:
    """A position with a rank member needs its series in every week of the walk-forward file
    (blend_model.wf_rank_problem). Raises SystemExit naming the fix: WR's file from before its member (Dec 2026) gets
    the two series from scripts/dev/wrrank/backfill.py, no member refitted."""
    import blend_model as BM
    st = _wf_state(pos, wf_dir)
    if st is None:
        return
    why = BM.wf_rank_problem(st, pos)
    if why:
        f = Path(wf_dir or WF) / f"{pos}.json.gz"
        raise SystemExit(f"{f}: {why}: add them with `python scripts/dev/wrrank/backfill.py {pos} --root "
                         f".cache/blend/mat` (reports/wr_rank_member_build.md) and save the file to the training "
                         f"branch")


def check_export_ranks(pos: str, exp: dict) -> None:
    """A new export of a position with a rank member must carry it (verify step): raises SystemExit otherwise."""
    import blend_model as BM
    why = BM.export_rank_problem(pos, exp)
    if why:
        raise SystemExit(f"{pos}: the new export is refused: {why}: refit it with the current code")


def check_export_inputs(pos: str, exp: dict) -> None:
    """A new export must read the position's extra input columns (verify step): raises SystemExit otherwise."""
    import blend_model as BM
    miss = [c for c in BM.INPUT_EXTRA.get(pos, ()) if c not in set(exp.get("columns") or ())]
    if miss:
        raise SystemExit(f"{pos}: the new export lacks the input columns {miss} (fitted without the extra inputs: "
                         f"refit it with the current code)")


def check_export_penalty(pos: str, folder: Path) -> None:
    """A new export's L2 must have been fitted with the position's L2 penalty multipliers (blend_model.L2_PENALTY,
    recorded in L2.json's params): raises SystemExit otherwise, so an export fitted before a penalty change is never
    committed as current. An export without an L2 member has nothing to check."""
    import blend_model as BM
    f = Path(folder) / "L2.json"
    if not f.exists():
        return
    why = BM.export_penalty_problem(pos, json.loads(f.read_text()))
    if why:
        raise SystemExit(f"{pos}: the new export is refused: {why}: refit it with the current code")


def ready(season: int, week: int, wf_dir: Path | None = None, e3: Path | None = None) -> dict:
    """Preflight: {pos: weeks to extend}. Raises SystemExit with the fix when a store is missing, fitted without
    the position's extra inputs, or the season isn't set up (frozen choices, RB family picks), before any download
    or fit."""
    todo = {p: todo_weeks(p, season, week, wf_dir) for p in POSITIONS}
    for p in POSITIONS:
        check_wf_inputs(p, wf_dir)
        check_wf_ranks(p, wf_dir)
    e3 = Path(e3 or CACHE / "bakeoff" / "E3" / "RB_2026_final.npz")
    if not e3.exists():
        raise SystemExit(f"{e3}: no RB family picks: {SEED}")
    if int(season) not in family_pick_seasons(e3):
        raise SystemExit(f"{e3}: no RB family picks for {season}: run the bake-off's member choice for it first "
                         f"(reports/foundation_training_job.md, new season)")
    return todo


def check_champ_fields(path: Path) -> None:
    """The branch's champion walk-forward numbers (bakeoff/champ.json.gz) must be made under today's
    own_model.FIELDS_VERSION (the matrices step refuses them otherwise: dev/bakeoff/data.champ_fields_ok). Raises
    SystemExit naming the fix; a missing file is left to the matrices step (it names it)."""
    import gzip
    if not Path(path).exists():
        return
    import own_model as OM
    got = json.loads(gzip.decompress(Path(path).read_bytes())).get("fields_version")
    if got != OM.FIELDS_VERSION:
        raise SystemExit(f"{path}: the champion's walk-forward numbers were made under own_model FIELDS_VERSION "
                         f"{got}, now {OM.FIELDS_VERSION}: rebuild them (setup_champ.py) with the walk-forward files "
                         f"and save them to the training branch (reports/league_points_build.md)")


def fit_window(week: int) -> bool:
    """A graded week whose next week an export serves: 2..LAST_FIT_WEEK - 1."""
    return 2 <= int(week) < LAST_FIT_WEEK


def up_to_date(season: int, week: int, wf_dir: Path | None = None, models=None) -> bool:
    """Every export as of (season, week + 1) (the newest of `models`' folders) and the walk-forward file through week."""
    dirs = [Path(m) for m in (models or [MODELS])]
    want = (int(season), int(week) + 1)
    return all(max((e for e in (export_week(p, d) for d in dirs) if e), default=None) == want
               and not todo_weeks(p, season, week, wf_dir) for p in POSITIONS)


def preflight(branch: Path, season=None, week=None, force=False, games=None) -> dict:
    """Before the libraries, caches or downloads (train_blend.yml): what the run would do, from games.csv and the
    data branch alone. {"todo": bool, "season", "week", "why"}. Raises SystemExit (job fails at once) when the branch
    has no walk-forward store or the season isn't set up."""
    b = Path(branch)
    if season is None or week is None:
        s0, w0 = graded_week(Path(games) if games else fresh_games(), season)
        season, week = season or s0, week or w0
    season, week = int(season), int(week)
    out = {"season": season, "week": week}
    if not fit_window(week):
        return {**out, "todo": False, "why": f"{season} week {week}: nothing to fit (graded weeks 2.."
                                             f"{LAST_FIT_WEEK - 1} only; the league's last week is {LAST_FIT_WEEK})"}
    if not (b / "wf").is_dir():
        raise SystemExit(f"{b}: the training branch has no walk-forward store (wf/): {SEED}")
    todo = ready(season, week, b / "wf", b / "bakeoff" / "E3" / "RB_2026_final.npz")
    check_champ_fields(b / "bakeoff" / "champ.json.gz")
    if not force and up_to_date(season, week, b / "wf", [b / "models", MODELS]):
        return {**out, "todo": False, "why": f"up to date: exports as of {season} week {week + 1}, walk-forward "
                                             f"file through week {week}"}
    return {**out, "todo": True, "why": f"training as of {season} week {week + 1}; walk-forward weeks to add: "
                                        f"{ {p: w for p, w in todo.items() if w} or 'none (refit)'}"}


def refresh_weather(season: int, max_requests: int = 40) -> dict:
    """The season's played outdoor games the archive now holds (6+ days old) into .cache/game_wx.json, so the rows of
    a week after the committed rain history (game_wx.rain_at) and wind fill read as-played weather. One call per
    venue. Never fatal: a failure is returned and logged, and those rows read the training fill."""
    try:
        import game_wx as WX
        return WX.refresh(WX.read_games(), season, max_requests=max_requests)
    except Exception as e:  # noqa: BLE001
        log(f"weather archive fill skipped ({type(e).__name__}: {e})")
        return {"requests": 0, "filled": 0, "error": f"{type(e).__name__}: {e}"}


# ---------------------------------------------------------------------------------------------- steps
def step(name: str, season: int, week: int, force: bool = False) -> dict:
    """One step, in this process (called by `run` in a child process)."""
    s, w = int(season), int(week)
    if name == "refresh":
        out = refresh(s, w)
        check_inputs(s, w)
        out["weather"] = refresh_weather(s)
        return out
    pin_last_week(s, w)
    if name == "store":
        import features_store as FS
        rc = FS.main(["build", f"{FIRST}-{s}"])
        if rc:
            raise SystemExit(f"features_store build {FIRST}-{s}: exit {rc}")
        return {}
    if name == "labels":
        import features_store as FS
        import fs_facts as FF
        seasons = [x for x in range(FIRST, s) if not FS.part_path(FS.STORE, "lb", x).exists()] + [s]
        return {"written": [str(p) for p in FF.write_labels(seasons)]}
    if name == "matrices":
        import blend_model as BM
        import data as D
        import numpy as np
        out = {}
        for p in POSITIONS:
            D.build(p, out=MAT)
            M = D.Mat(p, MAT)
            want = BM.INPUT_EXTRA.get(p, ())
            miss = [c for c in want if c not in M.ci]
            if miss:
                raise SystemExit(f"{p} matrix lacks the input columns {miss}: the store's legacy group didn't make them")
            null = {c: round(float(np.isnan(M.X[:, M.ci[c]]).mean()), 4) for c in want}
            if any(v > 0.5 for v in null.values()):
                raise SystemExit(f"{p} matrix: input columns mostly empty {null}")
            out[p] = {"extra_null": null}
        return out
    if name == "extend":
        import train_blend as T
        done = {}
        for p in POSITIONS:
            weeks = [w] if force else todo_weeks(p, s, w)
            I = T.Inputs(p, MAT)
            for x in weeks:
                T.extend(p, s, x, root=MAT, I=I, force=force)
            done[p] = weeks
        return {"weeks": done}
    if name == "current":
        import train_blend as T
        import assets
        sizes = T.current(s, w + 1, list(POSITIONS), root=MAT)
        assets.note_written(MODELS)
        return {"sizes": sizes}
    if name == "verify":
        # The live loader itself (blend_live.load_models, as a week W + 1 build calls it: position, format, members,
        # the build week, champion_version): an export the board would refuse is never committed.
        import blend_live as BL
        for p in POSITIONS:
            got = export_week(p)
            if got != (s, w + 1):
                raise SystemExit(f"{p}: export as of {got}, not ({s}, {w + 1})")
            check_export_inputs(p, json.loads((MODELS / f"blend_{p}" / "export.json").read_text()))
            check_export_ranks(p, json.loads((MODELS / f"blend_{p}" / "export.json").read_text()))
            check_export_penalty(p, MODELS / f"blend_{p}")
            check_wf_inputs(p)          # the store this run extended: one input design in every week
            check_wf_ranks(p)           # ... and the rank member's series in every week
        rep = BL.Report()
        models, why = BL.load_models(list(POSITIONS), s, w + 1, rep)
        if why:
            raise SystemExit(f"the live loader refuses {why}: " + "; ".join(rep.log))
        return {p: {"loaded": p in models, "registry_changed": bool(getattr(models[p], "registry_changed", False))}
                for p in POSITIONS} | {"log": rep.log, "page": rep.page}
    raise SystemExit(f"unknown step {name}")


def run_child(name: str, season: int, week: int, force: bool) -> dict:
    """The step in a child process: (seconds, peak RSS in GB, exit code)."""
    cmd = [sys.executable, str(Path(__file__).resolve()), "_step", name, str(season), str(week)] + (
        ["--force"] if force else [])
    t = time.time()
    p = subprocess.Popen(cmd, cwd=str(ROOT))
    _, status, ru = os.wait4(p.pid, 0)
    p.returncode = os.waitstatus_to_exitcode(status)
    return {"step": name, "s": round(time.time() - t, 1), "peak_gb": round(ru.ru_maxrss / 1024 / 1024, 2),
            "rc": p.returncode}


def run(season=None, week=None, force=False, steps=STEPS, report=None, guard="auto") -> int:
    """The steps in order, each in a child process; after a successful full run (every step, verify included)
    the season guard (guard_run) when guard="auto": a no-op with one log line without its one-off files, and
    never a change to the exit code (a failed guard is recorded in the report, its files not saved)."""
    if report and Path(report).exists():
        Path(report).unlink()                 # never leave an earlier run's report for this one's commit
    if season is None or week is None:
        s0, w0 = graded_week(fresh_games(), season)
        season, week = season or s0, week or w0
    season, week = int(season), int(week)
    if not fit_window(week):
        log(f"{season} week {week}: nothing to fit (graded weeks 2..{LAST_FIT_WEEK - 1} only)")
        return 0
    if "extend" in steps or set(steps) == set(STEPS):
        ready(season, week)                  # a missing store or an unset season stops here, before any download
        check_champ_fields(CACHE / "bakeoff" / "champ.json.gz")
    if not force and set(steps) == set(STEPS) and up_to_date(season, week):
        log(f"up to date: exports as of {season} week {week + 1}, walk-forward file through week {week}")
        return 0
    log(f"training as of {season} week {week + 1} (last graded week {week})")
    res, t0 = [], time.time()
    for name in steps:
        log(f"step {name}")
        r = run_child(name, season, week, force)
        res.append(r)
        log(f"step {name}: {r['s']} s, peak {r['peak_gb']} GB, exit {r['rc']}")
        if r["rc"]:
            break
    ok = all(r["rc"] == 0 for r in res) and len(res) == len(steps)
    summary = {"season": season, "week": week, "fit_week": week + 1, "ok": ok, "steps": res,
               "total_s": round(time.time() - t0, 1), "peak_gb": max((r["peak_gb"] for r in res), default=0.0)}
    print("\n| step | seconds | peak GB | exit |\n|---|---|---|---|")
    for r in res:
        print(f"| {r['step']} | {r['s']} | {r['peak_gb']} | {r['rc']} |")
    print(f"| total | {summary['total_s']} | {summary['peak_gb']} | {'ok' if ok else 'FAILED'} |")
    if report:
        Path(report).parent.mkdir(parents=True, exist_ok=True)
        Path(report).write_text(json.dumps(summary, indent=1) + "\n")
    if ok and guard == "auto" and set(steps) == set(STEPS):
        guard_run(season, week, report)
    return 0 if ok else 1


# ---------------------------------------------------------------------------------------------- the data branch
def current_season() -> int:
    import protocol as P
    return int(P.CURRENT)


def _store_files(src: Path, patterns) -> list[Path]:
    return sorted({f for pat in patterns for f in src.glob(pat) if f.is_file()})


def restore_store(branch_dir: Path, cache: Path = CACHE) -> list[str]:
    """Copies the data branch's stores into .cache (what is there replaces the cache's copy)."""
    got = []
    for local, remote, patterns in STORES:
        src, dst = Path(branch_dir) / remote, cache / local
        if not src.exists():
            continue
        if patterns:
            dst.mkdir(parents=True, exist_ok=True)
            for f in _store_files(src, patterns):
                shutil.copy2(f, dst / f.name)
                got.append(str(dst / f.name))
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            got.append(str(dst))
    return got + restore_guard(branch_dir, cache) + restore_guard(branch_dir, cache, LE_STORES[:1])   # the state file once


def save_store(branch_dir: Path, cache: Path = CACHE, models: Path = MODELS, summary: Path | None = None) -> list:
    """Copies the stores and data/models into the data branch's folder (models/ mirrors data/models/). Refuses
    (nothing copied) when a store is missing or empty."""
    b = Path(branch_dir)
    plan = []
    for local, remote, patterns in STORES:
        src = cache / local
        files = _store_files(src, patterns) if patterns and src.is_dir() else ([src] if src.is_file() else [])
        if remote == "facts":                     # finished seasons only: the current one is recomputed weekly
            files = [f for f in files if int(re.sub(r"\D", "", f.stem) or 0) < current_season()]
        if not files:
            raise SystemExit(f"{src} missing or empty: nothing saved")
        plan += [(f, (b / remote / f.name) if patterns else b / remote) for f in files]
    if not (models / "blend_RB" / "export.json").exists():
        raise SystemExit(f"{models}: no exports: nothing saved")
    put = []
    for f, dst in plan:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dst)
        put.append(str(dst))
    if (b / "models").exists():
        shutil.rmtree(b / "models")
    shutil.copytree(models, b / "models")
    put.append(str(b / "models"))
    if summary and Path(summary).exists():
        shutil.copy2(summary, b / "last_run.json")
        put.append(str(b / "last_run.json"))
    return (put + save_guard(b, cache, summary) + save_guard(b, cache, summary, LE_STORES, LE_REPORT_KEY)
            + save_line_params(b))


def check_export(path: Path, pos: str, build=None) -> list[str]:
    """The live loader's acceptance checks on an export folder that isn't data/models yet (blend_live.load_models
    reads data/models only): blend_model.load with the same expect (position, today's champion_version) and the
    build's (season, week) when known, then the inputs check (check_export_inputs: an export fitted without the
    position's extra inputs would serve with them silently off). Raises on a refusal; returns the loader's
    warnings. The test `test_check_export_matches_the_live_loader` keeps the two in step."""
    import blend_model as BM
    warn = []
    BM.load(Path(path), build=None if build is None else (int(build[0]), int(build[1])), warnings=warn,
            expect={"pos": pos, "champion_version": "current"})
    check_export_inputs(pos, json.loads((Path(path) / "export.json").read_text()))
    check_export_penalty(pos, Path(path))
    return warn


def build_week(cache: Path = CACHE, now=None):
    """(season, week) a board build would serve now (build_board.pick_week on the cached schedule, games.csv), or
    None when the schedule isn't there."""
    from datetime import datetime, timezone
    f = cache / "games.csv"
    if not f.exists():
        return None
    try:
        from build_board import pick_week
        from sources import FIRST_SEASON, kickoff_utc
        now = now or datetime.now(timezone.utc)
        with f.open(newline="") as fh:          # the build's schedule (Fetcher.schedule_all): REG, FIRST_SEASON on
            reg = [g for g in csv.DictReader(fh) if g.get("game_type") == "REG" and int(g["season"]) >= FIRST_SEASON]
        seasons = sorted({int(g["season"]) for g in reg})
        if not seasons:
            return None
        # the season of the next game (or the last one played): the league's season during the year
        nxt = [g for g in reg if kickoff_utc(g).timestamp() > now.timestamp() - 4 * 3600]
        season = min(int(g["season"]) for g in nxt) if nxt else seasons[-1]
        return season, pick_week([g for g in reg if int(g["season"]) == season], now)
    except Exception as e:  # noqa: BLE001  (no week: the loader's other checks still run)
        log(f"build week unknown ({type(e).__name__}: {e})")
        return None


def overlay(branch_models: Path, models: Path = MODELS, build=None) -> dict:
    """data/models takes the data branch's export of a position when the branch's is as of a later (season, week)
    (a tie keeps data/models: an export committed to main wins) and the live loader accepts it (check_export, with
    the build's (season, week) when known: an export dated after the build's week is in sample there and skipped).
    Any refusal or error keeps data/models' export. Returns {pos: "branch ..." | "kept ..."}."""
    out = {}
    for p in POSITIONS:
        m = export_week(p, models)
        try:
            b = export_week(p, Path(branch_models))
        except Exception as e:  # noqa: BLE001
            out[p] = f"kept {m} (branch export unreadable: {type(e).__name__})"
            continue
        if b is None or (m is not None and b <= m):
            out[p] = f"kept {m}"
            continue
        if build is not None and b > (int(build[0]), int(build[1])):
            out[p] = f"kept {m} (branch {b} is after the build's week {tuple(build)})"
            continue
        dst = models / f"blend_{p}"
        tmp = models / f".blend_{p}.new"
        try:
            if tmp.exists():
                shutil.rmtree(tmp)
            shutil.copytree(Path(branch_models) / f"blend_{p}", tmp)
            check_export(tmp, p, build)
        except (Exception, SystemExit) as e:  # noqa: BLE001  (SystemExit: the inputs check's plain refusal)
            shutil.rmtree(tmp, ignore_errors=True)
            out[p] = f"kept {m} (branch {b} refused: {type(e).__name__}: {str(e)[:160]})"
            continue
        if dst.exists():
            shutil.rmtree(dst)
        os.replace(tmp, dst)
        out[p] = f"branch {b}"
    return out



# ---------------------------------------------------------------------------------------------- season guard
# Watch and tell (owner, 25 Dec 2026; reports/season_guard.md 3.3-3.4, the contract in reports/season_guard_arm.md):
# the off arm of a guarded change is a second walk-forward file; guard_eval pairs its graded rows with the on arm's
# for one season and re-evaluates the season with season_guard.update (the one evaluator), writing the state in
# season_guard's own format (watch / flag / flag_after_week), which board.yml takes into .cache/season_guard.json
# for the tell path. A flag only tells: nothing switches off without the owner's word (a normal switch PR).
# Standard library only (CI re-checks it without numpy). Nothing here changes what a build serves.
GUARD = CACHE / "guard"
GUARD_ID = "rb_share_split"
GUARD_POS = "RB"
GUARD_VERSION = 1
GUARD_ONE_OFF = ("wf/RB.json.gz", "bakeoff/champ.json.gz")     # + at least one rows_delta_<season>.json.gz
GUARD_SHIFT_MIN = 300          # rainx.frame: a walk-forward median shift needs more than 300 earlier graded rows
GUARD_ALT = "E3"               # RB's rank-free recipe (rainx.ALT)
GUARD_LEAN_COLS = ("qb_good_delta", "q_swap", "om_newqb", "om_ret")


def guard_dir(root: Path, change: str = GUARD_ID) -> Path:
    """The change's folder: root/guard/<id> on a data branch checkout, root/<id> under .cache/guard."""
    root = Path(root)
    return root / "guard" / change if (root / "guard").is_dir() else root / change


def guard_ready(branch_or_cache: Path, change: str = GUARD_ID) -> bool:
    """True only when the change's one-off files (made once at switch-on) exist: the off arm's walk-forward file,
    its champion numbers and at least one finished season's rows delta. Without them every guard step is a no-op."""
    d = guard_dir(Path(branch_or_cache), change)
    return all((d / f).is_file() for f in GUARD_ONE_OFF) and any(d.glob("rows_delta_*.json.gz"))


def _npy(raw: bytes):
    """(dtype, shape, flat values) of one .npy body, standard library: little-endian f8, f4, i8, i4, bool and
    unicode only (the bake-off matrices' dtypes)."""
    import ast
    from array import array
    if raw[:6] != b"\x93NUMPY":
        raise SystemExit("not an .npy body")
    hl, off = (int.from_bytes(raw[8:10], "little"), 10) if raw[6] == 1 else (int.from_bytes(raw[8:12], "little"), 12)
    head = ast.literal_eval(raw[off:off + hl].decode("latin1"))
    body = raw[off + hl:]
    d, shape = head["descr"], tuple(head["shape"])
    if head.get("fortran_order"):
        raise SystemExit("fortran-ordered .npy not supported")
    codes = {"<f8": "d", "<f4": "f", "<i8": "q", "<i4": "i"}
    if d in codes:
        a = array(codes[d])
        a.frombytes(body)
        return d, shape, a
    if d in ("|b1", "?"):
        return d, shape, [bool(b) for b in body]
    if d.startswith("<U"):
        n = int(d[2:]) * 4
        return d, shape, [body[i:i + n].decode("utf-32-le").rstrip("\x00") for i in range(0, len(body), n)]
    raise SystemExit(f"dtype {d} not supported")


def guard_matrix(mat: Path, pos: str = GUARD_POS) -> dict:
    """The few columns guard_served reads from a bake-off matrix (dev/bakeoff/data.Mat), standard library: season,
    week, pid, team, game, y, played, champ, cluster, graded, and the lean's columns (from X or the legacy block)."""
    import zipfile
    f = Path(mat) / f"mat_{pos}.npz" if Path(mat).is_dir() else Path(mat)
    if not f.exists():
        raise SystemExit(f"{f}: no matrix")
    with zipfile.ZipFile(f) as z:
        get = lambda n: _npy(z.read(n + ".npy"))[2]  # noqa: E731
        out = {k: list(get(k)) for k in ("season", "week", "pid", "team", "game", "y", "played", "champ")}
        cols, legacy = list(get("cols")), list(get("legacy"))
        want = ("implied",) + GUARD_LEAN_COLS
        n = len(out["y"])
        if any(c in cols for c in want):
            _, shape, X = _npy(z.read("X.npy"))
            k = shape[1]
            for c in want:
                if c in cols:
                    j = cols.index(c)
                    out[c] = [float(X[i * k + j]) for i in range(n)]
        if any(c in legacy and c not in out for c in want):
            _, shape, L = _npy(z.read("L.npy"))
            k = shape[1]
            for c in want:
                if c in legacy and c not in out:
                    j = legacy.index(c)
                    out[c] = [float(L[i * k + j]) for i in range(n)]
    nan = lambda v: v != v  # noqa: E731
    out["season"] = [int(x) for x in out["season"]]
    out["week"] = [int(x) for x in out["week"]]
    out["graded"] = [p == 1 and not nan(y) for p, y in zip(out["played"], out["y"])]
    out["cluster"] = [f"{s}-{w}-{g}" if g else f"{s}-{w}-{t}"
                      for s, w, g, t in zip(out["season"], out["week"], out["game"], out["team"])]
    out["n"] = n
    return out


def _median(v):
    import statistics
    return float(statistics.median(v))


def guard_served(st: dict, M: dict, pos: str = GUARD_POS, seasons=None) -> dict:
    """{(season, week, pid): (number, actual, team_game)}: each graded row's walk-forward served number, value if
    he plays, rebuilt as dev/rainx/rainx.frame rebuilds it (the quantity section 2 back-tested): R3 where it differs
    from the rank-free recipe, else the rank-free one, each plus its walk-forward median shift (earlier weeks of
    every season, more than GUARD_SHIFT_MIN rows), floored at 0, leaned toward the champion by
    blend_model.lean_weight_for. seasons: the seasons whose rows count (default rainx.TARGETS, 2021 on)."""
    import blend_model as BM
    seasons = set(seasons or range(2021, 2100))
    S = st.get("series", {})
    alt_s, r3_s, ch_s = S.get(GUARD_ALT, {}), S.get("R3", {}), S.get("champ", {})
    nan = float("nan")
    isn = lambda v: v is None or v != v  # noqa: E731
    rows = []
    for i in range(M["n"]):
        s, w, p = M["season"][i], M["week"][i], M["pid"][i]
        if not M["graded"][i] or s not in seasons:
            continue
        k = f"{s}|{w}|{p}"
        alt = alt_s.get(k)
        if isn(alt):
            continue
        r3 = r3_s.get(k)
        ch = ch_s.get(k)
        ch = M["champ"][i] if isn(ch) else ch
        rows.append((s * 100 + w, i, k, float(alt), None if isn(r3) else float(r3), None if isn(ch) else float(ch)))
    rows.sort()
    out = {}
    ya, yr = [], []                       # earlier weeks' (actual - number), rank-free and rank recipes
    j = 0
    while j < len(rows):
        q = rows[j][0]
        grp = []
        while j < len(rows) and rows[j][0] == q:
            grp.append(rows[j])
            j += 1
        sa = _median(ya) if len(ya) > GUARD_SHIFT_MIN else 0.0
        sr = _median(yr) if len(yr) > GUARD_SHIFT_MIN else 0.0
        for _, i, k, alt, r3, ch in grp:
            y = float(M["y"][i])
            use = r3 is not None and abs(r3 - alt) > 1e-12
            raw = max(r3 + sr, 0.0) if use else max(alt + sa, 0.0)
            row = {c: (None if isn(M[c][i]) else float(M[c][i])) for c in GUARD_LEAN_COLS if c in M}
            imp = M.get("implied", [nan] * M["n"])[i]
            lw = BM.lean_weight_for(None if isn(imp) else float(imp), pos, row)
            num = raw if ch is None else max((1 - lw) * raw + lw * ch, 0.0)
            out[(int(k.split("|")[0]), int(k.split("|")[1]), k.split("|")[2])] = (num, y, M["cluster"][i])
        for _, i, k, alt, r3, ch in grp:
            y = float(M["y"][i])
            ya.append(y - alt)
            yr.append(y - (alt if r3 is None else r3))
    return out


def _guard_wf(path: Path, pos: str = GUARD_POS) -> dict:
    import gzip
    f = Path(path)
    if f.is_dir():
        f = f / f"{pos}.json.gz"
    if not f.exists():
        raise SystemExit(f"{f}: no walk-forward file")
    st = json.loads(gzip.decompress(f.read_bytes()))
    if st.get("format") != 1 or st.get("pos") != pos:
        raise SystemExit(f"{f}: format/position mismatch (want format 1, {pos})")
    return st


def guard_tag_problem(st: dict, arm: str, change: str) -> str | None:
    """None when the file's arm tag is right: the off arm carries "guard_off": [change] at its top level (and any
    week's inputs tag that records guard_off agrees), the on arm carries none."""
    top = list(st.get("guard_off") or [])
    weeks = [v.get("inputs", {}).get("guard_off") for v in st.get("weeks", {}).values()
             if isinstance(v.get("inputs"), dict) and "guard_off" in v["inputs"]]
    if arm == "off":
        if change not in top:
            return f"not tagged as the off arm of {change} (guard_off {top})"
        if any(change not in list(x or []) for x in weeks):
            return f"a week's inputs tag disagrees with the off arm of {change}"
        return None
    if top or any(weeks):
        return f"the on arm's file carries guard_off {top or weeks}: it is an off arm"
    return None


def guard_pairs(on_st: dict, off_st: dict, on_M: dict, off_M: dict, season: int, through_week: int,
                change: str = GUARD_ID, pos: str = GUARD_POS):
    """(rows, keys, weeks): the season's graded rows in both arms with week <= through_week, sorted by (week,
    team_game, player key). Raises SystemExit (the reason) on any disagreement between the arms."""
    for arm, st in (("off", off_st), ("on", on_st)):
        why = guard_tag_problem(st, arm, change)
        if why:
            raise SystemExit(f"{arm} arm: {why}")
    s, W = int(season), int(through_week)
    wk = lambda st: sorted(int(k.split("|")[1]) for k in st.get("weeks", {})  # noqa: E731
                           if int(k.split("|")[0]) == s and int(k.split("|")[1]) <= W)
    w_on, w_off = wk(on_st), wk(off_st)
    if w_on != w_off:
        raise SystemExit(f"{s}: the arms grade different weeks (on only {sorted(set(w_on) - set(w_off))}, off only "
                         f"{sorted(set(w_off) - set(w_on))})")
    if not w_on:
        raise SystemExit(f"{s}: no graded week up to week {W} in either arm")
    a = {k: v for k, v in guard_served(off_st, off_M, pos, seasons=None).items() if k[0] == s and k[1] <= W}
    b = {k: v for k, v in guard_served(on_st, on_M, pos, seasons=None).items() if k[0] == s and k[1] <= W}
    for w in w_on:
        ka = {k for k in a if k[1] == w}
        kb = {k for k in b if k[1] == w}
        if ka != kb:
            raise SystemExit(f"{s} week {w}: the arms grade different rows ({len(ka - kb)} off only, "
                             f"{len(kb - ka)} on only)")
        if not ka:
            raise SystemExit(f"{s} week {w}: claimed by both files but no graded row")
        for k in ka:
            if abs(a[k][1] - b[k][1]) > 1e-9:
                raise SystemExit(f"{s} week {w} {k[2]}: the arms' actual points differ ({a[k][1]} v {b[k][1]})")
            if a[k][2] != b[k][2]:
                raise SystemExit(f"{s} week {w} {k[2]}: the arms' team-games differ ({a[k][2]} v {b[k][2]})")
    extra = sorted({k[1] for k in a} - set(w_on))
    if extra:
        raise SystemExit(f"{s}: rows of weeks {extra} that neither file records as graded")
    order = sorted(a, key=lambda k: (k[1], a[k][2], k[2]))
    rows = [[k[1], a[k][2], a[k][0], b[k][0], a[k][1]] for k in order]
    return rows, [k[2] for k in order], w_on


def _sha(path: Path) -> str:
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _guard_load_state(sf: Path) -> dict:
    """The weekly state file as season_guard reads it, or an empty doc when there is none. A file that does not
    read cleanly is an error (SystemExit naming why): never silently started afresh, so a flag is never lost."""
    import season_guard as SG
    if not Path(sf).exists():
        return {"version": GUARD_VERSION, "changes": []}
    doc, warns = SG.load(sf)
    if doc.get("state") == SG.NOT_EVALUATED or warns:
        raise SystemExit(f"season guard: the state file {sf} does not read cleanly ({(warns or ['?'])[0]}); "
                         "check it by hand before the next evaluation")
    return json.loads(Path(sf).read_text())


def guard_eval(season: int, week: int, change: str = GUARD_ID, on_wf: Path | None = None,
               off_wf: Path | None = None, on_mat: Path | None = None, off_mat: Path | None = None,
               out: Path | None = None, pos: str = GUARD_POS, config: Path | None = None, now=None) -> dict:
    """The weekly evaluation (contract: reports/season_guard_arm.md). Pairs the two arms' graded rows of the season
    up to `week` and re-evaluates the change's season with season_guard.update (the one evaluator; the rule is the
    entry's own, from data/season_guard.json). Writes out/<id>/pairs_<season>.json.gz and
    out/season_guard_state.json atomically, in season_guard's own format (what the tell path reads), only after
    every check passed. What was told, the owner's answer and a flag of the same season are kept (a flag stays for
    the season); a new season starts on watch. Returns the season's state (with the arm's audit keys)."""
    import gzip
    out = Path(out or GUARD)
    gd = out / change
    entry = guard_change(change, config)
    on_wf = Path(on_wf or WF / f"{pos}.json.gz")
    off_wf = Path(off_wf or gd / "wf" / f"{pos}.json.gz")
    on_mat = Path(on_mat or MAT)
    off_mat = Path(off_mat or gd / "mat")
    on_st, off_st = _guard_wf(on_wf, pos), _guard_wf(off_wf, pos)
    rows, keys, weeks = guard_pairs(on_st, off_st, guard_matrix(on_mat, pos), guard_matrix(off_mat, pos),
                                    season, week, change, pos)
    s = int(season)
    body = gzip.compress(json.dumps({"version": GUARD_VERSION, "id": change, "pos": pos, "season": s,
                                     "through_week": int(week), "rows": rows, "keys": keys},
                                    separators=(",", ":")).encode(), 9, mtime=0)
    arms = {"off_arm": {"file": str(off_wf), "sha256": _sha(off_wf), "weeks": weeks},
            "on_arm": {"file": str(on_wf), "sha256": _sha(on_wf), "weeks": weeks}}
    return guard_write(entry, change, s, week, rows, body, arms, out, now)


def guard_write(entry: dict, change: str, season: int, week: int, rows, body: bytes, arms: dict, out: Path,
                now=None) -> dict:
    """The one state writer of every guard kind: re-evaluates the change's season with season_guard.update (the one
    evaluator, the entry's own rule) on `rows` ([[week, team_game, off, on, actual], ...]), keeps what was told,
    the owner's answer and a flag of the same season (keep_flag), and writes out/<id>/pairs_<season>.json.gz (`body`)
    and out/season_guard_state.json atomically, only after the new state reads back. Returns the season's state."""
    import datetime as dt
    import hashlib
    import copy
    import protocol as P
    import season_guard as SG
    out = Path(out)
    gd = out / change
    s = int(season)
    min_weeks = SG._rule(entry["rule"])
    sf = out / "season_guard_state.json"
    old = _guard_load_state(sf)
    prev = next((e for e in old.get("changes") or [] if isinstance(e, dict) and e.get("id") == change), None)
    base = copy.deepcopy(entry)
    base["seasons"] = copy.deepcopy((prev or {}).get("seasons") or {})
    new = SG.update(SG.with_answers(base), s, rows)
    st = new.get("seasons", {}).get(str(s)) if isinstance(new, dict) else None
    if not isinstance(st, dict) or st.get("state") not in SG.STATES or not isinstance(st.get("path"), list) \
            or "flag_after_week" not in st:
        raise RuntimeError(f"season guard {change}: season_guard.update returned the wrong shape: {str(st)[:200]}")
    st.update({"through_week": int(week), "min_weeks": int(min_weeks), "z_cut": P.SEASON_BLOCK_Z,
               "pairs": f"guard/{change}/pairs_{s}.json.gz", "pairs_sha256": hashlib.sha256(body).hexdigest(),
               "arms": arms})
    why = SG._entry_problem(new)
    if why:
        raise RuntimeError(f"season guard {change}: the new state does not read back ({why})")
    changes = [e for e in old.get("changes") or [] if not (isinstance(e, dict) and e.get("id") == change)]
    changes.append(new)
    when = (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    doc = {"version": GUARD_VERSION, "written": when, "changes": changes}
    _, warns = SG._check(copy.deepcopy(doc), sf.name)
    if warns:
        raise RuntimeError(f"season guard {change}: the state file would not read back ({warns[0]})")
    gd.mkdir(parents=True, exist_ok=True)
    _atomic_write(gd / f"pairs_{s}.json.gz", body)
    _atomic_write(sf, (json.dumps(doc, indent=1, sort_keys=True) + "\n").encode())
    return st



# ---------------------------------------------------------------------------------------------- season guard: the arm
# guard_arm (reports/season_guard_arm.md, "The arm"): the off arm of a guarded change, one graded week a run, kept
# entirely under .cache/guard/<id>/. Each sub-step runs in a child process on an arm tree (`<gd>/tree`: a copy of the
# code, the shared cache's raw files as read-only symlinks, the arm's own rows, packs, store, champion numbers,
# matrix, walk-forward file and export as real files under <gd>), so every module-level path of the code (the row
# cache, data/training, features_store.STORE, the champion file, train_blend's walk-forward folder, data/models)
# lands under <gd> without editing a file. In the child, fences refuse any write outside <gd> (a write to a symlinked
# raw file replaces the link, copy on write; the shared file is never touched) and any read of the on arm's rows.
# The change itself is read as data and applied in memory in the rows child (share_split_pos: model.SHARE_SPLIT_POS
# without the removed positions); scripts/model.py is never edited.
GUARD_CONFIG = ROOT / "data" / "season_guard.json"        # the guarded changes (season_guard's format)
GUARD_SUBSTEPS = ("packs", "tree", "fstore_seed", "rows", "store", "champ", "matrix", "extend", "current", "tag",
                  "verify")
GUARD_CHILD = ("rows", "store", "champ", "matrix", "extend", "current", "verify")   # in a fenced child process
# Shared cache entries an arm tree never links: the on arm's rows and everything derived from them (rebuilt under
# <gd>), the stores and the guard's own folder.
GUARD_TREE_SKIP = ("blend", "fstore", "bakeoff", "guard", "venv", "boards", "own_model_rows.json.gz")


class GuardFence(RuntimeError):
    """A guard child tried to write outside its folder or to read the on arm's rows."""


def guard_change(change: str = GUARD_ID, config: Path | None = None, kind: str = "share_split_pos",
                 pos: str = GUARD_POS) -> dict:
    """The guarded change as data: its entry in data/season_guard.json (season_guard's format, read through
    season_guard.load). Raises SystemExit naming the reason for a missing or unreadable file, an unknown id, a bad
    entry or a switch kind with no reader."""
    import season_guard as SG
    f = Path(config or GUARD_CONFIG)
    if not f.exists():
        raise SystemExit(f"season guard: {f} is missing: no guarded change to read")
    doc, warns = SG.load(f)
    if doc.get("state") == SG.NOT_EVALUATED:
        raise SystemExit(f"season guard: {f} does not read ({doc.get('why')})")
    e = next((x for x in doc["changes"] if isinstance(x, dict) and x.get("id") == change), None)
    if not e:
        raise SystemExit(f"season guard: no entry for {change} in {f}")
    if e.get("state") == SG.NOT_EVALUATED:
        raise SystemExit(f"season guard {change}: its entry in {f} does not read ({e.get('why')})")
    if (e.get("switch") or {}).get("kind") != kind or e.get("pos") != pos:
        raise SystemExit(f"season guard {change}: switch {e.get('switch')} at {e.get('pos')} has no reader yet "
                         f"(only {kind} at {pos})")
    return e


def guard_outputs(gd: Path) -> dict:
    """Every path an arm run writes, by name."""
    gd = Path(gd)
    return {"tree": gd / "tree", "packs": gd / "packs", "fstore": gd / "fstore", "bakeoff": gd / "bakeoff",
            "champ": gd / "bakeoff" / "champ.json.gz", "mat": gd / "mat", "wf": gd / "wf", "models": gd / "models",
            "times": gd / "arm_times.json"}


def guard_assert_outputs(gd: Path, paths=None) -> None:
    """Before any write: every output path is under <gd> (lexically and once resolved), and <gd> is
    .cache/guard/<id> of some root (a folder named for the change, inside a folder named guard). Raises
    GuardFence otherwise."""
    gd = Path(gd)
    if gd.parent.name != "guard":
        raise GuardFence(f"{gd}: an arm folder must be <cache>/guard/<id>")
    base_l, base_r = os.path.abspath(gd), os.path.realpath(gd)
    for name, p in (paths or guard_outputs(gd)).items():
        a = os.path.abspath(p)
        if not a.startswith(base_l + os.sep):
            raise GuardFence(f"guard output {name} {p} is outside {gd}")
        r = os.path.realpath(os.path.dirname(a))
        if not (r + os.sep).startswith(base_r + os.sep):
            raise GuardFence(f"guard output {name} {p} resolves outside {gd} ({r})")


def guard_on_patterns(root: Path = ROOT, cache: Path = CACHE) -> list[str]:
    """The on arm's rows and what is made from them, as resolved glob patterns: the off arm never reads these
    (the on row cache, the on packs without the delta, the on walk-forward files and matrices, the on champion
    numbers, the champion's row cache)."""
    c, r = os.path.realpath(cache), os.path.realpath(root)
    return [os.path.join(c, "matrix_rows_*.json"), os.path.join(r, "data", "training", "rows_*.json.gz"),
            os.path.join(c, "blend", "wf", "*"), os.path.join(c, "blend", "mat", "*"),
            os.path.join(c, "bakeoff", "champ.json.gz"), os.path.join(c, "bakeoff", "mat_*.npz"),
            os.path.join(c, "own_model_rows.json.gz"), os.path.join(r, "data", "models", "*")]


_FENCE = {}


def guard_fences(gd: Path, on_patterns) -> None:
    """In a guard child: writes only under <gd> (a symlinked file is replaced, copy on write) and no read of the on
    arm's rows. Patches open (builtins, io), os.replace/rename/remove/unlink/mkdir/rmdir and shutil.rmtree."""
    import builtins
    import fnmatch
    import io
    if _FENCE:
        return
    base = os.path.realpath(gd)
    orig = {"open": builtins.open, "replace": os.replace, "rename": os.rename, "remove": os.remove,
            "unlink": os.unlink, "mkdir": os.mkdir, "rmdir": os.rmdir, "rmtree": shutil.rmtree}
    _FENCE.update(orig)
    pats = list(on_patterns)

    def inside(p) -> bool:
        a = os.path.abspath(os.fspath(p))
        d = os.path.realpath(os.path.dirname(a))
        return (d + os.sep).startswith(base + os.sep) or d == base

    def w(p, mode="w"):
        if isinstance(p, int):
            return
        if not inside(p):
            raise GuardFence(f"guard arm: write outside {gd}: {p}")
        a = os.path.abspath(os.fspath(p))
        if os.path.islink(a):                    # copy on write: the shared target is never written
            keep = ("a" in mode or "+" in mode) and os.path.exists(a)
            body = orig["open"](a, "rb").read() if keep else None
            orig["unlink"](a)
            if body is not None:
                with orig["open"](a, "wb") as fh:
                    fh.write(body)

    def r(p):
        if isinstance(p, int):
            return
        real = os.path.realpath(os.fspath(p))
        if any(fnmatch.fnmatch(real, x) for x in pats):
            raise GuardFence(f"guard arm: the off arm read the on arm's rows: {p}")

    def fopen(file, mode="r", *a, **k):
        if any(c in mode for c in "wax+"):
            w(file, mode)
        else:
            r(file)
        return orig["open"](file, mode, *a, **k)

    def two(name):
        def f(src, dst, *a, **k):
            w(src)
            w(dst)
            return orig[name](src, dst, *a, **k)
        return f

    def one(name):
        def f(p, *a, **k):
            w(p)
            return orig[name](p, *a, **k)
        return f

    builtins.open = io.open = fopen
    os.replace, os.rename = two("replace"), two("rename")
    os.remove, os.unlink, os.mkdir, os.rmdir = one("remove"), one("unlink"), one("mkdir"), one("rmdir")
    shutil.rmtree = one("rmtree")


def guard_unfence() -> None:
    """Undo guard_fences (tests)."""
    import builtins
    import io
    if not _FENCE:
        return
    builtins.open = io.open = _FENCE["open"]
    for n in ("replace", "rename", "remove", "unlink", "mkdir", "rmdir"):
        setattr(os, n, _FENCE[n])
    shutil.rmtree = _FENCE["rmtree"]
    _FENCE.clear()


def _link_entries(src: Path, dst: Path, skip=()) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for e in sorted(Path(src).iterdir()) if Path(src).is_dir() else []:
        if e.name in skip or any(e.match(x) for x in skip if "*" in x):
            continue
        t = dst / e.name
        if not t.exists() and not t.is_symlink():
            t.symlink_to(os.path.realpath(e))


def guard_tree(gd: Path, code: Path = ROOT, cache: Path = CACHE) -> Path:
    """The arm tree <gd>/tree: scripts/ copied from `code` (real files, so each module's own paths resolve into the
    tree), its other top-level entries linked read-only, data/ linked entry by entry except data/training (-> <gd>/packs, the off packs)
    and data/models (-> <gd>/models) and data/training's packs (-> <gd>/packs, made by the packs sub-step
    first), .cache/ linked entry by entry to the shared cache except the rows and the
    stores, with .cache/blend/{wf,mat}, .cache/fstore and .cache/bakeoff pointing into <gd>. Rebuilt each run
    (the code copy is replaced)."""
    out = guard_outputs(gd)
    guard_assert_outputs(gd, out)
    t = out["tree"]
    if t.exists():
        shutil.rmtree(t)
    t.mkdir(parents=True)
    shutil.copytree(Path(code) / "scripts", t / "scripts", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    # every other top-level entry (reports/registry, config.json, ...) linked read-only (a write replaces the link)
    _link_entries(Path(code), t, skip=("scripts", "data", ".cache", ".git", ".github", ".claude", "scratch_guard",
                                       "node_modules", "__pycache__"))
    for k in ("packs", "fstore", "mat", "wf", "models"):
        out[k].mkdir(parents=True, exist_ok=True)
    (out["bakeoff"]).mkdir(parents=True, exist_ok=True)
    _link_entries(Path(code) / "data", t / "data", skip=("training", "models"))
    # data/training: its other files (rank history, ...) linked; the packs are the off arm's (<gd>/packs), never
    # the on packs
    _link_entries(Path(code) / "data" / "training", t / "data" / "training", skip=("rows_*.json.gz",))
    for f in sorted(out["packs"].glob("rows_*.json.gz")):
        (t / "data" / "training" / f.name).symlink_to(f.resolve())
    (t / "data" / "models").symlink_to(out["models"])
    _link_entries(cache, t / ".cache", skip=GUARD_TREE_SKIP + ("matrix_rows_*.json",))
    (t / ".cache" / "blend").mkdir()
    (t / ".cache" / "blend" / "wf").symlink_to(out["wf"])
    (t / ".cache" / "blend" / "mat").symlink_to(out["mat"])
    (t / ".cache" / "fstore").symlink_to(out["fstore"])
    (t / ".cache" / "bakeoff").symlink_to(out["bakeoff"])
    _link_entries(Path(cache) / "bakeoff", out["bakeoff"], skip=("champ.json.gz", "mat_*.npz", "*.tmp"))
    return t


def guard_packs(gd: Path, season: int, root: Path = ROOT) -> dict:
    """The off arm's finished-season packs: the on packs (data/training) with the saved delta applied
    (dev/guard_rows.apply), into <gd>/packs. Every finished season from FIRST needs its delta."""
    import guard_rows as GR
    out = guard_outputs(gd)
    guard_assert_outputs(gd, out)
    last = int(season) - 1
    miss = [s for s in range(FIRST, last + 1) if not (Path(gd) / f"rows_delta_{s}.json.gz").exists()]
    if miss:
        raise SystemExit(f"season guard: no rows delta for {miss} under {gd} (one-off files, "
                         f"reports/season_guard_arm.md)")
    return GR.apply(Path(root) / "data" / "training", gd, out["packs"], first=FIRST, last=last)


def guard_fstore_seed(gd: Path, cache: Path = CACHE) -> dict:
    """Copies into <gd>/fstore the store parts it lacks from the on store (labels reused; a part whose inputs
    differ in the off arm, the legacy rows' parts, is rebuilt by the store step: its hash names its inputs).
    The arm's own parts are kept."""
    out = guard_outputs(gd)
    guard_assert_outputs(gd, out)
    n = 0
    src = Path(cache) / "fstore"
    for f in sorted(src.glob("*")) if src.is_dir() else []:
        if f.is_file() and not (out["fstore"] / f.name).exists():
            shutil.copy2(f, out["fstore"] / f.name)
            n += 1
    return {"copied": n}


def guard_tag_files(gd: Path, change: str, pos: str = GUARD_POS) -> dict:
    """The arm tag on the off arm's own files: top-level "guard_off": [change] in the walk-forward file and in the
    export's export.json (beside the usual input tag). Written by this tool only."""
    import gzip
    out = guard_outputs(gd)
    guard_assert_outputs(gd, out)
    f = out["wf"] / f"{pos}.json.gz"
    st = json.loads(gzip.decompress(f.read_bytes()))
    st["guard_off"] = sorted(set(st.get("guard_off") or []) | {change})
    _atomic_write(f, gzip.compress(json.dumps(st, sort_keys=True, separators=(",", ":")).encode(), mtime=0))
    e = out["models"] / f"blend_{pos}" / "export.json"
    if e.exists():
        d = json.loads(e.read_text())
        d["guard_off"] = sorted(set(d.get("guard_off") or []) | {change})
        _atomic_write(e, (json.dumps(d, indent=1, sort_keys=True) + "\n").encode())
    return {"wf": st["guard_off"], "export": e.exists()}


def guard_child_paths(tree: Path, gd: Path) -> None:
    """In a guard child, before any model module is imported: the tree's scripts first on sys.path, and this
    module's ROOT/SCRIPTS/CACHE/MAT/WF/MODELS pointed at the tree and <gd> (pin_last_week reads SCRIPTS)."""
    global ROOT, SCRIPTS, CACHE, MAT, WF, MODELS
    tree, out = Path(tree), guard_outputs(gd)
    ROOT, SCRIPTS, CACHE = tree, tree / "scripts", tree / ".cache"
    MAT, WF, MODELS = out["mat"], out["wf"], out["models"]
    here = {str(Path(__file__).resolve().parents[1] / p) for p in ("", "dev", "dev/bakeoff", "dev/bakeoff/ranks")}
    here |= {str(Path(__file__).resolve().parents[1])}
    sys.path[:] = [p for p in sys.path if os.path.realpath(p).rstrip("/") not in
                   {os.path.realpath(x).rstrip("/") for x in here}]
    for p in (SCRIPTS / "dev" / "bakeoff" / "ranks", SCRIPTS / "dev" / "bakeoff", SCRIPTS / "dev", SCRIPTS):
        sys.path.insert(0, str(p))


def guard_sub(name: str, season: int, week: int, change: dict, gd: Path) -> dict:
    """One fenced sub-step in this (child) process, on the arm tree. guard_child_paths and guard_fences first."""
    s, w, pos = int(season), int(week), change["pos"]
    pin_last_week(s, w)
    if name == "rows":
        import model
        import matrix as MX
        from sources import Fetcher
        rm = set(change["switch"].get("remove") or ())
        model.SHARE_SPLIT_POS = tuple(p for p in model.SHARE_SPLIT_POS if p not in rm)
        cfg = json.loads((ROOT / "config.json").read_text())
        f = Fetcher()
        U = MX.Universe(f, s, f.sleeper(f"/league/{cfg['league_id']}"))
        n = {}
        for x in range(2, w + 1):
            p = Path(f.cache_dir) / f"matrix_rows_{s}_{x:02d}.json"
            if p.exists() or p.is_symlink():
                p.unlink()
            n[x] = len(MX.cached_rows(U, s, x))
        return {"share_split_pos": list(model.SHARE_SPLIT_POS), "rows": n}
    if name == "store":
        import features_store as FS
        rc = FS.main(["build", f"{FIRST}-{s}"])
        if rc:
            raise SystemExit(f"features_store build {FIRST}-{s}: exit {rc}")
        return {"store": str(FS.STORE)}
    if name == "champ":
        import runpy
        sys.argv = ["setup_champ.py"]
        runpy.run_path(str(SCRIPTS / "dev" / "bakeoff" / "setup_champ.py"), run_name="__main__")
        return {"champ": str(guard_outputs(gd)["champ"])}
    if name == "matrix":
        # Every position of the pooled member's pool, not RB alone: RB's H5 is fitted on the RB, WR and TE matrices
        # together (train_blend.fit_h5, VS.POOL), so the off arm's RB fit needs the off arm's WR and TE matrices too.
        import data as D
        for p in POSITIONS:
            D.build(p, out=MAT)
        return {"mat": str(MAT), "positions": list(POSITIONS)}
    if name == "extend":
        import train_blend as T
        weeks = todo_weeks(pos, s, w, WF)
        I = T.Inputs(pos, MAT, WF)
        for x in weeks:
            T.extend(pos, s, x, root=MAT, wf_dir=WF, I=I)
        return {"weeks": weeks}
    if name == "current":
        import train_blend as T
        return {"sizes": T.current(s, w + 1, [pos], out=MODELS, root=MAT)}
    if name == "verify":
        import blend_live as BL
        got = export_week(pos, MODELS)
        if got != (s, w + 1):
            raise SystemExit(f"guard {change['id']}: off export as of {got}, not ({s}, {w + 1})")
        st = _wf_state(pos, WF)
        why = guard_tag_problem(st, "off", change["id"])
        if why:
            raise SystemExit(f"guard {change['id']}: {why}")
        if change["id"] not in json.loads((MODELS / f"blend_{pos}" / "export.json").read_text()).get("guard_off", []):
            raise SystemExit(f"guard {change['id']}: the off export is not tagged")
        rep = BL.Report()
        models, why = BL.load_models([pos], s, w + 1, rep)
        if why or pos not in models:
            raise SystemExit(f"the live loader refuses the off export: {why}: " + "; ".join(rep.log))
        return {"loaded": True, "log": rep.log}
    raise SystemExit(f"unknown guard sub-step {name}")


def guard_child(name: str, season: int, week: int, change: str, gd: Path, tree: Path,
                on_root: Path, on_cache: Path) -> dict:
    """The `_guard` child's body: paths, fences, the sub-step."""
    ch = guard_change(change, Path(on_root) / "data" / "season_guard.json")
    guard_assert_outputs(gd)
    pats = guard_on_patterns(on_root, on_cache)
    guard_child_paths(tree, gd)
    guard_fences(gd, pats)
    return guard_sub(name, season, week, ch, gd)


def run_guard_child(name: str, season: int, week: int, change: str, gd: Path, tree: Path,
                    cache: Path | None = None) -> dict:
    """A fenced sub-step in a child process: (seconds, peak RSS in GB, exit code), as run_child."""
    cmd = [sys.executable, str(Path(__file__).resolve()), "_guard", name, str(season), str(week), "--id", change,
           "--gd", str(gd), "--tree", str(tree), "--on-root", str(ROOT), "--on-cache", str(cache or CACHE)]
    t = time.time()
    p = subprocess.Popen(cmd, cwd=str(tree))
    _, status, ru = os.wait4(p.pid, 0)
    return {"step": f"guard_{name}", "s": round(time.time() - t, 1),
            "peak_gb": round(ru.ru_maxrss / 1024 / 1024, 2), "rc": os.waitstatus_to_exitcode(status)}


def guard_arm(season: int, week: int, change: str = GUARD_ID, guard_root: Path | None = None, code: Path = ROOT,
              substeps=GUARD_SUBSTEPS, cache: Path | None = None) -> dict:
    """The off arm, one run: tree, packs, store seed, then the fenced children (rows, store, champ, matrix,
    extend, current), the tag, verify. Stops at the first failure. Returns {"ok", "steps", "total_s", "peak_gb"}.
    Needs the one-off files (guard_ready); never writes outside <guard_root>/<id>."""
    gd = Path(guard_root or GUARD) / change
    guard_change(change)
    guard_assert_outputs(gd)
    res, t0 = [], time.time()
    tree = guard_outputs(gd)["tree"]
    for name in substeps:
        t = time.time()
        if name in GUARD_CHILD:
            r = run_guard_child(name, season, week, change, gd, tree, cache)
        else:
            try:
                if name == "tree":
                    guard_tree(gd, code, cache or CACHE)
                elif name == "packs":
                    guard_packs(gd, season)
                elif name == "fstore_seed":
                    guard_fstore_seed(gd, cache or CACHE)
                elif name == "tag":
                    guard_tag_files(gd, change)
                rc = 0
            except (Exception, SystemExit) as e:  # noqa: BLE001
                log(f"guard {name}: {type(e).__name__}: {e}")
                rc = 1
            r = {"step": f"guard_{name}", "s": round(time.time() - t, 1), "peak_gb": 0.0, "rc": rc}
        res.append(r)
        log(f"guard {name}: {r['s']} s, peak {r['peak_gb']} GB, exit {r['rc']}")
        if r["rc"]:
            break
    ok = len(res) == len(substeps) and all(r["rc"] == 0 for r in res)
    return {"ok": ok, "steps": res, "total_s": round(time.time() - t0, 1),
            "peak_gb": max((r["peak_gb"] for r in res), default=0.0)}


def guard_run(season: int, week: int, report: Path | None = None, change: str = GUARD_ID,
              guard_root: Path | None = None) -> dict:
    """After `verify`: guard_arm then guard_eval when the one-off files exist (guard_ready), else one log line and
    nothing else. Never raises and never fails the run: the result goes into the run report under "guard"
    ({"ok": False, "why"} on a failure), and save_store copies the guard files only when it says ok, so a failed
    guard keeps last week's guard files on the data branch while the exports still commit."""
    root = Path(guard_root or GUARD)
    if not guard_ready(root, change):
        log(f"season guard {change}: no off arm's one-off files under {root}: nothing to do")
        return {}
    out = {"id": change, "ok": False}
    try:
        arm = guard_arm(season, week, change, root)
        out["arm"] = arm
        if not arm["ok"]:
            bad = next(r for r in arm["steps"] if r["rc"])
            out["why"] = f"{bad['step']} exit {bad['rc']}"
        else:
            t = time.time()
            e = guard_eval(season, week, change, out=root)
            out.update(ok=True, state=e["state"], flag_after_week=e["flag_after_week"],
                       eval_s=round(time.time() - t, 1))
    except (Exception, SystemExit) as e:  # noqa: BLE001  (the guard never fails the exports' run)
        out["why"] = f"{type(e).__name__}: {str(e)[:300]}"
    log(f"season guard {change}: " + ("ok, " + out.get("state", "") if out["ok"] else f"FAILED ({out['why']}): "
                                      "guard files not updated, exports unaffected"))
    if report:
        rp = Path(report)
        d = json.loads(rp.read_text()) if rp.exists() else {}
        d["guard"] = out
        rp.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write(rp, (json.dumps(d, indent=1) + "\n").encode())   # a stopped guard never leaves half a report
    return out


def guard_stores(change: str = GUARD_ID, pos: str = GUARD_POS) -> tuple:
    """GUARD_STORES for a change: (path under .cache, path on the branch, the files of a folder | None). Kept apart
    from STORES: an absent guard file is skipped silently, never 'missing or empty'."""
    g = f"guard/{change}"
    return ((g, g, ("rows_delta_*.json.gz", "pairs_*.json.gz")),
            (f"{g}/wf", f"{g}/wf", (f"{pos}.json.gz",)),
            (f"{g}/fstore", f"{g}/fstore", ("bm_*.jsonl.gz",)),
            (f"{g}/bakeoff/champ.json.gz", f"{g}/bakeoff/champ.json.gz", None),
            (f"{g}/models/blend_{pos}", f"{g}/models/blend_{pos}", ("*",)),
            ("guard/season_guard_state.json", "guard/season_guard_state.json", None))


GUARD_STORES = guard_stores()


def restore_guard(branch_dir: Path, cache: Path = CACHE, stores=None) -> list[str]:
    """The data branch's guard files into .cache/guard (absent ones skipped silently)."""
    got = []
    for local, remote, patterns in stores or GUARD_STORES:
        src, dst = Path(branch_dir) / remote, cache / local
        if patterns:
            for f in _store_files(src, patterns) if src.is_dir() else []:
                dst.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst / f.name)
                got.append(str(dst / f.name))
        elif src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            got.append(str(dst))
    return got


def save_guard(branch_dir: Path, cache: Path = CACHE, summary: Path | None = None, stores=None,
               key: str = "guard") -> list[str]:
    """.cache/guard -> the data branch, only when the run report says the guard ran ok this run (report[key]: {"ok":
    true}; "guard" the RB arm, "guard_line_estimate" the line-estimate frame); otherwise nothing (last week's guard
    files stay). Absent files are skipped silently."""
    try:
        d = json.loads(Path(summary).read_text()) if summary and Path(summary).exists() else {}
    except ValueError:                      # an unreadable report never stops the exports' save: no guard files
        d = {}
    if not isinstance(d, dict) or not (d.get(key) or {}).get("ok"):
        return []
    put = []
    for local, remote, patterns in stores or GUARD_STORES:
        src, dst = cache / local, Path(branch_dir) / remote
        if patterns:
            for f in _store_files(src, patterns) if src.is_dir() else []:
                dst.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst / f.name)
                put.append(str(dst / f.name))
        elif src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            put.append(str(dst))
    return put


# ------------------------------------------------------------------------------- season guard: line estimate
# The frame kind (reports/line_estimate_live.md, "What the weekly job still needs" and "Weekly guard wiring"): the
# entry line_estimate_volume (switch kind line_estimate_reader, remove volume) has no second walk-forward arm. Its two
# arms are columns of the line-estimate frame (scripts/dev/lineest/frame.py, control arm forced off by
# control.force_off): off = today's estimate (e0, each side's last 8 games), on = the nested pick (pick), on the
# RB/WR/TE later-week rows that read the estimated line (season_guard.frame_pairs). Each Tuesday, for the season in
# play: the line feed (futurenext/lines.py run) and the season's frame (frame.py run S, LINEEST_GROUP_C_ONLY=1:
# the guard's rows are group C, made from the row store alone; no group-A rows file), each in a child process
# with calibrate.LAST_WEEK pinned to {S: W}; then guard_pairs.pairs_doc and guard_write (the one state writer).
# Numpy in the children (the train job's libraries); the setup check, the pairs and the state writer are standard
# library. Never fails the job: the result goes into the run report under
# "guard_line_estimate"; save_store copies its files only when that says ok. Nothing here changes what a build serves.
LE_ID = "line_estimate_volume"
LE_KIND = "line_estimate_reader"
LE_POS = "RB,WR,TE"
LE_READER = "volume"
LE_FIRST_TARGET = 5             # the frame's first target week: build week w0 >= 3, h >= 2
LE_REPORT_KEY = "guard_line_estimate"
LE_PARAMS = ROOT / "data" / "line_estimate_params.json"
LE_PARAMS_BRANCH = "line_estimate/line_estimate_params.json"      # on the data branch (blend-train)
LE_FRAME = CACHE / "lineest"
LE_SCRIPTS = {"feed": (SCRIPTS / "dev" / "futurenext" / "lines.py", ["run"]),
              "frame": (SCRIPTS / "dev" / "lineest" / "frame.py", ["run", "{season}"])}
LE_STEPS = ("feed", "frame")
LE_STORES = ((f"guard/{LE_ID}", f"guard/{LE_ID}", ("pairs_*.json.gz",)),
             ("guard/season_guard_state.json", "guard/season_guard_state.json", None))


def le_params_season(path: Path = LE_PARAMS) -> int | None:
    """The season of a line-estimate params file (line_estimate.load_params), or None when it is missing or does
    not read."""
    import line_estimate as LE
    p = LE.load_params(Path(path))
    try:
        return int(p["season"]) if isinstance(p, dict) and isinstance(p.get("ratings"), dict) else None
    except (KeyError, TypeError, ValueError):
        return None


def le_setup(season: int, week: int, config: Path | None = None, params: Path = LE_PARAMS,
             games: Path | None = None) -> str | None:
    """None when the line-estimate guard can run for (season, week); else why not (a skip, never a failure): the
    entry does not read or is not this kind, its reader is switched off (season_guard.applied: nothing to watch),
    the season isn't set up (protocol.CURRENT, the schedule, this season's params: without them the live reader
    serves today's line, so there is nothing to compare), or no target week is graded yet."""
    import protocol as P
    import season_guard as SG
    try:
        e = guard_change(LE_ID, config, kind=LE_KIND, pos=LE_POS)
    except SystemExit as x:
        return str(x)
    if LE_READER not in (e.get("switch") or {}).get("remove", []):
        return f"season guard {LE_ID}: the entry does not guard the {LE_READER} reader"
    if SG.applied(e):
        return f"season guard {LE_ID}: the {LE_READER} reader is switched off: nothing to watch"
    s, w = int(season), int(week)
    if int(P.CURRENT) != s:
        return f"season guard {LE_ID}: protocol.CURRENT is {P.CURRENT}, not {s}: the season isn't set up"
    g = Path(games) if games else CACHE / "games.csv"
    if not g.exists():
        return f"season guard {LE_ID}: no schedule ({g})"
    ps = le_params_season(params)
    if ps != s:
        return (f"season guard {LE_ID}: {Path(params).name} is for {ps}, not {s}: the live reader serves today's "
                "line, nothing to watch")
    if w < LE_FIRST_TARGET:
        return f"season guard {LE_ID}: {s} week {w}: no target week graded yet (the first is week {LE_FIRST_TARGET})"
    return None


def le_child(name: str, season: int, week: int) -> None:
    """One line-estimate step in this process (`_le`): calibrate.LAST_WEEK pinned to {season: week}, then the
    research script as __main__ (its own argv)."""
    import runpy
    s, w = int(season), int(week)
    pin_last_week(s, w)
    if name == "params":
        import importlib.util
        f = SCRIPTS / "dev" / "lineest" / "export.py"         # params only, no test fixture
        spec = importlib.util.spec_from_file_location("lineest_export", f)
        EX = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(EX)
        EX.export(s, out=LE_PARAMS, fixture=False)
        return
    script, args = LE_SCRIPTS[name]
    if name == "frame":
        os.environ["LINEEST_GROUP_C_ONLY"] = "1"      # the guard's rows are group C: no group-A rows file needed
    sys.path[:0] = [str(SCRIPTS), str(script.parent)]
    sys.argv = [str(script)] + [a.format(season=s) for a in args]
    runpy.run_path(str(script), run_name="__main__")


def run_le_child(name: str, season: int, week: int) -> dict:
    """A line-estimate step in a child process: (seconds, peak RSS in GB, exit code)."""
    cmd = [sys.executable, str(Path(__file__).resolve()), "_le", name, str(season), str(week)]
    t = time.time()
    p = subprocess.Popen(cmd, cwd=str(ROOT))
    _, status, ru = os.wait4(p.pid, 0)
    return {"step": f"le_{name}", "s": round(time.time() - t, 1), "peak_gb": round(ru.ru_maxrss / 1024 / 1024, 2),
            "rc": os.waitstatus_to_exitcode(status)}


def le_state(season: int, week: int, frame_rows, out: Path | None = None, config: Path | None = None,
             frame_file: Path | None = None, now=None) -> dict:
    """The frame kind's state writer: the season's guard pairs from the frame's SKILL rows of target weeks <= week
    (guard_pairs.pairs_doc: graded line-reading RB/WR/TE rows, off e0, on pick; SystemExit when there is none or
    the arms never differ), then guard_write. Returns the season's state."""
    import gzip
    sys.path.insert(0, str(SCRIPTS / "dev" / "lineest"))
    import guard_pairs as GP
    out = Path(out or GUARD)
    s, w = int(season), int(week)
    entry = guard_change(LE_ID, config, kind=LE_KIND, pos=LE_POS)
    doc = GP.pairs_doc(entry, s, [r for r in frame_rows if int(r.get("w", 99)) <= w])
    body = gzip.compress(json.dumps(doc, separators=(",", ":")).encode(), 9, mtime=0)
    weeks = sorted({r[0] for r in doc["rows"]})
    src = {"file": str(frame_file) if frame_file else None,
           "sha256": _sha(frame_file) if frame_file and Path(frame_file).exists() else None, "weeks": weeks}
    arms = {"off_arm": {**src, "variant": doc["arms"]["off"]}, "on_arm": {**src, "variant": doc["arms"]["on"]}}
    return guard_write(entry, LE_ID, s, w, doc["rows"], body, arms, out, now)


def _report_put(report: Path | None, key: str, value: dict) -> None:
    if not report:
        return
    rp = Path(report)
    try:
        d = json.loads(rp.read_text()) if rp.exists() else {}
    except ValueError:
        d = {}
    d[key] = value
    rp.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(rp, (json.dumps(d, indent=1) + "\n").encode())


def le_guard_run(season: int, week: int, report: Path | None = None, out: Path | None = None,
                 config: Path | None = None, params: Path = LE_PARAMS, games: Path | None = None,
                 frame_dir: Path = LE_FRAME, runner=None, now=None) -> dict:
    """The line-estimate guard's weekly step: le_setup (a skip is one log line, recorded as {"skipped": why}), the
    feed and frame children (`runner`, default run_le_child), then le_state. Never raises and never fails the
    run: the result goes into the run report under "guard_line_estimate" ({"ok": False, "why"} on a failure, no
    file written), and save_store copies its files only when it says ok."""
    runner = runner or run_le_child
    s, w = int(season), int(week)
    res = {"id": LE_ID, "ok": False}
    try:
        why = le_setup(s, w, config, params, games)
        if why:
            log(why)
            res = {"id": LE_ID, "ok": False, "skipped": why}
            _report_put(report, LE_REPORT_KEY, res)
            return res
        steps, t0 = [], time.time()
        for name in LE_STEPS:
            r = runner(name, s, w)
            steps.append(r)
            log(f"season guard {LE_ID} {name}: {r['s']} s, peak {r['peak_gb']} GB, exit {r['rc']}")
            if r["rc"]:
                break
        res["steps"] = steps
        bad = next((r for r in steps if r["rc"]), None)
        if bad or len(steps) != len(LE_STEPS):
            res["why"] = f"{bad['step']} exit {bad['rc']}" if bad else "steps incomplete"
        else:
            ff = Path(frame_dir) / f"frame_SKILL_{s}.json"
            fr = json.loads(ff.read_text())["rows"]
            st = le_state(s, w, fr, out, config, ff, now)
            res.update(ok=True, state=st["state"], flag_after_week=st["flag_after_week"],
                       rows=(st["path"][-1] if st["path"] else {}).get("rows"), total_s=round(time.time() - t0, 1))
    except (Exception, SystemExit) as e:  # noqa: BLE001  (the guard never fails the exports' run)
        res["why"] = f"{type(e).__name__}: {str(e)[:300]}"
    log(f"season guard {LE_ID}: " + (f"ok, {res['state']}" if res["ok"] else
                                     f"FAILED ({res['why']}): guard files not updated, exports unaffected"))
    _report_put(report, LE_REPORT_KEY, res)
    return res


def le_params(season: int, week: int, branch_params: Path | None = None, params: Path = LE_PARAMS,
              runner=None) -> dict:
    """The yearly re-export of data/line_estimate_params.json: a no-op unless protocol.CURRENT is `season` and
    neither the checked-out file nor the data branch's copy is this season's; then the feed and export.py (children,
    `runner`) write it here, and save_store puts it on the data branch (line_estimate/line_estimate_params.json),
    which the build takes (le_params_overlay). Never raises: {"ok", "why"|"season"}. Until it lands, every reader
    falls back to today's line with a page warning (line_estimate.py: params for another season)."""
    import protocol as P
    runner = runner or run_le_child
    s = int(season)
    try:
        have = [x for x in (le_params_season(params), le_params_season(branch_params) if branch_params else None)
                if x is not None]
        if int(P.CURRENT) != s:
            return {"ok": True, "why": f"protocol.CURRENT is {P.CURRENT}, not {s}: the season isn't set up"}
        if have and max(have) >= s:
            return {"ok": True, "why": f"up to date: params for {max(have)}"}
        for name in ("feed", "params"):
            r = runner(name, s, int(week))
            log(f"line-estimate params {name}: {r['s']} s, exit {r['rc']}")
            if r["rc"]:
                return {"ok": False, "why": f"{r['step']} exit {r['rc']}: today's line serves (page warning)"}
        got = le_params_season(params)
        if got != s:
            return {"ok": False, "why": f"export wrote params for {got}, not {s}"}
        return {"ok": True, "season": s, "why": f"re-exported for {s}"}
    except (Exception, SystemExit) as e:  # noqa: BLE001
        return {"ok": False, "why": f"{type(e).__name__}: {str(e)[:300]}"}


def le_params_overlay(src: Path, dst: Path = LE_PARAMS) -> str:
    """dst <- src when src reads (line_estimate.load_params, with ratings) and is for a later season than dst (or
    dst is missing): the data branch's re-export reaches the build without a commit to main. Never raises."""
    try:
        a, b = le_params_season(src), le_params_season(dst)
        if a is None:
            return f"kept {b} ({src}: missing or unreadable)"
        if b is not None and a <= b:
            return f"kept {b} (branch {a})"
        tmp = Path(dst).with_suffix(".json.new")
        shutil.copy2(src, tmp)
        os.replace(tmp, dst)
        return f"branch {a}"
    except Exception as e:  # noqa: BLE001
        return f"kept ({type(e).__name__}: {e})"


def save_line_params(branch_dir: Path, params: Path = LE_PARAMS) -> list[str]:
    """data/line_estimate_params.json -> the data branch when it is for a later season than the branch's copy."""
    dst = Path(branch_dir) / LE_PARAMS_BRANCH
    a, b = le_params_season(params), le_params_season(dst)
    if a is None or (b is not None and a <= b):
        return []
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(params, dst)
    return [str(dst)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--season", type=int)
    r.add_argument("--week", type=int, help="the last graded week (default: from games.csv)")
    r.add_argument("--force", action="store_true", help="re-extend week W and refit even when up to date")
    r.add_argument("--steps", default=",".join(STEPS))
    r.add_argument("--report", default=str(CACHE / "blend" / "train_weekly.json"))
    r.add_argument("--guard", choices=("auto", "off"), default="auto",
                   help="auto: the season guard after verify when its one-off files exist (the workflow runs it as "
                        "its own step: off)")
    gr = sub.add_parser("guard", help="the season guard after a run: guard_arm then guard_eval (no-op without the "
                                      "one-off files; never fails: the result goes into the report)")
    gr.add_argument("--id", default=GUARD_ID)
    gr.add_argument("--season", type=int, required=True)
    gr.add_argument("--week", type=int, required=True)
    gr.add_argument("--report", default=str(CACHE / "blend" / "train_weekly.json"))
    gc = sub.add_parser("_guard")
    gc.add_argument("name")
    gc.add_argument("season", type=int)
    gc.add_argument("week", type=int)
    for x in ("--id", "--gd", "--tree", "--on-root", "--on-cache"):
        gc.add_argument(x, required=True)
    sub.add_parser("week")
    pf = sub.add_parser("preflight", help="what a run would do, from games.csv and the data branch only (stdlib)")
    pf.add_argument("branch")
    pf.add_argument("--season", type=int)
    pf.add_argument("--week", type=int)
    pf.add_argument("--force", action="store_true")
    for c in ("restore-store", "save-store"):
        sub.add_parser(c).add_argument("dir")
    ov = sub.add_parser("overlay")
    ov.add_argument("dir")
    ov.add_argument("--season", type=int)
    ov.add_argument("--week", type=int, help="the build's week (default: from the cached schedule, as the build)")
    ge = sub.add_parser("guard-eval", help="the season guard's weekly evaluation (stdlib; no-op without the "
                                           "change's one-off files)")
    ge.add_argument("--id", default=GUARD_ID)
    ge.add_argument("--season", type=int)
    ge.add_argument("--week", type=int, help="the last graded week (default: from games.csv)")
    ge.add_argument("--on-wf")
    ge.add_argument("--off-wf")
    ge.add_argument("--on-mat")
    ge.add_argument("--off-mat")
    ge.add_argument("--out", default=str(GUARD))
    gl = sub.add_parser("guard-line", help="the line-estimate guard (line_estimate_volume): feed, frame, "
                                           "pairs and state (no-op when the season isn't set up; never fails)")
    gl.add_argument("--season", type=int, required=True)
    gl.add_argument("--week", type=int, required=True)
    gl.add_argument("--report", default=str(CACHE / "blend" / "train_weekly.json"))
    lp = sub.add_parser("line-params", help="re-export data/line_estimate_params.json once a season (no-op when "
                                            "up to date; never fails)")
    lp.add_argument("--season", type=int, required=True)
    lp.add_argument("--week", type=int, required=True)
    lp.add_argument("--branch", help="the data branch checkout (its line_estimate/ copy counts as up to date)")
    lo = sub.add_parser("line-params-overlay", help="data/line_estimate_params.json <- the data branch's copy "
                                                    "when it is for a later season")
    lo.add_argument("src")
    le = sub.add_parser("_le")
    le.add_argument("name", choices=LE_STEPS + ("params",))
    le.add_argument("season", type=int)
    le.add_argument("week", type=int)
    k = sub.add_parser("_step")
    k.add_argument("name")
    k.add_argument("season", type=int)
    k.add_argument("week", type=int)
    k.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        steps = tuple(x for x in a.steps.split(",") if x)
        bad = [x for x in steps if x not in STEPS]
        if bad:
            raise SystemExit(f"unknown steps {bad}; steps are {', '.join(STEPS)}")
        return run(a.season, a.week, a.force, steps, a.report, a.guard)
    if a.cmd == "guard":
        rp = Path(a.report)
        d = json.loads(rp.read_text()) if rp.exists() else {}
        if not d.get("ok"):
            log(f"season guard {a.id}: the run report {rp} does not say ok: nothing to do")
            return 0
        guard_run(a.season, a.week, rp, a.id)
        return 0
    if a.cmd == "guard-line":
        rp = Path(a.report)
        try:
            d = json.loads(rp.read_text()) if rp.exists() else {}
        except ValueError:
            d = {}
        if not d.get("ok"):
            log(f"season guard {LE_ID}: the run report {rp} does not say ok: nothing to do")
            return 0
        le_guard_run(a.season, a.week, rp)
        return 0
    if a.cmd == "line-params":
        r = le_params(a.season, a.week, Path(a.branch) / LE_PARAMS_BRANCH if a.branch else None)
        log(f"line-estimate params: {'ok' if r['ok'] else 'FAILED'}: {r['why']}")
        return 0
    if a.cmd == "line-params-overlay":
        log(f"line-estimate params: {le_params_overlay(Path(a.src))}")
        return 0
    if a.cmd == "_le":
        le_child(a.name, a.season, a.week)
        return 0
    if a.cmd == "_guard":
        out = guard_child(a.name, a.season, a.week, a.id, Path(a.gd), Path(a.tree), Path(a.on_root),
                          Path(a.on_cache))
        log(f"guard {a.name}", json.dumps(out, default=str)[:2000])
        return 0
    if a.cmd == "preflight":
        r = preflight(Path(a.branch), a.season, a.week, a.force)
        log(r["why"])
        lines = [f"todo={'true' if r['todo'] else 'false'}", f"season={r['season']}", f"week={r['week']}"]
        out = os.environ.get("GITHUB_OUTPUT")
        if out:
            with open(out, "a") as fh:
                fh.write("\n".join(lines) + "\n")
        else:
            print("\n".join(lines))
        return 0
    if a.cmd == "week":
        s, w = graded_week(fresh_games())
        print(s, w)
        return 0
    if a.cmd == "restore-store":
        for f in restore_store(Path(a.dir)):
            log("restored", f)
        return 0
    if a.cmd == "overlay":
        if not Path(a.dir).is_dir():
            log(f"{a.dir}: no exports on the data branch; data/models kept")
            return 0
        build = (a.season, a.week) if a.season and a.week else build_week()
        log(f"build week {build}" if build else "build week unknown: the loader's other checks only")
        for p, how in overlay(Path(a.dir), models=MODELS, build=build).items():   # the module's folder now (tests patch it)
            log(f"blend_{p}: {how}")
        return 0
    if a.cmd == "guard-eval":
        out = Path(a.out)
        off = Path(a.off_wf) if a.off_wf else None
        if (off is None and not guard_ready(out, a.id)) or (off is not None and not off.exists()):
            log(f"season guard {a.id}: no off arm's one-off files under {out}: nothing to evaluate")
            return 0
        if a.season and a.week:
            s, w = a.season, a.week
        else:
            s, w = graded_week(fresh_games())
        e = guard_eval(s, w, a.id, a.on_wf, off, a.on_mat, a.off_mat, out)
        last = e["path"][-1] if e["path"] else {}
        log(f"season guard {a.id} {s} through week {w}: {e['state']}"
            + (f" after week {e['flag_after_week']}" if e["flag_after_week"] is not None else "")
            + f"; z {last.get('z')} over {len(e['path'])} weeks, {last.get('rows')} rows (season_guard.evaluate)"
            + (" (a flag only tells: nothing switches off without the owner's word)" if e["state"] == "flag" else ""))
        return 0
    if a.cmd == "save-store":
        rep = CACHE / "blend" / "train_weekly.json"
        for f in save_store(Path(a.dir), summary=rep):
            log("saved", f)
        return 0
    out = step(a.name, a.season, a.week, a.force)
    if a.name != "refresh":
        out = {**(out or {}), "last_week_pin_seen_by": check_pinned(a.season, a.week)}
    log(a.name, json.dumps(out, default=str)[:2000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
