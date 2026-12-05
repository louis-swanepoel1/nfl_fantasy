"""fsg/game.py: the game (g_*, table gm) and each team's side of it (t_g_*, table tw) (design:
reports/foundation_design.md 1.1 S9, 1.2 "Game lines" and "Schedule and weather", 1.5 "Rest and travel", "Referee
crew", 3.2-3.5; job 6 of section 7).

Groups:
  game       (gm) g_total (the closing total), g_spread_home (+ = home favoured), g_spread_abs, g_home_wp (the
             moneylines' home win chance, margin removed), g_shootout (total 50+ and spread within 3.5, as
             script_adj), g_div, g_neutral, g_intl, g_thu, g_mon, g_sat, g_ko_hour_et (kickoff hour, US Eastern);
             roof type g_roof_dome / g_roof_retract / g_roof_out, g_roof_closed_prior (a retractable roof's share
             of closed games at that stadium before this one), g_turf; weather bands from climate g_wx_temp_clim,
             g_wx_wind_clim, g_wx_cold, g_wx_windy, g_wx_clim_n. No referee columns: decision 5.
  game_team  (tw) t_g_home, t_g_spread (+ = this team favoured), t_g_implied, t_g_opp_implied, t_g_li (log of
             implied over the week's mean), t_g_wp, t_g_fav7, t_g_dog7, t_g_rest, t_g_opp_rest, t_g_rest_diff,
             t_g_short_rest, t_g_bye_last, t_g_tz_change, t_g_west_early, t_g_road_n

A team's side of the game is on the team table (`t_g_*`), not on gm: a player's row joins gm by game_id alone and
cannot pick its side, while tw joins through his team (and the opponent's defense through o_*). The opponent's
side of a line is t_g_opp_implied; rest and travel of the opponent are t_g_opp_rest and t_g_rest_diff.

Point-in-time (the row's own game, before kickoff): only the `schedule` record (class pregame, dated 90 minutes
before kickoff: the closing lines, rest, roof, surface, stadium, kickoff, location; never its `referee`). Weather
as played, the final score and the starting quarterbacks are the `results` source (class game): they reach a row
only for earlier games (the climate table). A retractable roof's state is never read for the row's own game:
the own record's roof says only whether the stadium is a fixed dome or open air ("dome" / "outdoors"); "open",
"closed" or blank means the type comes from the stadium's earlier games (retractable when any was "open" or
"closed"), and whether this game's roof is open is unknown. History has no dated forecast, so the weather columns
are climate: the mean temperature and wind of the stadium's earlier games in the same calendar month (indoors: no
weather, wind 0). Live will have the same columns from the same facts (lines of the moment, the published roof
type, climate); the Open-Meteo forecast stays a live display input until dated forecasts are recorded.

Champion parity (tests.test_fs_team): t_g_implied = total / 2 + spread / 2, t_g_spread = the team's spread,
g_total - 44 = the champion's `total`, t_g_short_rest = rest < 6, all equal to matrix.week_rows' values where the
lines exist. Where they don't, the champion substitutes 44 and 0 (or a points-based proxy); the store leaves null.

Decisions (the simplest reading where the design left a choice):
 1. t_g_li's week mean is over the week's games whose lines the row can see (dated before its kickoff), its own
    included: a Thursday row sees fewer games than a Sunday one (the champion uses every closing line of the week).
 2. Time zones are each team's home zone in hours from US Eastern (Arizona counted with the Pacific teams: the
    season is mostly under daylight time); a game abroad takes its city's (INTL, by its venue's prefix, decision 6);
    a neutral US site, the home team's. t_g_west_early: a Mountain or Pacific team kicking off before 14:00 Eastern.
 3. Road games in a row (t_g_road_n) count this season's games, this one included, that were away or at a
    neutral site; 0 for a home game.
 4. Bands: cold below COLD_F degrees, windy from WINDY_MPH of climate; indoors 0 and 0. A stadium with no earlier
    game in that month (or only games without weather) has null climate.
 5. Referee crew: not built. The design wants the own game's crew (penalty, pass-interference and points rates
    of its earlier games), but no source dates the assignment before kickoff: games.csv fills `referee` after the
    game (blank in 2026 for Weeks 5-13 and every unplayed game, filled for older weeks), and nflverse
    `officials.csv` (S21) has no date per assignment and is a release refreshed at irregular times (on
    5 Dec 2026 it holds 2026 Week 1 only, last changed 2 Sep). History would know every crew and live none, so
    the columns are left out until assignments are recorded with the time they were first seen.
 6. Games abroad: games.csv marks them only by location "Neutral", and its stadium id, name, roof and surface can be
    the home team's (2025's Sao Paulo, Dublin, London, Berlin and Madrid games carry the home stadium's id; 2026
    PHI@JAX in London has JAX00 named "Tottenham"; 2026's Paris and Munich games say "dome"). NEUTRAL_INTL lists
    the regular-season games abroad of 2019-26 (38: 5, 0, 2, 5, 5, 5, 7, 9 a season), each with its venue, city,
    country and the venue's roof type, all published with the schedule before the season. For a listed game
    g_intl = 1, the zone is its city's, the roof type is the table's (a retractable's closed share is null: listed
    games' roof fields are not read), climate is from the venue's earlier games, and g_turf is null (an NFL pitch abroad
    can be laid over the football one); its games.csv roof and surface are never read, for it or as a later
    game's history. A neutral game not listed counts as abroad when its own stadium id has a city prefix in INTL
    (a new season's games: add them to the table when the schedule is published). Neutral US sites (2020's San
    Francisco games in Arizona, 2021 GB@NO in Jacksonville, 2022 CLE@BUF in Detroit) carry the real stadium.
    These five are the only rows where g_neutral and g_intl differ (equal within 2019 and 2023-26).
 7. g_turf: a blank surface (115 of 2026's played games) takes the stadium's latest earlier non-blank surface.
Standard library only.
"""
import datetime as dt
import math
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import features_store as FS  # noqa: E402

