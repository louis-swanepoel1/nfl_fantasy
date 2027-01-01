"""blend_live.py: the blend's healthy value in the live build (Phase 5 job 2; reports/foundation_wirein.md).

One function gives an RB's, WR's or TE's value if he plays, for each kind of week the board values:
    this     this week's game        recipe "this_week" (TE R3+s, the weekly-rank member always; RB and WR R3+s
                                     when the latest weekly scrape is at most 3 days before the game's date
                                     (own_model.rank_fresh), else RB E3+s, WR E4+s: the number without the member)
    next     next week's game        recipe "later" (WR E4+s; TE and RB E6+s)
    neutral  a neutral game          recipe "later" (the other half of the weeks after next)
`apply` puts those numbers into the values every consumer already reads (model.Ctx.matrix_values,
pregame_values and next_values, matrix.live's layout), so the board, Ctx.live_values, Ctx.ros_live,
later_weeks, Future lineups, waivers and trades follow with no second path:
    healthy  the blend's median (shifted)                  value  healthy x the row's chance of playing
    mean     unshifted blend + own_model's mean - median, floored at 0 (sums, rest of season)
    neutral  the blend's mean on a neutral game            recipe the series that made the number ("E4+s")
    neutral_med  the blend's median on that game (Future lineups' later weeks on This week's basis)
Everything else in an entry (chance of playing, its basis, status, own_model's factor table and own number,
the volume model's base) is own_model's as before, so the chance of playing, absence pricing, return curves,
ranges and the QB layers apply on top exactly as today. Only `healthy`, `mean`, `value`, `neutral`,
`neutral_med` and `recipe` change (KEEP is the whitelist): no member, series, rank column or backfield share leaves this module.

Switch: data/blend_switch.json, per position (RB, WR, TE); all off = nothing loaded, the values untouched.
QB, K and DEF never pass through here.

Next week on this week's recipe (data/next_week_switch.json, per position: WR on (owner, 26 Dec 2026, after the
re-check of reports/next_week_wr_on.md), TE off; changes only on the owner's word; reports/future_next_week.md, test A): for a blended position switched on, next week's value (next_values'
healthy, mean and value: Future lineups' next week, Start/Sit's, the first term of every rest-of-season sum) is
this week's served recipe on next week's own row, without ranks (finish(..., "this") on the next-week members:
the QB-change lean and triggered recency apply, as blend_live.healthy kind "this" would score that row), in
place of the "later" recipe. Weeks after next keep reading TODAY's next-week number (the registered candidate
changed week +1 only): the entry carries it as "later_healthy" / "later_mean" and "next_recipe" names the recipe
(Ctx.skill_ros_live reads them; with_without.mix moves them with the rest). Off, missing or unreadable: nothing
changes. Where the new number can't be made for every player of the position, or it trips the output guard,
the position keeps today's next-week numbers with a page warning (never a stale "later" number as the new one).
That output guard reads its own band, data/next_week_band.json (next week's row on this week's recipe against
own_model's next-week number, 2021-26 frame weeks, mean +- 4 SD; scripts/dev/futurenext/next_band.py): the export's
this-week band measures another comparison and its edge sat inside ordinary 2025-26 WR weeks.

Fail soft, owner first: any failure for a position (no, refused or out-of-date weekly file, facts or rows
unavailable, the memory guard, too few rows blended, inputs or outputs outside their history) leaves that position
on own_model and adds one plain-words line to the board's warnings (`Report`: the page gets plain words, the build
log gets the technical detail). A single row the blend can't score keeps own_model's number.

Builds.
  full  loads the feature store's facts (fs_build.load, about a minute and 3 GB), makes this week's and next week's
        rows (fs_live) and scores them. It keeps two private copies in the cache (rank-derived numbers never leave
        .cache): blend_live_<season>_<week>.json (every member number, 140 KB) and blend_facts_<season>_<week>.pkl
        (the sources the status-dependent and champion features read, plus this week's rows: about 310 MB,
        pickle, standard library).
  fast  (FAST_BUILD=1, team news before kickoff) loads the second copy (about 3 s, 1.3 GB) and rebuilds this week's
        rows with today's statuses through fs_live.fast_rows (the status-dependent features and the champion's
        columns recomputed on fresh champion rows; every other column is the full build's): the same rows a full
        build would make (0 columns differ, 2026 Week 13 with a top WR forced Out). It then scores them with the
        export and today's own_model numbers as the champion member, and refreshes the weekly ranks. Next week's
        rows are the full build's (they carry no statuses). If that rebuild fails, the full build's members are
        re-finished with today's champion (team news then moves the blend only through own_model), with a warning.
Standard library only."""
from __future__ import annotations

import hashlib
import json
import math
import os
import pickle
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SWITCH = ROOT / "data" / "blend_switch.json"
NEXT_SWITCH = ROOT / "data" / "next_week_switch.json"   # next week on this week's recipe (reports/future_next_week.md)
NEXT_BAND = ROOT / "data" / "next_week_band.json"    # ... its output guard band (scripts/dev/futurenext/next_band.py)
NEXT_KIND = "this"                       # ... the kind whose recipe and layers next week's row is finished with
NEXT_POSITIONS = ("WR", "TE")            # ... the positions that passed its registered rule (RB failed: never wired)
POSITIONS = ("RB", "WR", "TE")
KINDS = ("this", "next", "neutral")
RECIPE = {"this": "this_week", "next": "later", "neutral": "later"}
LEAN_KINDS = ("this", "next")            # the line lean: a real game's implied total (never the neutral game)
QB_LEAN_KINDS = ("this",)                # the QB-change lean (blend_model.QB_LEAN_POS): this week's row, as scored
TRIG_KINDS = ("this",)                   # triggered recency (blend_model.TRIGGER_RECENT_POS): this week's row only
RAIN_KINDS = ("this",)                   # rain (blend_model.RAIN_X_POS, and the off RAIN_LAYER_POS): this week's row only
# The rank member's freshness gate is own_model's one rule (rank_fresh: RB and WR only on a weekly scrape at most
# own_model.RANK_FRESH_DAYS days before the game's date; TE always), the same the Base's own rank model follows
# (owner, 6 Dec 2026 for RB; WR with its member, reports/wr_rank_member_build.md). No second copy here.
KEEP_OPTIONAL = ("trig", "hi_line")      # ... fields an entry may lack (a ledger entry frozen before they existed)
KEEP = ("median", "mean", "recipe", "median_raw", "lean", "trig", "hi_line")   # all that leaves the scorer for the board (the lean
# weight and the number before it go to the ledger, so a leaned number can be graded apart: review S2)
TRIG_ROW_COLS = ("p_ep_total_fantasy_points_exp_l4", "p_ep_total_fantasy_points_exp_s", "p_games_s_n", "p_games_l4_n",
                 "a_ret_missed", "a_ret_since", "a_mate_key_out", "a_mate_out_tsh", "a_mate_out_new_tsh",
                 "a_mate_out_csh", "a_mate_out_new_csh", "om_b_new_ramp", "t_opc_games", "week", "p_target_share_l4",
                 "p_target_share_s", "p_carries_l4", "p_targets_l4", "p_carries_s", "p_targets_s")
SPLIT_COLS = ("om_lead", "om_g")         # the RB stack's split columns (blend_model._split), kept for a fast build
# ... the line lean's implied total (blend_model.LEAN_COL; a test pins it) and the QB-change lean's fields
# (blend_model.QB_LEAN_COLS), so a fast build re-leans from the private copy
# ... and the return lean's om_ret (blend_model.RET_LEAN_COL; read only while RET_LEAN_POS is on)
# ... and triggered recency's columns (blend_model.TRIGGER_RECENT_COLS; a test pins that they are all kept)
ROW_KEEP = SPLIT_COLS + ("implied", "qb_good_delta", "q_swap", "om_newqb", "om_ret") + TRIG_ROW_COLS
CACHE_STALE = timedelta(hours=30)
MIN_AVAIL_GB = 3.5                       # the facts load needs about 3 GB
MIN_AVAIL_FAST_GB = 2.0                  # the fast build's saved facts need about 1.3 GB
MIN_SHARE = 0.80                         # a position whose values the blend covers less than this stays on own_model
FAST_STATE_VERSION = 2            # 2: the rows carry rain_mm at WR and TE (reports/rain_switch_build.md)

# Input guard (export "guards.inputs", train_blend.input_profile): the live rows of one position-week against the
# profile of the 8 weeks before the export's week. Fitted on 2022-26 history (every week from Week 3, each against
# the 8 weeks before it): at most 6 columns a week have under half their values inside the profile's 0.5-99.5%
# range (trend counts, rare events), and no column's null share rises by more than 0.48.
GUARD_FROM_WEEK = 3                      # weeks 1-2: the profile is last season's (dozens of columns move by design)
GUARD_INSIDE = 0.5                       # a column is out of range when under half its live values sit inside
GUARD_OUT_COLS = 25                      # a gross shift: this many columns out of range at once
GUARD_NULL_JUMP = 0.6                    # ... or one column's null share up by more than this
GUARD_MIN_ROWS = 20
# Columns legitimately different live (reports/foundation_store.md section 12, the history-vs-live list): lines of
# the moment against closing lines and what is built on them, forecast against as-played weather, PFR a week late,
# mid-week reports and Sleeper's statuses, the live-only flags, the ranks (scrape age), and the formulas built on them.
LIVE_DIFFERENT_PREFIX = ("g_", "t_g_", "a_rep", "a_report", "a_unplayed", "p_role_pbp_missing", "t_pbp_missing",
                         "ecr_", "x_", "p_pfr", "p_den_pfr", "p_den_targets_w_pfr", "o_pfr")
