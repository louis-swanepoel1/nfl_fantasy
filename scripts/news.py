"""Dated injury and role news from free sources (stdlib only; research 1 Dec 2026).

The 30 Nov finding: what own_model lacks at RB is the expected workload from news (returners
are -8.7% against the matrix, 45% of its RB gap). This module turns the dated, free news we can
reach into point-in-time fields for a player-week (season s, week w):

  - nflverse injury reports (`injuries_{season}.csv`): that week's final report (status and the
    final practice level, out by Friday for a Sunday game) and every earlier week's;
  - nflverse weekly rosters (`roster_weekly_{season}.csv`): each EARLIER week's roster status
    (ACT, INA, RES = reserve/injured, R48 = designated to return, R04 = PUP, ...). The current
    week's status is game-day (inactives come 90 minutes before kickoff), so it is never used
    for the player himself.

Everything read for (s, w) is from weeks before w, except the week-w injury report, which is
published before the game. own_model passes the week's status from the row (`cur`): there
matrix.week_rows puts the nflverse report, or Sleeper's live status before the report is out.

Fields (all 0/1 unless noted; the `nw_` prefix):
  nw_onrep     on this week's report (any status or practice line)
  nw_q         listed Questionable (or Doubtful) this week
  nw_lim       limited or no practice this week (final day)
  nw_full      full practice this week while listed
  For returners (missed his team's last game or more, with earlier games):
  nw_r_clean   back with no status this week (off the report, or full practice and no status)
  nw_r_q       back and Questionable
  nw_r_lim     back with limited or no practice
  nw_r_ir      back from a reserve list (last week's roster status RES / PUP / NFI)
  nw_r_dfr     designated to return during the absence (R48), i.e. practising for 1+ weeks
  nw_r_prac    practised (limited or full) in an earlier week of the absence while still out
  nw_r_soft    the absence's injury is soft tissue (hamstring, groin, calf, quad, pectoral)
  nw_r_conc    concussion
  nw_r_noinj   absent without an injury listing (suspension, personal, healthy scratch)
  nw_r_long    missed 4+ games
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import status as AV

SOFT_TISSUE = ("hamstring", "groin", "calf", "quad", "pectoral", "oblique", "abdom", "hip flexor", "adductor")
RESERVE = {"RES"}            # roster status: reserve (IR, PUP, NFI, ...)
DFR_CODES = {"R48", "R49"}   # reserve/injured, designated for return
FIELDS = ("nw_onrep", "nw_q", "nw_lim", "nw_full", "nw_r_clean", "nw_r_q", "nw_r_lim", "nw_r_ir", "nw_r_dfr",
          "nw_r_prac", "nw_r_soft", "nw_r_conc", "nw_r_noinj", "nw_r_long")
# Adopted as own_model inputs (RB, WR; research 1 Dec 2026): an injury absence (a returner the
# report or the reserve list says was hurt) and its interaction with his level.
INPUTS = ("nw_r_inj", "nw_r_inj_shr")


def inputs(f: dict, back: bool, level: float) -> dict:
    """own_model's news inputs from features(): nw_r_inj (a returner whose absence was an injury:
    not one without any injury listing) and nw_r_inj x his shrunk level (om_shr)."""
    inj = 1.0 if (back and not f.get("nw_r_noinj")) else 0.0
    return {"nw_r_inj": inj, "nw_r_inj_shr": inj * float(level or 0.0)}


def _in_doubt(st) -> bool:
    """Listed Questionable or Doubtful, by the status table: a string nobody has listed counts as
    questionable there, so it does here too, in the report index and on this week's row alike."""
    return st is not None and AV.category(st) in (AV.QUESTIONABLE, AV.DOUBTFUL)