PREFIXES = ("g_", "t_g_")
ET = ZoneInfo("America/New_York")
COLD_F, WINDY_MPH = 40.0, 12.0
SHORT_REST = 6
TEAM_TZ = {t: 0 for t in ("ATL", "BAL", "BUF", "CAR", "CIN", "CLE", "DET", "IND", "JAX", "MIA", "NE", "NYG", "NYJ",
                          "PHI", "PIT", "TB", "WAS")}
TEAM_TZ.update({t: -1 for t in ("CHI", "DAL", "GB", "HOU", "KC", "MIN", "NO", "TEN")})
TEAM_TZ.update({"DEN": -2, **{t: -3 for t in ("ARI", "LA", "LAC", "LV", "OAK", "SD", "SEA", "SF")}})
INTL = {"LON": 5, "DUB": 5, "GER": 6, "MUN": 6, "FRA": 6, "PAR": 6, "MAD": 6, "BER": 6, "MEX": -1, "SAO": 1,
        "RIO": 1, "MEL": 14}
# Regular-season games abroad, 2019-26 (decision 6): game_id -> (venue id, city, country, roof type). Found through
# games.csv's location "Neutral"; venues from the published schedule (announced before each season). The venue id
# is nflverse's where it has one (LON00 Wembley, LON02 Tottenham, GER00 Allianz Arena, FRA00 Frankfurt, MEX00 Azteca,
# SAO00 Corinthians), else a new code with the city's prefix. Roof type is the stadium's build, not a game's state.
_V = {"LON00": ("London", "GB", "out"), "LON02": ("London", "GB", "out"), "GER00": ("Munich", "DE", "out"),
      "FRA00": ("Frankfurt", "DE", "retract"), "BER00": ("Berlin", "DE", "out"), "MEX00": ("Mexico City", "MX", "out"),
      "SAO00": ("Sao Paulo", "BR", "out"), "RIO00": ("Rio de Janeiro", "BR", "out"), "DUB00": ("Dublin", "IE", "out"),
      "MAD01": ("Madrid", "ES", "retract"), "PAR00": ("Paris", "FR", "out"), "MEL00": ("Melbourne", "AU", "out")}