LIVE_DIFFERENT = {"implied", "opp_implied", "spread", "total", "li", "snap_x_imp", "opp_x_imp", "om_opp_x_imp",
                  "om_xpts_imp_q", "om_xpts_imp_cq", "om_k_imp2", "wind", "cold", "dome", "xfp", "yac", "broken",
                  "drops", "rz", "gl", "om_rb_esh"}

# Per-column guard (export "guards.columns", train_blend.influential): each export's most influential input columns
# (the largest mean change in the blend when one column is x10 or /100 on the 8 guard weeks, own_model's number held),
# checked one by one on this week's rows and (full builds) next week's, the expert-rank columns included (after they
# are added), lines and PFR included (their scale is the same live as in history; only their timing differs). A
# column trips on any of: its null share up by over COL_NULL_JUMP; under COL_INSIDE of its values inside the
# profile's 0.5-99.5% range; its mean more than COL_MEAN_SD weekly SDs AND COL_MEAN_REL of mean |x| from the
# profile's; its mean |x| more than a factor e^COL_SCALE (3) away; its within-week SD under COL_SPREAD_LO or over
# COL_SPREAD_HI times the profile's. Fitted on 2022-26 history (every week from Week 3 against its 8 weeks before,
# 222 position-weeks; reports/foundation_wirein.md, third-review fixes): no trip; worst share of each bar: inside
# 0.41, mean 0.62, scale 0.50, spread 0.77 (RB o_qbr_s), null 0.45. Next week's rows (210 point-in-time builds):
# none but the status columns' nulls (by design; not read). x10 and /100 move the scale log by 2.13 or more.
COL_INSIDE = 0.75
COL_MEAN_SD = 10.0
COL_SCALE = math.log(3.0)
COL_MEAN_REL = 0.25        # ... and the mean shift over this share of the profile's mean |x| (SF1, third review)
COL_SPREAD_LO = 1.0 / 3.0  # the within-week SD under this times the profile's (a column stuck at one value) ...
COL_SPREAD_HI = 4.0        # ... or over this times it
COL_SPREAD_MIN_CV = 0.05   # a column whose within-week SD is under this share of its mean |x| is near-constant: no spread test
COL_NULL_JUMP = 0.3        # an influential column's null share up by more than this (input_guard's bar is 0.6, all columns)
# A derived input (blend_model.DERIVED_X: an event's flag x the player's level) is 0 on every row without its event,
# so its weekly mean, mean |x| and within-week SD follow the week's event count, not the column's health: replayed on
# 2022-26 (74 weeks each against its 8 before), the whole-week tests would trip RB's event columns in 7-49 weeks if a
# refit made them influential (reports/blendrb_review.md S2). Those tests are not read for a derived input. It is
# judged on its event rows (finite, non-zero) instead: with DERIVED_MIN_EVENTS or more of them, at least COL_INSIDE
# must sit inside the event bound, the hull of flag range x level range from the export's input profile (a threshold
# flag: 0..1), each end widened DERIVED_WIDEN times (the column's own profile range when a field has no profile;
# no range there: not judged). Its null share is read as for every column (_null_base). Nothing here reads the
# event count, so a calm week and an event-heavy week are judged alike. A week where DERIVED_DENSE or more of its
# values are non-zero is not event-shaped (the QB-quality change is non-zero on 48-78% of a week's rows; the listing,
# the swapped QB and wind 15+ on at most 31%, 2022-26): there the whole-week tests are read as well, so a dense
# column's scale is still judged (reports/blendrb_round.md, review fixes).
# A derived input whose flag is a quantity (blend_model.DERIVED_QUANTITY) is dense by design and always reads the
# whole-week tests, whatever this week holds: collapsed to all zeros it trips, as before the event rule.
DERIVED_MIN_EVENTS = 5
DERIVED_WIDEN = 2.0
DERIVED_DENSE = 0.4
RANK_KNOWN = "ecr_wk_na"   # set on every row with a usable scrape: a rank column's null share is read on those rows
# Snap counts come out days after the stats. A row whose last played game has stats but no snap counts yet is marked
# (SNAP_PENDING, own_model.SNAP_PENDING_ROW, from own_model.History.snap_pending; mark_snap_pending). own_model's
# snap columns can't carry a value there: the jump is 0 (the missing value, as training serves a game without his
# snaps) and the step averages two of its last three games. The guards read these columns on the unmarked rows only;
# with fewer than SNAP_PENDING_MIN unmarked rows a column is not judged (a log note, never a trip). Every other column,
# and these on a week with no marked row, read all the rows as before (snapjump round, review fixes).
SNAP_PENDING = "snap_pending"
SNAP_PENDING_COLS = ("om_b_snap_jump", "om_b_snap_step")
SNAP_PENDING_MIN = GUARD_MIN_ROWS

# Plain words for the page (no file, member or column names; the build log keeps the detail).
REASON = {
    "file_missing": "the new model's weekly file is missing or unreadable",
    "assets_missing": "the new model's weekly file wasn't fetched from the private assets",
    "file_mismatch": "the new model's weekly file doesn't match this week or this code",
    "file_old": "the new model's weekly file is out of date",
    "no_rows": "the player data it needs couldn't be loaded",
    "memory": "there wasn't enough memory to load the player data it needs",
    "no_copy": "there is no earlier full build of this week to start from",
    "copy_changed": "the new model's weekly file changed since the last full build",
    "inputs": "its player data looks unusual (a data feed may have changed)",
    "output": "its numbers moved unusually far from the earlier model's",
    "failed": "the new model hit an unexpected error",
    "coverage": "it could value too few of the players",
}


class Unavailable(RuntimeError):
    """The blend can't serve this build. `code` is a REASON key; the message is the technical detail."""

    def __init__(self, msg, code="no_rows"):
        super().__init__(msg)
        self.code = code


class Report:
    """The build's notes: `page` (plain words, the board's warnings) and `log` (technical, the build log)."""

    def __init__(self):
        self.page, self.log = [], []

    def warn(self, text):
        if text not in self.page:
            self.page.append(text)

    def note(self, text):
        self.log.append(text)


def _names(ps) -> str:
    ps = list(ps)
    return ps[0] if len(ps) == 1 else ", ".join(ps[:-1]) + " and " + ps[-1]


def fallback_line(ps, code, where="") -> str:
    """'RB numbers use the earlier model this build: the new model's weekly file is out of date.'"""
    return f"{_names(ps)} numbers use the earlier model{where} this build: {REASON.get(code, REASON['failed'])}."


def load_switch(path: Path | None = None) -> dict:
    """{pos: bool} for RB, WR and TE; a missing or unreadable file is all off."""
    try:
        pos = json.loads(Path(path or SWITCH).read_text()).get("positions") or {}
    except (OSError, ValueError, AttributeError):
        pos = {}
    return {p: pos.get(p) is True for p in POSITIONS}


def load_next_switch(path: Path | None = None) -> dict:
    """{pos: bool} for RB, WR and TE from data/next_week_switch.json; a missing or unreadable file is all off."""
    return load_switch(path or NEXT_SWITCH)


def _avail_gb() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024 / 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def _peak_gb() -> float | None:
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 / 1024
    except Exception:  # noqa: BLE001
        return None


