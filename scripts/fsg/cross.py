"""cross.py: cross-group features and interactions, registered once every group exists (design:
reports/foundation_design.md 2.3, 3.2; Phase 2 job 9, the two left open by job 7).

    group cross (pw, RB WR TE)
      q_cov_ypa_man_d, q_cov_ypa_zone_d, q_cov_sack_blitz_d, q_cov_n_man, q_cov_n_zone
                    his team's expected QB's coverage splits (scheme.py's p_qbcov_* of that QB, on the receiver's row)
      q_swap        1 when the expected QB is not the last game's passer because the week's final report rules that
                    passer out or Doubtful; 0 otherwise; null with no expected QB
    interactions
      x_cov_edge_share  (p_ppt_man_d - p_ppt_zone_d) * o_man_best * p_target_share_h4   (RB WR TE)
      x_q_cov           (q_cov_ypa_man_d - q_cov_ypa_zone_d) * o_man_best               (RB WR TE)

Decisions:
 1. The expected QB is player.py's rule (`_expected_qb`: the most pass attempts for the team in its latest visible
    game), one method for the quantity. When this week's report as avail.py reads it (`report_lines`: the final
    report, or a live build's merged report with Sleeper's statuses) lists him Out or Doubtful (`status.expected_out`), the team's latest visible depth chart's QBs in depth
    order take his place (the first not expected out), else the team's QB with the most pass attempts this season
    (visible games) other than him; `q_swap` = 1. Hence the group is status_dependent.
 2. The QB's splits are scheme.py's `qb_hist` for that QB on this row's view (participation seasons before the
    row's), called, not copied. Sibling group modules are found by file in `sys.modules` (any name: discover's
    `fsg_<stem>` or a fresh registry's); if none is loaded, `features_store.discover()` loads them.
 3. The group's hash folds in player.py's, scheme.py's and avail.py's sources (as champ.py does for the matrix), so a change
    there rebuilds these columns.
 4. x_qb_cov (job 7) stays on the QB's own row; the receivers' version is x_q_cov (one name, one formula). The
    target share in x_cov_edge_share is the recency-weighted one (half-life 4 games, across seasons), so a
    receiver with history has it from Week 1.
Standard library only."""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import features_store as FS  # noqa: E402
import status as AV  # noqa: E402

HERE = Path(__file__).resolve().parent
PREFIXES = ("q_cov_", "q_swap", "x_cov_edge_share", "x_q_cov")
RECV = ("RB", "WR", "TE")
QB_MAP = {"p_qbcov_ypa_man_d": "q_cov_ypa_man_d", "p_qbcov_ypa_zone_d": "q_cov_ypa_zone_d",
          "p_qbcov_sack_blitz_d": "q_cov_sack_blitz_d", "p_qbcov_n_man": "q_cov_n_man",
          "p_qbcov_n_zone": "q_cov_n_zone"}
NAMES = list(QB_MAP.values()) + ["q_swap"]
SIBLINGS = ("player", "scheme", "avail")


def sibling(stem):
    """The loaded group module of scripts/fsg/<stem>.py (decision 2)."""
    path = HERE / f"{stem}.py"
    for name in (f"fsg_{stem}",) + tuple(n for n in list(sys.modules) if n.endswith("_" + stem)):
        m = sys.modules.get(name)
        f = getattr(m, "__file__", None) if m is not None else None
        if f and Path(f).resolve() == path:
            return m
    FS.discover()
    return sys.modules[f"fsg_{stem}"]


def _final_status(view, pid):
    """His status on this week's readable report (avail.py's one reader: the final report, or a live build's merged
    report)."""
    rs = sibling("avail").report_lines(view, "pid", pid)
    return rs[-1].get("status") if rs else None


def expected_qb(view, team):
    """(pid, swapped) by decision 1."""
    key = ("fsg_cross", "eqb", team, view.season, view.week, view.kickoff)
    memo = view.memo
    if key in memo:
        return memo[key]
    base = sibling("player")._expected_qb(view, team)
    out = (base, 0)
    if base and AV.expected_out(_final_status(view, base)):
        alt = None
        chart = view.this_week("depth", "team", team) or _last_chart(view, team)
        qbs = sorted((d for d in chart if d.get("slot") == "QB" and d.get("pid") and d["pid"] != base),
                     key=lambda d: (d.get("depth") if isinstance(d.get("depth"), (int, float)) else 99, d["pid"]))
        for d in qbs:
            if not AV.expected_out(_final_status(view, d["pid"])):
                alt = d["pid"]
                break
        if alt is None:
            att = {}
            for r in view.records("player_stats", "team", team):
                if r.get("season") == view.season and r.get("pid") != base and r.get("position") == "QB":
                    att[r["pid"]] = att.get(r["pid"], 0) + (r.get("attempts") or 0)
            alt = max(sorted(att), key=lambda p: att[p]) if att else None
        out = (alt, 1) if alt else (base, 0)
    memo[key] = out
    return out


def _last_chart(view, team):
    rs = view.records("depth", "team", team)
    if not rs:
        return []
    wk = rs[-1]["known"]
    return [r for r in rs if r["known"] == wk]


@FS.feature("cross", NAMES, positions=RECV, sources=["player_stats", "injuries", "depth", "scheme_part_player"],
            classes=["game", "report", "snapshot", "season_after"], status_dependent=True)
def qb_cov(view, row):
    team = row.get("team")
    if not team:
        return {}
    qb, swap = expected_qb(view, team)
    if not qb:
        return {}
    h = sibling("scheme").qb_hist(view, qb)
    out = {QB_MAP[k]: v for k, v in h.items() if k in QB_MAP}
    out["q_swap"] = swap
    return out


FS.interaction("x_cov_edge_share", "(p_ppt_man_d - p_ppt_zone_d) * o_man_best * p_target_share_h4", positions=RECV)
FS.interaction("x_q_cov", "(q_cov_ypa_man_d - q_cov_ypa_zone_d) * o_man_best", positions=RECV)


def _fold_sibling_sources():
    h = hashlib.sha256()
    for s in SIBLINGS:
        try:
            h.update((HERE / f"{s}.py").read_bytes())
        except OSError:
            h.update(b"<missing>")
    for f in FS.REGISTRY.by("cross"):
        f.src_hash = hashlib.sha256((f.src_hash + h.hexdigest()).encode()).hexdigest()[:16]


_fold_sibling_sources()
