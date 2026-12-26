"""Task 3: the Week 16 replay of the registered primary (r3m_ret_rb) on today's saved board. Research only.

No network, nothing live is written. Reads:
  - the owner's saved board (.cache/boards/11.json, built 2026-12-24 15:28 UTC) and that build's saved blend state
    (.cache/blend_live_2026_16.json: per RB the members' numbers and the split/lean columns, as blend_live.finish
    reads them);
  - blend-train's head export of RB (models/blend_RB/, `git show origin/blend-train:...`) for the control, and the
    same export with R3m.json and the recipes replaced by Task 2's as-of-Week-15 fit for the primary
    (primary_latest_fit.json in scratch);
  - own_model's history in the private tree (fsg.champ.Champion.history) for om_ret at 2026 Week 16, recomputed
    exactly as own_model.features does (this season and last at PREV_W, one game of 0 as prior, earlier games only);
  - the expert-rank history the live build reads (ecr_hist.provider on the cache: history + live file).

Two readings per RB:
  served:          the rank as the build read it (own_model.rank_fresh, 3 days for RB): what the board serves;
  fresh_rank:      a counterfactual: the latest scrape before the game counted as fresh (the only route by which the
                   primary can move a number, since it changes only R3m and the ranked recipe).

Run with the private tree on the path (RBRET_TREE), from the worktree:
    python3 scripts/dev/rbret/replay.py
Writes replay.json in the scratch folder and prints the tables."""
from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import frame as F                                      # noqa: E402  (puts the private tree's scripts on the path)

OUT = F.OUT
CACHE = WT / ".cache"
BOARD = CACHE / "boards" / "11.json"
STATE = CACHE / "blend_live_2026_16.json"
FIT = OUT / "primary_latest_fit.json"
SEASON, WEEK = 2026, 16
RET = 0.5


def export_dirs():
    """Scratch copies of blend-train's RB export: pub (as published) and pri (R3m and recipes from the primary)."""
    names = subprocess.run(["git", "-C", str(WT), "ls-tree", "--name-only", "origin/blend-train", "models/blend_RB/"],
                           capture_output=True, text=True, check=True).stdout.split()
    out = {}
    for tag in ("pub", "pri"):
        d = OUT / f"exp_{tag}" / "blend_RB"
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        for n in names:
            b = subprocess.run(["git", "-C", str(WT), "show", f"origin/blend-train:{n}"], capture_output=True,
                               check=True).stdout
            (d / Path(n).name).write_bytes(b)
        out[tag] = d
    fit = json.loads(FIT.read_text())
    d = out["pri"]
    e = json.loads((d / "export.json").read_text())
    for k in ("ranked", "unranked"):
        e["recipes"]["this_week"][k] = fit["recipes"]["this_week"][k]
    e["recipes"]["later"] = fit["recipes"]["later"]
    raw = json.dumps(fit["R3m"]).encode()
    (d / "R3m.json").write_bytes(raw)
    import hashlib
    e["member_files"]["R3m"] = hashlib.sha256(raw).hexdigest()       # scratch copy only: the manifest's own check
    (d / "export.json").write_text(json.dumps(e))
    return out, fit


def om_ret_at(H, OM, gsis, season, week):
    past = H.before(gsis, season, week)
    cur = [g["ret"] for k, g in past if k[0] == season]
    prev = [g["ret"] for k, g in past if k[0] == season - 1]
    pw = OM.r4("PREV_W", "RB")
    return (sum(cur) + pw * sum(prev)) / (len(cur) + pw * len(prev) + 1.0)