def _finite(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def export_sha(pos: str) -> str | None:
    import blend_model as BM
    try:
        return hashlib.sha256((BM.model_path(pos) / BM.MANIFEST).read_bytes()).hexdigest()[:16]
    except OSError:
        return None


# ---------------------------------------------------------------------------------------------- one function
def healthy(model, rows, kind, champ=None, ecr=None, now=None, warnings=None) -> dict:
    """THE blended healthy value: {row pid: {"median", "mean", "recipe", "_m", "_x"}} for one position's rows of
    one kind (this / next / neutral). champ: {pid: (median, mean)}, own_model's healthy numbers (the champion
    member); a row without one uses the export's champion (the neutral game). Rows are copied (add_ranks writes
    into them). "_m" (members) and "_x" (split columns) are for the private fast-build copy only (finish).
    warnings receives the scorer's technical lines (rank coverage, per-player state)."""
    rows = ranked_rows(model, rows, kind, ecr, now, warnings)
    state, warn, _ = model.state_check(rows)
    if warnings is not None:
        warnings.extend(warn)
    champ = champ or {}
    out = {}
    for r in rows:
        pid = str(r.get("pid"))
        mem, cm = model.member_numbers(r, champ.get(pid), state)
        x = {c: r.get(c) for c in ROW_KEEP}
        res = finish(model, mem, cm, x, kind)
        if res:
            out[pid] = dict(res, _m=mem, _cm=cm, _x=x)
    return out


def ranked_rows(model, rows, kind, ecr=None, now=None, warnings=None) -> list:
    """Copies of the rows with this week's expert-rank columns added (kind "this", an export with a rank member),
    as the scorer reads them: what `healthy` scores and what the per-column guard checks. A row whose scrape fails
    own_model.rank_fresh gets none, so it takes the rank-free recipe."""
    import blend_model as BM
    import own_model as OM
    rows = [dict(r) for r in rows]
    pos = model.pos
    if kind == "this" and rank_member(model):
        BM.add_ranks(rows, ecr, pos, now=now, key=lambda r: r.get("sleeper_id"), fresh=OM.rank_fresh,
                     warnings=warnings)
    return rows


def rank_member(model) -> bool:
    """Whether the export has a rank member (an export fitted before its position got one has none: its rows are
    never given ranks, and it serves its one recipe as before)."""
    return any(m.get("kind") == "rank" for m in (getattr(model, "members", None) or {}).values())


def finish(model, mem, cm, x, kind) -> dict | None:
    """{"median", "mean", "recipe", "median_raw", "lean"} from member numbers (a fresh champion may replace
    mem["champ"] and cm), or None when the recipe has no finite number. This week's and next week's game take the
    line lean (blend_model.lean_weight) on the game's implied total kept in x; a neutral game never does.
    "median_raw" is the number before the lean (the output guard's: its band is the unleaned walk-forward's)."""
    import blend_model as BM
    implied = x.get(BM.LEAN_COL) if kind in LEAN_KINDS else None
    o = model.from_members(mem, cm, x, RECIPE[kind], implied=implied, qb_row=x if kind in QB_LEAN_KINDS else None,
                           trig_row=x if kind in TRIG_KINDS else None)
    top = o[RECIPE[kind]]
    med, mean = top["median"], top["mean"]
    if not _finite(med):
        return None
    if not _finite(mean):
        mean = med
    raw = top["median_raw"] if _finite(top.get("median_raw")) else med
    out = {"median": med, "mean": mean, "recipe": f"{top['series']}+s", "median_raw": raw, "lean": o["lean"],
           "trig": o.get("trig"),        # triggered recency's factor on the leaned number (None: none), ledger
           "hi_line": o.get("hi_line") or 0.0}     # the high-line lift's g (blend_model.HI_LINE_POS), for the ledger
    if kind in RAIN_KINDS and BM.RAIN_LAYER_POS:      # off: nothing below runs (reports/research_rain.md)
        m2, mean2, f = BM.rain_layer(med, mean, x, getattr(model, "pos", None))
        if f != 1.0:
            out.update(median=m2, mean=mean2, rain_layer=round(f, 4))
    return out


# ---------------------------------------------------------------------------------------------- rows
def _need_sources(reg) -> set:
    """The fact sources a fast rebuild reads: the status-dependent and champion features' own, plus what the live
    overlay and the universe read (fs_live.live_facts, week_universe)."""
    need = {"injuries", "depth", "schedule", "rosters", "bio"}
    for f in reg.features:
        if f.status_dependent or f.legacy:
            need |= set(f.sources)
    return need


def fast_state_path(cache_dir, season, wk) -> Path:
    return Path(cache_dir) / f"blend_facts_{season}_{wk:02d}.pkl"


def save_fast_state(path, facts, res, reg, season, wk, build_id) -> dict:
    """The fast build's starting point: the facts a fast rebuild reads and this week's result (pickle, protocol 5,
    written atomically; other weeks' files removed). Returns {"mb", "s"}."""
    import features_store as FS
    t = time.time()
    sub = FS.Facts(facts.stamps, facts.loader_version)
    need = _need_sources(reg)
    sub._src = {k: v for k, v in facts._src.items() if k in need}
    state = {"version": FAST_STATE_VERSION, "season": int(season), "week": int(wk), "build_id": build_id,
             "loader_version": facts.loader_version, "stamps": dict(facts.stamps),
             "registry_hash": res.get("registry_hash"), "facts": sub,
             "prev": {k: v for k, v in res.items() if k != "facts"}}
    path = Path(path)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "wb") as fh:
        pickle.dump(state, fh, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, path)
    for old in path.parent.glob("blend_facts_*.pkl"):
        if old != path:
            try:
                old.unlink()
            except OSError:
                pass
    return {"mb": round(path.stat().st_size / 1e6, 1), "s": round(time.time() - t, 1)}


def load_fast_state(path, season, wk, build_id) -> dict:
    """The full build's saved state for (season, week), refused (Unavailable) for another state format
    (FAST_STATE_VERSION: code deployed between the full build and this one) or week, another full build than the
    member copy's, or another facts loader. Its age needs no check: the build id is the copy's `saved_at`, which
    _read_copy already flags over 30 hours."""
    import fs_build
    p = Path(path)
    if not p.exists():
        raise Unavailable(f"{p.name} missing", "no_copy")
    gb = _avail_gb()
    if gb is not None and gb < MIN_AVAIL_FAST_GB:
        raise Unavailable(f"only {gb:.1f} GB of memory free (the saved facts need {MIN_AVAIL_FAST_GB:g})", "memory")
    with open(p, "rb") as fh:          # our own cache file, written by save_fast_state
        st = pickle.load(fh)
    if st.get("version") != FAST_STATE_VERSION or (st.get("season"), st.get("week")) != (int(season), int(wk)):
        raise Unavailable(f"{p.name}: version {st.get('version')} for {st.get('season')} week {st.get('week')}",
                          "no_copy")
    if st.get("build_id") != build_id:
        raise Unavailable(f"{p.name} is from the full build of {st.get('build_id')}, the members from {build_id}",
                          "no_copy")
    if st.get("loader_version") != fs_build.loader_version():
        raise Unavailable(f"{p.name}: facts loader {st.get('loader_version')}, now {fs_build.loader_version()}",
                          "no_copy")
    return st


def _kinds_from(res, reg, kinds=("this", "neutral")) -> dict:
    import fs_live as L
    out = {k: {} for k in kinds}
    lg = L.league_values(res) if "neutral" in kinds else None
    for p in POSITIONS:
        rows = L.join(res, p, reg)
        if "this" in kinds:
            out["this"][p] = rows
        if "neutral" in kinds:
            out["neutral"][p] = [L.neutral(r, lg, reg) for r in rows]
    return out


def facts_rows(U, season, wk, statuses, now, next_week=True, keep=None, build_id=None, rep=None) -> dict:
    """{kind: {pos: [joined rows]}} from the feature store's facts: this week's (statuses merged where the
    game hasn't kicked off), each of them on a neutral game, and next week's (no statuses). keep: where to save the
    fast build's state (save_fast_state); a failure there is logged, never raised."""
    import fs_build
    import fs_live as L
    gb = _avail_gb()
    if gb is not None and gb < MIN_AVAIL_GB:
        raise Unavailable(f"only {gb:.1f} GB of memory free (the feature rows need {MIN_AVAIL_GB:g})", "memory")
    reg = L.registry()
    facts = fs_build.load([season], fetch=True)
    if rep is not None:           # a late source that stopped updating: say so on the page
        for line in fs_build.stale_warnings(facts):
            rep.warn(line)
    res = L.live_rows(U, season, wk, statuses, facts=facts, reg=reg, now=now)
    if keep is not None:
        try:
            info = save_fast_state(keep, facts, res, reg, season, wk, build_id)
            if rep is not None:
                rep.note(f"fast-build state saved: {info}")
        except Exception as e:  # noqa: BLE001  (the fast build then re-finishes the members only)
            if rep is not None:
                rep.note(f"fast-build state not saved: {type(e).__name__}: {e}")
    out = _kinds_from(res, reg)
    out["next"] = {}
    del res
    if next_week:
        nx = L.next_week_rows(U, season, wk, facts=facts, reg=reg, now=now)
        for p in POSITIONS:
            out["next"][p] = L.join(nx, p, reg)
        del nx
    del facts
    return out


def fast_rows(U, season, wk, statuses, now, state, champ_rows=None) -> dict:
    """{"this": {pos: rows}, "neutral": {pos: rows}}: this week's rows rebuilt from the full build's saved state
    with today's statuses (fs_live.fast_rows on fresh champion rows). A player the full build had no row for is
    left out (he keeps own_model's number); one the champion no longer lists is dropped, as a full build would."""
    import fs_live as L
    reg = L.registry()
    if champ_rows is None:
        champ_rows = L.champion_rows(U, season, wk, statuses)
    fresh = {r.get("pid") for r in champ_rows if r.get("pid")}
    prev = state["prev"]
    pw = [r for r in prev["tables"]["pw"]["rows"] if r.get("pid") in fresh]
    res = L.fast_rows(prev, U, season, wk, statuses, facts=state["facts"], reg=reg, champ_rows=champ_rows, now=now,
                      pw_rows=pw)
    return _kinds_from(res, reg)


# ---------------------------------------------------------------------------------------------- guards
def _live_different(c) -> bool:
    return c in LIVE_DIFFERENT or c.startswith(LIVE_DIFFERENT_PREFIX)


def _null_base(pos, c, rows) -> list:
    """The rows a column's null share is read on. A derived input (blend_model.DERIVED_X) whose event field is live-
    different (the week's report, the forecast wind) is missing wherever that field is, by design (an unread
    report): its null share is read only on the rows whose event field is known, so a missing report never trips
    it, while a derived input missing where both of its fields are known (broken, or never derived) still does
    (blendfix2 review S1). Every other column: all the rows."""
    import blend_model as BM
    spec = (BM.DERIVED_X.get(pos) or {}).get(c)
    if spec is None or not _live_different(spec[0]):
        return rows
    return [r for r in rows if _finite(r.get(spec[0]))]


def _event_bound(model, spec, lo, hi):
    """(low, high) a derived input's event rows must sit in (DERIVED_* above), or None when there is nothing to
    judge them against."""
    fa, fb, thr = spec
    prof = ((((getattr(model, "exp", None) or {}).get("guards") or {}).get("inputs") or {}).get("cols")) or {}

    def rng(c):
        st = prof.get(c) or []
        return (st[2], st[3]) if len(st) >= 4 and _finite(st[2]) and _finite(st[3]) else None
    fr = (0.0, 1.0) if thr is not None else rng(fa)
    lr = rng(fb)
    if fr and lr:
        p = [a * b for a in fr for b in lr]
        lo, hi = min(p), max(p)
    elif not (_finite(lo) and _finite(hi)):
        return None
    lo, hi = min(lo, 0.0) * DERIVED_WIDEN, max(hi, 0.0) * DERIVED_WIDEN
    return (lo, hi) if hi > lo else None


