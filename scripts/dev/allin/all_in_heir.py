"""All in: a stud lead lost long-term early, one clear heir (research only; owner, 16 Dec 2026).

    python3 scripts/dev/allin/all_in_heir.py register     # pre-register the trigger, before scoring
    python3 scripts/dev/allin/all_in_heir.py run          # events, outcomes, league claims -> out/all_in_heir.json

Standard library. Reads nflverse weekly player stats, weekly rosters and injury reports
(2019-26 from the shared .cache, 2015-18 fetched once into .cache/allin) and this league's cached
Sleeper transactions and drafts (sim_tx_*, sim_draft*). Nothing here is read by the live board.

Points are nflverse full-PPR points (no return yards or bonuses): the league's scoring to within
the return men, who are not this report's players.
"""
from __future__ import annotations
import csv, json, math, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
CACHE = Path("/home/user/nfl_fantasy/.cache")
OLD = CACHE / "allin"
OUT = Path(__file__).resolve().parent / "out"
REG = ROOT / "reports/registry/all_in_heir_20261216.jsonl"
IDEA = "all_in_heir"

SEASONS = range(2016, 2027)
LAST_WEEK = 17                                    # go_for_it.LAST_WEEK
KEY_SHARE = {"RB": 0.40, "WR": 0.20, "TE": 0.20}  # spikes.KEY_SHARE
STUD = 12
WINDOW = 4                                        # prior played games (lead), prior team games (heir)
MIN_GAMES = 3                                     # games needed in the lead's window
EARLY = 10                                        # event week 1-10
OTHER_MAX = 0.15                                  # another healthy teammate's share must be under this
OTHER_REL = 0.5                                   # ... and under half the heir's
GOBIG = {"RB": 12, "WR": 24, "TE": 8}             # research_go_big_tier's outcome
USABLE = {"RB": 24, "WR": 36, "TE": 12}
TOPTIER = {"RB": 12, "WR": 24, "TE": 8}
ROSTERED = {"RB": 45, "WR": 60, "TE": 16}         # the earlier reports' free-agent cut
ROSTERED_LAST = {"RB": 36, "WR": 48, "TE": 12}
RESERVE = {"RES", "PUP", "SUS", "NWT", "RSN", "EXE"}
TEAM = {"OAK": "LV", "SD": "LAC", "STL": "LA", "LAR": "LA"}

SPECS = {
    "primary": (
        "RB. Lead: (1) points a game over his last 4 played games before week w (this season, then last "
        "season's; 3+ games) rank top 12 among RBs measured the same way; (2) 40%+ of his team's backs' "
        "carries in those games (KEY_SHARE); (3) ruled out long-term at week w, the first of: on a reserve "
        "list on week w's weekly roster (RES, PUP, SUS, NWT) having played one of his team's last 3 games "
        "this season, or listed Out for a third straight missed game; first such week of his season; "
        "(4) w <= 10. Heir: the back on the team's week-w roster, not on a reserve list and not listed Out "
        "or Doubtful for week w, with the most carries in the team's last 4 games this season (ties: "
        "targets), and every other such healthy back under 15% of the backs' carries in that window and "
        "under half the heir's share. Outcome (the Go big outcome of research_go_big_tier): from week w to "
        "Week 17 the heir plays max(3, half) of his team's games and his points a game rank RB top 12 among "
        "backs who played half of those weeks; needs 3+ team games left. Compared with the broad heir class "
        "(variant any_lead, and the 1-in-25 of the Go big report). 'Picks out the season changers' = the "
        "rate's Wilson 95% interval lies above 4% AND the rate is at least 25%."),
    "any_week": "primary without (4): any week with 3+ team games left to Week 17.",
    "top24": "primary with the lead in the top 24 instead of the top 12.",
    "wr": "primary at WR: lead top 12 WR with 20%+ of team targets; heir and others by the WRs' targets.",
    "te": "primary at TE: lead top 12 TE with 20%+ of team targets; heir and others by the TEs' targets.",
    "no_single": "primary without the 'only healthy one' test: the most-used healthy backup, whoever else is there.",
    "any_lead": "the broad class: any RB lead with 40%+ of the backs' carries ruled out long-term (rule 3), any "
                "week, most-used healthy backup, no stud and no 'only one' test. The control rate.",
    "reserve_only": "primary counting only the reserve-list route of rule 3 (no third-straight-Out route).",
    "hindsight_ceiling": "POST-HOC, registered after the first results were seen (a diagnostic, never adoptable): on "
                         "the no_single events, the team's best back from week w to Week 17 on points a game "
                         "(max(3, half) of the games), whoever he was. The ceiling any heir rule could reach.",
    "free_agent": "primary kept only where the heir was likely unrostered: not top 45 RB on season points to "
                  "date (week 4+; before that, on last season's points), not top 36 last season, not a "
                  "rookie drafted in the top 100.",
}


