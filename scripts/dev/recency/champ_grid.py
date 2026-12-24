"""Recency research, the Base (own_model, the Blend's champion member): each season-vs-recent weight of the volume
model's share, and the form inputs, walked rolling-origin 2021-26 (offline; numpy).
reports/research_recency_weight.md.

    python3 scripts/dev/recency/champ_grid.py [family ...]     # .cache/recency/champ_<family>.json, preds .npz

The harness is scripts/own_model_exp.py's Runner: own_model as served (control), each variant one change, every
week fitted on earlier weeks only, compared on identical graded rows, paired, clustered by team-game, seasons
pooled equally. The control must score exactly 0. A share variant replaces the `vol` column by the volume model's
points under that share (rec_common.vol_column: an exact recomputation), the model refitted on it each week.

Families (registered before scoring, 14 Dec 2026; the primary of each is named, the rest are diagnostics):
  blend    WR/TE target share (1-b) recent + b season, b in 0, 0.25, 0.4, 0.5, 0.6, 1 (served 0.75).
           PRIMARY "wrte blend 0.5" (the usage grid's best fixed weight, read before this run).
  rb       RB shares: season weight b in 0.25, 0.5, 0.75, 1 on targets and carries; on targets only; half-lives.
           PRIMARY "rb tgt blend 0.5" (the usage grid: RB targets want more season, carries are right as served).
  hl       WR/TE target share by half-life 1, 2, 4, 8 over the season's games. PRIMARY "wrte hl 4".
  adapt    the weight by state: "by games" (1-3 season games: the recent window alone, which then holds last
           season's games; 4+: as served) PRIMARY; RB targets hl 8 from 4 games; and the data-driven lean: an extra
           input vol_gap = points under the recent window minus points under the season share, alone and split by
           early / big gap / teammate out / QB change, so the ridge fits the weight each week.
  gate     the usage grid's candidate (registered after it, before this family was walked): the target share is
           the recent window alone until 4 healthy season games, then 0.25 window + 0.75 season, at RB, WR and TE
           (today: WR/TE blend from the first game, RB never). PRIMARY "gate 0.75 from 4, targets, RB+WR+TE".
  qb       QB (served by own_model itself): EW points at half-lives 1-4 added, or in place of the last-4 mean
           (`recent`); the last two games; the season level. PRIMARY "qb: recent -> ewp2". qb_proj's own in-season
           decay was tested before (reports/qb_passing.md: half-lives 8 and 16, 0.00% and -0.08%).
  form     own_model's own form inputs (own_model_exp fam_form, fam_form2): EW points, targets and carries at
           half-lives 1-4 added; the season level replaced by them; EW usage in the availability shares.
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

import rec_common as RC

sys.path.insert(0, str(RC.ROOT / "scripts"))
import own_model as OM  # noqa: E402
import own_model_exp as X  # noqa: E402
import own_views as OV  # noqa: E402

SK = ("RB", "WR", "TE")


class Lab:
    def __init__(self):
        self.R = X.Runner(log=lambda *a: None)
        self.rows = self.R.rows
        self.roles = RC.load_roles()
        self.vol = self.R.cols.col("vol")
        D = self.R.D
        ev = [OV.events(r) for r in self.rows]
        n = np.zeros(len(self.rows))
        gap = np.zeros(len(self.rows))
        for i, e in self.roles.items():
            n[i] = len(e["sea"])
            pos = self.rows[i]["pos"]
            t0, c0 = RC.shares(e, pos, ("blend_tc", 0.0))
            t1, c1 = RC.shares(e, pos, ("blend_tc", 1.0))
            gap[i] = RC.dvol(e, pos, t0, c0) - RC.dvol(e, pos, t1, c1)      # points: recent window minus season
        self.n, self.gap = n, gap
        big = np.zeros(len(self.rows), bool)
        for p in SK:
            m = (D.pos == p) & (n >= 4)
            big |= m & (np.abs(gap) > np.quantile(np.abs(gap[m]), 0.8))
        self.masks = {"games 1-3": (n >= 1) & (n <= 3), "games 4-7": (n >= 4) & (n <= 7), "games 8+": n >= 8,
                      "big gap": big, "teammate out": np.array([e["teammate_out"] for e in ev]),
                      "QB change": np.array([e["qb_change"] for e in ev]),
                      "returner": np.array([e["returner"] for e in ev]), "new team": np.array([e["new_team"] for e in ev])}
        self.out, self.preds = {}, {}

    def vol_of(self, spec_of):
        return RC.vol_column(self.rows, self.roles, self.vol, spec_of)

    def run(self, name, spec_of=None, names_fn=None, override=None, positions=SK):
        t = time.time()
        ov = dict(override or {})
        if spec_of is not None:
            ov["vol"] = self.vol_of(spec_of)
        pred, v = self.R.run(name, names_fn, override=ov or None, positions=positions)
        rec = {}
        for p in positions:
            d = v[p]
            pl = d["pooled"]
            s26 = d["seasons"].get(2026, {})
            rec[p] = {"pct": pl["pct"], "z": pl["z"], "won": d["wins_or_ties"], "adopt": d["adopt"],
                      "seasons": {int(s): x["pct"] for s, x in d["seasons"].items()},
                      "s26": s26.get("pct"), "z26": s26.get("z"), "subsets": {}}
            for sn, m in self.masks.items():
                tab = X.E.by_pos_season(self.R.D, self.R.base, pred, positions=(p,), mask=m)[p]
                rec[p]["subsets"][sn] = {"n": int(sum(x.get("n", 0) for x in tab["seasons"].values())),
                                         "pct": tab["pooled"]["pct"], "z": tab["pooled"]["z"]}
        self.out[name] = rec
        self.preds[name] = pred
        cells = " | ".join(f"{p} {100 * (rec[p]['pct'] or 0):+.2f}% z {rec[p]['z']} won {rec[p]['won']} "
                           f"26 {100 * (rec[p]['s26'] or 0):+.2f}" for p in positions)
        print(f"{name:34s} {cells}  ({time.time() - t:.0f}s)", flush=True)
        return pred


def only(positions, spec):
    return lambda p: spec if p in positions else None


def fam_blend(L):
    L.run("control (served shares recomputed)", lambda p: ("blend", RC.LIVE_BLEND[p]))
    for b in (0.0, 0.25, 0.4, 0.5, 0.6, 1.0):
        L.run(f"wrte blend {b:g}", only(("WR", "TE"), ("blend", b)), positions=("WR", "TE"))


def fam_rb(L):
    for b in (0.25, 0.5, 0.75, 1.0):
        L.run(f"rb tgt+car blend {b:g}", only(("RB",), ("blend_tc", b)), positions=("RB",))
    for b in (0.25, 0.5, 0.75, 1.0):
        L.run(f"rb tgt blend {b:g}", only(("RB",), ("blend", b)), positions=("RB",))
    for h in (1, 2, 4, 8):
        L.run(f"rb tgt+car hl {h}", only(("RB",), ("hl_tc", h)), positions=("RB",))
    for h in (2, 8):
        L.run(f"rb tgt hl {h}", only(("RB",), ("hl", h)), positions=("RB",))


def fam_hl(L):
    for h in (1, 2, 4, 8):
        L.run(f"wrte hl {h}", only(("WR", "TE"), ("hl", h)), positions=("WR", "TE"))
    for n in (1, 2):
        L.run(f"wrte last {n}", only(("WR", "TE"), ("last", n)), positions=("WR", "TE"))


def fam_adapt(L):
    rows, roles = L.rows, L.roles
    v = L.vol.copy()
    for i, e in roles.items():
        pos = rows[i]["pos"]
        if pos in ("WR", "TE") and len(e["sea"]) <= 3 and not np.isnan(v[i]):
            v[i] += RC.dvol(e, pos, *RC.shares(e, pos, ("blend", 0.0)))
    L.run("wrte by games (1-3: window)", override={"vol": v}, positions=("WR", "TE"))
    L.run("rb tgt hl 8 from 4 games", only(("RB",), ("hl", 8)), positions=("RB",))
    gap = L.gap
    early = L.masks["games 1-3"]
    cols = {"rc_gap": gap, "rc_gap_early": gap * early, "rc_gap_late": gap * ~early,
            "rc_gap_big": gap * L.masks["big gap"], "rc_gap_mate": gap * L.masks["teammate out"],
            "rc_gap_qb": gap * L.masks["QB change"]}
    L.run("+ vol_gap (ridge fits the lean)", names_fn=X.add(["rc_gap"]), override=cols)
    L.run("+ vol_gap early / late", names_fn=X.add(["rc_gap_early", "rc_gap_late"]), override=cols)
    L.run("+ vol_gap, x big gap", names_fn=X.add(["rc_gap", "rc_gap_big"]), override=cols)
    L.run("+ vol_gap, x teammate out", names_fn=X.add(["rc_gap", "rc_gap_mate"]), override=cols)
    L.run("+ vol_gap, x QB change", names_fn=X.add(["rc_gap", "rc_gap_qb"]), override=cols)


def fam_form(L):
    R = L.R
    for k in ("ewp", "ewt", "ewc"):
        for h in OM.FORM_HL:
            L.run(f"form: + {k}{h}", names_fn=X.add([f"om_{k}{h}"]))
    L.run("form: + all ew", names_fn=X.add([f"om_{k}{h}" for k in ("ewp", "ewt", "ewc") for h in OM.FORM_HL]))
    L.run("form: + dev2, odev2, hot", names_fn=X.add(["om_dev2", "om_odev2", "om_hot"]))
    for h in OM.FORM_HL:
        L.run(f"form: om_shr -> ewp{h}", names_fn=X.replace({"om_shr": f"om_ewp{h}"}))
        L.run(f"form: om_shr+ppg -> ewp{h}", names_fn=X.replace({"om_shr": f"om_ewp{h}", "om_ppg": f"om_ewp{h}"}))
    L.run("form: drop recent, om_l2", names_fn=lambda p: [n for n in OM.FEATURES[p] if n not in ("recent", "om_l2")])
    L.run("form: drop om_ppg, om_ppg_prev, om_shr",
          names_fn=lambda p: [n for n in OM.FEATURES[p] if n not in ("om_ppg", "om_ppg_prev", "om_shr")])
    for h in (1, 2, 3, 4, 6):
        L.run(f"form: EW usage in shares hl {h}", override=X.refields(R, usage_hl=h))


def fam_gate(L):
    L.run("control (no change)")
    L.run("gate 0.75 from 4, targets, RB+WR+TE", lambda p: ("gate", 0.75, 4))
    L.run("gate 0.75 from 4, WR+TE only", only(("WR", "TE"), ("gate", 0.75, 4)), positions=("WR", "TE"))
    L.run("gate 0.75 from 3, targets, RB+WR+TE", lambda p: ("gate", 0.75, 3))
    L.run("gate 0.5 from 4, targets, RB+WR+TE", lambda p: ("gate", 0.5, 4))
    L.run("gate 0.9 from 4, targets, RB+WR+TE", lambda p: ("gate", 0.9, 4))


def fam_qb(L):
    q = ("QB",)
    for h in OM.FORM_HL:
        L.run(f"qb: + ewp{h}", names_fn=X.add([f"om_ewp{h}"], positions=q), positions=q)
    for h in OM.FORM_HL:
        L.run(f"qb: recent -> ewp{h}", names_fn=lambda p, h=h: [f"om_ewp{h}" if n == "recent" else n for n in OM.FEATURES[p]],
              positions=q)
    L.run("qb: + om_l2", names_fn=X.add(["om_l2"], positions=q), positions=q)
    L.run("qb: + om_ppg, om_g", names_fn=X.add(["om_ppg", "om_g"], positions=q), positions=q)
    L.run("qb: + om_shr", names_fn=X.add(["om_shr"], positions=q), positions=q)
    L.run("qb: drop recent", names_fn=lambda p: [n for n in OM.FEATURES[p] if n != "recent"], positions=q)


FAMS = {"gate": fam_gate, "qb": fam_qb, "blend": fam_blend, "rb": fam_rb, "hl": fam_hl, "adapt": fam_adapt, "form": fam_form}


def main():
    names = sys.argv[1:] or list(FAMS)
    L = Lab()
    for f in names:
        L.out, L.preds = {}, {}
        print(f"## {f}", flush=True)
        FAMS[f](L)
        (RC.WORK / f"champ_{f}.json").write_text(json.dumps(L.out, indent=1, default=float))
        np.savez_compressed(RC.WORK / f"champ_{f}_preds.npz", base=L.R.base, **{k.replace("/", "_"): v for k, v in L.preds.items()})


if __name__ == "__main__":
    main()
