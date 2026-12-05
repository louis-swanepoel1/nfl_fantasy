"""Probe (foundation phase 1): for each cached CSV family, the seasons held, rows, weeks and columns.
Reads .cache only. Standard library only."""
import csv, sys, re, collections
from pathlib import Path
csv.field_size_limit(10**9)
C = Path(__file__).resolve().parents[3] / ".cache"
fams = collections.defaultdict(list)
for p in sorted(C.glob("*.csv")):
    m = re.match(r"(.*?)_?(20\d\d)?\.csv$", p.name)
    fams[m.group(1)].append((m.group(2), p))
for fam, files in fams.items():
    out = []
    cols = None
    for s, p in files:
        with open(p, newline="", encoding="utf-8", errors="replace") as fh:
            rd = csv.DictReader(fh); n = 0; wks = set(); seas = set()
            for r in rd:
                n += 1
                w = r.get("week")
                if w and w.isdigit(): wks.add(int(w))
                if r.get("season"): seas.add(r["season"])
            cols = rd.fieldnames
        out.append(f"{s or sorted(seas)[:1] + sorted(seas)[-1:]}:{n}r w{min(wks) if wks else '-'}-{max(wks) if wks else '-'}")
    print(f"== {fam}  [{len(cols)} cols]  " + "  ".join(out))
    if "-v" in sys.argv: print("   ", ",".join(cols))