NEUTRAL_INTL = {g: (v,) + _V[v] for g, v in {
    "2019_05_CHI_OAK": "LON02", "2019_06_CAR_TB": "LON02", "2019_08_CIN_LA": "LON00", "2019_09_HOU_JAX": "LON00",
    "2019_11_KC_LAC": "MEX00",
    "2021_05_NYJ_ATL": "LON02", "2021_06_MIA_JAX": "LON02",
    "2022_04_MIN_NO": "LON02", "2022_05_NYG_GB": "LON02", "2022_08_DEN_JAX": "LON00", "2022_10_SEA_TB": "GER00",
    "2022_11_SF_ARI": "MEX00",
    "2023_04_ATL_JAX": "LON00", "2023_05_JAX_BUF": "LON02", "2023_06_BAL_TEN": "LON02", "2023_09_MIA_KC": "FRA00",
    "2023_10_IND_NE": "FRA00",
    "2024_01_GB_PHI": "SAO00", "2024_05_NYJ_MIN": "LON02", "2024_06_JAX_CHI": "LON02", "2024_07_NE_JAX": "LON00",
    "2024_10_NYG_CAR": "GER00",
    "2025_01_KC_LAC": "SAO00", "2025_04_MIN_PIT": "DUB00", "2025_05_MIN_CLE": "LON02", "2025_06_DEN_NYJ": "LON02",
    "2025_07_LA_JAX": "LON00", "2025_10_ATL_IND": "BER00", "2025_11_WAS_MIA": "MAD01",
    "2026_01_SF_LA": "MEL00", "2026_03_BAL_DAL": "RIO00", "2026_04_IND_WAS": "LON02", "2026_05_PHI_JAX": "LON02",
    "2026_06_HOU_JAX": "LON00", "2026_07_PIT_NO": "PAR00", "2026_09_CIN_ATL": "MAD01", "2026_10_NE_DET": "GER00",
    "2026_11_MIN_SF": "MEX00"}.items()}

GAME = ["g_total", "g_spread_home", "g_spread_abs", "g_home_wp", "g_shootout", "g_div", "g_neutral", "g_intl",
        "g_thu", "g_mon", "g_sat", "g_ko_hour_et"]