def T(t):
    return TEAM.get(t, t)


def rows(kind, s):
    p = CACHE / f"{kind}_{s}.csv"
    if not p.exists():
        p = OLD / f"{kind}_{s}.csv"
    with p.open(newline="") as fh:
        yield from csv.DictReader(fh)


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


class Data:
    def __init__(self):
        self.g = defaultdict(dict)            # (s, pid) -> {w: game}
        self.pos, self.name = {}, {}
        self.team_weeks = defaultdict(set)    # (s, team) -> weeks played
        self.bypos = defaultdict(lambda: defaultdict(list))   # (s, w) -> pos -> [(pts, pid)]
        self.tg = defaultdict(lambda: defaultdict(list))      # (s, team, w) -> pos -> [(pid, car, tgt)]
        self.team_tgt = defaultdict(float)
        self.roster = defaultdict(dict)       # (s, w) -> pid -> (team, status, abbr)
        self.team_roster = defaultdict(list)  # (s, w, team) -> [pid]
        self.inj = {}                         # (s, w, pid) -> report status
        self.sleeper = {}                     # gsis id -> Sleeper id (weekly rosters)
        self.rookie = {}                      # pid -> (rookie_year, draft_number)
        for s in range(2015, 2027):
            for r in rows("stats_player_week", s):
                if r["season_type"] != "REG":
                    continue
                w, team, pid = int(r["week"]), T(r["team"]), r["player_id"]
                self.team_weeks[(s, team)].add(w)
                self.team_tgt[(s, team, w)] += fnum(r["targets"])
                if r["position"] not in KEY_SHARE:
                    continue
                gm = {"w": w, "team": team, "pts": fnum(r["fantasy_points_ppr"]), "car": fnum(r["carries"]),
                      "tgt": fnum(r["targets"])}
                self.g[(s, pid)][w] = gm
                self.pos[pid] = r["position"]
                self.name[pid] = r["player_display_name"]
                self.bypos[(s, w)][r["position"]].append((gm["pts"], pid))
                self.tg[(s, team, w)][r["position"]].append((pid, gm["car"], gm["tgt"]))
            if s < 2016:
                continue
            for r in rows("roster_weekly", s):
                if r["game_type"] != "REG" or r["position"] not in KEY_SHARE or not r["gsis_id"]:
                    continue
                w, pid, team = int(r["week"]), r["gsis_id"], T(r["team"])
                self.roster[(s, w)][pid] = (team, r["status"], r.get("status_description_abbr") or "")
                self.team_roster[(s, w, team)].append(pid)
                self.name.setdefault(pid, r["full_name"])
                self.pos.setdefault(pid, r["position"])
                if r.get("sleeper_id"):
                    self.sleeper[pid] = r["sleeper_id"]
                if r.get("rookie_year"):
                    self.rookie[pid] = (int(fnum(r["rookie_year"])), int(fnum(r.get("draft_number"))) or None)
            for r in rows("injuries", s):
                if r["game_type"] == "REG" and r["gsis_id"]:
                    self.inj[(s, int(r["week"]), r["gsis_id"])] = r["report_status"]
        for v in self.bypos.values():
            for lst in v.values():
                lst.sort(key=lambda x: (-x[0], x[1]))
        self._rank = {}
        self._tot = {}

    def last_games(self, s, pid, w, n=WINDOW):
        """His last n played games before week w: this season, then last season's (to Week 17)."""
        out = [g for ww, g in sorted(self.g.get((s, pid), {}).items(), reverse=True) if ww < w]
        out += [dict(g, prev=True) for ww, g in sorted(self.g.get((s - 1, pid), {}).items(), reverse=True)
                if ww <= LAST_WEEK]
        return out[:n]

    def stud_rank(self, s, w, pos):
        """pid -> rank on points a game over the last 4 played games (3+), among players with a game
        this season before w, or (weeks 1-4) last season."""
        k = (s, w, pos)
        if k not in self._rank:
            vals = []
            pids = {p for (ss, p), gs in self.g.items() if self.pos.get(p) == pos and
                    ((ss == s and any(ww < w for ww in gs)) or (ss == s - 1 and w <= 4))}
            for p in pids:
                gs = self.last_games(s, p, w)
                if len(gs) >= MIN_GAMES:
                    vals.append((-sum(g["pts"] for g in gs) / len(gs), p))
            vals.sort()
            self._rank[k] = {p: i + 1 for i, (_, p) in enumerate(vals)}
        return self._rank[k]

    def total_rank(self, s, pos, before):
        """pid -> rank on total points in season s in weeks < before (<= Week 17)."""
        k = (s, pos, before)
        if k not in self._tot:
            tot = defaultdict(float)
            for (ss, p), gs in self.g.items():
                if ss == s and self.pos.get(p) == pos:
                    for ww, g in gs.items():
                        if ww < before and ww <= LAST_WEEK:
                            tot[p] += g["pts"]
            order = sorted(tot.items(), key=lambda x: (-x[1], x[0]))
            self._tot[k] = {p: i + 1 for i, (p, _) in enumerate(order)}
        return self._tot[k]

    def week_rank(self, s, w, pos, pid):
        for i, (_, p) in enumerate(self.bypos[(s, w)][pos]):
            if p == pid:
                return i + 1
        return None

    def status(self, s, w, pid):
        return self.roster.get((s, w), {}).get(pid)

    def healthy(self, s, w, pid, team):
        st = self.status(s, w, pid)
        if not st or st[0] != team or st[1] in RESERVE or st[1] in ("CUT", "RET", "DEV", "TRC", "TRD"):
            return False
        return self.inj.get((s, w, pid)) not in ("Out", "Doubtful")


