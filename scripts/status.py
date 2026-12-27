"""One status table: every availability status string, from every source, in one place
(standard library only).

Sleeper's `injury_status` and roster `status`, the nflverse injury report's `report_status` and
the nflverse weekly roster's `status` all describe the same thing in different words. Each module
used to keep its own list of which strings mean "out", and the lists disagreed: a holdout (DNR)
was the expected starting QB in one place and out in another (reports/lineup_status_inventory.md).
Here every string maps to one of six categories, and the questions the app asks are predicates
on the category.

    import status as AV               # "availability"; see the note on the name below
    AV.category("PUP")            -> "long_term"
    AV.is_out_now("DNR")          -> True     ruled out this week: chance of playing 0
    AV.expected_out("Doubtful")   -> True     won't be started, counts as out for his teammates
    AV.is_long_term("Out")        -> False    out this week only; later weeks unknown
    AV.report_status("Sus")       -> "Out"    in the injury report's terms
    AV.merge("Questionable", "IR") -> "Out"   the more serious of report and Sleeper
    AV.practice("Did Not Participate In Practice") -> "dnp"

Import it as `AV`, never as `status`: a dozen functions in scripts/ already have a local or a
parameter called `status` (features.PlayProbability.p, waivers.lineup_entry, returns.absence,
def_components and def_absences' player loops, build_board.main), and there the bare module name
is the local string: `status.expected_out(status)` raises AttributeError or UnboundLocalError.
`ST` is taken by `stats` in eight scripts. Nothing in scripts/ binds `AV` (tests/test_status.py
checks).

The rule where the old lists disagreed (CLAUDE.md: "the more serious of the nflverse report and
Sleeper's status counts"; value = chance of playing x value if he plays):
- NA, DNR and COV are not available this week, everywhere: chance of playing 0, never a lineup
  or waiver suggestion, skipped as the expected starting QB, out for the defense card, and out
  for his teammates' roles (rule 3). So are NFI and Suspended, which some lists missed.
- Doubtful is expected out (he played under 1% of the time, 2020-25) but not ruled out.
- Out is this week only. A reserve list (IR, PUP, NFI, suspended, COV) and a player who isn't
  with the team (NA, DNR, practice squad) are long term: no return date until news gives one.
- A status string nobody has listed counts as questionable (in doubt, check news): the learned
  table's default for an unknown listing has always been 0.6. `known()` tells them apart.
- Letter case and a reason in brackets don't matter: "OUT" and "Out (Coach's Decision)" are Out.
  So the matrix rows' "IR (off report)" (missed games while off the report) is IR: expected out
  and long term. Its chance of playing is the row's learned chance of being back (at most 0.245
  in the 1,678 cached rows of 2020-26), which the row already carries; don't ask `known_p_play`.
"""
from __future__ import annotations

import re

HEALTHY = "healthy"                  # no listing, or active
QUESTIONABLE = "questionable"        # in doubt: ranked on his healthy value x chance of playing
DOUBTFUL = "doubtful"                # expected out, not ruled out
OUT = "out_this_week"                # ruled out this week; next week unknown
LONG_TERM = "long_term"              # on a reserve list: out until activated
NOT_WITH_TEAM = "not_with_team"      # not on the active roster for another reason
CATEGORIES = (HEALTHY, QUESTIONABLE, DOUBTFUL, OUT, LONG_TERM, NOT_WITH_TEAM)

# How serious each category is this week, for "the more serious of the two sources counts".
SEVERITY = {HEALTHY: 0, QUESTIONABLE: 1, DOUBTFUL: 2, OUT: 3, LONG_TERM: 3, NOT_WITH_TEAM: 3}

