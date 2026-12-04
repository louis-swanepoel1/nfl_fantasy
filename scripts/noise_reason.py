"""Rule 3 by reason (research Dec 2026, reports/research_noise_reason.md; standard library).

trail_shares(season, path): {(team, week): s}, s = the share of the team's pass attempts in that
game thrown while trailing by TRAIL_MARGIN+ points at the snap (nflverse play-by-play:
pass_attempt 1, not a sack, not a two-point try; posteam's score_differential). A past game's
play-by-play only, so point-in-time wherever it feeds a later week (research_noise_reason.TRAIL_SHARE).
Cached per season at .cache/noise_trail_{season}.json."""
from __future__ import annotations

import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path

TRAIL_MARGIN = 9


def _f(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def trail_counts(lines) -> dict:
    """{(team, week): [attempts, attempts while trailing by TRAIL_MARGIN+]} from play-by-play rows (dicts)."""
    out = defaultdict(lambda: [0, 0])
    for r in lines:
        if _f(r.get("pass_attempt")) != 1 or _f(r.get("sack")) == 1 or _f(r.get("two_point_attempt")) == 1:
            continue
        team = r.get("posteam")
        if not team or r.get("score_differential") in (None, "", "NA"):
            continue
        c = out[(team, int(_f(r.get("week"))))]
        c[0] += 1
        c[1] += _f(r["score_differential"]) <= -TRAIL_MARGIN
    return dict(out)


def shares(counts: dict) -> dict:
    return {k: (t / a if a else 0.0) for k, (a, t) in counts.items()}


def trail_shares(season: int, path: Path | None, cache_dir: Path | None = None) -> dict:
    cache = None if cache_dir is None else Path(cache_dir) / f"noise_trail_{season}.json"
    if cache is not None and cache.exists():
        return {(k.split("|")[0], int(k.split("|")[1])): v for k, v in json.loads(cache.read_text()).items()}
    if path is None or not Path(path).exists():
        return {}
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", newline="") as fh:
        out = shares(trail_counts(csv.DictReader(fh)))
    if cache is not None:
        cache.write_text(json.dumps({f"{t}|{w}": round(v, 4) for (t, w), v in out.items()}))
    return out


def model_table(by_season: dict) -> dict:
    """{season: {(team, week): s}} -> research_noise_reason.TRAIL_SHARE's keys (season, team, week)."""
    return {(s, t, w): v for s, d in by_season.items() for (t, w), v in d.items()}
