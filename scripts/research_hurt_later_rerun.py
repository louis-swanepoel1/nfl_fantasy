"""Retired 5 Dec 2026: expert ranks removed (owner; reports/remove_expert_ranks.md). The rank inputs this script
measured are no longer in own_model or keepers; kept as the record, it may measure nothing now.

Hurt in the game just played, later weeks: the rerun on a point-in-time level (3 Dec 2026;
research, offline; nothing here is read by a build). Report: reports/research_hurt_later_rerun.md.

WHY. The first run (branch hurtlater-round, scripts/research_hurt_later.py) priced each case at the
level of the origin week's row: own_model on week W's inputs. That row carries week W's expert
ranks (scraped Tuesday to Sunday of week W) and week W's injury report, which both already know
how the injury was ruled. A Monday board has neither.

NAMED BEFORE ANY RUN (nothing below was changed after seeing a result)
  LEVEL (primary) "pit": the row a board built the day after the game he left would have had.
      - expert ranks: the latest scrape dated no later than the day after his team's previous game
        (and within ecr_hist.MAX_AGE of week W's game, as the live lookup measures age), for him
        and for the backs his backfield share is computed over;
      - no week-W injury report. In its place the statuses left over from the game: the case
        himself (and every other stand-in case that week, QBs included) Out; a player listed Out
        or Doubtful for his team's previous game who did not play it, still Out; nobody else listed;
      - depth chart: the latest one dated no later than that day (weekly charts: week W - 1's);
      - the model is fitted on the standard rows before (season, W), as a live build fits it.
      Left as they are and stated: week W+1's closing line (next week's game), the reserve lists
      read from earlier weeks' rosters (already point-in-time), and the choice of cases itself (the
      1 Dec stand-in needs week W's report to say he was hurt and where).
  RULE (primary, one): the hurt family's curve for EVERY injury; later weeks = level x the family's
      chance of being back x one constant k. k = points scored / (level x chance) over the later
      weeks of the stand-in cases of the seasons before the test season (2020 included, on the
      curve fitted on 2020). Against today's rule: concussions the family, every other injury the
      Out curve joined to this week's chance (returns.week_only_curve). Unit: mean of weeks W+1..17
      a player-week; rolling origin by season 2021-26; identical rows; paired SE clustered by
      team-game; the no-change control must be exactly 0. Judged by protocol.verdict on absolute
      error (the house objective) with no sound-path reason given; squared error reported beside it.
      Views: all, ex-TE, TE, concussion, other.
  DIAGNOSTICS (reported, never a candidate)
      D1 "ranks":   the first run's row with only the ranks re-dated (how much of the move is ranks)
      D2 "rebuilt": the origin row rebuilt today with the real week-W report (the cached rows the
                    first run read differ from a rebuild; this separates that drift from the leak)
      D3 the primary rule on the first run's level "old" (what the leaky harness says of this rule)
      D4 the family without the constant, on "pit" (curve and constant apart)
      D5 (`dlv`, the second check; named after the primary was scored, before it was run) the
         delivery factor for RB/WR/TE, scored / published by weeks ahead, on the level and the
         population of a Monday board against the fit's (week W's ranks and final report), all
         rows and the returner cell

    HURT2=dir RET_CACHE=dir DELIVERY_CACHE=dir python scripts/research_hurt_later_rerun.py build --seasons 2020,2021
    ... python scripts/research_hurt_later_rerun.py score [--out reports/research_hurt_later_rerun.json]
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import statistics
import sys
import time
from bisect import bisect_right
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import later_weeks as LW  # noqa: E402
import protocol as P  # noqa: E402
import returns as R  # noqa: E402
import returns_fit as RF  # noqa: E402
from sources import CACHE  # noqa: E402
from stats import game_cluster, paired_diff  # noqa: E402

SKILL = ("RB", "WR", "TE")
OWN = Path(os.environ.get("HURT2") or CACHE)
DROWS = Path(os.environ.get("DELIVERY_CACHE") or CACHE) / "research_delivery_rows.json.gz"
LEVELS = ("old", "ranks", "rebuilt", "pit")
SERVED_TODAY = ("concussion",)
LAST = 17


# ---------------------------------------------------------------------------
# build: the levels (numpy)
# ---------------------------------------------------------------------------
def prev_days(schedule) -> dict:
    """{(season, team, week): (the date of his team's previous game, the date of this one)}."""
    by = defaultdict(dict)
    for g in schedule:
        if g.get("game_type", "REG") != "REG":
            continue
        for t in (g["home_team"], g["away_team"]):
            by[(int(g["season"]), t)][int(g["week"])] = g["gameday"]
    out = {}
    for (s, t), wk in by.items():
        ws = sorted(wk)
        for a, b in zip(ws, ws[1:]):
            out[(s, t, b)] = (wk[a], wk[b])
    return out


def scrape_asof(src, kind: str, pos: str, cut: str, gameday: str) -> str | None:
    """The latest scrape dated no later than `cut`, if within MAX_AGE days of the game (the age the
    live lookup measures: ecr_hist.ECR.scrape against his game's date)."""
    import ecr_hist
    ds = src.dates.get(kind, {}).get(pos) or []
    i = bisect_right(ds, cut)
    if not i:
        return None
    d = ds[i - 1]
    if (date.fromisoformat(gameday) - date.fromisoformat(d)) > timedelta(days=ecr_hist.MAX_AGE[kind]):
        return None
    return d


def ecr_asof(src, key, pos: str, season: int, cut: str, gameday: str, games: float) -> dict:
    """ecr_hist.ECR.features with the scrape capped at `cut` (the same fields, the same formulas)."""
    import ecr_hist
    cap = ecr_hist.CAP.get(pos, 60)
    out = dict.fromkeys(ecr_hist.FIELDS)
    for kind in ("wk", "ros"):
        d = scrape_asof(src, kind, pos, cut, gameday)
        if d:
            r = src.ranks[kind][pos][d].get(key) if key else None
            lr = math.log(min(r or cap, cap))
            out.update({f"ecr_{kind}_l": lr, f"ecr_{kind}_l2": lr * lr, f"ecr_{kind}_inv": math.exp(-lr),
                        f"ecr_{kind}_na": 0.0 if r else 1.0})
    pre = src.pre.get(season)
    if pre and pre["date"] <= cut and pos in pre:
        r = pre[pos].get(key) if key else None
        out["ecr_pre_l"] = math.log(min(r or cap, cap))
        out["ecr_pre_na"] = 0.0 if r else 1.0
        out["ecr_pre_fade"] = out["ecr_pre_l"] / (1.0 + games / 4.0)
    return out


def redate(rows: list[dict], src, days: dict) -> list[dict]:
    """Copies of one week's rows with the expert ranks as of the day after each team's previous
    game, and the backfield share recomputed on them."""
    import own_model as OM
    out = []
    for r in rows:
        r = dict(r)
        if r.get("pos") in SKILL:
            pd = days.get((r["season"], r["team"], r["week"]))
            if pd:
                cut = (date.fromisoformat(pd[0]) + timedelta(days=1)).isoformat()
                f = ecr_asof(src, r.get("sleeper_id"), r["pos"], r["season"], cut, pd[1], OM._num(r.get("om_g")))
            else:
                f = dict.fromkeys(OM._ECR)
            r.update({k: f.get(k) for k in OM._ECR})
        out.append(r)
    if hasattr(OM, "add_backfield"):   # retired 5 Dec 2026 (expert ranks removed)
        OM.add_backfield(out)
    return out


def leftover_report(inj: list[dict], pw: list[dict], days: dict, s: int, w: int, hurt: set, weeks_of: dict) -> list[dict]:
    """The season's report rows with week w's replaced by the statuses left over from the last
    game: the stand-in cases Out; a player Out or Doubtful for his team's previous game who did
    not play it, still Out."""
    played = {(r["player_id"], int(r["week"])) for r in pw}
    prev = {t: max((x for x in ws if x < w), default=None) for t, ws in weeks_of.items()}
    keep, add, seen = [], [], set()
    wk_type = type(inj[0]["week"]) if inj else int
    for r in inj:
        rw = int(r["week"])
        if rw == w:
            if r["gsis_id"] in hurt and r["gsis_id"] not in seen:
                seen.add(r["gsis_id"])
                add.append({**r, "report_status": "Out", "practice_status": ""})
            continue
        keep.append(r)
        if (rw == prev.get(r["team"]) and r.get("report_status") in ("Out", "Doubtful")
                and (r["gsis_id"], rw) not in played and r["gsis_id"] not in seen):
            seen.add(r["gsis_id"])
            add.append({**r, "week": wk_type(w), "report_status": "Out", "practice_status": ""})
    return keep + add


class LagDepth:
    """features.DepthCharts read as of the day after the player's team's previous game."""

    def __init__(self, real, team_of: dict, days: dict, s: int):
        self.real, self.team_of, self.days, self.s = real, team_of, days, s

    def rank(self, gsis, week, kickoff):
        pd = self.days.get((self.s, self.team_of.get(gsis), week))
        if not pd:
            return self.real.rank(gsis, week, kickoff)
        cut = datetime.fromisoformat(pd[0]).replace(tzinfo=timezone.utc) + timedelta(days=2)
        return self.real.rank(gsis, week - 1, min(cut, kickoff))


def build(seasons: list[int], everyone: bool = False) -> None:
    """everyone: every RB/WR/TE row of every origin week, levels "rebuilt" and "pit" only (the delivery
    factor's leak check, `dlv`); else the stand-in cases with all four levels."""
    import numpy as np
    import calibrate as C
    import matrix as MX
    import own_model as OM
    import own_model_eval as E
    import qb_context
    import research_delivery as RD
    import research_later_weeks as RL

    t0 = time.time()
    L = RF.Loader()
    src = RD.source(L)
    U = MX.Universe(RF.CacheOnly(), P.CURRENT, RF.league())
    days = prev_days(L.schedule)
    ecr = OM.ecr_source() if hasattr(OM, "ecr_source") else False   # retired 5 Dec 2026
    rows = E.augmented_rows(print)
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    ids = E.sleeper_to_gsis()
    key = [(r.get("gsis") or ids.get(r.get("sleeper_id") or "")) if r["pos"] != "DEF" else None for r in D.rows]
    at = {(r["season"], r["week"], key[i]): i for i, r in enumerate(D.rows) if key[i]}
    hurt_all = RF.hurt_select(RF.hurt_all_rows())
    drows = {(d["s"], d["w0"], d["key"]): d for d in json.loads(gzip.decompress(DROWS.read_bytes())) if d["pos"] in SKILL}
    print(f"loaded ({time.time() - t0:.0f}s)", flush=True)

    def predict(use, X, row, pos):
        raw = np.maximum(use["beta"][0] + ((X - use["mu"]) / use["sd"]) @ use["beta"][1:], 0.0)
        med = raw.copy()
        if use["offsets"]:
            b = np.searchsorted(np.array(OM.CALIB_EDGES, float), raw, side="right")
            off = np.array([use["offsets"].get(int(x), 0.0) for x in b])
            med = np.where(off != 0, np.maximum(raw + off, 0.0), raw)
        mean = raw.copy()
        if E.LAYER and pos in OM.QB_LAYER_POS:
            import qb_quality as Q
            prm = OM.layer_params()
            for j in range(len(med)):
                k = Q.qb_upgrade_adj(pos, float(med[j]), row, prm)[0]
                mean[j] *= k
        return mean

    def level(row, fm, ctx, s, w0, pos, g, team, last, allowed, imp_next, wind_avg):
        """research_delivery.build's three numbers for one row: this week, a neutral game, next week."""
        need = [n for n in OM.FEATURES[pos] if n in OM.NEEDS]
        have = all(row.get(n) is not None for n in need)
        use = fm["full"] if (not need or have) and fm["full"] else fm["rest"]
        if use is None:
            return None
        names = use["names"]
        clean = OM.clean_row(row)
        x0 = np.array([OM.value(clean, n) for n in names], float)
        sp = {"player_id": "gsis:" + g, "gsis_id": g, "full_name": row.get("name") or g, "position": pos, "team": team}
        prof = ctx.profile("gsis:" + g, sp)
        if not prof or prof["team"] != team:
            return None
        X = [x0, np.array(OM.vector(LW.neutral_row(row), names), float)]
        nxt = (team, w0 + 1) in ctx.cur.games and w0 + 1 <= last
        if nxt:
            w = w0 + 1
            v0, v1 = (ctx.skill_week(prof, w0) or {}).get("exp_pts"), (ctx.skill_week(prof, w) or {}).get("exp_pts")
            vol_row = float(OM.value(clean, "vol"))
            imp0 = float(OM.value(clean, "implied")) or 22.0
            snap4 = float(OM.value(clean, "snap4"))
            spread, total, _ = ctx.cur.lines(team, w)
            imp = (total or 44) / 2 + (spread or 0) / 2
            dome = src.roof.get((s, w, team), False)
            wa, ca = (0.0, 0.0) if dome else wind_avg
            rest = src.rest.get((s, w, team))
            vw = vol_row * (v1 / v0) if v0 and v1 is not None else (v1 or 0.0)
            ov = RL.game_inputs(x0, names, vw, vol_row, imp0, snap4, imp, spread or 0.0, total or 44.0,
                                allowed.get((ctx.cur.games[(team, w)]["opp"], pos), 1.0), imp_next, wa, ca,
                                1.0 if rest is not None and rest < 6 else 0.0)
            xw = x0.copy()
            for n, v in ov.items():
                xw[names.index(n)] = v
            X.append(xw)
        mean = predict(use, np.vstack(X), row, pos)
        return {"L": float(mean[0]), "neutral": float(mean[1]), "N": float(mean[2]) if nxt else None,
                "ranks": bool(need and have and fm["full"])}

    out, check = [], {"n": 0, "max_abs": 0.0, "over_1e6": 0}
    for s in seasons:
        last = min(LAST, C.LAST_WEEK.get(s, 18))
        insample = s == P.FIRST_SEASON
        fits0 = {}
        real_inj, real_inj_l = U.raw[s]["injuries"], L.raw[s]["injuries"]
        weeks_of = defaultdict(set)
        for (ss, t, w), _ in days.items():
            if ss == s:
                weeks_of[t].add(w)
        for g in L.schedule:   # week 1 too (prev_days starts at each team's second game)
            if int(g["season"]) == s and g.get("game_type", "REG") == "REG":
                weeks_of[g["home_team"]].add(int(g["week"]))
                weeks_of[g["away_team"]].add(int(g["week"]))
        by_week = defaultdict(list)
        for r in hurt_all:
            if r["season"] == s and r["week"] <= 17:
                by_week[r["week"]].append(r)
        for w0 in (range(2, last) if everyone else sorted(by_week)):
            cached_week = [D.rows[i] for i in np.where((D.season == s) & (D.week == w0))[0]]
            if everyone:
                cases = [{"gsis": key[at[(s, w0, k)]], "pos": r["pos"], "team": r["team"]} for r in cached_week
                         for k in [r.get("gsis") or ids.get(r.get("sleeper_id") or "")] if r["pos"] in SKILL and (s, w0, k) in at]
            else:
                cases = [r for r in by_week[w0] if r["pos"] in SKILL and (s, w0, r["gsis"]) in at]
            if not cases or w0 >= last + 1:
                continue
            hurt = {r["gsis"] for r in by_week[w0]}
            team_of = {}
            for r in U.raw[s]["player_weeks"]:
                if int(r["week"]) < w0:
                    team_of[r["player_id"]] = r["team"]   # rows are in week order within a player
            fm = {}
            for pos in {r["pos"] for r in cases}:
                if insample:
                    if pos not in fits0:
                        fits0[pos] = RD.fit_models(D, cols, s, w0, pos, True)
                    fm[pos] = fits0[pos]
                else:
                    fm[pos] = RD.fit_models(D, cols, s, w0, pos)
            k_out = (D.season < s) & np.isin(D.pos, SKILL) & (cols.col("dome") == 0)
            if not k_out.any():
                k_out = (D.season == s) & np.isin(D.pos, SKILL) & (cols.col("dome") == 0)
            wind_avg = (float(cols.col("wind")[k_out].mean()), float(cols.col("cold")[k_out].mean()))

            def state(patched: bool):
                """(rows by gsis, the volume model's Ctx) with the real report or the left-over one."""
                inj = leftover_report(real_inj, U.raw[s]["player_weeks"], days, s, w0, hurt, weeks_of) if patched else real_inj
                U.raw[s]["injuries"], L.raw[s]["injuries"] = inj, (
                    leftover_report(real_inj_l, L.raw[s]["player_weeks"], days, s, w0, hurt, weeks_of) if patched else real_inj_l)
                real_depth = U.depth(s)
                qb_context._CACHE.clear()
                try:
                    if patched:
                        U._depth[s] = LagDepth(real_depth, team_of, days, s)
                    wr = MX.week_rows(U, s, w0)
                    ctx = src.ctx(s, w0)
                    al = MX.opp_allowed(ctx.cur, src.scoring, w0)
                    vals = [(to or 44) / 2 + (sp or 0) / 2 for (team, wk) in ctx.cur.games if wk == w0 + 1
                            for sp, to, _ in [ctx.cur.lines(team, w0 + 1)]]
                    return wr, ctx, al, (statistics.mean(vals) if vals else 22.0)
                finally:
                    U._depth[s] = real_depth
                    U.raw[s]["injuries"], L.raw[s]["injuries"] = real_inj, real_inj_l
                    qb_context._CACHE.clear()

            wr_real, ctx_real, al_real, imp_real = state(False)
            wr_pit, ctx_pit, al_pit, imp_pit = state(True)
            sets = {"old": {r.get("gsis") or ids.get(r.get("sleeper_id") or ""): r for r in cached_week},
                    "ranks": {r.get("gsis") or ids.get(r.get("sleeper_id") or ""): r for r in redate(cached_week, ecr, days)},
                    "rebuilt": {r.get("gsis"): r for r in wr_real},
                    "pit": {r.get("gsis"): r for r in redate(wr_pit, ecr, days)}}
            for r in cases:
                g, pos, team = r["gsis"], r["pos"], r["team"]
                pd = days.get((s, team, w0))
                if not pd:
                    continue
                cut = (date.fromisoformat(pd[0]) + timedelta(days=1)).isoformat()
                rec = {"s": s, "w0": w0, "key": g, "pos": pos, "team": team, "cut": cut, "gameday": pd[1],
                       "scrape_old": {k: ecr.scrape(k, pos, pd[1]) if ecr else None for k in ("wk", "ros")},
                       "scrape_pit": {k: scrape_asof(ecr, k, pos, cut, pd[1]) if ecr else None for k in ("wk", "ros")},
                       "levels": {}}
                for name in (LEVELS[2:] if everyone else LEVELS):
                    row = sets[name].get(g)
                    if not row or row.get("team") != team or row.get("pos") != pos:
                        continue
                    pit = name == "pit"
                    lv = level(row, fm[pos], ctx_pit if pit else ctx_real, s, w0, pos, g, team, last,
                               al_pit if pit else al_real, imp_pit if pit else imp_real, wind_avg)
                    if lv:
                        lv.update(status=row.get("status"), depth=row.get("depth_rank"), wk=row.get("ecr_wk_l"),
                                  ros=row.get("ecr_ros_l"), vol=row.get("vol"), pp=row.get("p_play"))
                        rec["levels"][name] = lv
                dr = drows.get((s, w0, g))
                if dr and "old" in rec["levels"]:    # the harness control: the first run's level, reproduced
                    o = rec["levels"]["old"]
                    for a, b in ((o["L"], dr["L"]), (o["neutral"], dr["neutral"]), (o["N"], dr.get("N"))):
                        if a is not None and b is not None:
                            check["n"] += 1
                            check["max_abs"] = max(check["max_abs"], abs(a - b))
                            check["over_1e6"] += abs(a - b) > 1e-6
                out.append(rec)
            print(f"{s} W{w0}: {len(out)} cases ({time.time() - t0:.0f}s) control {check}", flush=True)
    import ecr_hist
    tag = "_".join(str(x) for x in seasons)
    (OWN / f"hurt2_{'dlv' if everyone else 'levels'}_{tag}.json").write_text(json.dumps({"rows": out, "check": check, "max_age": ecr_hist.MAX_AGE}))


# ---------------------------------------------------------------------------
# score (stdlib)
# ---------------------------------------------------------------------------
def load_levels() -> tuple[dict, dict]:
    rows, check = {}, {"n": 0, "max_abs": 0.0, "over_1e6": 0}
    for p in sorted(OWN.glob("hurt2_levels_*.json")):
        got = json.loads(p.read_text())
        for r in got["rows"]:
            rows[(r["s"], r["w0"], r["key"])] = r
        check["n"] += got["check"]["n"]
        check["over_1e6"] += got["check"]["over_1e6"]
        check["max_abs"] = max(check["max_abs"], got["check"]["max_abs"])
    return rows, check


def published(lv: dict, w0: int, weeks: list[int]) -> list[float]:
    """The board's number for each week (research_delivery.Cells): this week the mean, next week our
    model on that game, later weeks later_weeks.later_value."""
    later = LW.later_value(lv.get("N"), lv["neutral"], lv["L"])
    nxt = lv["N"] if lv.get("N") is not None else later
    return [lv["L"] if w == w0 else nxt if w - w0 == 1 else later for w in weeks]


def per_game(curve: list[float], n: int) -> list[float]:
    return [curve[min(i, len(curve) - 1)] for i in range(n)]


def records() -> list[dict]:
    """One record per stand-in case with all four levels: what he scored in the later weeks, and
    per level the level, today's rule, the family, and the sums the constant is fitted on."""
    levels, _ = load_levels()
    drows = {(d["s"], d["w0"], d["key"]): d for d in json.loads(gzip.decompress(DROWS.read_bytes())) if d["pos"] in SKILL}
    main_rows, _ = RF.all_rows()
    fit_rows = RF.hurt_select(RF.hurt_all_rows())
    out = []
    for s in range(RF.FIRST_SEASON, RF.CURRENT + 1):
        fs = max(s, RF.FIRST_SEASON + 1)        # 2020 trains the constant only, on the curve fitted on 2020
        hm, om = RF.season_model(fit_rows, fs), RF.season_model(main_rows, fs)
        for r in fit_rows:
            if r["season"] != s or r["pos"] not in SKILL or r["week"] > LAST:
                continue
            k = (s, r["week"], r["gsis"])
            dr, lv = drows.get(k), levels.get(k)
            if not dr or not lv or dr["team"] != r["team"] or len(dr["weeks"]) < 2 or any(n not in lv["levels"] for n in LEVELS):
                continue
            n = len(dr["weeks"])
            c_h, c_o = hm.curve(RF.hurt_state(r)), om.curve(RF.today_state(r))
            base = c_h if r["body"] in SERVED_TODAY else R.week_only_curve(c_h[0], c_o)
            sh_b, sh_f = per_game(base, n), per_game(c_h, n)
            rec = {"season": s, "week": r["week"], "gsis": r["gsis"], "name": r["name"], "pos": r["pos"], "team": r["team"],
                   "body": r["body"], "listed": r["listed"], "cluster": game_cluster(s, r["week"], r["team"], r.get("opp")),
                   "actual": statistics.mean(dr["act"][1:]), "sum_act": sum(dr["act"][1:]), "lv": {},
                   "cut": lv["cut"], "scrape_old": lv["scrape_old"], "scrape_pit": lv["scrape_pit"],
                   "status_old": lv["levels"]["old"].get("status"), "ranks_used": {m: lv["levels"][m]["ranks"] for m in LEVELS},
                   "wk_moved": lv["levels"]["old"].get("wk") != lv["levels"]["pit"].get("wk"),
                   "depth_moved": lv["levels"]["rebuilt"].get("depth") != lv["levels"]["pit"].get("depth")}
            for m in LEVELS:
                pub = published(lv["levels"][m], r["week"], dr["weeks"])
                fam = [pub[i] * sh_f[i] for i in range(1, n)]
                rec["lv"][m] = {"level": statistics.mean(pub[1:]), "base": statistics.mean(pub[i] * sh_b[i] for i in range(1, n)),
                                "fam": statistics.mean(fam), "sum_fam": sum(fam)}
            out.append(rec)
    return out


def constants(recs: list[dict], m: str) -> dict:
    """k per test season: scored / (level x family chance) over the later weeks of earlier seasons' cases."""
    out = {}
    for s in RF.ZERO_SEASONS:
        prior = [x for x in recs if x["season"] < s]
        b = sum(x["lv"][m]["sum_fam"] for x in prior)
        out[s] = sum(x["sum_act"] for x in prior) / b if b else 1.0
    return out


def compare(sub: list[dict], new, base, squared: bool = False) -> dict:
    """protocol.verdict's input (per season) and its reading, plus the every-row pooled comparison."""
    per = {}
    for s in RF.ZERO_SEASONS:
        ss = [x for x in sub if x["season"] == s]
        if len(ss) < 2:
            continue
        d = paired_diff([base(x) - x["actual"] for x in ss], [new(x) - x["actual"] for x in ss], [x["cluster"] for x in ss], squared)
        per[s] = {"gain": d["mean"], "se": d["se"], "z": d["z"], "n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"],
                  "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}
    if not per:
        return {"n": len(sub)}
    old, nw, cl = [base(x) - x["actual"] for x in sub], [new(x) - x["actual"] for x in sub], [x["cluster"] for x in sub]
    d = paired_diff(old, nw, cl, squared)
    ctl = paired_diff(old, old, cl, squared)
    v = P.verdict(per, None, None)
    root = math.sqrt if squared else (lambda t: t)
    cur = per.get(P.CURRENT) or {}
    r2 = lambda t, k=2: None if t is None else round(t, k)  # noqa: E731
    return {"n": len(sub), "err_today": round(root(d["loss_a"]), 3), "err_new": round(root(d["loss_b"]), 3),
            "rows_pct": r2(100 * d["mean"] / d["loss_a"]) if d["loss_a"] else None, "rows_z": r2(d["z"]),
            "pooled_pct": r2(100 * v["pooled"]["pct"]) if v["pooled"].get("pct") is not None else None,
            "pooled_z": r2(v["pooled"].get("z")), "wins_or_ties": f"{v['wins_or_ties']} of {len(per)}",
            "seasons": {s: [r2(100 * p["pct"]) if p["pct"] is not None else None, r2(P._z(p)), p["n"]] for s, p in per.items()},
            "pct_2026": r2(100 * cur["pct"]) if cur.get("pct") is not None else None, "z_2026": r2(P._z(cur)) if cur else None,
            "bias_today": round(statistics.mean(old), 2), "bias_new": round(statistics.mean(nw), 2),
            "verdict": {"adopt": v["adopt"], "path": v["path"], "two_se_fails": v["two_se"], "small_win_fails": v["small_win"],
                        "sound_fails_besides_the_reason": [x for x in v["reasons"] if "reason" not in x], "watch": v["watch"]},
            "control": ctl["mean"]}


VIEWS = (("all", lambda x: True), ("ex-TE", lambda x: x["pos"] != "TE"), ("TE", lambda x: x["pos"] == "TE"),
         ("concussion", lambda x: x["body"] in SERVED_TODAY), ("other", lambda x: x["body"] not in SERVED_TODAY),
         ("RB", lambda x: x["pos"] == "RB"), ("WR", lambda x: x["pos"] == "WR"))


def table(test: list[dict], new, base) -> dict:
    return {name: {"abs": compare([x for x in test if f(x)], new, base), "sq": compare([x for x in test if f(x)], new, base, True)}
            for name, f in VIEWS}


def score(out: str | None) -> None:
    recs = records()
    _, check = load_levels()
    test = [x for x in recs if x["season"] in RF.ZERO_SEASONS]
    ks = {m: constants(recs, m) for m in LEVELS}
    res = {"rows": len(test), "training_rows_2020": len(recs) - len(test), "old_level_control": check,
           "k": {m: {s: round(v, 3) for s, v in ks[m].items()} for m in LEVELS},
           "k_all_seasons": {m: round(sum(x["sum_act"] for x in recs) / sum(x["lv"][m]["sum_fam"] for x in recs), 3) for m in LEVELS},
           "scored": round(statistics.mean(x["actual"] for x in test), 2),
           "level": {m: round(statistics.mean(x["lv"][m]["level"] for x in test), 2) for m in LEVELS},
           "level_by_listing": {lst: {"n": sum(1 for x in test if x["listed"] == lst),
                                      **{m: round(statistics.mean(x["lv"][m]["level"] for x in test if x["listed"] == lst), 2) for m in LEVELS},
                                      "scored": round(statistics.mean(x["actual"] for x in test if x["listed"] == lst), 2)}
                                for lst in sorted({x["listed"] for x in test})}}
    later = lambda x, k: (x["scrape_old"][k] or "") > x["cut"]  # noqa: E731
    res["leak_audit_rows"] = {
        "rows": len(test),
        "weekly_rank_scrape_after_the_cut": sum(1 for x in test if later(x, "wk")),
        "ros_rank_scrape_after_the_cut": sum(1 for x in test if later(x, "ros")),
        "either": sum(1 for x in test if later(x, "wk") or later(x, "ros")),
        "old_row_used_the_rank_inputs": sum(1 for x in test if x["ranks_used"]["old"]),
        "pit_row_used_the_rank_inputs": sum(1 for x in test if x["ranks_used"]["pit"]),
        "weekly_rank_input_changed": sum(1 for x in test if x["wk_moved"]),
        "old_row_status_from_week_W_report": {str(k): sum(1 for x in test if x["status_old"] == k)
                                              for k in sorted({str(x["status_old"]) for x in test})},
        "depth_rank_changed": sum(1 for x in test if x["depth_moved"])}
    res["leak_audit_rows"]["old_row_status_from_week_W_report"] = {
        k: sum(1 for x in test if str(x["status_old"]) == k) for k in sorted({str(x["status_old"]) for x in test})}

    def rule(m, kind):
        if kind == "base":
            return lambda x: x["lv"][m]["base"]
        if kind == "fam":
            return lambda x: x["lv"][m]["fam"]
        return lambda x: x["lv"][m]["fam"] * ks[m][x["season"]]
    res["PRIMARY_pit_family_x_k"] = table(test, rule("pit", "fam_k"), rule("pit", "base"))
    res["D1_ranks_only_level"] = table(test, rule("ranks", "fam_k"), rule("ranks", "base"))
    res["D2_rebuilt_level"] = table(test, rule("rebuilt", "fam_k"), rule("rebuilt", "base"))
    res["D3_old_level"] = table(test, rule("old", "fam_k"), rule("old", "base"))
    res["D4_pit_family_no_constant"] = table(test, rule("pit", "fam"), rule("pit", "base"))
    res["continuity_first_run_old_level_family_no_constant"] = table(test, rule("old", "fam"), rule("old", "base"))
    if out:
        Path(out).write_text(json.dumps(res, indent=1))
    print("rows", res["rows"], "+2020", res["training_rows_2020"], "scored", res["scored"], "level", res["level"])
    print("k", res["k"], "all", res["k_all_seasons"])
    print("control (old level vs the first run's rows)", check)
    print("leak", json.dumps(res["leak_audit_rows"]))
    print("by listing", json.dumps(res["level_by_listing"]))
    for name in ("PRIMARY_pit_family_x_k", "D1_ranks_only_level", "D2_rebuilt_level", "D3_old_level", "D4_pit_family_no_constant",
                 "continuity_first_run_old_level_family_no_constant"):
        print(name)
        for v, t in res[name].items():
            for m in ("abs", "sq"):
                c = t[m]
                if "verdict" not in c:
                    continue
                print(f"  {v:10} {m:3} n {c['n']:4} {c['err_today']:.3f}->{c['err_new']:.3f} rows {c['rows_pct']:+6.2f}% z {c['rows_z']:+5.2f} | "
                      f"pooled {c['pooled_pct']:+6.2f}% z {c['pooled_z']:+5.2f} | {c['wins_or_ties']} | 2026 {c['pct_2026']:+6.2f}% z {c['z_2026']:+5.2f} | "
                      f"bias {c['bias_today']:+.2f}->{c['bias_new']:+.2f} | {c['verdict']['path'] or 'no'}"
                      f" sound-nums-fail {len(c['verdict']['sound_fails_besides_the_reason'])} ctl {c['control']}")


def dlv_score(out: str | None) -> None:
    """The delivery factor's leak check (RB/WR/TE): scored / published by weeks ahead, on the level
    and the population a Monday board has, against the fit's (week W's ranks and final report)."""
    import delivery as DL
    lv = {}
    for p in sorted(OWN.glob("hurt2_dlv_*.json")):
        for r in json.loads(p.read_text())["rows"]:
            lv[(r["s"], r["w0"], r["key"])] = r["levels"]
    absent = ("Out", "Doubtful", "IR")
    sums = defaultdict(lambda: [[0.0, 0.0, 0] for _ in range(6)])
    n = 0
    drows = [d for d in json.loads(gzip.decompress(DROWS.read_bytes())) if d["pos"] in SKILL]
    back = {(d["s"], d["key"], w) for d in drows if d.get("back") == 1.0 for w in d["weeks"][:DL.RETURN_GAMES]}
    for d in drows:
        ret = (d["s"], d["key"], d["w0"]) in back      # research_delivery.Cells' returner
        got = lv.get((d["s"], d["w0"], d["key"]))
        if not got or "pit" not in got or "rebuilt" not in got:
            continue
        n += 1
        pp = d.get("p_play")
        fit_pop = (d["L"] >= DL.MIN_LEVEL and (1.0 if pp is None else pp) >= DL.MIN_P_PLAY and not (
            d.get("listed") in absent or (d.get("state") or {}).get("status") in absent or d.get("placed")))
        pit = got["pit"]
        ppm = pit.get("pp")
        mon_pop = pit["L"] >= DL.MIN_LEVEL and (1.0 if ppm is None else ppm) >= DL.MIN_P_PLAY and not (
            str(pit.get("status") or "").startswith(("Out", "Doubtful", "IR")))
        pubs = {"first_run": published(d, d["w0"], d["weeks"]), "rebuilt": published(got["rebuilt"], d["w0"], d["weeks"]),
                "pit": published(pit, d["w0"], d["weeks"])}
        for name, pop, pub in (("fit: week-W report population, first run's level", fit_pop, pubs["first_run"]),
                               ("same population, level rebuilt today", fit_pop, pubs["rebuilt"]),
                               ("same population, Monday level", fit_pop, pubs["pit"]),
                               ("Monday population, Monday level", mon_pop, pubs["pit"]),
                               ("Monday population only (level rebuilt today)", mon_pop, pubs["rebuilt"])):
            if not pop:
                continue
            for i, w in enumerate(d["weeks"]):
                h = w - d["w0"]
                if 1 <= h <= 5:
                    for c in [sums[name][h]] + ([sums["RETURNERS " + name][h]] if ret else []):
                        c[0] += d["act"][i]
                        c[1] += pub[i]
                        c[2] += 1
    res = {"rows_joined": n, "factor": {k: {h: {"n": v[h][2], "d": round(v[h][0] / v[h][1], 4) if v[h][1] else None} for h in range(1, 6)}
                                        for k, v in sums.items()}}
    if out:
        Path(out).write_text(json.dumps(res, indent=1))
    print("rows", n)
    for k, v in res["factor"].items():
        print(f"{k:52}", " ".join(f"h{h} {c['d']:.3f} ({c['n']})" for h, c in v.items()))




if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("build", "score", "dlv", "dlv-score"))
    ap.add_argument("--seasons", default=",".join(str(s) for s in range(P.FIRST_SEASON, P.CURRENT + 1)))
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd in ("build", "dlv"):
        build([int(x) for x in a.seasons.split(",")], a.cmd == "dlv")
    elif a.cmd == "dlv-score":
        dlv_score(a.out)
    else:
        score(a.out)