def main():
    import blend_model as BM
    import blend_live as BL
    import ecr_hist
    import own_model as OM
    import train_weekly as TW
    TW.pin_last_week(SEASON, WEEK - 1)
    import champ as CH

    board = json.loads(BOARD.read_text())
    state = json.loads(STATE.read_text())
    now = datetime.fromisoformat(board["generated_at"].replace("Z", "+00:00"))
    rbs = {sid: v for sid, v in state["this"].items() if v.get("pos") == "RB"}

    sl = json.loads((CACHE / "sleeper_players.json").read_text())
    sl = sl.get("players", sl) if isinstance(sl, dict) else sl
    g2s, s2g = {}, {}
    with (CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("gsis_id") and r.get("sleeper_id"):
                s2g[str(r["sleeper_id"])] = r["gsis_id"]
    for sid, p in sl.items():
        if p.get("gsis_id"):
            s2g.setdefault(str(sid), str(p["gsis_id"]).strip())
    games = {}
    with (CACHE / "games.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["season"] == str(SEASON) and r["week"] == str(WEEK) and r["game_type"] == "REG":
                t = r["gametime"] or "13:00"
                et = datetime.fromisoformat(f"{r['gameday']}T{t}:00")
                ko = (et + timedelta(hours=5)).replace(tzinfo=timezone.utc)      # ET (standard time) -> UTC
                for tm in (r["home_team"], r["away_team"]):
                    games[tm] = (r["gameday"], ko.strftime("%Y-%m-%dT%H:%M:%SZ"))

    C = CH.Champion()
    H = C.history()
    # parity: Week 15 om_ret recomputed here v own_model's rebuilt rows (the frame's join)
    import gzip
    om15 = json.loads(gzip.decompress((OUT / "om_rows_RB.json.gz").read_bytes()))["rows"]
    par = [abs(om_ret_at(H, OM, k.split("|")[2], 2026, 15) - v["om_ret"]) for k, v in om15.items()
           if k.startswith("2026|15|") and v.get("om_ret") is not None]

    rows = []
    for sid, v in rbs.items():
        p = sl.get(sid, {})
        tm = p.get("team")
        gd, ko = games.get(tm, (None, None))
        gsis = s2g.get(sid)
        rows.append({"sleeper_id": sid, "pid": gsis, "season": SEASON, "week": WEEK, "team": tm, "gameday": gd,
                     "kickoff_utc": ko, "name": p.get("full_name") or f"{p.get('first_name')} {p.get('last_name')}",
                     "om_ret": om_ret_at(H, OM, gsis, SEASON, WEEK) if gsis else None})
    ecr = ecr_hist.provider(CACHE)
    dirs, fit = export_dirs()
    models = {t: BM.load(d, expect={"pos": "RB"}, build=(SEASON, WEEK)) for t, d in dirs.items()}
    r3 = {"pub": models["pub"].members["R3m"], "pri": models["pri"].members["R3m"]}
    owned = {p["id"]: p for p in board["players"]}

    res = {}
    for reading, fresh in (("served", OM.rank_fresh), ("fresh_rank", lambda _r: True)):
        rr = [dict(r) for r in rows]
        BM.add_ranks(rr, ecr, "RB", now=now, key=lambda r: r.get("sleeper_id"), fresh=fresh)
        out = {}
        for r in rr:
            sid = r["sleeper_id"]
            st = rbs[sid]
            x = dict(st["x"])
            x["om_ret"] = r["om_ret"]
            one = {}
            for t in ("pub", "pri"):
                mem = {k: v for k, v in st["m"].items() if v is not None}
                v3 = BM.score_rank(r3[t], {**r, **x}) if r.get("ecr_wk_l") is not None else None
                if v3 is not None:
                    mem["R3m"] = v3
                o = BL.finish(models[t], mem, None, x, "this")
                one[t] = {"median": None if o is None else o["median"], "recipe": None if o is None else o["recipe"],
                          "R3m": v3}
            out[sid] = {"name": r["name"], "team": r["team"], "om_ret": r["om_ret"], "rank_l": r.get("ecr_wk_l"),
                        "control": one["pub"]["median"], "primary": one["pri"]["median"],
                        "recipe": one["pub"]["recipe"], "R3m_control": one["pub"]["R3m"],
                        "R3m_primary": one["pri"]["R3m"],
                        "move": (None if one["pub"]["median"] is None or one["pri"]["median"] is None
                                 else one["pri"]["median"] - one["pub"]["median"]),
                        "owned_slot": owned.get(sid, {}).get("slot"),
                        "board_healthy": owned.get(sid, {}).get("healthy_pts")}
        res[reading] = out
    meta = {"board": str(BOARD), "built": board["generated_at"], "state_exports": state.get("exports"),
            "rb_rows": len(rows), "om_ret_parity_w15": {"n": len(par), "max_abs": max(par) if par else None},
            "fit_as_of": fit["as_of"], "fit_for": fit["for_week"],
            "served_ranked_rows": sum(1 for v in res["served"].values() if v["rank_l"] is not None),
            "fresh_ranked_rows": sum(1 for v in res["fresh_rank"].values() if v["rank_l"] is not None),
            "latest_scrape": ecr.scrape("wk", "RB", "2026-12-27", at=now) if ecr else None}
    (OUT / "replay.json").write_text(json.dumps({"meta": meta, **res}, indent=1))
    print(json.dumps(meta, indent=1))
    for reading in res:
        top = sorted(res[reading].values(), key=lambda v: -(v["om_ret"] or 0))[:16]
        print(f"\n{reading}: name | team | om_ret | owned | recipe | control | primary | move")
        for v in top:
            f = lambda z: "-" if z is None else f"{z:.2f}"
            print(v["name"], v["team"], f(v["om_ret"]), v["owned_slot"], v["recipe"], f(v["control"]),
                  f(v["primary"]), f(v["move"]))
        mv = [abs(v["move"]) for v in res[reading].values() if v["move"] is not None]
        print("rows", len(mv), "max |move|", max(mv) if mv else None, "moved 0.5+", sum(m >= 0.5 for m in mv))


if __name__ == "__main__":
    main()