def lead_event(D: Data, s, pid):
    """First week of his season he is ruled out long-term: (w, route, code) or None."""
    gs = D.g.get((s, pid), {})
    if not gs:
        return None
    for w in range(2, LAST_WEEK + 1):
        if w in gs:
            continue
        played = sorted(ww for ww in gs if ww < w)
        if not played:
            continue
        team = gs[played[-1]]["team"]
        tw = sorted(x for x in D.team_weeks[(s, team)] if x <= LAST_WEEK)
        if w not in tw:
            continue                                   # bye
        before = [x for x in tw if x < w]
        st = D.status(s, w, pid)
        if st and st[0] != team:
            return None                                # moved teams: not this report's case
        if st and st[1] in RESERVE and played[-1] in before[-3:]:
            return w, "reserve", st[1], team
        if (len(before) >= 2 and before[-1] not in gs and before[-2] not in gs
                and D.inj.get((s, w, pid)) == "Out" and (len(before) < 3 or before[-3] in gs)):
            return w, "out3", "Out", team
    return None


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 3), round(min(1, c + h), 3)]


def outcome(D: Data, s, w, pid, pos, team, lead):
    tw = sorted(x for x in D.team_weeks[(s, team)] if w <= x <= LAST_WEEK)
    gs = D.g.get((s, pid), {})
    played = [x for x in tw if x in gs]
    o = {"left": len(tw), "games": len(played)}
    if len(tw) < 3:
        o["gradable"] = False
        return o
    o["gradable"] = True
    need = max(3, math.ceil(len(tw) / 2))
    pts = [gs[x]["pts"] for x in played]
    o["ppg"] = round(sum(pts) / len(pts), 1) if pts else None
    o["first"] = gs[tw[0]]["pts"] if tw[0] in gs else None
    half = math.ceil(len(tw) / 2)
    pool = []
    for (ss, p), g2 in D.g.items():
        if ss == s and D.pos.get(p) == pos:
            xs = [g2[x]["pts"] for x in tw if x in g2]
            if len(xs) >= half:
                pool.append((-sum(xs) / len(xs), p))
    pool.sort()
    rk = next((i + 1 for i, (_, p) in enumerate(pool) if p == pid), None)
    o["ros_rank"] = rk
    o["gobig"] = bool(len(played) >= need and rk and rk <= GOBIG[pos])
    wr = [D.week_rank(s, x, pos, pid) for x in played]
    o["wk_top"] = sum(1 for r in wr if r and r <= TOPTIER[pos])
    o["wk_usable"] = sum(1 for r in wr if r and r <= USABLE[pos])
    o["season_starter"] = o["wk_usable"] >= need
    # over the lead's absence: team weeks from w until the lead next plays
    lg = D.g.get((s, lead), {})
    ab = []
    for x in tw:
        if x in lg:
            break
        ab.append(x)
    ap = [gs[x]["pts"] for x in ab if x in gs]
    aw = [D.week_rank(s, x, pos, pid) for x in ab if x in gs]
    o["abs_weeks"] = len(ab)
    o["abs_games"] = len(ap)
    o["abs_ppg"] = round(sum(ap) / len(ap), 1) if ap else None
    o["abs_top"] = sum(1 for r in aw if r and r <= TOPTIER[pos])
    o["abs_usable"] = sum(1 for r in aw if r and r <= USABLE[pos])
    cut = 0.0
    for x in played:
        lst = D.bypos[(s, x)][pos]
        c = lst[USABLE[pos] - 1][0] if len(lst) >= USABLE[pos] else 0.0
        cut += gs[x]["pts"] - c
    o["over_cut"] = round(cut, 1)
    return o


