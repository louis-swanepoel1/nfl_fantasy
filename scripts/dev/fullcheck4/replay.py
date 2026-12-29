#!/usr/bin/env python3
"""replay.py: the full check's live replay (diagnostic live_replay_one_week), a dev tool. Offline, no network.

    python3 scripts/dev/fullcheck4/replay.py [--record]

Week 15 has no saved build state in .cache (blend_live_2026_15.json is gone), so Week 16 is replayed, as registered.
The saved state .cache/blend_live_2026_16.json (a full build's member numbers and inputs per player, saved
2026-12-24 15:28 UTC, RB and TE; WR had fallen back to own_model on that build) is re-scored by today's
blend_live.finish with the exports that build read (data/models at main 0ad6b6c2: the state's export hashes match
it exactly), and set beside the ledger's frozen pre-kickoff publication of the same player (origin/ledger
2026/week_16.json). Nothing is refitted and nothing is written but the JSON beside the reports.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import blend_live as BL      # noqa: E402
import blend_model as BM     # noqa: E402
import protocol as P         # noqa: E402

WEEK = 16
EXPORT_COMMIT = "0ad6b6c2"
NEXT_EXPORT_ON_MAIN = "2026-12-25T14:46:54Z"     # PR 138 merged (RB share split, FIELDS_VERSION 20 exports)
REG = ROOT / "reports" / "registry" / "full_check_2026_wk16.jsonl"
OUT = ROOT / "reports" / "full_check_2026_wk16_replay.json"


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True).stdout


def exports_at(commit, root, positions):
    for pos in positions:
        d = Path(root) / f"blend_{pos}"
        d.mkdir(parents=True)
        for name in git("ls-tree", "--name-only", f"{commit}:data/models/blend_{pos}/").decode().split():
            (d / name).write_bytes(git("show", f"{commit}:data/models/blend_{pos}/{name}"))


def main(record=False):
    state = json.load(open(ROOT / ".cache" / f"blend_live_2026_{WEEK}.json"))
    led = json.loads(git("show", f"origin/ledger:2026/week_{WEEK}.json"))
    pub = dict(led.get("league") or {})
    pub.update(led.get("players") or {})
    tmp = tempfile.mkdtemp()
    exports_at(EXPORT_COMMIT, tmp, state["pos"])
    models, sha_ok = {}, {}
    for pos in state["pos"]:
        sha = hashlib.sha256((Path(tmp) / f"blend_{pos}" / BM.MANIFEST).read_bytes()).hexdigest()[:16]
        sha_ok[pos] = sha == state["exports"][pos]
        models[pos] = BM.load(BM.model_path(pos, tmp), build=None)
    rows = []
    for sid, rec in sorted(state["this"].items()):
        p = pub.get(sid)
        if p is None or not p.get("frozen") or p.get("healthy_pts") is None:
            continue
        f = BL.finish(models[rec["pos"]], dict(rec["m"]), rec.get("cm"), rec["x"], "this")
        if f is None:
            continue
        first = p.get("first") or {}
        rows.append(dict(sid=sid, name=p.get("name"), pos=rec["pos"], team=p.get("team"),
                         published=p["healthy_pts"], rebuilt=round(f["median"], 2), d=round(f["median"] - p["healthy_pts"], 2),
                         pub_raw=p.get("median_raw"), reb_raw=round(f["median_raw"], 2),
                         pub_lean=p.get("lean"), reb_lean=f.get("lean"), pub_recipe=p.get("recipe"), reb_recipe=f["recipe"],
                         served=p.get("own_model"), published_at=p.get("published_at"), first=first.get("healthy_pts"),
                         first_at=first.get("published_at"), implied=rec["x"].get("implied"),
                         practice=p.get("practice"), status=p.get("status") or p.get("injury_status"), p_play=p.get("p_play")))
    out = {"week": WEEK, "state_saved_at": state["saved_at"], "export_commit": EXPORT_COMMIT, "export_sha_matches_state": sha_ok,
           "state_positions": state["pos"], "state_fallback": state["why"], "ledger_builds": len(led["builds"]), "by_pos": {}}

    def cut(rs, key="published", raw=False):
        ds = [abs((r["reb_raw"] if raw else r["rebuilt"]) - r[key]) for r in rs if r.get(key) is not None]
        if not ds:
            return None
        return {"n": len(ds), "identical_0.05": round(sum(x <= 0.05 + 1e-9 for x in ds) / len(ds), 4),
                "within_0.5": round(sum(x <= 0.5 for x in ds) / len(ds), 4), "mean_abs": round(sum(ds) / len(ds), 4),
                "max": round(max(ds), 2)}

    for pos in state["pos"] + ["all"]:
        rs = [r for r in rows if pos == "all" or r["pos"] == pos]
        early = [r for r in rs if (r["published_at"] or "") < NEXT_EXPORT_ON_MAIN]
        same = [r for r in rs if r["pub_recipe"] == r["reb_recipe"]]
        out["by_pos"][pos] = {"frozen": cut(rs), "frozen_before_next_export": cut(early), "frozen_after_next_export":
                              cut([r for r in rs if r not in early]), "frozen_median_raw": cut(rs, "pub_raw", raw=True),
                              "first_publication": cut(rs, "first"),
                              "frozen_same_recipe": cut(same), "frozen_other_recipe": cut([r for r in rs if r not in same]),
                              "blend_rows": sum(r["served"] == "blend" for r in rs),
                              "recipe_same": sum(r["pub_recipe"] == r["reb_recipe"] for r in rs)}
        print(pos, json.dumps(out["by_pos"][pos]))
    out["largest"] = sorted(rows, key=lambda r: -abs(r["d"]))[:10]
    for r in out["largest"]:
        print(json.dumps(r))
    out["rows"] = rows
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True))
    if record:
        P.Registry(REG).record("full_check_2026_wk16", "live_replay_one_week",
                               {"file": str(OUT.relative_to(ROOT)), "week": WEEK, "state_saved_at": state["saved_at"],
                                "export_commit": EXPORT_COMMIT, "export_sha_matches_state": sha_ok, "by_pos": out["by_pos"],
                                "wr": "not replayed: the saved state holds no WR rows (that build's WR fell back: inputs)",
                                "week_15": "no saved state in .cache", "seeds": "none (no refit)"})


if __name__ == "__main__":
    main("--record" in sys.argv)
