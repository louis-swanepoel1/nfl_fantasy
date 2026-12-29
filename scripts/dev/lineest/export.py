"""Export the nested pick's line estimate for one season to data/line_estimate_params.json (offline; numpy).

Reads .cache/futurenext/lines_b_result.json's 'nested' entry for the season (the candidate and each rating's
lam, carry, shrink chosen on line error in seasons before it only; scripts/dev/futurenext/lines.py run), rebuilds
last season's FINAL ratings with lines.py's own chain at those settings (the prior the season's ratings are pulled
toward) and last season's game sums (mu and the home edge), and writes them so the build (scripts/line_estimate.py)
needs only this season's games. Also writes the offline test's fixture, tests/data/line_estimate_<season>.json:
the season's games and the feed's 'pick' lines for every origin (w0 3..15, h 2..5), and checks the standard-library
estimate against the feed (to 0.1).

    python scripts/dev/lineest/export.py [season]     # default 2026; re-run each season after lines.py run
"""
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "dev" / "futurenext")]

import line_estimate as LE  # noqa: E402
import lines as LN  # noqa: E402

RESULT = ROOT / ".cache" / "futurenext" / "lines_b_result.json"
FEED = ROOT / ".cache" / "futurenext" / "lines_b.json.gz"


def export(season: int = 2026, out: Path | None = None, fixture: bool = True) -> dict:
    """Writes the params to `out` (default data/line_estimate_params.json); the test fixture only when `fixture`
    (the weekly job passes False: it only re-exports the params, train_weekly.le_params)."""
    res = json.loads(RESULT.read_text())
    nest = res["nested"][str(season)]
    G, _cols = LN.load()
    T = {t: i for i, t in enumerate(LN.teams_of(G))}
    inv = {i: t for t, i in T.items()}
    ratings = {}
    for kind in ("pts", "mkt"):
        lam, carry, shrink = nest["settings"][kind]
        ch = LN.chain(G, T, kind, lam, carry)          # its own prior chain, as lines.py runs it
        # last season's final rating at these settings: lines.chain's `prior` after season - 1
        prior, prev = None, None
        for s in range(LN.FIRST, season):
            gs = G.get(s, [])
            _mu, _e, off, dfn = LN.rating(gs, prev, 99, kind, lam, carry, prior, T)
            prior, prev = (off, dfn), gs
        mine = LN.rating(G[season], prev, LN.W0, kind, lam, carry, prior, T)
        assert all(abs(float(a) - float(b)) < 1e-9 for x, y in zip(ch[(season, LN.W0)], mine)
                   for a, b in zip(list(LN.np.atleast_1d(x)), list(LN.np.atleast_1d(y)))), "prior differs from the chain"
        base = LN.obs(prev, 99, kind)
        hy = [y for _t, _o, e, y in base if e > 0]
        ay = [y for _t, _o, e, y in base if e < 0]
        ratings["R_" + kind] = {
            "lam": lam, "carry": carry, "shrink": shrink,
            "prior": {inv[i]: [round(float(prior[0][i]), 6), round(float(prior[1][i]), 6)] for i in range(len(T))},
            "base": [round(sum(hy), 4), len(hy), round(sum(ay), 4), len(ay)]}
    params = {
        "note": ("Nested-pick line estimate for later weeks (scripts/line_estimate.py). Candidate and settings "
                 f"picked on line error in {LN.SCORED[0]}..{season - 1} only (scripts/dev/futurenext/lines.py "
                 "run, 'nested'); prior = last season's final ratings at those settings; base = last season's "
                 "[home sum, home n, away sum, away n] of y. Re-export each season: scripts/dev/lineest/export.py."),
        "season": season, "picked": nest["picked"], "mae_before": nest["mae_before"], "ratings": ratings}
    Path(out or ROOT / "data" / "line_estimate_params.json").write_text(json.dumps(params, indent=1, sort_keys=True)
                                                                         + "\n")
    import assets
    assets.note_written(Path(out or ROOT / "data" / "line_estimate_params.json"))
    # fixture: this season's games and the feed's pick
    feed = json.loads(gzip.decompress(FEED.read_bytes())).get(str(season), {})
    games = [{k: g[k] for k in ("week", "home", "away", "hs", "as", "spread", "total")} for g in G[season]]
    expect = {w0: {h: {t: v["pick"] for t, v in d.items()} for h, d in hs.items()} for w0, hs in feed.items()}
    fix = {"season": season, "games": games, "pick": expect}
    if fixture:
        fx = ROOT / "tests" / "data" / f"line_estimate_{season}.json"
        fx.write_text(json.dumps(fix, separators=(",", ":"), sort_keys=True) + "\n")
    worst, n = check(fix, params)
    print(json.dumps({"season": season, "picked": nest["picked"], "fixture_lines": n, "max_abs_diff": worst}))
    assert worst <= 0.1 + 1e-9, worst
    return params


def check(fix: dict, params: dict) -> tuple[float, int]:
    """Largest |standard-library estimate - feed| over the fixture's (spread, total) pairs, and their count."""
    worst, n = 0.0, 0
    for w0, hs in fix["pick"].items():
        est = LE.Estimate(fix["games"], int(w0), params)
        for h, teams in hs.items():
            wk = int(w0) + int(h)
            for g in fix["games"]:
                if g["week"] != wk or g["home"] not in teams:
                    continue
                v = est.line(g["home"], g["away"], wk)
                for t, sign in ((g["home"], 1.0), (g["away"], -1.0)):
                    sp, tot = teams[t]
                    worst = max(worst, abs(sign * v[0] - sp), abs(v[1] - tot))
                    n += 1
    return round(worst, 4), n


if __name__ == "__main__":
    export(int(sys.argv[1]) if len(sys.argv) > 1 else 2026)
