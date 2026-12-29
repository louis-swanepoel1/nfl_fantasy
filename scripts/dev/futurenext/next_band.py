"""The output guard's band for next week on this week's recipe (blend_live._next_this_guard; reports/next_week_wr_on.md,
"Output guard band (26 Dec 2026)"). Offline research; standard library. Nothing live runs this; the build reads its
output, data/next_week_band.json.

Why: the export's band (train_blend.output_band, "this_week") is the walk-forward distribution of THIS week's blend
minus own_model on THIS week's rows. The guard on next week compares this week's recipe on NEXT week's row (before
the lean, median_raw) with own_model's next-week number, a different quantity: at WR it sits higher (2021-26 centre
+0.04 against -0.32; 2026 weeks +0.20..+0.58 against a band ending at +0.65), so ordinary weeks reach the edge.
This file measures that statistic on the next-week frame and writes its own band at the same coverage
(train_blend.GUARD_SD: mean +- 4 SD of the weekly statistic; mad: the upper bound only, as output_guard reads it).

    frame   .cache/futurenext/v21/fm_<POS>_<season>.json (WR, own_model version 21: scripts/dev/futurenext/wr_v21.py) and
            .cache/futurenext/v20mix (TE); per player-origin P["1"] = this week's recipe on week w0+1's row
            [median, mean, recipe, lean, trig, hi_line] and old.ch[0] = the champion member on that row
    median_raw  P["1"] median with the hi-line lift, triggered recency and the line lean undone
            (blend_model.Blend.finish order: lean, trigger, hi-line): raw = (med/(1+g)/tf - w*champ) / (1 - w)

    python scripts/dev/futurenext/next_band.py            # print the distribution and the trip counts
    python scripts/dev/futurenext/next_band.py --write    # also write data/next_week_band.json
"""
import glob
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SD = 4.0                                 # train_blend.GUARD_SD (numpy-free here)
FRAMES = {"WR": ROOT / ".cache/futurenext/v21", "TE": ROOT / ".cache/futurenext/v20mix"}
OUT = ROOT / "data" / "next_week_band.json"
MIN_ROWS = 20                            # train_blend.output_band's weekly minimum


def unlean(p1, ch):
    med, w, tf, g = p1[0], p1[3] or 0.0, p1[4], p1[5]
    if g:
        med = med / (1.0 + g)
    if tf not in (None, 1.0):
        med = med / tf
    return (med - w * ch) / (1.0 - w)


def weekly(folder, pos):
    weeks = {}
    for f in sorted(glob.glob(str(folder / f"fm_{pos}_*.json"))):
        for k, v in json.load(open(f))["vals"].items():
            s, w, _ = k.split("|")
            p1 = (v.get("P") or {}).get("1")
            ch = ((v.get("old") or {}).get("ch") or [None])[0]
            if p1 and p1[0] is not None and ch is not None:
                weeks.setdefault((int(s), int(w)), []).append(unlean(p1, ch) - ch)
    out = []
    for k in sorted(weeks):
        d = weeks[k]
        if len(d) >= MIN_ROWS:
            out.append((k, sum(d) / len(d), sum(abs(x) for x in d) / len(d)))
    return out


def export_band(pos):
    e = json.load(open(ROOT / "data" / "models" / f"blend_{pos}" / "export.json"))
    return e["guards"]["output"]["this_week"], [e["season"], e["week"]]


def band(pos):
    rows = weekly(FRAMES[pos], pos)
    md, mad = [r[1] for r in rows], [r[2] for r in rows]
    mu, sg, mu2, sg2 = st.mean(md), st.stdev(md), st.mean(mad), st.stdev(mad)
    old, built = export_band(pos)
    lo1, hi1 = old["mean_diff"]
    trips_old = [r[0] for r in rows if not (lo1 <= r[1] <= hi1 and r[2] <= old["mad"][1])]
    b = {"mean_diff": [round(mu - SD * sg, 4), round(mu + SD * sg, 4)],
         "mad": [round(mu2 - SD * sg2, 4), round(mu2 + SD * sg2, 4)],
         "mean_diff_range": [round(min(md), 4), round(max(md), 4)], "mad_range": [round(min(mad), 4), round(max(mad), 4)],
         "centre": [round(mu, 4), round(mu2, 4)], "weeks": len(rows),
         "seasons": sorted({r[0][0] for r in rows}), "source": str(FRAMES[pos].relative_to(ROOT))}
    trips_new = [r[0] for r in rows if not (b["mean_diff"][0] <= r[1] <= b["mean_diff"][1] and r[2] <= b["mad"][1])]
    by_season = {}
    for (s, _), x, _m in rows:
        by_season.setdefault(s, []).append(x)
    info = {"export_this_week_band": {"mean_diff": old["mean_diff"], "mad": old["mad"], "export": built},
            "trips_with_export_band": [list(t) for t in trips_old], "trips_with_new_band": [list(t) for t in trips_new],
            "season_mean_diff": {s: [round(min(v), 3), round(st.mean(v), 3), round(max(v), 3)] for s, v in by_season.items()}}
    return b, info


def main():
    res, info = {}, {}
    for pos in FRAMES:
        res[pos], info[pos] = band(pos)
    print(json.dumps({"band": res, "check": info}, indent=1))
    if "--write" in sys.argv:
        doc = {"_doc": "blend_live._next_this_guard's output band per position: next week's row on this week's recipe "
                       "(median_raw) minus own_model's next-week number, each 2021-26 frame week's mean and mean absolute "
                       "difference, mean +- 4 SD (scripts/dev/futurenext/next_band.py; reports/next_week_wr_on.md, "
                       "'Output guard band (26 Dec 2026)'). A position missing here reads the export's this_week band.",
               "recipe": "this_week", **res}
        OUT.write_text(json.dumps(doc, indent=1) + "\n")
        print("wrote", OUT)
        sys.path.insert(0, str(ROOT / "scripts"))
        import assets
        assets.note_written(OUT)


if __name__ == "__main__":
    main()
