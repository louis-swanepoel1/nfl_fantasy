"""Display rules shared by every view (owner, 4 Dec 2026: "Change defense names to team name
excluding city, i.e. buccaneers. Also, in schedules there's LA. I need it to be LAR or LAC").

- `def_name`: a defence is shown by its nickname ("Buccaneers"), never "Tampa Bay Buccaneers".
  Sleeper's DEF objects carry first_name = city, last_name = nickname. Ids and keys are unchanged.
- `page_board`: the one choke point where a board is written for the page. nflverse codes the
  Rams "LA"; Sleeper and the owner say "LAR". Every team code on the page (dict keys, values,
  "@LA", "vs LA", "LA's line ...") reads LAR there. Internal codes and joins keep nflverse's "LA".
"""
from __future__ import annotations

import re

# nflverse code -> the code the page shows (Chargers are LAC in both sources).
PAGE_TEAM = {"LA": "LAR"}
_CODE = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(map(re.escape, PAGE_TEAM)) + r")(?![A-Za-z0-9])")


def def_name(sp: dict, pid: str = "") -> str:
    """A defence's shown name: its nickname (last_name), else first + last, else the id."""
    last = (sp.get("last_name") or "").strip()
    if last:
        return last
    return f"{sp.get('first_name', '') or ''} {sp.get('last_name', '') or ''}".strip() or pid


def page_team(code):
    """A team code as the page shows it ("LA" -> "LAR"); anything else unchanged."""
    return PAGE_TEAM.get(code, code) if isinstance(code, str) else code


def page_text(s: str) -> str:
    """Every standalone team code in a string, as the page shows it ("@LA" -> "@LAR")."""
    return _CODE.sub(lambda m: PAGE_TEAM[m.group(1)], s) if "LA" in s else s


def page_board(obj):
    """A copy of a board with every team code (keys and strings) as the page shows it."""
    if isinstance(obj, dict):
        return {(page_text(k) if isinstance(k, str) else k): page_board(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [page_board(v) for v in obj]
    if isinstance(obj, str):
        return page_text(obj)
    return obj