ROOF = ["g_roof_dome", "g_roof_retract", "g_roof_out", "g_roof_closed_prior", "g_turf"]
WX = ["g_wx_temp_clim", "g_wx_wind_clim", "g_wx_cold", "g_wx_windy", "g_wx_clim_n"]
SIDE = ["t_g_home", "t_g_spread", "t_g_implied", "t_g_opp_implied", "t_g_li", "t_g_wp", "t_g_fav7", "t_g_dog7"]
REST = ["t_g_rest", "t_g_opp_rest", "t_g_rest_diff", "t_g_short_rest", "t_g_bye_last", "t_g_tz_change",
        "t_g_west_early", "t_g_road_n"]


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def _kick(rec):
    return dt.datetime.strptime(rec["kickoff_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


def _ml_prob(ml):
    ml = _num(ml)
    if ml is None or ml == 0:
        return None
    return 100.0 / (ml + 100.0) if ml > 0 else -ml / (-ml + 100.0)


def home_wp(rec):
    """The home side's win chance from the moneylines, the bookmaker's margin removed."""
    h, a = _ml_prob(rec.get("home_moneyline")), _ml_prob(rec.get("away_moneyline"))
    return h / (h + a) if h is not None and a is not None and h + a > 0 else None


def _abroad(rec):
    """(venue id, city, country, roof type) for a game abroad, or None (decision 6). A neutral game outside the
    table whose own stadium id has a city prefix in INTL is abroad too (a later season's game not yet listed)."""
    if rec.get("location") != "Neutral":
        return None
    hit = NEUTRAL_INTL.get(rec.get("game_id"))
    if hit:
        return hit
    sid = str(rec.get("stadium_id") or "")
    return (sid, sid[:3], None, None) if sid[:3] in INTL else None


def _intl(rec):
    return _abroad(rec) is not None


def venue(rec):
    """The stadium key for climate, roof and surface history: the table's venue abroad, else games.csv's id."""
    a = _abroad(rec)
    return a[0] if a else rec.get("stadium_id")


def _listed(rec):
    """A table game abroad: games.csv's roof, surface and stadium for it may be the home team's (decision 6)."""
    return rec.get("location") == "Neutral" and rec.get("game_id") in NEUTRAL_INTL


# ---------------------------------------------------------------------------------------------- roof and climate
def _past(view):
    """{stadium_id: [schedule records of games before this week]} and {game_id: result} for the visible past (known
    before the row's week only: the same for every kickoff of the week). Memo per as-of week."""
    key = ("g6_past", view.season, view.week)
    hit = view.memo.get(key)
    if hit is None:
        cut = (view.season, view.week)
        by_st, by_gid = {}, {}
        for r in view.records("schedule"):
            if r["known"] < cut:
                by_gid[r["game_id"]] = r
                if venue(r):
                    by_st.setdefault(venue(r), []).append(r)
        res = {r["game_id"]: r for r in view.records("results")}
        hit = view.memo[key] = (by_st, by_gid, res)
    return hit


def roof_type(rec, past_games):
    """"dome", "retract", "out" or None: decision in the module docstring (never this game's open or closed). A
    listed game abroad takes the table's type; listed games' own roof fields are never read (decision 6)."""
    if _listed(rec):
        return NEUTRAL_INTL[rec["game_id"]][3]
    past_games = [g for g in past_games if not _listed(g)]
    own = rec.get("roof")
    if own in ("dome", "outdoors"):
        return "dome" if own == "dome" else "out"
    kinds = {g.get("roof") for g in past_games}
    if kinds & {"open", "closed"} or own in ("open", "closed"):
        return "retract"
    if "dome" in kinds:
        return "dome"
    if "outdoors" in kinds:
        return "out"
    return None


def turf(rec, past_games):
    """1 artificial, 0 grass, None unknown: the game's surface, else the stadium's latest earlier one (decision 7).
    Listed games abroad: None (their surface field may be the home team's)."""
    if _listed(rec):
        return None
    surf = str(rec.get("surface") or "").strip()
    if not surf:
        for g in sorted(past_games, key=lambda g: g["kickoff_utc"], reverse=True):
            surf = "" if _listed(g) else str(g.get("surface") or "").strip()
            if surf:
                break
    return int(surf != "grass") if surf else None


@FS.feature("game", ROOF + WX, table="gm", sources=["schedule", "results"], classes=["pregame", "game"])
def roof_weather(view, row):
    rec = view.game(row["game_id"])
    if not rec:
        return {}
    by_st, _, res = _past(view)
    past = by_st.get(venue(rec), [])
    kind = roof_type(rec, past)
    out = {"g_roof_dome": None if kind is None else int(kind == "dome"),
           "g_roof_retract": None if kind is None else int(kind == "retract"),
           "g_roof_out": None if kind is None else int(kind == "out")}
    rp = [g.get("roof") for g in past if g.get("roof") in ("open", "closed") and not _listed(g)]
    out["g_roof_closed_prior"] = (sum(r == "closed" for r in rp) / len(rp)) if kind == "retract" and rp else None
    out["g_turf"] = turf(rec, past)
    if kind == "dome":
        out.update(g_wx_temp_clim=None, g_wx_wind_clim=0.0, g_wx_cold=0, g_wx_windy=0, g_wx_clim_n=0)
        return out
    month = _kick(rec).month
    temps, winds = [], []
    for g in past:
        if _kick(g).month != month:
            continue
        r = res.get(g["game_id"])
        if r:
            if _num(r.get("temp")) is not None:
                temps.append(r["temp"])
            if _num(r.get("wind")) is not None:
                winds.append(r["wind"])
    t = sum(temps) / len(temps) if temps else None
    w = sum(winds) / len(winds) if winds else None
    out.update(g_wx_temp_clim=t, g_wx_wind_clim=w, g_wx_cold=None if t is None else int(t < COLD_F),
               g_wx_windy=None if w is None else int(w >= WINDY_MPH), g_wx_clim_n=max(len(temps), len(winds)))
    return out


# ---------------------------------------------------------------------------------------------- lines and slot
@FS.feature("game", GAME, table="gm", sources=["schedule"], classes=["pregame"])
def lines(view, row):
    rec = view.game(row["game_id"])
    if not rec:
        return {}
    tot, sp = _num(rec.get("total")), _num(rec.get("spread"))
    ko = _kick(rec).astimezone(ET)
    return {"g_total": tot, "g_spread_home": sp, "g_spread_abs": None if sp is None else abs(sp),
            "g_home_wp": home_wp(rec),
            "g_shootout": None if tot is None or sp is None else int(tot >= 50 and abs(sp) <= 3.5),
            "g_div": _num(rec.get("div_game")), "g_neutral": int(rec.get("location") == "Neutral"),
            "g_intl": int(_intl(rec)), "g_thu": int(ko.weekday() == 3), "g_mon": int(ko.weekday() == 0),
            "g_sat": int(ko.weekday() == 5), "g_ko_hour_et": ko.hour + ko.minute / 60}


# ---------------------------------------------------------------------------------------------- the team's side
def side_lines(rec, team):
    """(spread for `team`, total, implied, opponent implied, home) from a schedule record; None where absent."""
    home = rec.get("home") == team
    sp, tot = _num(rec.get("spread")), _num(rec.get("total"))
    tsp = None if sp is None else (sp if home else -sp)
    imp = None if tsp is None or tot is None else tot / 2 + tsp / 2
    opp = None if tsp is None or tot is None else tot / 2 - tsp / 2
    return tsp, tot, imp, opp, home


def _week_mean(view):
    """Mean implied points over the week's games whose lines are visible to this view (decision 1)."""
    key = ("g6_wk", view.season, view.week, view.kickoff)
    hit = view.memo.get(key)
    if hit is None:
        imps = []
        for r in view.this_week("schedule"):
            for t in (r["home"], r["away"]):
                i = side_lines(r, t)[2]
                if i is not None:
                    imps.append(i)
        hit = view.memo[key] = (sum(imps) / len(imps)) if imps else None
    return hit


@FS.feature("game_team", SIDE, table="tw", sources=["schedule"], classes=["pregame"])
def team_lines(view, row):
    rec = view.game(row["game_id"])
    if not rec:
        return {}
    tsp, tot, imp, opp, home = side_lines(rec, row["team"])
    wk = _week_mean(view)
    hw = home_wp(rec)
    return {"t_g_home": int(home), "t_g_spread": tsp, "t_g_implied": imp, "t_g_opp_implied": opp,
            "t_g_li": None if imp is None or not wk else math.log(max(imp, 5.0) / wk),
            "t_g_wp": None if hw is None else (hw if home else 1.0 - hw),
            "t_g_fav7": None if tsp is None else int(tsp >= 7), "t_g_dog7": None if tsp is None else int(tsp <= -7)}


def loc_tz(rec):
    a = _abroad(rec)
    if a:
        return INTL.get(a[0][:3])
    return TEAM_TZ.get(rec.get("home"))


def _season_games(view):
    """{team: this season's schedule records of earlier weeks, by week} (memo per as-of week)."""
    key = ("g6_season", view.season, view.week)
    hit = view.memo.get(key)
    if hit is None:
        cut, hit = (view.season, view.week), {}
        for r in view.records("schedule"):
            if r["season"] == view.season and r["known"] < cut:
                for t in (r["home"], r["away"]):
                    hit.setdefault(t, []).append(r)
        for v in hit.values():
            v.sort(key=lambda r: r["week"])
        view.memo[key] = hit
    return hit


@FS.feature("game_team", REST, table="tw", sources=["schedule"], classes=["pregame"])
def rest_travel(view, row):
    rec = view.game(row["game_id"])
    if not rec:
        return {}
    team = row["team"]
    home = rec.get("home") == team
    rest = _num(rec.get("home_rest" if home else "away_rest"))
    orest = _num(rec.get("away_rest" if home else "home_rest"))
    lt, tt = loc_tz(rec), TEAM_TZ.get(team)
    ko = _kick(rec).astimezone(ET)
    road = not home or rec.get("location") == "Neutral"
    n = 0
    if road:
        n = 1
        for r in reversed(_season_games(view).get(team, [])):
            if r["home"] == team and r.get("location") != "Neutral":
                break
            n += 1
    return {"t_g_rest": rest, "t_g_opp_rest": orest,
            "t_g_rest_diff": None if rest is None or orest is None else rest - orest,
            "t_g_short_rest": None if rest is None else int(rest < SHORT_REST),
            "t_g_bye_last": None if rest is None else int(rest >= 13),
            "t_g_tz_change": None if lt is None or tt is None else lt - tt,
            "t_g_west_early": None if tt is None else int(tt <= -2 and ko.hour < 14),
            "t_g_road_n": n}