class News:
    """reports: {season: injury-report rows}; rosters: {season: weekly roster rows} (either may be
    missing a season: its fields are then 0)."""

    def __init__(self, reports: dict | None = None, rosters: dict | None = None):
        self.rep = {}       # (s, w, gsis) -> (status, practice level, injury)
        for s, rows in (reports or {}).items():
            for r in rows:
                if (r.get("game_type") or "REG") != "REG":
                    continue
                try:
                    w = int(r["week"])
                except (TypeError, ValueError):
                    continue
                g = r.get("gsis_id")
                if not g:
                    continue
                st = AV.report_status(r.get("report_status"))   # a "Note" is no status
                self.rep[(int(s), w, g)] = (st, AV.practice(r.get("practice_status")),
                                            (r.get("report_primary_injury") or r.get("practice_primary_injury")
                                             or "").strip().lower())
        self.ros = {}       # (s, w, gsis) -> (status, abbr)
        for s, rows in (rosters or {}).items():
            for r in rows:
                if (r.get("game_type") or "REG") != "REG":
                    continue
                try:
                    w = int(r["week"])
                except (TypeError, ValueError):
                    continue
                g = r.get("gsis_id")
                if g:
                    self.ros[(int(s), w, g)] = ((r.get("status") or "").strip(),
                                                (r.get("status_description_abbr") or "").strip())
        self.seasons_rep = {s for s, _, _ in self.rep}
        self.seasons_ros = {s for s, _, _ in self.ros}

    @classmethod
    def from_fetcher(cls, f, seasons, current: int, reports: dict | None = None) -> "News":
        """Live: reports {season: injury rows} as the build has them (matrix.Universe.raw), and the
        weekly rosters fetched for each season (sources.Fetcher.weekly_rosters); a season that
        fails is left out (its fields fall back as for a season without reports)."""
        ros = {}
        for s in seasons:
            try:
                ros[s] = f.weekly_rosters(s, current)
            except Exception:  # noqa: BLE001
                continue
        return cls(reports or {}, ros)

    @classmethod
    def from_cache(cls, cache: Path, seasons) -> "News":
        reps, ros = {}, {}
        for s in seasons:
            p = Path(cache) / f"injuries_{s}.csv"
            if p.exists():
                with p.open(newline="") as fh:
                    reps[s] = list(csv.DictReader(fh))
            p = Path(cache) / f"roster_weekly_{s}.csv"
            if p.exists():
                with p.open(newline="") as fh:
                    ros[s] = [{k: r.get(k, "") for k in ("week", "game_type", "gsis_id", "status",
                                                         "status_description_abbr")} for r in csv.DictReader(fh)]
        return cls(reps, ros)

    def report(self, s: int, w: int, g: str | None):
        return self.rep.get((s, w, g)) if g else None

    def features(self, g: str | None, s: int, w: int, miss: float = 0.0, back: bool = False,
                 cur: tuple | None = None) -> dict:
        """Point-in-time news fields for player g in (s, w). miss: games missed in a row before w
        (own_model's om_miss); back: he is returning (own_model's om_back). cur: this week's
        (status, practice text) as the row has it (matrix.week_rows: the nflverse report, or
        Sleeper's live status before it is out); None reads the report."""
        out = dict.fromkeys(FIELDS, 0.0)
        if not g:
            return out
        rep = self.report(s, w, g)
        if cur is not None:
            # the row's status: ruled out (the row's own "IR (off report)" label too) reads "Out"
            st = "Out" if AV.is_out_now(cur[0]) else AV.norm(cur[0])
            pr = AV.practice(cur[1])
            rep = (st, pr, rep[2] if rep else "") if (st or pr != "none") else None
        if rep:
            st, pr, _inj = rep
            out["nw_onrep"] = 1.0 if (st or pr != "none") else 0.0
            out["nw_q"] = 1.0 if _in_doubt(st) else 0.0
            out["nw_lim"] = 1.0 if pr in ("limited", "dnp") else 0.0
            out["nw_full"] = 1.0 if (pr == "full" and out["nw_onrep"]) else 0.0
        if not back:
            return out
        st = rep[0] if rep else None
        pr = rep[1] if rep else "none"
        out["nw_r_q"] = 1.0 if _in_doubt(st) else 0.0
        out["nw_r_lim"] = 1.0 if pr in ("limited", "dnp") else 0.0
        out["nw_r_clean"] = 1.0 if (not st and pr in ("none", "full")) else 0.0
        out["nw_r_long"] = 1.0 if miss >= 4 else 0.0
        # The absence: the weeks before w he missed (up to `miss` team games; byes skipped by
        # looking back over a few more weeks than games missed).
        n = int(max(miss, 1))
        weeks = [x for x in range(w - 1, max(0, w - 1 - n - 2), -1)]
        injuries, listed = [], False
        for x in weeks:
            r = self.rep.get((s, x, g))
            if r:
                listed = True
                if r[2]:
                    injuries.append(r[2])
                if r[1] in ("limited", "full"):
                    out["nw_r_prac"] = 1.0
            ro = self.ros.get((s, x, g))
            if ro:
                if ro[1] in DFR_CODES:
                    out["nw_r_dfr"] = 1.0
                    out["nw_r_prac"] = 1.0
                if x == weeks[0] and (ro[0] in RESERVE):
                    out["nw_r_ir"] = 1.0
        inj = injuries[-1] if injuries else (rep[2] if rep else "")   # the earliest listing of the absence
        out["nw_r_soft"] = 1.0 if any(t in inj for t in SOFT_TISSUE) else 0.0
        out["nw_r_conc"] = 1.0 if "concussion" in inj else 0.0
        have_rep = s in self.seasons_rep
        # no injury listing: not on any report of the absence or of this week, not on a reserve list
        out["nw_r_noinj"] = 1.0 if (have_rep and not listed and not out["nw_r_ir"] and not inj
                                    and not out["nw_onrep"]) else 0.0
        return out