def events(D: Data, pos):
    out = []
    for s in SEASONS:
        for (ss, pid) in sorted(k for k in D.g if k[0] == s and D.pos.get(k[1]) == pos):
            ev = lead_event(D, s, pid)
            if not ev:
                continue
            w, route, code, team = ev
            lgs = D.last_games(s, pid, w)
            if len(lgs) < MIN_GAMES:
                continue
            # the lead's share in his window games
            num = den = 0.0
            for g in lgs:
                gs_ = s - 1 if g.get("prev") else s
                grp = D.tg[(gs_, g["team"], g["w"])]
                if pos == "RB":
                    num += g["car"]; den += sum(c for _, c, _ in grp["RB"])
                else:
                    num += g["tgt"]; den += D.team_tgt[(gs_, g["team"], g["w"])]
            share = num / den if den else 0.0
            if share < KEY_SHARE[pos]:
                continue
            rank = D.stud_rank(s, w, pos).get(pid)
            # the heir: usage in the team's last 4 games this season
            tw = sorted(x for x in D.team_weeks[(s, team)] if x < w)[-WINDOW:]
            use = defaultdict(lambda: [0.0, 0.0])
            for x in tw:
                for p, c, t in D.tg[(s, team, x)][pos]:
                    use[p][0] += c; use[p][1] += t
            k = 0 if pos == "RB" else 1
            tot = sum(v[k] for v in use.values()) or 1.0
            mates = [p for p in D.team_roster[(s, w, team)] if D.pos.get(p) == pos and p != pid]
            healthy = [p for p in mates if D.healthy(s, w, p, team)]
            cand = sorted(((-(use[p][k]), -(use[p][1 - k]), p) for p in healthy if use[p][k] > 0))
            e = {"s": s, "w": w, "pos": pos, "team": team, "lead": D.name[pid], "lead_id": pid, "route": route,
                 "code": code, "lead_rank": rank, "lead_share": round(share, 2),
                 "lead_ppg": round(sum(g["pts"] for g in lgs) / len(lgs), 1)}
            others_out = [D.name[p] for p in mates if p not in healthy and use[p][k] / tot >= 0.05
                          and (D.status(s, w, p) or ("",))[0] == team]
            e["mates_out"] = others_out
            if not cand:
                e["heir"] = None
                out.append(e)
                continue
            h = cand[0][2]
            hs = use[h][k] / tot
            rest = [(use[p][k] / tot, D.name[p]) for p in healthy if p != h]
            nxt = max(rest, default=(0.0, ""))
            e.update(heir=D.name[h], heir_id=h, heir_share=round(hs, 2), next_share=round(nxt[0], 2),
                     next_name=nxt[1], single=bool(nxt[0] < OTHER_MAX and nxt[0] < OTHER_REL * hs))
            # likely unrostered
            why = []
            if w >= 4:
                r = D.total_rank(s, pos, w).get(h)
                if r and r <= ROSTERED[pos]:
                    why.append(f"{pos}{r} to date")
            else:
                r = D.total_rank(s - 1, pos, 99).get(h)
                if r and r <= ROSTERED[pos]:
                    why.append(f"{pos}{r} last season")
            r = D.total_rank(s - 1, pos, 99).get(h)
            if r and r <= ROSTERED_LAST[pos] and not why:
                why.append(f"{pos}{r} last season")
            ry = D.rookie.get(h)
            if ry and ry[0] == s and ry[1] and ry[1] <= 100:
                why.append(f"rookie pick {ry[1]}")
            e["rostered_why"] = why
            e["free"] = not why
            e["heir_rookie"] = bool(ry and ry[0] == s)
            e["out"] = outcome(D, s, w, h, pos, team, pid)
            if (rank or 999) <= 24:
                e["best"] = hindsight(D, s, w, pos, team, pid, use, k, tot)
            out.append(e)
    return out


