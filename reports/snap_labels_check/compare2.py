
import sys, json
from pathlib import Path
W = Path(sys.argv[1]); sys.path.insert(0, "scripts")
import numpy as np, sources
sources.CACHE = W / "pc_old"
import calibrate as C, own_model_eval as E, protocol as P
C.ROOT = W / "oldroot"
rows = C.load_rows(); D = C.Data(rows, C.opponents())
a = np.load(W / "arms" / "before.npz")["pred"]
key = lambda r: tuple(map(str, (r["season"], r["week"], r.get("sleeper_id") or (r.get("name"), r.get("team")), r["pos"])))
names = {"joemixon","samajeperine","giovanibernard","trayveonwilliams","chasebrown","tahjbrooks"}
hb = np.array([sources.norm_name(r.get("name")) in names and r["pos"] == "RB" and (r["season"] == 2021 or (r["season"] in (2025, 2026) and r["team"] == "CIN")) for r in rows])
cin = np.array([r["team"] == "CIN" and r["season"] in (2021, 2025, 2026) for r in rows])
pc = lambda x: "n/a" if x is None else f"{100 * x:+.2f}%"
res = {}
for name in sys.argv[2:]:
    kp = {tuple(k): i for i, k in enumerate(json.load(open(W / "arms" / f"{name}_keys.json")))}
    pp = np.load(W / "arms" / f"{name}.npz")["pred"]
    c = np.array([pp[kp[key(r)]] if key(r) in kp else np.nan for r in rows])
    tab = E.by_pos_season(D, a, c); res[name] = {}
    print(f"== before -> {name} (rows in the new pack {len(kp)}, of {len(rows)})")
    print("pos | n | pooled | z | " + " | ".join(map(str, E.TARGETS)) + " | 2026 z | HB backs n, change, z | 2021 / 2025 / 2026 HB backs (n, change, z) | other RBs: change, z")
    for p in ("RB", "WR", "TE", "QB", "K", "DEF"):
        pl, se = tab[p]["pooled"], tab[p]["seasons"]
        n = sum(d.get("n", 0) for d in se.values())
        def sub(m):
            cc = C.compare(D, a, c, D.graded & m & (D.pos == p))
            return (cc.get("n", 0), cc.get("pct"), P._z(cc) if cc.get("n") else None)
        t = sub(hb); ys = [sub(hb & (D.season == y)) for y in (2021, 2025, 2026)]
        oth = E.by_pos_season(D, a, c, positions=(p,), mask=~hb)[p]["pooled"]
        f = lambda x: f"{x[0]}, {pc(x[1])}, {x[2]}"
        print(f"{p} | {n} | {pc(pl.get('pct'))} | {pl.get('z')} | " + " | ".join(pc(se.get(y, {}).get('pct')) for y in E.TARGETS) + f" | {P._z(se[2026])} | {f(t)} | " + " / ".join(f(y) for y in ys) + f" | {pc(oth.get('pct'))}, {oth.get('z')}")
        res[name][p] = {"n": n, "pooled_pct": pl.get("pct"), "z": pl.get("z"), "seasons": {y: se.get(y, {}).get("pct") for y in E.TARGETS}, "z_2026": P._z(se[2026]),
                        "hb_backs": t, "hb_backs_by_season": dict(zip((2021, 2025, 2026), ys)), "others": [oth.get("pct"), oth.get("z")]}
json.dump(res, open(W / "full_check.json", "w"), indent=1)
