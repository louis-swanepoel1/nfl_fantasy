import json, sys, collections, gzip
W = sys.argv[1]; a, b = sys.argv[2], sys.argv[3]
key = lambda r: (r["season"], r["week"], r["sleeper_id"], r["pos"])
tot = collections.Counter(); byf = collections.Counter(); byteam = collections.Counter(); ex = []
nondet = 0
for s in range(2020, 2027):
    A = json.load(open(f"{W}/rows/{a}_{s}.json")); Bn = json.load(open(f"{W}/rows/{b}_{s}.json"))
    ka = {key(r): r for r in A}; kb = {key(r): r for r in Bn}
    tot["rows"] += len(ka); tot["only_a"] += len(set(ka) - set(kb)); tot["only_b"] += len(set(kb) - set(ka))
    for k in ka.keys() & kb.keys():
        ra, rb = ka[k], kb[k]
        ch = [f for f in set(ra) | set(rb) if not isinstance(ra.get(f), (dict, list)) and ra.get(f) != rb.get(f)
              and not (isinstance(ra.get(f), float) and isinstance(rb.get(f), (int, float)) and abs(ra[f] - rb[f]) < 1e-9)]
        chd = [f for f in set(ra) | set(rb) if isinstance(ra.get(f), (dict, list)) and ra.get(f) != rb.get(f)]
        if ch or chd:
            tot["changed"] += 1; byteam[(s, ra["team"], ra["pos"])] += 1
            for f in ch + ["*" + x for x in chd]: byf[f] += 1
            ex.append((k, ra["name"], ra["team"], {f: (ra.get(f), rb.get(f)) for f in ch}))
print(a, "->", b, dict(tot))
print("fields:", byf.most_common(60))
print("team/pos:", sorted(byteam.items()))
json.dump(ex, open(f"{W}/diff_{a}_{b}.json", "w"))