def hindsight(D, s, w, pos, team, lead, use, k, tot):
    """Post-hoc ceiling (registered after the first results, a diagnostic): the team's best back from
    week w to Week 17 on points a game (max(3, half) of the games), whoever he was."""
    tw = [x for x in sorted(D.team_weeks[(s, team)]) if w <= x <= LAST_WEEK]
    if len(tw) < 3:
        return None
    need = max(3, math.ceil(len(tw) / 2))
    best = None
    for (ss, p), gs in D.g.items():
        if ss != s or p == lead or D.pos.get(p) != pos:
            continue
        xs = [gs[x]["pts"] for x in tw if x in gs and gs[x]["team"] == team]
        if len(xs) >= need and (best is None or sum(xs) / len(xs) > best[0]):
            best = (sum(xs) / len(xs), p)
    if not best:
        return None
    p = best[1]
    o = outcome(D, s, w, p, pos, team, lead)
    st = D.status(s, w, p)
    return {"name": D.name[p], "id": p, "ppg": o["ppg"], "ros_rank": o["ros_rank"], "gobig": o["gobig"],
            "season_starter": o["season_starter"], "prior_share": round(use[p][k] / tot, 2) if p in use else 0.0,
            "on_roster": bool(st and st[0] == team), "healthy": D.healthy(s, w, p, team),
            "first_game_week": min(x for x in tw if x in gs_of(D, s, p))}


def gs_of(D, s, p):
    return D.g.get((s, p), {})


def variant(ev, name):
    def base(e, top=STUD, early=True, single=True, route=None):
        return (e.get("heir") and (e["lead_rank"] or 999) <= top and (not early or e["w"] <= EARLY)
                and (not single or e["single"]) and (route is None or e["route"] == route)
                and e["out"]["gradable"])
    if name == "primary":
        return [e for e in ev["RB"] if base(e)]
    if name == "any_week":
        return [e for e in ev["RB"] if base(e, early=False)]
    if name == "top24":
        return [e for e in ev["RB"] if base(e, top=24)]
    if name == "wr":
        return [e for e in ev["WR"] if base(e)]
    if name == "te":
        return [e for e in ev["TE"] if base(e)]
    if name == "no_single":
        return [e for e in ev["RB"] if base(e, single=False)]
    if name == "any_lead":
        return [e for e in ev["RB"] if base(e, top=10 ** 6, early=False, single=False)]
    if name == "reserve_only":
        return [e for e in ev["RB"] if base(e, route="reserve")]
    if name == "hindsight_ceiling":
        return [e for e in ev["RB"] if base(e, single=False)]
    if name == "free_agent":
        return [e for e in ev["RB"] if base(e) and e["free"]]
    raise KeyError(name)


def med(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    m = len(xs) // 2
    return round(xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2, 1)


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 1) if xs else None


def summary(es):
    n = len(es)
    k = sum(e["out"]["gobig"] for e in es)
    ss = sum(e["out"]["season_starter"] for e in es)
    per = defaultdict(int)
    for e in es:
        per[e["s"]] += 1
    return {"n": n, "per_season": {str(s): per.get(s, 0) for s in SEASONS}, "a_season": round(n / len(SEASONS), 2),
            "gobig": k, "rate": round(k / n, 3) if n else None, "ci": wilson(k, n),
            "season_starter": ss, "ss_ci": wilson(ss, n),
            "free": sum(e["free"] for e in es),
            "free_gobig": sum(e["out"]["gobig"] for e in es if e["free"]),
            "ppg_mean": mean([e["out"]["ppg"] for e in es]), "ppg_median": med([e["out"]["ppg"] for e in es]),
            "abs_ppg_mean": mean([e["out"]["abs_ppg"] for e in es]),
            "abs_ppg_median": med([e["out"]["abs_ppg"] for e in es]),
            "first_mean": mean([e["out"]["first"] for e in es]), "first_median": med([e["out"]["first"] for e in es]),
            "abs_weeks": mean([e["out"]["abs_weeks"] for e in es]),
            "wk_top": mean([e["out"]["wk_top"] for e in es]), "wk_usable": mean([e["out"]["wk_usable"] for e in es]),
            "games": mean([e["out"]["games"] for e in es]), "left": mean([e["out"]["left"] for e in es]),
            "over_cut": mean([e["out"]["over_cut"] for e in es])}