# THE table. Every status string seen in the code or the data (tests/test_status.py lists where).
STATUS = {
    # Sleeper injury_status; the first three are also the nflverse report_status values.
    "Questionable": QUESTIONABLE,
    "Doubtful": DOUBTFUL,
    "Out": OUT,
    "IR": LONG_TERM,                 # injured reserve
    "PUP": LONG_TERM,                # physically unable to perform
    "NFI": LONG_TERM,                # non-football injury list
    "Sus": LONG_TERM,                # suspended (Sleeper's spelling)
    "Suspended": LONG_TERM,
    "COV": LONG_TERM,                # reserve/COVID-19 (legacy)
    "DNR": NOT_WITH_TEAM,            # did not report (holdout)
    "NA": NOT_WITH_TEAM,             # not active: practice squad, exempt, unsigned
    # nflverse report_status extras.
    "Note": HEALTHY,                 # a note on the report, not a game status
    "Probable": HEALTHY,             # retired by the NFL in 2016; kept for old rows
    # Sleeper roster status (the player's `status` field).
    "Active": HEALTHY,
    "Inactive": NOT_WITH_TEAM,       # not on an active roster
    "Injured Reserve": LONG_TERM,
    "Physically Unable to Perform": LONG_TERM,
    "Non Football Injury": LONG_TERM,
    "Practice Squad": NOT_WITH_TEAM,
    # nflverse weekly roster status.
    "ACT": HEALTHY,
    "INA": OUT,                      # game-day inactive
    "RES": LONG_TERM,                # reserve (IR, PUP, NFI, designated to return)
    "SUS": LONG_TERM,
    "RSN": LONG_TERM,                # reserve/suspended
    "DEV": NOT_WITH_TEAM,            # practice squad
    "CUT": NOT_WITH_TEAM,
    "RET": NOT_WITH_TEAM,            # retired
    "RSR": NOT_WITH_TEAM,            # reserve/retired
    "NWT": NOT_WITH_TEAM,            # not with team
    "EXE": NOT_WITH_TEAM,            # exempt
    "E01": NOT_WITH_TEAM,
    "E14": NOT_WITH_TEAM,            # exempt, international pathway
    "UFA": NOT_WITH_TEAM,
    "RFA": NOT_WITH_TEAM,
    "TRC": NOT_WITH_TEAM,            # traded (contract moved)
    "TRD": NOT_WITH_TEAM,            # traded
    "TRT": NOT_WITH_TEAM,
}

# The table's spelling for any letter case ("OUT", "questionable" -> "Out", "Questionable"); where
# two spellings differ only by case ("Sus", "SUS") the first listed stands for both.
_SPELLING: dict = {}
for _s in STATUS:
    _SPELLING.setdefault(_s.casefold(), _s)

# Sleeper league settings that open the IR slot to a status (IR, PUP and NFI always qualify).
IR_SLOT_SETTING = {"Out": "reserve_allow_out", "Doubtful": "reserve_allow_doubtful", "Sus": "reserve_allow_sus",
                   "Suspended": "reserve_allow_sus", "COV": "reserve_allow_cov", "NA": "reserve_allow_na",
                   "DNR": "reserve_allow_dnr"}
IR_SLOT_ALWAYS = ("IR", "PUP", "NFI")

# A teammate with a chance of playing under this is expected out this week (rule 3). Read it through
# out_now_p(): a derived value waits behind scripts/derived_out_now.py's switch (off).
OUT_NOW_P = 0.5
# A player with a chance of playing under this, listed or not, is in doubt (in_doubt).
IN_DOUBT_P = 0.95
# An unlisted starter in doubt who misses less often than this gets the star only: no "no cover"
# card and no "check news" suggestion (slight_doubt; review, 5 Dec 2026).
SLIGHT_MISS = 0.10
# A bench player with no listing and at least this chance is a sound sub or backup (sub_sound).
SUB_SOUND_P = 0.5


def _derived(name: str, today: float) -> float:
    """Today's value, or the derived one when derived_r6 switches `name` on (reports/availability_cuts.md). Every
    reader of the three cuts goes through in_doubt_p, slight_miss and sub_sound_p, so the board's flags
    (players[].in_doubt) carry the switch to the page."""
    import derived_r6
    return derived_r6.availability_cut(name, today)


def in_doubt_p(pos=None) -> float:
    """The in-doubt cut. A QB reads derived_r6's QB_IN_DOUBT_P when it is named on (on as shipped, 0.83; owner, 24 Dec
    2026; off: the shared cut, as every other position); every other position, and a call without one, reads exactly
    what it always did."""
    if pos == "QB":
        import derived_r6
        if derived_r6.named_on("QB_IN_DOUBT_P"):
            return derived_r6.VALUES["QB_IN_DOUBT_P"]
    return _derived("IN_DOUBT_P", IN_DOUBT_P)


def in_doubt_cuts() -> dict:
    """The in-doubt cut by position as the board carries it (board.in_doubt_p): "default" for every position, and
    QB, the one position whose cut can differ (in_doubt_p). The page's fallback for a row without in_doubt reads
    it, so the page never keeps a cut of its own; with QB_IN_DOUBT_P on (as shipped) QB reads 0.83 and default 0.95; off
    both read 0.95."""
    return {"default": in_doubt_p(), "QB": in_doubt_p("QB")}


