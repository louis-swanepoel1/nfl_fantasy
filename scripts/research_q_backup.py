"""Backups of a key player in doubt: how often the starter then missed, and how often his backup was a
usable start (the "Vaki case", owner 8 Dec 2026; reports/q_backup.md). Research only: nothing here is
read by the board except the measured rates, which spikes.DOUBT_RATE and DOUBT_BASE copy by hand.

Reads the point-in-time rows research_teammate_doubt.py already built (.cache/research_teammate_doubt/
rows_SSSS_WW.json.gz: matrix.week_rows on every week from raw data, and each week's key teammates in doubt
with their final-report status and kind). Standard library only.

    python scripts/research_q_backup.py            # prints the table, writes reports/q_backup.json

Events. A key teammate (with_without.is_key: 20%+ of his team's targets or 40%+ of its carries over the
last four team games, spikes.team_shares) flipped by that harness as
  questionable  listed Questionable on the week's final report (kind "doubt"), or
  hurt          the hurt-pending stand-in (kind "hurt": he left his team's last game early and is on this
                week's report with an injury, returns_fit.hurt_rows), the state a live board sees as
                Sleeper's left-over Out before the report rules (returns.report_pending).
A Doubtful mate is not an event here: Doubtful is expected out (status.expected_out) and already goes
through the teammate-out sign.

Backups. Point-in-time, before the game: his teammates in his group (backs for a back; WR and TE for a
receiver), the mate excluded, who look like free agents in a 12-team league: below FA_RANK at their
position league-wide that week on `recent` (points a game over the last four healthy games, the row's
pre-game form). The best BACKUPS of them by `recent` (the page shows up to 3, ranked on our projection;
`recent` stands in because our model's rolling-origin fit isn't in these rows).

Outcomes, after the game:
  missed   the key mate did not play (no row with played True)
  usable   the backup scored at least that week's USABLE-th best score at his position (RB24, WR36, TE12:
           a start in a 12-team league with two FLEX)
Reported per event: the starter missed; the best backup usable; any of the up-to-3 usable; each split by
whether the starter missed. The base rate: the best free-agent-looking teammate in a team-group-week with
no key mate in doubt and no teammate listed Out or Doubtful (no sign at all)."""
from __future__ import annotations

import glob
import gzip
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / ".cache" / "research_teammate_doubt"
OUT = ROOT / "reports" / "q_backup.json"
FA_RANK = {"RB": 40, "WR": 55, "TE": 16}      # rostered players at each position in a 12-team league (about)
USABLE = {"RB": 24, "WR": 36, "TE": 12}
BACKUPS = 3


def group(pos: str) -> str:
    return "RB" if pos == "RB" else "REC"


def rate(k: int, n: int) -> dict:
    p = k / n if n else None
    return {"k": k, "n": n, "p": None if p is None else round(p, 3),
            "se": None if not n else round(math.sqrt(p * (1 - p) / n), 3)}


def week_facts(base: list[dict]):
    """Per-week: the usable cut by position, each player's free-agent look, and played ids."""
    cut, fa = {}, set()
    by_pos = defaultdict(list)
    for r in base:
        if r.get("pos") in USABLE:
            by_pos[r["pos"]].append(r)
    for pos, rs in by_pos.items():
        acts = sorted((r.get("actual") or 0.0 for r in rs if r.get("played")), reverse=True)
        cut[pos] = acts[USABLE[pos] - 1] if len(acts) >= USABLE[pos] else (acts[-1] if acts else 0.0)
        ranked = sorted(rs, key=lambda r: -(r.get("recent") or 0.0))
        fa |= {r["gsis"] for r in ranked[FA_RANK[pos]:]}
    played = {r["gsis"] for r in base if r.get("played")}
    return cut, fa, played


def backups(base, team, grp, exclude, fa) -> list[dict]:
    rs = [r for r in base if r.get("team") == team and r.get("pos") in USABLE and group(r["pos"]) == grp
          and r.get("gsis") not in exclude and r.get("gsis") in fa]
    rs.sort(key=lambda r: -(r.get("recent") or 0.0))
    return rs[:BACKUPS]


def usable(r, cut) -> bool:
    return bool(r.get("played")) and (r.get("actual") or 0.0) >= cut[r["pos"]]


def main() -> int:
    files = sorted(glob.glob(str(SRC / "rows_*.json.gz")))
    if not files:
        print(f"no rows in {SRC}: run scripts/research_teammate_doubt.py rows first")
        return 1
    kinds = ("questionable", "hurt", "base")
    tally = {f"{k}{g}": defaultdict(int) for k in kinds for g in ("", "_RB", "_REC")}
    by_season = defaultdict(lambda: defaultdict(int))
    for p in files:
        d = json.load(gzip.open(p))
        base = d.get("base") or []
        if not base:
            continue
        season = base[0].get("season")
        cut, fa, played = week_facts(base)
        signed = set()        # (team, group) with any listed teammate: out of the base rate
        for r in base:
            if r.get("status") and r.get("pos") in USABLE:
                signed.add((r.get("team"), group(r["pos"])))
        seen = set()
        for f in d.get("flips") or []:
            m = f["mate"]
            kinds = m.get("kinds") or []
            kind = ("questionable" if "doubt" in kinds and m.get("status") == "Questionable"
                    else "hurt" if "hurt" in kinds else None)
            key = (f["team"], m["gsis"])
            if kind is None or key in seen or m.get("pos") not in USABLE:
                continue
            seen.add(key)
            grp = group(m["pos"])
            signed.add((f["team"], grp))
            mates = {x["mate"]["gsis"] for x in d["flips"] if x["team"] == f["team"]}
            bs = backups(base, f["team"], grp, mates, fa)
            if not bs:
                continue
            missed = m["gsis"] not in played
            for t in (tally[kind], tally[f"{kind}_{grp}"], by_season[(kind, season)]):
                t["n"] += 1
                t["missed"] += missed
                t["best"] += usable(bs[0], cut)
                t["any"] += any(usable(b, cut) for b in bs)
                t["n_missed" if missed else "n_played"] += 1
                t[("best_missed" if missed else "best_played")] += usable(bs[0], cut)
        for team, grp in {(r.get("team"), group(r["pos"])) for r in base if r.get("pos") in USABLE}:
            if (team, grp) in signed:
                continue
            bs = backups(base, team, grp, set(), fa)
            for t in (tally["base"], tally[f"base_{grp}"]) if bs else ():
                t["n"] += 1
                t["best"] += usable(bs[0], cut)
                t["any"] += any(usable(b, cut) for b in bs)
    out = {}
    for kind, t in tally.items():
        row = {"best_usable": rate(t["best"], t["n"]), "any_usable": rate(t["any"], t["n"])}
        if not kind.startswith("base"):
            row.update({"starter_missed": rate(t["missed"], t["n"]),
                        "best_usable_if_missed": rate(t["best_missed"], t["n_missed"]),
                        "best_usable_if_played": rate(t["best_played"], t["n_played"])})
        out[kind] = row
    out["by_season"] = {f"{k}_{s}": {"n": t["n"], "missed": t["missed"], "best": t["best"]}
                        for (k, s), t in sorted(by_season.items())}
    out["method"] = {"fa_rank": FA_RANK, "usable": USABLE, "backups": BACKUPS, "files": len(files)}
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    for kind in tally:
        print(kind, json.dumps({k: v for k, v in out[kind].items()}))
    for k, v in out["by_season"].items():
        print(" ", k, v)
    return 0


if __name__ == "__main__":
    sys.exit(main())
