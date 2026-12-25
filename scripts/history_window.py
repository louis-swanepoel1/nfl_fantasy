"""The adoption window (standard library; longer history, owner 25 Dec 2026: "Widen; old seasons pooled only").

Two windows: "six" (today: every position scored 2021-2026, every season in the season check and the count) and
"wide" (the registered frame of idea `longer_history`, reports/registry/longer_history.jsonl): QB, K and DEF
scored from 2013, RB, WR and TE from 2019; a season before POOLED_ONLY_BEFORE counts in the pooled gain and SE
only. A pre-2021 season is fitted on built seasons from FIT_FROM (QB/K/DEF 2012: snap counts; RB/WR/TE 2018: the
three PFR inputs, never filled with a constant) with model.ramp_share's six-season cut lifted.

The constants live here until reports/longer_history_protocol.patch lands in scripts/protocol.py (ADOPT_FROM,
seasons_for there); tests/test_history_window.py checks both agree when it has. Nothing live reads this module.
"""
from __future__ import annotations

FIRST_SCORED = 2021          # = protocol.FIRST_SCORED (today's first scored season)
CURRENT = 2026               # = protocol.CURRENT
POOLED_ONLY_BEFORE = 2021    # a season before this is pooled only (gain and SE; no season check, no count)
ADOPT_FROM = {"QB": 2013, "K": 2013, "DEF": 2013, "RB": 2019, "WR": 2019, "TE": 2019}
FIT_FROM = {"QB": 2012, "K": 2012, "DEF": 2012, "RB": 2018, "WR": 2018, "TE": 2018}
WINDOWS = ("six", "wide")


class Window:
    """Which seasons are scored at each position, which are pooled only, and where a pre-2021 fit starts."""

    def __init__(self, name: str = "six", current: int = CURRENT):
        if name not in WINDOWS:
            raise ValueError(f"unknown window {name!r} (one of {', '.join(WINDOWS)})")
        self.name, self.current = name, int(current)

    @property
    def wide(self) -> bool:
        return self.name == "wide"

    def seasons_for(self, pos: str | None = None) -> list[int]:
        """Scored seasons of a position (ALL or None: the union over positions)."""
        if not self.wide:
            return list(range(FIRST_SCORED, self.current + 1))
        first = ADOPT_FROM.get(pos, min(ADOPT_FROM.values()))
        return list(range(first, self.current + 1))

    def all_seasons(self, positions=None) -> list[int]:
        got = set()
        for p in (positions or ADOPT_FROM):
            got.update(self.seasons_for(p))
        return sorted(got)

    def pooled_only(self, seasons) -> list[int]:
        """The seasons of `seasons` that count in the pooled gain and SE only (none in the six-season window)."""
        return [s for s in seasons if self.wide and s < POOLED_ONLY_BEFORE]

    def fit_from(self, pos: str) -> int:
        """First training season of a pre-2021 fit (seasons from 2021 keep today's training rows, from 2020)."""
        return FIT_FROM[pos]

    def __repr__(self):
        return f"Window({self.name!r})"


def seasons_for(pos: str | None = None, wide: bool = False) -> list[int]:
    return Window("wide" if wide else "six").seasons_for(pos)


def pooled_only(seasons, wide: bool = True) -> list[int]:
    return Window("wide" if wide else "six").pooled_only(seasons)