def _derived_check(model, spec, vals, lo, hi):
    """(why or None, judged): a derived input's event-row test (DERIVED_* above); judged False when it has under
    DERIVED_MIN_EVENTS event rows or no bound."""
    ev = [v for v in vals if v != 0.0]
    bound = _event_bound(model, spec, lo, hi)
    if len(ev) < DERIVED_MIN_EVENTS or bound is None:
        return None, False
    blo, bhi = bound
    tol = 1e-3 * max(1.0, abs(blo), abs(bhi))
    inside = sum(blo - tol <= v <= bhi + tol for v in ev) / len(ev)
    if inside < COL_INSIDE:
        return f"{inside:.2f} of {len(ev)} event rows inside {blo:.4g}..{bhi:.4g}", True
    return None, True


def _pending_rows(c, rows):
    """(rows a column is read on, None) or (None, skip note) for the late-snap rule (SNAP_PENDING_COLS): the
    unmarked rows of a snap column when any row is marked; all the rows otherwise."""
    if c not in SNAP_PENDING_COLS:
        return rows, None
    keep = [r for r in rows if not r.get(SNAP_PENDING)]
    if len(keep) == len(rows):
        return rows, None
    if len(keep) < SNAP_PENDING_MIN:
        return None, (c, len(rows) - len(keep), len(rows))
    return keep, None


def mark_snap_pending(rows_by_kind, U, rep=None) -> dict:
    """Marks (SNAP_PENDING) the this-week and next-week rows whose last played game's snap counts aren't out yet,
    from own_model's History on U (the one the champion's rows were built with). {kind: {pos: marked}}; nothing is
    marked when U has no History (a stand-in Universe)."""
    import own_model as OM
    h = getattr(U, "_own_history", None)
    if not isinstance(h, OM.History):
        h = OM.history_for(U) if isinstance(getattr(U, "raw", None), dict) else None
    out = {}
    if h is None:
        return out
    for kind in ("this", "next"):
        for p, rows in (rows_by_kind.get(kind) or {}).items():
            n = 0
            for r in rows or ():
                r[SNAP_PENDING] = bool(h.snap_pending(r.get("pid"), r.get("season"), r.get("week")))
                n += r[SNAP_PENDING]
            if n:
                out.setdefault(kind, {})[p] = n
                if rep is not None:
                    rep.note(f"{p} {kind}-week rows: {n} of {len(rows)} wait for their last game's snap counts "
                             f"(snap jump 0, the missing value; the guards read {', '.join(SNAP_PENDING_COLS)} on "
                             f"the other rows)")
    return out


def input_guard(model, rows, week) -> tuple[bool, dict]:
    """(ok, detail): this week's rows of one position against the export's input profile. Trips on a gross shift:
    GUARD_OUT_COLS or more columns with under GUARD_INSIDE of their live values inside the profile's 0.5-99.5%
    range, or any column whose null share rose by more than GUARD_NULL_JUMP. Columns legitimately different live
    (LIVE_DIFFERENT) are not read; weeks before GUARD_FROM_WEEK are not checked. An export without a profile passes."""
    prof = ((getattr(model, "exp", None) or {}).get("guards") or {}).get("inputs") or {}
    cols = prof.get("cols") or {}
    if not cols or int(week) < GUARD_FROM_WEEK or len(rows) < GUARD_MIN_ROWS:
        return True, {"checked": 0}
    out_cols, null_cols, pend = [], [], []
    pos = getattr(model, "pos", None)
    all_rows = rows
    for c, (mu, sd, lo, hi, null) in cols.items():
        if _live_different(c):
            continue
        rows, skip = _pending_rows(c, all_rows)
        if skip:
            pend.append(skip)
            continue
        vals = [r.get(c) for r in rows]
        vals = [float(v) for v in vals if _finite(v)]
        base = _null_base(pos, c, rows)
        if null is not None and len(base) >= GUARD_MIN_ROWS:
            share = sum(not _finite(r.get(c)) for r in base) / len(base)
            if share - null > GUARD_NULL_JUMP:
                null_cols.append((c, round(share, 2), null))
        if lo is None or hi is None or len(vals) < GUARD_MIN_ROWS:
            continue
        tol = 1e-3 * max(1.0, abs(lo), abs(hi))     # the profile keeps 4 significant digits
        inside = sum(lo - tol <= v <= hi + tol for v in vals) / len(vals)
        if inside < GUARD_INSIDE:
            out_cols.append((c, round(inside, 2), round(sum(vals) / len(vals), 4), mu, sd))
    ok = len(out_cols) < GUARD_OUT_COLS and not null_cols
    det = {"checked": len(cols), "out_of_range": len(out_cols), "examples": out_cols[:6], "null_jumps": null_cols[:6]}
    if pend:
        det["pending_skipped"] = pend
    return ok, det


def status_dependent_cols() -> set | None:
    """The store's columns computed from injury statuses (fs_live's fast path recomputes them): None on next week's
    rows by design (next week's rows carry no statuses). None if the registry can't be read."""
    try:
        import fs_live as L
        return {n for f in L.registry().features for n in f.names if f.status_dependent}
    except Exception:  # noqa: BLE001
        return None


def column_guard(model, rows, week, no_null=()) -> tuple[bool, dict]:
    """(ok, detail): this week's rows of one position (expert ranks added) against the export's per-column profile
    of its most influential columns, one column at a time (COL_* above): the share inside the range, the mean
    (COL_MEAN_SD weekly SDs and COL_MEAN_REL of mean |x|), the scale, the within-week spread and the null share.
    The null share is read first: a rank column's among the rows with a usable scrape (RANK_KNOWN; none: not
    read); then a column with under GUARD_MIN_ROWS values is skipped. Weeks before GUARD_FROM_WEEK are not
    checked. An export without the profile passes; an older profile without the spread and null fields skips
    those two tests. A derived input (blend_model.DERIVED_X) is judged on its event rows, and on the whole week
    only when it is dense that week (DERIVED_* above).
    no_null: columns whose null share is not read (True: none is), for next week's rows."""
    import blend_model as BM
    cols = ((((getattr(model, "exp", None) or {}).get("guards") or {}).get("columns") or {}).get("cols")) or {}
    if not cols or int(week) < GUARD_FROM_WEEK or len(rows) < GUARD_MIN_ROWS:
        return True, {"checked": 0}
    rank = set(BM.RANK_COLS.get(getattr(model, "pos", None)) or ())
    known = [r for r in rows if _finite(r.get(RANK_KNOWN))] if rank else rows
    trips, skipped, pend, few, checked = [], [], [], [], 0
    derived = BM.DERIVED_X.get(getattr(model, "pos", None)) or {}
    all_rows = rows
    for c in sorted(cols):
        st = list(cols[c]) + [None] * (7 - len(cols[c]))
        mu, sd, lo, hi, mabs, sdw, null = st[:7]
        why = []
        rows, skip = _pending_rows(c, all_rows)
        if skip:
            pend.append(skip)
            continue
        base = known if c in rank else _null_base(getattr(model, "pos", None), c, rows)
        if null is not None and len(base) >= GUARD_MIN_ROWS and no_null is not True and c not in no_null:
            live_null = sum(not _finite(r.get(c)) for r in base) / len(base)
            if live_null - null > COL_NULL_JUMP:
                why.append(f"null share {live_null:.2f} vs {null}")
        vals = [float(r[c]) for r in rows if _finite(r.get(c))]
        if len(vals) < GUARD_MIN_ROWS:
            if why:
                trips.append((c, "; ".join(why)))
            else:
                skipped.append(c)
            continue
        spec = derived.get(c)
        if spec is not None:                    # an event column: judged on its event rows only (DERIVED_* above)
            w2, judged = _derived_check(model, spec, vals, lo, hi)
            if w2:
                why.append(w2)
            if (spec[0] not in BM.DERIVED_QUANTITY
                    and sum(v != 0.0 for v in vals) < DERIVED_DENSE * len(vals)):
                if judged:
                    checked += 1
                else:
                    few.append(c)
                if why:
                    trips.append((c, "; ".join(why)))
                continue
        checked += 1
        if lo is not None and hi is not None:
            tol = 1e-3 * max(1.0, abs(lo), abs(hi))
            inside = sum(lo - tol <= v <= hi + tol for v in vals) / len(vals)
            if inside < COL_INSIDE:
                why.append(f"{inside:.2f} inside {lo}..{hi}")
        mean = sum(vals) / len(vals)
        if (mu is not None and sd and abs(mean - mu) > COL_MEAN_SD * sd
                and (not mabs or abs(mean - mu) > COL_MEAN_REL * mabs)):
            why.append(f"mean {mean:.4g} vs {mu} +- {COL_MEAN_SD:g} x {sd}")
        if mabs:
            la = sum(abs(v) for v in vals) / len(vals)
            if la <= 0 or abs(math.log(la / mabs)) > COL_SCALE:
                why.append(f"mean |x| {la:.4g} vs {mabs}")
        if sdw and mabs and sdw >= COL_SPREAD_MIN_CV * mabs:      # a near-constant column has no spread to test
            sdl = math.sqrt(sum((v - mean) ** 2 for v in vals) / len(vals))
            if sdl < sdw * COL_SPREAD_LO or sdl > sdw * COL_SPREAD_HI:
                why.append(f"within-week SD {sdl:.4g} vs {sdw}")
        if why:
            trips.append((c, "; ".join(why)))
    det = {"checked": checked, "tripped": trips[:6], "n_tripped": len(trips), "skipped": skipped[:6]}
    if pend:
        det["pending_skipped"] = pend
    if few:
        det["events_unjudged"] = few
    return not trips, det


