"""Rebuilds the tables of reports/foundation_bakeoff.md from the units on disk (offline).

    .cache/venv/bin/python scripts/dev/bakeoff/report.py

The narrative lives in reports/foundation_bakeoff_text.md (hand-written); this script writes the report as that
text with the block between `<!-- tables -->` markers replaced by the current tables.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data as D  # noqa: E402
import run as R  # noqa: E402
import score as S  # noqa: E402

REP = HERE.parents[2] / "reports"
ORDER = ["champ_4w", "champ_fs", "L1", "L2", "L3", "L4", "L5", "L6", "A1", "A2", "A3", "A4", "A5", "A6", "H1", "H2", "H3", "H4",
         "H5", "M1", "M2", "M3", "M4", "M5", "M6", "E1", "E2", "E3", "E4", "NESTED"]


def chosen(name, pos):
    out = []
    for s in D.TARGETS:
        u = R.load_unit(name, pos, s, "final")
        p = (u[2] or {}).get("params") if u else None
        out.append("" if not p else ",".join(str(v) for v in p.values()))
    return out


def main():
    parts, res = [], {}
    for pos in D.POS:
        rows = S.table(pos)
        keys = sorted(rows, key=lambda n: (ORDER.index(n) if n in ORDER else 100 + (n in ("sleeper", "matrix")) * 100, n))
        rows = {k: rows[k] for k in keys}
        res[pos] = rows
        parts.append(S.fmt(pos, rows))
        tuned = [n for n in keys if any(chosen(n, pos))] if True else []
        if tuned:
            parts.append("\nChosen grid point per season (2021-26), in the registry's key order:\n\n| Variant | "
                         + " | ".join(map(str, D.TARGETS)) + " |\n|---|" + "---|" * 6)
            for n in tuned:
                parts.append(f"| {n} | " + " | ".join(chosen(n, pos)) + " |")
        parts.append("")
    S.RESULTS.write_text(json.dumps(res, indent=0, default=float))
    text = (REP / "foundation_bakeoff_text.md").read_text()
    a, b = text.index("<!-- tables -->"), text.index("<!-- /tables -->")
    (REP / "foundation_bakeoff.md").write_text(text[:a] + "<!-- tables -->\n" + "\n".join(parts) + "\n" + text[b:])
    print("written", REP / "foundation_bakeoff.md")


if __name__ == "__main__":
    main()