def slight_miss(calibrated: bool = True) -> float:
    """The slight-miss cut for a chance on the scale it is served on. `calibrated`: play_calib recalibrated this
    chance. With PLAY_CALIB on, an uncalibrated chance (QB, K, a row the layer skips) keeps today's SLIGHT_MISS: the
    re-derived cut belongs to the recalibrated scale only."""
    import derived_r6
    if not calibrated and derived_r6.named_on("PLAY_CALIB"):
        return SLIGHT_MISS
    return _derived("SLIGHT_MISS", SLIGHT_MISS)


def sub_sound_p() -> float:
    return _derived("SUB_SOUND_P", SUB_SOUND_P)


# ---------------------------------------------------------------------------
# Reading a status
# ---------------------------------------------------------------------------
def norm(status) -> str | None:
    """The status string as the table spells it: trimmed, without a reason in brackets
    ("Out (Coach's Decision)" -> "Out"), in the table's letter case ("OUT" -> "Out"); None for
    nothing. A string the table doesn't have comes back trimmed, as written."""
    if not status or not isinstance(status, str):
        return None
    s = status.split(" (")[0].strip()
    if not s or s in STATUS:
        return s or None
    return _SPELLING.get(s.casefold(), s)


def known(status) -> bool:
    """Is this string in the table (or empty)? An unknown one is worth a warning."""
    s = norm(status)
    return s is None or s in STATUS


def category(status) -> str:
    """One of CATEGORIES. No status is healthy; a string nobody listed is questionable."""
    s = norm(status)
    if s is None:
        return HEALTHY
    return STATUS.get(s, QUESTIONABLE)


def severity(status) -> int:
    return SEVERITY[category(status)]


def more_serious(a, b):
    """The more serious of two statuses this week (the first on a tie)."""
    return b if severity(b) > severity(a) else a


def player_category(sp: dict | None) -> str:
    """A Sleeper player object's category: the more serious of his injury_status and his roster
    status ("Inactive", "Injured Reserve", ...). When both rule him out, the one that also rules
    out the coming weeks counts (injury_status "Out" on an "Injured Reserve" roster status is
    long term), so is_long_term can be asked of the answer."""
    sp = sp or {}
    a, b = category(sp.get("injury_status")), category(sp.get("status"))
    if SEVERITY[a] != SEVERITY[b]:
        return a if SEVERITY[a] > SEVERITY[b] else b
    return b if a == OUT else a


def player_out_now(sp: dict | None) -> bool:
    """Is this Sleeper player ruled out this week, by either field (injury_status "Out", or a
    roster status such as "Injured Reserve" or "Inactive")?"""
    return SEVERITY[player_category(sp)] >= 3


# ---------------------------------------------------------------------------
# The questions the app asks
# ---------------------------------------------------------------------------
def is_healthy(status) -> bool:
    return category(status) == HEALTHY


def is_questionable(status) -> bool:
    return category(status) == QUESTIONABLE


def is_out_now(status) -> bool:
    """Ruled out this week: his chance of playing is 0 and nobody should start him."""
    return SEVERITY[category(status)] >= 3


def expected_out(status) -> bool:
    """Ruled out or Doubtful: not started, not a waiver target for this week, and out for his
    teammates' roles (rule 3). With no return timeline, later weeks count half."""
    return SEVERITY[category(status)] >= 2


def is_long_term(status) -> bool:
    """On a reserve list or not with the team: out for every coming week until news says
    otherwise (Future lineups and Coming weeks show 0)."""
    return category(status) in (LONG_TERM, NOT_WITH_TEAM)


def known_p_play(status) -> float | None:
    """The chance of playing the status fixes on its own: 0 when ruled out, else None (learned
    from injury reports and practice: features.PlayProbability)."""
    return 0.0 if is_out_now(status) else None


def report_status(status) -> str | None:
    """Any status in the injury report's terms: None, "Questionable", "Doubtful" or "Out".
    The learned chance-of-playing table and the expected starting QB are keyed on these."""
    return {HEALTHY: None, QUESTIONABLE: "Questionable", DOUBTFUL: "Doubtful"}.get(category(status), "Out")


def merge(report, live) -> str | None:
    """The injury report's status and Sleeper's live status as one, in the report's terms: the
    more serious counts (Questionable on Friday, inactive on Sunday); the report's on a tie."""
    return report_status(more_serious(report, live))