# The event rate (reports/event_rate_guard.md; blendrb review N1): an event input (blend_model.event_inputs: a derived
# input whose flag is an event, every position, influential or not) that silently loses its event (the flag stuck at
# 0, or missing on the event rows only) passes the other guards: its event rows are gone, so nothing is judged. Here
# a this-week position trips when an event input has no event row (finite, non-zero) among EVENT_MIN_ROWS or more
# rows with a finite value (on its base rows, blend_model.EVENT_BASE: the listing and the swapped QB on a final
# report), while the
# export's profile (train_blend.event_profile, the 8 guard weeks) says it is common: a share of EVENT_SHARE_MIN or
# more, at least one event in every guard week (a clustered event such as wind 15+ has calm weeks: not judged), and
# EVENT_MIN_EXPECTED or more events expected this week at that share. An export without the event profile (older)
# or without a column's entry passes, with a log note: a missing profile field never trips.
# The share floor is low (the listing is about 4-5% of WR rows, 4% of TE, the swapped QB about 2.5%): the expected
# count does the work. At 8 expected a healthy week shows 0 events with odds e^-8 (about 0.03%), and a trip drops the
# whole position. A flag set for a whole team at once (blend_model.EVENT_TEAM: the swapped QB) expects share x its
# distinct teams, not share x rows: 2-4 swapped teams a week are 2-4 pieces of evidence however many rows they hold.
EVENT_SHARE_MIN = 0.02
EVENT_MIN_EXPECTED = 8.0
EVENT_MIN_ROWS = GUARD_MIN_ROWS


def event_guard(model, rows, week) -> tuple[bool, dict]:
    """(ok, detail): this week's rows of one position (derived inputs added, blend_model.derive) against the
    export's event profile (EVENT_* above). Weeks before GUARD_FROM_WEEK are not checked. detail: "checked" (columns
    judged), "tripped" [(col, why)], "unjudged" [(col, why)] in column order, "note" when the export has no event
    profile."""
    import blend_model as BM
    pos = getattr(model, "pos", None)
    names = BM.event_inputs(pos)
    if not names or int(week) < GUARD_FROM_WEEK:
        return True, {"checked": 0}
    prof = (((getattr(model, "exp", None) or {}).get("guards") or {}).get("inputs") or {})
    ev = prof.get("events")
    if not isinstance(ev, dict):
        return True, {"checked": 0, "note": "the export has no event profile (older export): event rates not judged"}
    trips, unjudged, checked = [], [], 0
    for c in names:
        st = ev.get(c)
        if not isinstance(st, (list, tuple)) or not st or not _finite(st[0]):
            unjudged.append((c, "no profile entry"))
            continue
        share = float(st[0])
        low = st[1] if len(st) > 1 else None
        bf = BM.EVENT_BASE.get(BM.DERIVED_X[pos][c][0])
        base = [r for r in rows if bf is None or r.get(bf) == 1]
        fin = [r for r in base if _finite(r.get(c))]
        vals = [float(r[c]) for r in fin]
        if len(vals) < EVENT_MIN_ROWS:
            unjudged.append((c, f"{len(vals)} rows with a value"))
            continue
        if share < EVENT_SHARE_MIN:
            unjudged.append((c, f"profile share {share:.3f} under {EVENT_SHARE_MIN:g}"))
            continue
        if not _finite(low):
            unjudged.append((c, "no weekly share in the profile"))
            continue
        if low <= 0:
            unjudged.append((c, "a guard week had no event"))
            continue
        tf = BM.EVENT_TEAM.get(BM.DERIVED_X[pos][c][0])
        units = len(vals) if tf is None else len({r.get(tf) for r in fin if r.get(tf) is not None})
        if share * units < EVENT_MIN_EXPECTED:
            unjudged.append((c, f"{share * units:.1f} events expected"
                                + ("" if tf is None else f" ({units} teams)")))
            continue
        checked += 1
        n_ev = sum(v != 0.0 for v in vals)
        if n_ev == 0:
            trips.append((c, f"0 event rows of {len(vals)} vs profile share {share:.3f} "
                             f"(lowest week {float(low):.3f})"))
    det = {"checked": checked, "tripped": trips, "unjudged": unjudged}
    return not trips, det


def output_guard(model, pairs, recipe, band=None) -> tuple[bool, dict]:
    """(ok, detail): pairs [(blend median, own_model median)] of one position-week; the mean of blend - own and the
    mean absolute difference must sit inside the export's walk-forward band for the recipe (train_blend.output_band:
    each history week's statistic, mean +- 4 SD), or inside `band` where the caller gives one (next week on this
    week's recipe: next_band). An export without a band passes."""
    band = band or ((((getattr(model, "exp", None) or {}).get("guards") or {}).get("output") or {}).get(recipe)) or {}
    if not band or len(pairs) < GUARD_MIN_ROWS:
        return True, {"checked": False}
    d = [b - o for b, o in pairs]
    md = sum(d) / len(d)
    mad = sum(abs(x) for x in d) / len(d)
    lo1, hi1 = band["mean_diff"]
    lo2, hi2 = band["mad"]
    ok = lo1 <= md <= hi1 and mad <= hi2       # a small difference is never a fault
    return ok, {"mean_diff": round(md, 3), "mad": round(mad, 3), "band_mean_diff": [lo1, hi1], "band_mad": [lo2, hi2],
                "rows": len(d)}


# ---------------------------------------------------------------------------------------------- models
def load_models(positions, season, wk, rep=None) -> tuple[dict, dict]:
    """({pos: Blend}, {pos: REASON code}) for the positions switched on. Refused (that position stays on own_model):
    another position or format, an export in sample, of another season or more than blend_model.MAX_MISSED_FITS
    weekly fits behind (blend_model.build_check), a champion member that is not today's own_model
    (champion_version); any export column the live rows lack is refused by the caller once the rows are built
    (missing_cols), so a build with no usable export never loads them. A registry hash that differs
    (the store's code changed since the weekly fit: the legacy group's hash folds in every module matrix.py and
    own_model.py import) is not a refusal (design 3.9: fs_live.check_export warns, never errors); it is noted on
    the model (`registry_changed`) for the build log. An export a fit or two behind is served with a page line."""
    import blend_model as BM
    import fs_live as L
    rep = rep or Report()
    models, why = {}, {}
    try:
        reg = L.registry_hash()
    except Exception:  # noqa: BLE001
        reg = None
    for p in positions:
        try:
            w = []
            expect = {"pos": p, "champion_version": "current"}
            m = BM.load(BM.model_path(p), expect=expect, build=(season, wk), warnings=w)
            for x in w:
                rep.note(f"{p}: {x}")
            missed = int(wk) - int(m.exp["week"]) - 1
            if missed >= 1:
                rep.warn(f"{p} numbers come from the new model as fitted {missed + 1} weeks ago: its weekly refit "
                         f"hasn't run since.")
            m.registry_changed = reg is not None and m.exp.get("registry_hash") != reg
            models[p] = m
        except Exception as e:  # noqa: BLE001
            msg = f"{type(e).__name__}: {e}"
            code = ("assets_missing" if not export_present(p) else "file_old" if "weekly fits behind" in msg else
                    "file_mismatch" if isinstance(e, BM.ExportMismatch) else "file_missing")
            why[p] = code
            rep.note(f"{p} not loaded ({code}): {msg}")
    return models, why


def export_present(p) -> bool:
    """Is position p's export folder (blend_model.model_path, a private asset: scripts/assets.py) there and non-empty?
    Absent, the position falls back to own_model with the 'assets_missing' line."""
    import blend_model as BM
    d = BM.model_path(p)
    try:
        return d.is_dir() and any(d.iterdir())
    except OSError:
        return False


def missing_cols(model, cols) -> list:
    """The export's columns the live rows (column names `cols`) lack; the rank columns are added later."""
    import blend_model as BM
    want = set(model.exp.get("columns") or [])
    der = BM.DERIVED_X.get(model.pos) or {}
    want = (want - set(der)) | {c for n in want & set(der) for c in BM.derived_fields(model.pos, n)}  # its fields
    return sorted(want - set(cols) - set(BM.RANK_COLS[model.pos]) - {"ecr_wk_inv"})


# ---------------------------------------------------------------------------------------------- merge
def champ_of(e: dict | None):
    """own_model's healthy (median, mean) from a values entry, or None where own_model didn't publish it."""
    if not e or e.get("fit") is None or not _finite(e.get("healthy")):
        return None
    return (float(e["healthy"]), float(e["mean"]) if _finite(e.get("mean")) else float(e["healthy"]))


