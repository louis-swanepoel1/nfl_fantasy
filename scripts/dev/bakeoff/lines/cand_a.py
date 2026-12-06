"""Candidate (a): WR = E6+s (champion as a third member) against the shipped E4+s and the champion."""
from __future__ import annotations

import sys

import common as C
import adopt as A


def main(pos="WR", names=("E6+s", "E6", "E4")):
    I, M, S = C.load(pos)
    k = C.base_mask(M, S, ["champ", "ship"] + list(names))
    print(f"### Candidate (a) at {pos}: rows {int(k.sum())}\n")
    print("Against the shipped recipe (ship):\n")
    print(A.header(pos))
    print(A.row("control (ship vs itself)", A.evaluate(M, pos, S["ship"], S["ship"], k), pos))
    for n in names:
        print(A.row(n, A.evaluate(M, pos, S["ship"], S[n], k), pos))
    print("\nAgainst the champion:\n")
    print(A.header(pos))
    for n in ("ship",) + tuple(names):
        print(A.row(n, A.evaluate(M, pos, S["champ"], S[n], k), pos))


if __name__ == "__main__":
    main(*(sys.argv[1:2] or ["WR"]))
