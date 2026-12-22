"""Stage 9 diagnostic `decisions`: would another playoff weight change the saved regular-season boards' advice?

Reads saved boards (a list of paths on stdin), keeps the regular-season ones (week <= 14), one per (week, team,
waiver rows), and re-ranks with each candidate weight:
  A. the flat form (model.ros, trades.week_weight): free-agent rows by rest of season over their drop, my roster by
     rest of season (the cheapest drop), from the saved weekly numbers;
  B. the bid form (bid_value.week_weights, 1.5 x my playoff chance): rows by weighted lineup gain a week
     (importance.weeks[].gain).
Research only; an approximation of the planner (DropCost's weekly lineup losses are not saved).

    find ... | python scripts/dev/stage9/decisions.py <score_d3.json> <out.json>
"""
from __future__ import annotations

import json
import sys

PO = (15, 16, 17)


def flat_value(weekly: dict, w: float, shape=None) -> float:
    num = den = 0.0
    for k, v in weekly.items():
        wk = int(k)
        x = (w * (shape or {}).get(wk, 1.0)) if wk in PO else 1.0
        den += x
        num += x * (v or 0.0)
    return num / den if den else 0.0


def main():
    score = json.loads(open(sys.argv[1]).read())
    R, c = score["primary"]["r"], score["bid_form_c"]["r"]
    sbw = score["standing_by_week"]
    pw = [score["by_po_week"][str(w)]["r"] for w in PO]
    shape = {w: 3 * x / sum(pw) for w, x in zip(PO, pw)}
    seen, boards = set(), []
    for path in sys.stdin.read().split():
        try:
            b = json.loads(open(path).read())
        except (OSError, ValueError):
            continue
        wv = b.get("waivers") if isinstance(b, dict) else None
        if not wv or not isinstance(b.get("week"), int) or b["week"] > 14:
            continue
        me = next((t for t in (b.get("league_odds") or {}).get("teams") or [] if t.get("me")), None)
        if not me:
            continue
        key = (b["week"], me.get("roster_id") or me.get("name"),
               tuple((t.get("player_id"), t.get("ros"), t.get("gain")) for t in wv.get("targets") or []))
        if key in seen:
            continue
        seen.add(key)
        boards.append((b, me))
    out = {"boards": len(boards), "by_week": {}, "A": {}, "B": {}}
    for b, me in boards:
        out["by_week"][b["week"]] = out["by_week"].get(b["week"], 0) + 1
    def stand(p):
        return "contender" if p >= 0.8 else "out" if p < 0.2 else "bubble"
    def tally(d, name, base, alt):
        r = d.setdefault(name, {"n": 0, "top1": 0, "top3": 0, "examples": []})
        if len(base) < 2:
            return
        r["n"] += 1
        if base[0] != alt[0]:
            r["top1"] += 1
            if len(r["examples"]) < 4:
                r["examples"].append([base[0], alt[0]])
        if set(base[:3]) != set(alt[:3]):
            r["top3"] += 1
    for b, me in boards:
        wk, p = b["week"], float(me.get("playoff_prob") or 0.0)
        own = sbw[stand(p)].get(str(wk)) or R
        tg = [t for t in b["waivers"].get("targets") or [] if (t.get("importance") or {}).get("weeks")]
        mine = {str(x.get("id")): x for x in b.get("players") or [] if (x.get("ros") or {}).get("weekly")}
        # A: flat form
        def a_rows(w, sh=None):
            rows = []
            for t in tg:
                wkly = {x["week"]: x.get("proj") for x in t["importance"]["weeks"]}
                d = mine.get(str((t.get("drop") or {}).get("player_id")))
                dv = flat_value({k: v for k, v in d["ros"]["weekly"].items() if int(k) in wkly}, w, sh) if d else 0.0
                rows.append((-(flat_value(wkly, w, sh) - dv), t["name"]))
            return [n for _, n in sorted(rows)]
        def a_drops(w, sh=None):
            ids = [str(d.get("player_id")) for d in b["waivers"].get("drop_candidates") or []]
            rows = [(flat_value(mine[i]["ros"]["weekly"], w, sh), mine[i]["name"]) for i in ids if i in mine]
            return [n for _, n in sorted(rows)]
        for name, w, sh in (("flat_derived", R, None), ("flat_1.0", 1.0, None), ("flat_own_standing", own, None),
                            ("flat_derived_week_shape", R, shape), ("flat_2.0", 2.0, None)):
            tally(out["A"], name + "/adds", a_rows(1.5), a_rows(w, sh))
            tally(out["A"], name + "/drops", a_drops(1.5), a_drops(w, sh))
        # B: bid form on weekly lineup gains
        def b_rows(wt):
            rows = []
            for t in tg:
                ws = t["importance"]["weeks"]
                den = sum(wt(x["week"]) for x in ws)
                rows.append((-(sum(wt(x["week"]) * (x.get("gain") or 0.0) for x in ws) / den if den else 0.0), t["name"]))
            return [n for _, n in sorted(rows)]
        today = lambda w: 1.5 * p if w in PO else 1.0          # noqa: E731
        base = b_rows(today)
        for name, f in (("bid_cxP", lambda w: c * p if w in PO else 1.0),
                        ("flat_derived", lambda w: R if w in PO else 1.0),
                        ("own_standing", lambda w: own if w in PO else 1.0),
                        ("own_standing_week_shape", lambda w: own * shape[w] if w in PO else 1.0)):
            tally(out["B"], name, base, b_rows(f))
    open(sys.argv[2], "w").write(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