def merged(e: dict, b: dict | None, neutral: dict | None = None) -> dict:
    """A copy of one values entry with the blend's numbers (only KEEP's fields are read from `b`)."""
    out = dict(e)
    if b:
        med, mean = float(b["median"]), float(b["mean"])
        out["healthy"] = round(med, 2)
        out["value"] = round(med * (e.get("p_play") or 0.0), 2)
        out["mean"] = round(max(mean, 0.0), 2)
        out["recipe"] = str(b["recipe"])
        if _finite(b.get("lean")):              # the line lean's weight and the median before it (ledger)
            out["lean"] = round(float(b["lean"]), 4)
            out["median_raw"] = round(float(b["median_raw"]) if _finite(b.get("median_raw")) else med, 2)
        if _finite(b.get("trig")):              # triggered recency's factor (ledger; absent when none)
            out["trig"] = round(float(b["trig"]), 4)
        if _finite(b.get("hi_line")) and b["hi_line"]:     # the high-line lift applied after the lean (ledger)
            out["hi_line"] = round(float(b["hi_line"]), 4)
    if neutral and out.get("neutral") is not None:
        out["neutral"] = round(max(float(neutral["mean"]), 0.0), 2)
        # Its median beside it (week_value.card_weeks); a copy saved without one leaves none, never own_model's
        # median beside the blend's mean (later weeks on the median then hold next week's, later_weeks.later_value).
        if "neutral_med" in out:                # matrix.live's entries carry it (None without a neutral game)
            med = neutral.get("median")
            out["neutral_med"] = round(max(float(med), 0.0), 2) if _finite(med) else None
    return out


def shift(e: dict | None) -> float:
    """The blend's healthy number minus own_model's for one values entry (0.0 where the blend didn't serve it):
    with_without's what-if numbers (own_model's) move by this to the scale of the number the row shows."""
    if not e or not e.get("recipe") or not _finite(e.get("own")) or not _finite(e.get("healthy")):
        return 0.0
    return float(e["healthy"]) - float(e["own"])


def shifted(v: dict, d: float, healthy: bool) -> float:
    """One what-if entry (matrix.live's) on the row's scale: if he plays, own_model's number + d floored at 0; the
    expected number, that times the entry's chance of playing. d = 0 returns the entry's own number."""
    if not d:
        return v["healthy"] if healthy else v["value"]
    h = max(float(v["healthy"]) + d, 0.0)
    if healthy:
        return h
    p = v.get("p_play")
    if not _finite(p):
        p = (v["value"] / v["healthy"]) if _finite(v.get("healthy")) and v["healthy"] > 0 else 0.0
    return h * p


# ---------------------------------------------------------------------------------------------- the build
def apply(U, season, wk, now, locked_teams, mv, pv, nv, sleeper_players=None, live=True, fast=False,
          cache_dir=None, schedule=None, switch=None, rows_fn=None, ecr_fn=None, positions=None, fast_fn=None,
          published=None, next_switch=None):
    """(matrix_values, pregame_values, next_values, page warnings, summary) with the blend's numbers for the
    positions switched on; the inputs themselves are never changed. With every position off the three dicts
    are returned as they came (the same objects) and nothing is loaded. positions: {Sleeper id: position}
    (default: sleeper_players' "position"), which decides a player's switch and his position's coverage.
    rows_fn / ecr_fn / fast_fn: tests' sources of rows ({kind: {pos: rows}}), ranks and a fast build's rows
    ({"this", "neutral"}). summary["log"] holds the technical detail for the build log.
    published: {Sleeper id: prediction-ledger entry} (model.Inputs.published). A player whose game has kicked off
    keeps the number published before his kickoff in pregame_values (frozen_entry): the ledger's entry first, as
    model.use_published does for the page; without one, the re-run on pre-kickoff inputs (statuses left out,
    ranks as of his kickoff: blend_model.rank_at).
    next_switch: {pos: bool} (default data/next_week_switch.json): next week on this week's recipe, for a position
    the blend serves (module docstring); summary["next_recipe"] = {pos: recipe kind} where it served."""
    switch = load_switch() if switch is None else switch
    on = [p for p in POSITIONS if switch.get(p)]
    if not on:
        return mv, pv, nv, [], None
    t0 = time.time()
    rep = Report()
    if positions is None:
        positions = {sid: sp.get("position") for sid, sp in (sleeper_players or {}).items() if isinstance(sp, dict)}
    summary = {"positions": on, "fast": bool(fast), "counts": {}, "recipes": {}, "log": rep.log}
    path = Path(cache_dir) / f"blend_live_{season}_{wk:02d}.json" if (live and cache_dir) else None
    fpath = fast_state_path(cache_dir, season, wk) if (live and cache_dir) else None
    models = why_m = None
    try:
        if fast and live:
            kept, why = _read_copy(path, season, wk, now)
            if kept is not None:
                models, why_m = _refresh_fast(U, season, wk, now, locked_teams, mv, pv, sleeper_players, on, kept,
                                              fpath, schedule, ecr_fn, fast_fn, rep, summary)
        else:
            build_id = _iso(now)
            kept, why = _full(U, season, wk, now, locked_teams, mv, pv, nv, sleeper_players, live, on, schedule,
                              rows_fn, ecr_fn, rep, summary, fpath, build_id), None
            models, why_m = kept.pop("_models"), dict(kept["why"])
            if path is not None:
                _write_copy(path, season, wk, build_id, kept)
    except Exception as e:  # noqa: BLE001
        code = e.code if isinstance(e, Unavailable) else "failed"
        rep.note(f"blend build failed: {type(e).__name__}: {e}")
        kept, why = None, code
        if path is not None and not fast:     # a failed full build reads the last full build's copy
            kept, _ = _read_copy(path, season, wk, now)
            if kept is not None:
                rep.warn(f"{_names(on)} numbers reuse the new model's full build of {kept['_saved_sast']} SAST: this "
                         f"build couldn't update it ({REASON.get(code, REASON['failed'])}).")
                models = why_m = None
    if kept is None:
        rep.warn(fallback_line(on, why))
        return mv, pv, nv, rep.page, dict(summary, fallback=on, why=why)
    if kept.get("_stale"):
        rep.warn(f"{_names(on)} numbers start from the new model's full build of {kept['_saved_sast']} SAST, over 30 "
                 f"hours ago.")
    if models is None:
        models, why_m = load_models([p for p in on if p in kept["pos"]], season, wk, rep=rep)
    for p in on:
        if p not in kept["pos"] or p in why_m:
            rep.warn(fallback_line([p], why_m.get(p) or kept.get("why", {}).get(p) or "no_rows"))
    summary["registry_changed"] = sorted(p for p, m in models.items() if getattr(m, "registry_changed", False))
    _output_guards(models, kept, mv, nv, positions, rep, summary)
    nxt = load_next_switch() if next_switch is None else next_switch
    as_this = _next_this_guard(models, kept, nv, positions, rep, summary,
                               [p for p in on if nxt.get(p) and p in NEXT_POSITIONS])
    out = {}
    for name, vals, kind in (("mv", mv, "this"), ("pv", pv, "this"), ("nv", nv, "next")):
        out[name] = _merge_kind(vals, kept, kind, models, summary, rep, name, positions,
                                published if name == "pv" else None, as_this if name == "nv" else ())
    summary["seconds"] = round(time.time() - t0, 1)
    summary["peak_gb"] = _peak_gb()
    return out["mv"], out["pv"], out["nv"], rep.page, summary


def _entry_blend(kept, kind, models, sid, e, p, finish_as=None):
    """The blend's numbers for one entry from the copy's members of `kind`, finished as `finish_as` (default the
    same kind; next week's row finished as "this": next week on this week's recipe)."""
    k = kept[kind].get(sid)
    if not k or k.get("pos") != p or p not in models:
        return None
    c = champ_of(e)
    if c is None:
        return None
    mem = dict(k["m"])
    mem["champ"] = c[0]
    return finish(models[p], mem, c[1], k["x"], finish_as or kind)


NEXT_REASON = {"missing": "this week's method couldn't value every player for next week",
               "output": "this week's method moved next week's numbers unusually far from the earlier model's"}


def next_line(ps, code) -> str:
    return (f"{_names(ps)} next-week numbers use the later-weeks method this build: "
            f"{NEXT_REASON.get(code, NEXT_REASON['missing'])}.")


def next_band(p, path=None) -> dict | None:
    """The output band for position p's next week on this week's recipe (data/next_week_band.json: {"mean_diff":
    [lo, hi], "mad": [lo, hi], ...}), or None (missing or unreadable file, position absent): the export's this_week
    band then, as before. The export's band is this week's row against own_model's this-week number; next week's row
    on that recipe against own_model's next-week number sits higher at WR (reports/next_week_wr_on.md)."""
    try:
        b = json.loads(Path(path or NEXT_BAND).read_text()).get(p)
        lo1, hi1 = b["mean_diff"]
        lo2, hi2 = b["mad"]
        if all(_finite(x) for x in (lo1, hi1, lo2, hi2)) and lo1 < hi1:
            return b
    except Exception:  # noqa: BLE001
        pass
    return None


def _next_this_guard(models, kept, nv, positions, rep, summary, wanted) -> set:
    """The positions whose next week is served by this week's recipe: switched on (next_week_switch), still served by
    the blend, every next-week entry the blend values valued that way too, and inside next week's own output band
    (next_band; the export's this-week band where it has none). Any other switched position keeps today's next-week numbers with one page line."""
    ok = set()
    for p in wanted:
        if p not in models:
            continue            # the blend itself fell back: own_model's numbers, already said
        pairs, miss = [], 0
        for sid, e in (nv or {}).items():
            if positions.get(sid) != p or not isinstance(e, dict) or champ_of(e) is None:
                continue
            if _entry_blend(kept, "next", models, sid, e, p) is None:
                continue        # today's recipe can't value him either: own_model's number, as today
            b = _entry_blend(kept, "next", models, sid, e, p, NEXT_KIND)
            if b is None:
                miss += 1
            else:
                pairs.append((b["median_raw"], champ_of(e)[0]))
        if miss:
            rep.note(f"{p} next week on this week's recipe: {miss} entries without a number")
            rep.warn(next_line([p], "missing"))
            continue
        nb = next_band(p)
        good, det = output_guard(models[p], pairs, RECIPE[NEXT_KIND], band=nb)
        det["band"] = "next_week_band" if nb else "export_this_week"
        summary.setdefault("output_guard", {})[f"{p}:next_as_this"] = det
        if not good:
            rep.note(f"{p} output guard (next week as this week): {det}")
            rep.warn(next_line([p], "output"))
            continue
        ok.add(p)
    if ok:
        summary["next_recipe"] = {p: RECIPE[NEXT_KIND] for p in sorted(ok)}
    return ok