def reason(status) -> str | None:
    """Why he's unavailable, in the page's words, or None when he isn't."""
    s, c = norm(status), category(status)
    if c in (HEALTHY, QUESTIONABLE):
        return None
    if c == DOUBTFUL:
        return "doubtful"
    if c == OUT:
        return "out"
    if s in ("Sus", "Suspended", "SUS", "RSN"):
        return "suspended"
    if s in ("IR", "PUP", "NFI"):
        return s
    if s in ("Injured Reserve", "RES"):
        return "IR"
    if s == "Physically Unable to Perform":
        return "PUP"
    if s == "Non Football Injury":
        return "NFI"
    if s == "COV":
        return "COVID list"
    if s == "DNR":
        return "did not report"
    return "not on the active roster"


# Ruled long-term by the words (owner, 3 Dec 2026: "How did we miss the injury/surgery?").
# Sleeper's injury_status, injury_body_part and injury_notes (and the injury report's text) can
# say that an absence is longer than the coming game even while the status is a plain Out: a
# surgery, a reserve-list designation, the season, weeks. Small, explicit and conservative: a
# body part alone ("Knee", "Knee - Meniscus") stays a knock, and a clause that negates the word
# ("no surgery", "avoids surgery", "won't need surgery") does not count.
LONG_TERM_RESERVE_WORDS = ("injured reserve", "reserve list", "reserve/", "designated to return",
                           "season-ending", "season ending", "for the season", "rest of the season",
                           "out for season")
LONG_TERM_RESERVE_TOKENS = ("IR",)        # whole word, upper case: "IR", "placed on IR"
LONG_TERM_OUT_WORDS = ("surgery", "surgical", "multiple weeks", "several weeks", "weeks")
LONG_TERM_NEGATIONS = ("no ", "not ", "avoid", "won't", "wont ", "without", "doesn't", "does not",
                       "ruled out surgery", "rule out surgery")


def ruled_long_term(*texts) -> str | None:
    """Do these texts (Sleeper's injury_status, injury_body_part, injury_notes; the injury
    report's text) say the absence is longer than the coming game? The verdict:
    - LONG_TERM  a reserve list or the season (injured reserve, IR, designated to return,
                 season-ending): priced as a reserve-list player (later weeks 0, returns);
    - OUT        a surgery or "weeks": ruled out this week, later weeks by his status's curve;
    - None       nothing says so (a body part alone, an empty note).
    A ruled verdict is never "hurt in the game just played" (returns.ruled_out_state): the
    status is a ruling, not left over from the game. One reading for every caller."""
    import re
    verdict = None
    for t in texts:
        if not isinstance(t, str) or not t.strip():
            continue
        for clause in re.split(r"[.;,()]|\s-\s", t):
            low = " " + clause.lower().strip() + " "
            if not low.strip() or any(n in low for n in LONG_TERM_NEGATIONS):
                continue
            if any(w in low for w in LONG_TERM_RESERVE_WORDS) or any(
                    re.search(r"\b" + k + r"\b", clause) for k in LONG_TERM_RESERVE_TOKENS):
                return LONG_TERM
            if any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in LONG_TERM_OUT_WORDS):
                verdict = OUT
    return verdict


def ir_slot_ok(status, league_settings: dict | None) -> bool:
    """May he sit in the fantasy IR slot? IR, PUP and NFI always; the others when the league's
    Sleeper setting (reserve_allow_*) is on. Never in a league with no IR slot (its settings'
    reserve_slots 0 or missing); league_settings None (not known) checks the status alone."""
    if league_settings is not None and not league_settings.get("reserve_slots"):
        return False
    s = norm(status)
    if s in IR_SLOT_ALWAYS:
        return True
    key = IR_SLOT_SETTING.get(s or "")
    return bool(key and (league_settings or {}).get(key))


# ---------------------------------------------------------------------------
# Practice
# ---------------------------------------------------------------------------
NON_INJURY = re.compile(r"not injury|\brest(?:ing)?\b|personal", re.I)


def non_injury(reason: str | None) -> bool:
    """A practice line's reason that is no injury: "Not injury related - resting player",
    "- personal matter", "Rest", "Resting Veteran" (nflverse's practice_primary_injury). Illness
    is not one: it is read like an injury."""
    return bool(reason and isinstance(reason, str) and NON_INJURY.search(reason))


def reason_class(reason: str | None) -> str | None:
    """The reason behind a report line in one word, for the chance-of-playing table
    (features.PlayProbability): "ni" (not an injury: rest, personal), "inj" (any other reason,
    illness included) or None (no reason known: the pooled cell is read)."""
    if not reason or not isinstance(reason, str) or not reason.strip():
        return None
    return "ni" if non_injury(reason) else "inj"