# ---- this league's claims -------------------------------------------------------------------
def league(D: Data):
    sp = json.loads((CACHE / "sleeper_players.json").read_text())
    sid_of = {(v.get("gsis_id") or "").strip(): k for k, v in sp.items() if v.get("gsis_id")}
    sid_of.update(D.sleeper)
    seasons = {}
    for f in CACHE.glob("sim_league_*.json"):
        try:
            d = json.loads(f.read_text())
            seasons[int(d["season"])] = d
        except (ValueError, KeyError, TypeError):
            continue
    drafted = defaultdict(dict)
    for f in CACHE.glob("sim_drafts_*.json"):
        for d in json.loads(f.read_text()):
            pf = CACHE / f"sim_draft_picks_{d['draft_id']}.json"
            if pf.exists():
                for p in json.loads(pf.read_text()):
                    drafted[int(d["season"])][p["player_id"]] = p["round"]
    claims = defaultdict(list)       # (season, sleeper id) -> [(leg, bid, status, roster, time)]
    for s in seasons:
        for w in range(1, 19):
            f = CACHE / f"sim_tx_{s}_{w}.json"
            if not f.exists():
                continue
            for t in json.loads(f.read_text()):
                if t.get("type") not in ("waiver", "free_agent") or not t.get("adds"):
                    continue
                for p in t["adds"]:
                    claims[(s, p)].append({"leg": t.get("leg"), "bid": (t.get("settings") or {}).get("waiver_bid") or 0,
                                           "status": t["status"], "type": t["type"],
                                           "roster": (t.get("roster_ids") or [None])[0],
                                           "t": t.get("status_updated") or 0})
    return sid_of, sorted(seasons), drafted, claims


def league_row(e, sid_of, drafted, claims):
    sid = sid_of.get(e["heir_id"])
    s = e["s"]
    cs = [c for c in claims.get((s, sid), []) if (c["leg"] or 0) >= e["w"] - 1 and (c["leg"] or 0) <= e["w"] + 1]
    win = [c for c in cs if c["status"] == "complete"]
    teams = {}
    for c in cs:
        if c["type"] == "waiver":
            teams[c["roster"]] = max(teams.get(c["roster"], 0), c["bid"])
    bids = sorted(teams.values(), reverse=True)
    return {"sleeper_id": sid, "drafted_round": drafted.get(s, {}).get(sid),
            "claimed": bool(win), "win_bid": max((c["bid"] for c in win), default=None),
            "bids": bids, "all_claims": sorted({(c["leg"], c["bid"]) for c in claims.get((s, sid), [])
                                                if c["status"] == "complete"})}