def _output_guards(models, kept, mv, nv, positions, rep, summary):
    """A position whose this-week or next-week blend sits outside its history band against own_model falls back
    (removed from `models`) with a page line."""
    summary["output_guard"] = {}
    for p in list(models):
        for kind, vals, recipe in (("this", mv, "this_week"), ("next", nv, "later")):
            pairs = []
            for sid, e in (vals or {}).items():
                if positions.get(sid) != p or not isinstance(e, dict):
                    continue
                b = _entry_blend(kept, kind, models, sid, e, p)
                if b:
                    pairs.append((b["median_raw"], champ_of(e)[0]))     # before the line lean: the band's basis
            ok, det = output_guard(models[p], pairs, recipe)
            summary["output_guard"][f"{p}:{kind}"] = det
            if not ok:
                rep.note(f"{p} output guard ({kind}): {det}")
                rep.warn(fallback_line([p], "output"))
                del models[p]
                break


FROZEN = "pregame_frozen"   # a values entry rebuilt from the ledger's pre-kickoff number (plays_hurt.apply skips it)


def frozen_entry(e: dict | None) -> dict | None:
    """What a ledger entry published before the player's kickoff (ledger.pregame) says his blend number was:
    {"blend": KEEP's fields} when the blend published it (a recipe recorded), {"blend": None} when own_model did
    (the page showed own_model's number, so his pre-kickoff value stays own_model's), None without such an entry
    (the caller re-runs on pre-kickoff inputs)."""
    import ledger
    e = ledger.pregame(e)
    if not e or not _finite(e.get("healthy_pts")):
        return None
    if not e.get("recipe"):
        return {"blend": None}
    med = float(e["healthy_pts"])
    return {"blend": {"median": med, "mean": float(e["mean_pts"]) if _finite(e.get("mean_pts")) else med,
                      "recipe": e["recipe"], "lean": e.get("lean"), "median_raw": e.get("median_raw"),
                      "hi_line": e.get("hi_line"), FROZEN: True, "plays_hurt": e.get("plays_hurt")}}


def _merge_kind(vals, kept, kind, models, summary, rep, name, positions, published=None, as_this=()):
    """vals with the blend's numbers for each player whose position the blend serves; the copy's members are
    re-finished with the entry's own champion. A position covering under MIN_SHARE stays own_model. published
    (pregame_values only): the ledger's entries; one published before kickoff stands (frozen_entry).
    as_this (next_values only): positions whose next week is finished with this week's recipe (_next_this_guard);
    today's next-week numbers stay beside it for the weeks after next (later_healthy, later_mean)."""
    if not vals:
        return vals
    neut = kept["neutral"] if kind == "this" else {}
    new, tally = {}, {}
    for sid, e in vals.items():
        p = positions.get(sid) if isinstance(e, dict) else None
        if p not in models or champ_of(e) is None:
            continue
        t = tally.setdefault(p, [0, 0, {}])
        t[0] += 1
        fz = frozen_entry((published or {}).get(sid))
        if fz is not None and fz["blend"] is None:      # own_model's number was published: it stays
            t[1] += 1
            continue
        b = fz["blend"] if fz is not None else _entry_blend(kept, kind, models, sid, e, p)
        if b:
            t[1] += 1
            t[2][b["recipe"]] = t[2].get(b["recipe"], 0) + 1
            nb = neut.get(sid)
            later = None
            b2 = _entry_blend(kept, kind, models, sid, e, p, NEXT_KIND) if p in as_this else None
            if b2:                      # next week on this week's recipe; today's number kept for later weeks
                later, b = b, b2
            new[sid] = (b, nb if nb and nb.get("pos") == p else None, later)
    out = dict(vals)
    for p, (n, hit, rec) in tally.items():
        summary["counts"][f"{name}:{p}"] = [hit, n]
        summary["recipes"][f"{name}:{p}"] = rec
        if n and hit / n < MIN_SHARE:
            rep.note(f"{p} coverage {hit} of {n} ({name})")
            rep.warn(fallback_line([p], "coverage", " for next week" if kind == "next" else ""))
            continue
        if hit < n and name == "mv":
            rep.note(f"{p}: {n - hit} of {n} projections have no blend row and keep own_model's number")
        for sid, (b, nb, later) in new.items():
            if positions.get(sid) == p:
                out[sid] = merged(vals[sid], {k: b[k] for k in KEEP if k not in KEEP_OPTIONAL or k in b}, nb)
                if later is not None:
                    ref = merged(vals[sid], {k: later[k] for k in KEEP if k not in KEEP_OPTIONAL or k in later})
                    out[sid]["later_healthy"], out[sid]["later_mean"] = ref["healthy"], ref["mean"]
                    out[sid]["next_recipe"] = RECIPE[NEXT_KIND]
                if b.get(FROZEN):
                    # the number the ledger froze before kickoff, already after any plays-hurt discount: marked so
                    # plays_hurt.apply never discounts it again (its d kept where the ledger recorded one)
                    out[sid][FROZEN] = True
                    if _finite(b.get("plays_hurt")):
                        out[sid]["plays_hurt"] = round(float(b["plays_hurt"]), 4)
    return out



def _champs(mv, pv, nv) -> dict:
    champs = {"this": {}, "next": {}}
    for vals, kind in ((mv, "this"), (pv, "this"), (nv, "next")):
        for sid, e in (vals or {}).items():
            c = champ_of(e)
            if c is not None:
                champs[kind].setdefault(sid, c)
    return champs


def _ranked_pos(models, on) -> list:
    """The positions on whose loaded export has a rank member (rank_member): the ones a build reads ranks for. WR
    counts once its export carries the member, whether or not RB and TE are on."""
    return [p for p in on if p in models and rank_member(models[p])]


def _ecr(ecr_fn, schedule, rep, ranked=("RB", "TE")):
    """The expert-rank history, for the positions that read it (`ranked`; none: None, nothing is loaded)."""
    if not ranked:
        return None
    try:
        if ecr_fn is not None:
            return ecr_fn()
        import ecr_hist
        from sources import CACHE
        return ecr_hist.provider(CACHE, schedule=schedule)
    except Exception as e:  # noqa: BLE001  (then every row takes the rank-free recipe)
        rep.note(f"expert-rank history unavailable: {type(e).__name__}: {e}")
        rep.warn(f"{_names(ranked)} numbers this week use the new model without the experts' weekly rankings: the "
                 f"rankings couldn't be read.")
        return None


def rank_time(now, ecr, live):
    """The time a build reads its expert ranks as of: its own time, or for a live build the later of that and the
    live rank file's fetch (ecr_hist.provider's live_fetched). A build holds every file it fetched; its `now` is
    taken at its start, before the fetch, so without this the build that fetched a new scrape couldn't see it while
    a fast build from its copy could (rankdrift round, 6 Dec 2026). A replay (live False) keeps its own time."""
    f = getattr(ecr, "live_fetched", None) if live else None
    if not f or now is None:
        return now
    t = datetime.fromisoformat(f.replace("Z", "+00:00"))
    n = now.astimezone(timezone.utc) if now.tzinfo else now.replace(tzinfo=timezone.utc)
    return max(n, t)


def rain_cols(pos) -> set:
    """The position's rain flag and the derived inputs made from it: null on next week's rows by design (no_rain),
    so next week's column guard does not read their null share (as with the status columns)."""
    import blend_model as BM
    flags = set(BM.FLAG_ONLY.get(pos, ()))
    return flags | {n for n, spec in (BM.DERIVED_X.get(pos) or {}).items() if spec[0] in flags}


def no_rain(rows, kind) -> list:
    """Rain is this week's game's only (RAIN_KINDS): next week's row and the neutral later-weeks game read no rain
    (a week-ahead rain forecast is noise; reports/research_rain_blend.md section 5), so their rain inputs take the
    training fill. The rows' rain field is set to None IN PLACE; a row without the field is left as it is."""
    import blend_model as BM
    if kind not in RAIN_KINDS:
        for r in rows:
            if r.get(BM.RAIN_X_FLAG) is not None:
                r[BM.RAIN_X_FLAG] = None
    return rows