def practice(text) -> str:
    """A practice status in four words: "dnp", "limited", "full" or "none" (not listed).
    Reads the nflverse report ("Did Not Participate In Practice") and short forms."""
    p = (text or "").strip().lower() if isinstance(text, str) else ""
    if "did not" in p or p in ("dnp", "out"):
        return "dnp"
    if "limited" in p:
        return "limited"
    if "full" in p:
        return "full"
    return "none"


# ---------------------------------------------------------------------------
# Rule 5 and the page's asterisk: a player in doubt
# ---------------------------------------------------------------------------
def in_doubt(status=None, p_play: float | None = None, hurt: bool = False, pos=None) -> bool:
    """One definition of "in doubt" (coverage audit P2, 4 Dec 2026): the page's asterisk and
    healthy number, rule 5's auto-subs and late swaps, and the "check news" suggestion all read it
    (the board writes it per player as players[].in_doubt).
    - A chance of playing of 0, or a status that rules him out, is not in doubt: he is out.
      `hurt` (model.hurt_pending: Sleeper's Out left over from the game he was hurt in, with the
      hurt family's chance above 0) overrides the status.
    - With a chance: under in_doubt_p(pos) (95%; a QB 83%) whether listed or not (a learned chance from practice
      or the depth chart counts like a listing), or any listing at all (Questionable, Doubtful,
      a string nobody has named).
    - Without one: Questionable, Doubtful or an unknown listing (category).
    `pos`: the player's position; only a QB's cut can differ (in_doubt_p, derived_r6 QB_IN_DOUBT_P, on: 0.83)."""
    if p_play is not None and p_play <= 0:
        return False
    if hurt:
        return True
    if is_out_now(status):
        return False
    if p_play is not None:
        return p_play < in_doubt_p(pos) or category(status) != HEALTHY
    return category(status) in (QUESTIONABLE, DOUBTFUL)


def slight_doubt(status=None, p_play: float | None = None, hurt: bool = False, calibrated: bool = False,
                 pos=None) -> bool:
    """In doubt only on a learned chance just under IN_DOUBT_P: no listing, not hurt_pending, and a
    miss chance under SLIGHT_MISS (Okonkwo at 92%). He keeps the page's star and can still get an
    auto-sub when one is spare, but no "nobody can cover him" card and no "check news" line.
    `calibrated`: play_calib recalibrated this chance (model.chance_recalibrated); only then is the cut the
    re-derived one (slight_miss). `pos` reaches in_doubt only (a QB's in-doubt cut); SLIGHT_MISS is the same for all."""
    return (in_doubt(status, p_play, hurt, pos) and not hurt and category(status) == HEALTHY
            and p_play is not None and 1 - p_play < slight_miss(calibrated))


def sub_sound(status=None, p_play: float | None = None, hurt: bool = False) -> bool:
    """A sound sub or late-swap backup (rule 5): no listing, not hurt_pending, and at least SUB_SOUND_P
    to play (no chance known counts as sound). The in-doubt bar (95%; a QB 83%) is for starters; a bench player
    at 70% unlisted is still a sound sub, ranked on his expected points (exp_pts, already x chance)."""
    return not hurt and category(status) == HEALTHY and (p_play is None or p_play >= sub_sound_p())


# ---------------------------------------------------------------------------
# Rule 3: teammates expected out this week
# ---------------------------------------------------------------------------
def out_now_p() -> float:
    """Rule 3's cut: OUT_NOW_P, or its derived value while scripts/derived_out_now.py names it on (off: today's
    0.5, so a test that patches OUT_NOW_P still moves it)."""
    import derived_out_now
    return derived_out_now.value("OUT_NOW_P", OUT_NOW_P)


def likely_out(status=None, p_play: float | None = None) -> bool:
    """Is he expected to miss this week? A status that rules him out always says yes, whatever
    chance of playing came with it (a caller that still gives NA or NFI the unknown listing's
    0.6 gets the same answer as one that gives 0). Otherwise by his chance of playing when we
    have one (under OUT_NOW_P: Doubtful, and Questionable after no practice), else by his status
    (expected_out)."""
    if is_out_now(status):
        return True
    if p_play is not None:
        return p_play < out_now_p()
    return expected_out(status)


def out_now(entries, gone=()) -> set:
    """Rule 3's out_now, one definition for the board, the matrix rows and own_model: the ids
    expected to miss this week, plus `gone` (ids no longer on the team they last played for:
    traded or released, or absent off the report).
    entries: (id, status, chance of playing or None) for every player with a listing."""
    out = {i for i in gone if i}
    out.update(i for i, st, pp in entries if i and likely_out(st, pp))
    return out