def main():
    from protocol import Registry
    reg = Registry(REG)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "register":
        for v, spec in SPECS.items():
            if (IDEA, v) not in reg._reg:
                reg.register(IDEA, v, spec, primary=(v == "primary"))
        print("registered", len(SPECS), "->", REG)
        return
    D = Data()
    ev = {pos: events(D, pos) for pos in KEY_SHARE}
    res = {"variants": {}, "cases": {}}
    for v in SPECS:
        es = variant(ev, v)
        res["variants"][v] = summary(es)
        if v == "hindsight_ceiling":
            bs = [e["best"] for e in es if e.get("best")]
            kk = sum(b["gobig"] for b in bs)
            res["variants"][v] = {"n": len(bs), "gobig": kk, "rate": round(kk / len(bs), 3), "ci": wilson(kk, len(bs)),
                                  "season_starter": sum(b["season_starter"] for b in bs),
                                  "is_trigger_heir": sum(b["id"] == e["heir_id"] for e in es for b in [e.get("best")] if b),
                                  "healthy_on_roster": sum(b["healthy"] for b in bs),
                                  "gobig_healthy_on_roster": sum(b["gobig"] and b["healthy"] for b in bs),
                                  "ppg_mean": mean([b["ppg"] for b in bs])}
        res["cases"][v] = es if v != "any_lead" else []
        if "--no-record" not in sys.argv:
            reg.record(IDEA, v, {k: x for k, x in res["variants"][v].items() if k != "per_season"})
    # the broad class by early/late and by single, for the comparison table
    broad = variant(ev, "any_lead")
    res["broad_splits"] = {
        "early": summary([e for e in broad if e["w"] <= EARLY]),
        "late": summary([e for e in broad if e["w"] > EARLY]),
        "single": summary([e for e in broad if e["single"]]),
        "not_single": summary([e for e in broad if not e["single"]]),
        "stud12": summary([e for e in broad if (e["lead_rank"] or 999) <= 12]),
        "not_stud12": summary([e for e in broad if (e["lead_rank"] or 999) > 12]),
        "since_2021": summary([e for e in broad if e["s"] >= 2021]),
        "reserve": summary([e for e in broad if e["route"] == "reserve"]),
    }
    res["broad_gobig"] = [e for e in broad if e["out"]["gobig"]]
    res["no_heir"] = [e for e in ev["RB"] if not e.get("heir") and (e["lead_rank"] or 999) <= STUD and e["w"] <= EARLY]
    sid_of, lseasons, drafted, claims = league(D)
    res["league_seasons"] = lseasons
    lg = []
    wide = [e for e in ev["RB"] if e.get("heir") and (e["lead_rank"] or 999) <= 24 and e["w"] <= EARLY and e["out"]["gradable"]]
    for v, es in (("rb", wide), ("wr", variant(ev, "wr"))):
        for e in es:
            if e["s"] in lseasons:
                lg.append(dict(variant=v, s=e["s"], w=e["w"], lead=e["lead"], lead_rank=e["lead_rank"], route=e["route"],
                               heir=e["heir"], single=e["single"],
                               free=e["free"], gobig=e["out"]["gobig"], ppg=e["out"]["ppg"],
                               over_cut=e["out"]["over_cut"], **league_row(e, sid_of, drafted, claims)))
    res["league"] = lg
    # the league's big RB claims against the event table (any KEY_SHARE lead event, any week)
    big = []
    for (s, sid), cs in claims.items():
        for c in cs:
            if c["status"] == "complete" and c["bid"] >= 50:
                big.append((s, c["leg"], sid, c["bid"]))
    sp = json.loads((CACHE / "sleeper_players.json").read_text())
    rows_ = []
    gid_of = {v: k for k, v in D.sleeper.items()}
    for s, leg, sid, bid in sorted(big):
        p = sp.get(sid) or {}
        gid = gid_of.get(sid) or (p.get("gsis_id") or "").strip()
        if p.get("position") not in KEY_SHARE or drafted.get(s, {}).get(sid):
            continue
        m = [e for e in ev.get(p.get("position"), []) if e["s"] == s and e.get("heir_id") == gid]
        m2 = [e for e in ev.get(p.get("position"), []) if e["s"] == s and e["team"] == T(p.get("team") or "")]
        rows_.append({"s": s, "leg": leg, "name": p.get("full_name"), "pos": p.get("position"), "bid": bid,
                      "event": [{k: e.get(k) for k in ("w", "lead", "lead_rank", "lead_share", "route", "single", "free",
                                                       "next_name", "next_share", "heir_share")} | {"gobig": e["out"]["gobig"]}
                                for e in m],
                      "team_events_now": [(e["w"], e["lead"], e.get("heir")) for e in m2] if not m else []})
    res["league_big"] = rows_
    OUT.mkdir(exist_ok=True)
    (OUT / "all_in_heir.json").write_text(json.dumps(res, indent=1, default=str))
    for v, x in res["variants"].items():
        if v == "hindsight_ceiling":
            print(v, x)
            continue
        print(f"{v:13s} n={x['n']:3d} a season {x['a_season']:.2f} gobig {x['gobig']} rate {x['rate']} ci {x['ci']} "
              f"starter {x['season_starter']} free {x['free']}/{x['free_gobig']} ppg {x['ppg_mean']}/{x['ppg_median']} "
              f"abs {x['abs_ppg_mean']} first {x['first_mean']}/{x['first_median']} top {x['wk_top']} us {x['wk_usable']}")
    print("per season", res["variants"]["primary"]["per_season"])
    for k, x in res["broad_splits"].items():
        print(f"broad {k:11s} n={x['n']:3d} gobig {x['gobig']} rate {x['rate']} ci {x['ci']} starter {x['season_starter']} "
              f"ppg {x['ppg_mean']} first {x['first_mean']}/{x['first_median']}")


if __name__ == "__main__":
    main()
