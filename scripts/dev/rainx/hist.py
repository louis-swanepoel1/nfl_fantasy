#!/usr/bin/env python3
"""hist.py: the compact rain history (reports/research_rain_blend.md, section 1).

    python3 scripts/dev/rainx/hist.py build     # .cache/rain_wx.json (research_rain.py fill) -> data/training/rain_hist.json.gz
    python3 scripts/dev/rainx/hist.py coverage  # fill rate and bands by season

One record per played regular-season game, 2020-26: outdoor games [k, g3, snow, temp] = precipitation (mm) in the
hour ending at the kickoff hour (the label the live forecast reads, features.parse_forecast), the total over the
game's three hours (the three hourly labels after it), snowfall (cm) over those three hours and the kickoff-hour
temperature (C), from Open-Meteo's archive (ERA5) at the stadium (game_wx.STADIUMS). A dome or closed roof is in
"indoor" (rain 0); an open retractable roof is in "open" (unread, as for wind). Standard library only."""
import gzip
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SCRIPTS))
import game_wx as GW  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

DEST = ROOT / "data" / "training" / "rain_hist.json.gz"
SEASONS = range(2020, 2027)
TRACE, LIGHT, MOD = 0.1, 1.0, 2.5


def played():
    return [g for g in GW.read_games() if int(g["season"]) in SEASONS and g.get("game_type", "REG") == "REG"
            and g.get("home_score") not in ("", None, "NA")]


def build():
    raw = json.loads((CACHE / "rain_wx.json").read_text())
    have = raw["games"]
    out = {"source": "Open-Meteo archive (ERA5), archive-api.open-meteo.com, hourly precipitation, snowfall, "
                     "temperature_2m at the stadium; scripts/research_rain.py fill", "fetched": raw.get("fetched"),
           "fields": ["k_mm", "g3_mm", "snow_cm", "temp_c"], "games": {}, "indoor": [], "open": [], "missing": []}
    for g in played():
        gid, roof = g["game_id"], g.get("roof")
        if roof in GW.NO_WEATHER_ROOFS:
            out["indoor"].append(gid)
        elif roof not in GW.FILLABLE_ROOFS:
            out["open"].append(gid)
        elif gid in have:
            h = have[gid]
            p, sn = h["precip"], [v or 0.0 for v in h["snow_cm"][1:4]]
            out["games"][gid] = [round(p[0], 2), round(sum(p[1:4]), 2), round(sum(sn), 2),
                                 None if h["temp_c"][0] is None else round(h["temp_c"][0], 1)]
        else:
            out["missing"].append(gid)
    DEST.write_bytes(gzip.compress(json.dumps(out, sort_keys=True, separators=(",", ":")).encode(), 9, mtime=0))
    print(f"{DEST.name}: outdoor read {len(out['games'])}, missing {len(out['missing'])}, indoor {len(out['indoor'])}, "
          f"open roof {len(out['open'])}; {DEST.stat().st_size} bytes")


def load(path=DEST):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def band(rec, measure=0):
    """none / light / moderate / heavy on the kickoff hour (measure 0) or the game's mean hour (1); snow apart
    (0.1+ mm at 0 C or colder, or 0.1+ cm of snowfall in the game)."""
    k, g3, sn, t = rec
    r = k if measure == 0 else g3 / 3.0
    if (r >= TRACE and t is not None and t <= 0.0) or sn >= 0.1:
        return "snow"
    return "none" if r < TRACE else "light" if r < LIGHT else "moderate" if r < MOD else "heavy"


def coverage():
    H = load()
    ind, opn, mis = set(H["indoor"]), set(H["open"]), set(H["missing"])
    names = ("none", "light", "moderate", "heavy", "snow")
    print("| Season | Played | Indoor | Open roof | Outdoor | Read | Missing | " + " | ".join(names) + " | game: " + " | ".join(names[1:]) + " |")
    tot = [0, 0]
    for s in SEASONS:
        pre = f"{s}_"
        o = {k: v for k, v in H["games"].items() if k.startswith(pre)}
        c = [sum(k.startswith(pre) for k in x) for x in (ind, opn, mis)]
        b0 = [sum(band(v) == n for v in o.values()) for n in names]
        b1 = [sum(band(v, 1) == n for v in o.values()) for n in names[1:]]
        tot[0] += len(o)
        tot[1] += len(o) + c[2]
        print(f"| {s} | {len(o) + sum(c)} | {c[0]} | {c[1]} | {len(o) + c[2]} | {len(o)} | {c[2]} | " + " | ".join(map(str, b0 + b1)) + " |")
    print(f"read {tot[0]} of {tot[1]} outdoor games ({100 * tot[0] / tot[1]:.1f}%)")
    both = [(v[0] >= 1.0, v[1] / 3 >= 1.0) for v in H["games"].values()]
    print(f"1+ mm: kickoff hour {sum(a for a, _ in both)}, game mean {sum(b for _, b in both)}, both {sum(a and b for a, b in both)}")


if __name__ == "__main__":
    {"build": build, "coverage": coverage}[sys.argv[1]]()