def _score(rows, models, ecr, champs, now, kinds, rep, week, positions=POSITIONS) -> dict:
    """{kind: {sid: {"m", "x", "pos"} or {"mean", "pos"} (neutral)}} for the positions in `models`; a position whose
    this-week rows trip the input guard is left out (and removed from `models`). now: the ranks' time (rank_time)."""
    out = {k: {} for k in kinds}
    for p in positions:
        m = models.get(p)
        if m is None:
            continue
        for kind in kinds:      # the derived inputs (blend_model.DERIVED_X), before the guards read the rows
            import blend_model as BM
            no_rain(rows.get(kind, {}).get(p) or [], kind)
            BM.derive(rows.get(kind, {}).get(p) or [], p)
        if "this" in kinds:
            this = rows.get("this", {}).get(p) or []
            ok, det = input_guard(m, this, week)
            if det.get("checked"):
                rep.note(f"{p} input guard: {json.dumps(det, default=str)}")
            _pending_note(p, "input guard", det, rep)
            if ok:
                ok, det = column_guard(m, ranked_rows(m, [r for r in this if r.get("sleeper_id")], "this", ecr, now),
                                       week)
                if det.get("checked"):
                    rep.note(f"{p} column guard: {json.dumps(det, default=str)}")
                _pending_note(p, "column guard", det, rep)
            if ok:
                ok, det = event_guard(m, this, week)
                if det.get("checked") or det.get("note") or det.get("tripped"):
                    rep.note(f"{p} event guard: {json.dumps(det, default=str)}")
            if not ok:
                rep.warn(fallback_line([p], "inputs"))
                del models[p]
                continue
        if "next" in kinds and rows.get("next", {}).get(p):
            # next week's rows against the same this-week profile (2022-26 history: next-week rows built point-in-
            # time at every build week from Week 3, no trip but the status columns' nulls, which are by design)
            sdep = status_dependent_cols()
            ok, det = column_guard(m, [r for r in rows["next"][p] if r.get("sleeper_id")], week,
                                   no_null=True if sdep is None else set(sdep) | rain_cols(p))
            if det.get("checked"):
                rep.note(f"{p} column guard (next week): {json.dumps(det, default=str)}")
            _pending_note(p, "column guard (next week)", det, rep)
            if not ok:
                rep.warn(fallback_line([p], "inputs"))
                del models[p]
                continue
        for kind in kinds:
            prs = rows.get(kind, {}).get(p) or []
            sid_of = {str(r.get("pid")): str(r.get("sleeper_id")) for r in prs if r.get("sleeper_id")}
            ch = {} if kind == "neutral" else {pid: champs[kind][s] for pid, s in sid_of.items() if s in champs[kind]}
            tech = []
            res = healthy(m, [r for r in prs if str(r.get("pid")) in sid_of], kind, ch, ecr, now, tech)
            _scorer_lines(p, tech, rep)
            for pid, o in res.items():
                sid = sid_of[pid]
                if kind == "neutral":
                    out["neutral"][sid] = {"mean": o["mean"], "median": o["median"], "pos": p}
                else:
                    out[kind][sid] = {"m": dict(o["_m"]), "x": o["_x"], "pos": p}
    return out


def _pending_note(p, label, det, rep):
    """A log line per snap column a guard didn't judge (too few rows with their last game's snap counts out). No
    page line: those rows are served the missing value (no jump), the honest neutral one, and every other column
    is judged as usual."""
    for c, n, of in det.get("pending_skipped") or ():
        rep.note(f"{p} {label}: {c} not judged this build: {n} of {of} rows wait for their last game's snap "
                 f"counts (fewer than {SNAP_PENDING_MIN} others)")


def _scorer_lines(p, tech, rep):
    """The scorer's technical lines to the log, with one plain page line per kind of fault."""
    for t in tech:
        rep.note(f"{p}: {t}")
        if "ranks off" in t:
            rep.warn(f"{p} numbers this week use the new model without the experts' weekly rankings: the rankings "
                     f"couldn't be matched to players.")
        elif "per-player state" in t:
            rep.warn(f"{p} numbers use the new model without its per-player adjustments this build: the player ids "
                     f"didn't match.")


def _full(U, season, wk, now, locked_teams, mv, pv, nv, sleeper_players, live, on, schedule, rows_fn, ecr_fn,
          rep, summary, fpath, build_id) -> dict:
    """The full build: rows, models and ranks, every member number (the copy a fast build reuses)."""
    models, why = load_models(on, season, wk, rep=rep)
    if not models:          # every export refused: don't pay for the player data (about 95 s, 2 GB, the pickle)
        rep.note("no usable model file: player data not loaded")
        return {"pos": [], "why": why, **{k: {} for k in KINDS}, "exports": {}, "_models": models}
    t = time.time()
    statuses = None
    if live and sleeper_players:
        import matrix as M
        statuses = M.without_statuses(sleeper_players, set(locked_teams or ()))   # kicked off: the pre-game report
    rows = (rows_fn or (lambda: facts_rows(U, season, wk, statuses, now, next_week=bool(nv), keep=fpath,
                                           build_id=build_id, rep=rep)))()
    summary["rows_s"] = round(time.time() - t, 1)
    _mark(rows, U, rep)
    for p in list(models):
        first = (rows.get("this", {}).get(p) or [])[:1]
        if not first:           # no rows for this position: its coverage rule says so later
            continue
        miss = missing_cols(models[p], set(first[0]))
        if miss:
            why[p] = "file_mismatch"
            rep.note(f"{p} not loaded (file_mismatch): {len(miss)} export columns are not in the rows' column list: "
                     f"{miss[:5]}")
            del models[p]
    ecr = _ecr(ecr_fn, schedule, rep, _ranked_pos(models, on))
    t = time.time()
    scored = _score(rows, models, ecr, _champs(mv, pv, nv), rank_time(now, ecr, live), KINDS, rep, wk)
    for p in on:
        if p not in models and p not in why:
            why[p] = "inputs"
    kept = {"pos": [p for p in on if p in models], "why": why, **scored,
            "exports": {p: export_sha(p) for p in on if p in models}}
    summary["score_s"] = round(time.time() - t, 1)
    kept["_models"] = models
    return kept


def _mark(rows, U, rep):
    try:
        mark_snap_pending(rows, U, rep)
    except Exception as e:  # noqa: BLE001  (unmarked: the guards read every row, as before the rule)
        rep.note(f"snap-pending marks not set: {type(e).__name__}: {e}")


def _refresh_fast(U, season, wk, now, locked_teams, mv, pv, sleeper_players, on, kept, fpath, schedule, ecr_fn,
                  fast_fn, rep, summary):
    """A fast build: this week's rows rebuilt from the full build's saved state with today's statuses and scored
    (fresh ranks, today's champion), replacing the copy's this-week and neutral members. On failure the copy's
    members stay (re-finished with today's champion), with a page line. Returns (models, why)."""
    t = time.time()
    models, why = load_models([p for p in on if p in kept["pos"]], season, wk, rep=rep)
    if not models:      # the full build used no export (or this one refuses them all): apply's fallback lines say so
        summary["fast_rows"] = False
        return models, why
    try:
        if fast_fn is not None:
            rows = fast_fn()
        else:
            import matrix as M
            st = load_fast_state(fpath, season, wk, kept.get("saved_at"))    # its age: the copy's 30 h flag
            rep.note(f"fast-build state: full build {st['build_id']}, facts {st['stamps'].get(season)}, loaded "
                     f"{time.time() - t:.1f} s")
            statuses = M.without_statuses(sleeper_players or {}, set(locked_teams or ()))
            rows = fast_rows(U, season, wk, statuses, now, st)
            del st
        _mark(rows, U, rep)
        for p in list(models):
            first = (rows.get("this", {}).get(p) or [])[:1]
            miss = missing_cols(models[p], set(first[0])) if first else []
            if miss:
                raise Unavailable(f"{p}: rebuilt rows lack {len(miss)} export columns, e.g. {miss[:5]}", "no_rows")
        ecr = _ecr(ecr_fn, schedule, rep, _ranked_pos(models, on))
        scored = _score(rows, models, ecr, _champs(mv, pv, {}), rank_time(now, ecr, True), ("this", "neutral"), rep,
                        wk)
        for kind in ("this", "neutral"):
            keep_other = {s: v for s, v in kept[kind].items() if v.get("pos") not in models}
            kept[kind] = {**keep_other, **scored[kind]}
        for p in on:
            if p in kept["pos"] and p not in models and p not in why:
                why[p] = "inputs"
        summary["fast_rows"] = True
    except Exception as e:  # noqa: BLE001
        rep.note(f"fast rebuild failed, members re-finished: {type(e).__name__}: {e}")
        rep.warn(f"Team news since the full build of {kept['_saved_sast']} SAST reaches {_names(on)} numbers only in "
                 f"part this build: the saved player data couldn't be reused.")
        summary["fast_rows"] = False
    summary["fast_s"] = round(time.time() - t, 1)
    return models, why


def _write_copy(path: Path, season, wk, build_id, kept) -> None:
    try:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"season": season, "week": wk, "saved_at": build_id, **kept},
                                  separators=(",", ":"), default=str))
        os.replace(tmp, path)
    except Exception:  # noqa: BLE001  (a fast build then says it has no copy)
        pass


def _read_copy(path, season, wk, now):
    """(the last full build's copy, None) or (None, REASON code)."""
    try:
        kept = json.loads(Path(path).read_text())
        saved = datetime.fromisoformat(kept["saved_at"].replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return None, "no_copy"
    if (kept.get("season"), kept.get("week")) != (season, wk):
        return None, "no_copy"
    stale = [p for p in kept.get("pos", []) if kept.get("exports", {}).get(p) != export_sha(p)]
    if any(not export_present(p) for p in stale):     # the private assets weren't fetched (scripts/assets.py)
        return None, "assets_missing"
    if stale:
        return None, "copy_changed"
    kept["_stale"] = now is not None and now - saved > CACHE_STALE
    from sources import sast
    kept["_saved_sast"] = sast(saved)
    return kept, None


def _iso(t) -> str:
    t = t or datetime.now(timezone.utc)
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
