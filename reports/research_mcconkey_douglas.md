# McConkey over Douglas: why the owner was right (research, 7 Dec 2026)

**Trigger (owner, 7 Dec 2026):** "I was so right about ranking ladd over douglas. Find out why. Most likely a better qb and ladd being a better wr than douglas overall"

Work in progress. Sections are filled as each step lands.

## Registry (written before any candidate was scored)

Base: main's WR blend (blendfix2 adopted: L2 with the derived inputs, M1, E4 + shift, line lean). In-model forms are
L2 block refits on blendfix2's schedule against its `combo_WR` refit (main's design); M1 is untouched, so a form moves
the served number by 0.5 x its L2 change, then the served lean is reapplied. Leans act on main's served number.
Scored rolling origin 2021–26, identical rows, paired, SE by team-game; control exactly 0. Targeted rows: WR rows
where main's served number and own_model (the champion) differ by 1.5+ points. Sound path: pooled, 2026, targeted
rows and targeted starters all z ≥ −1.

| # | Form | Owner's reason | What it is |
|---|---|---|---|
| K1 | `qbfree` | QB | the expected starter's quality columns already in L2 (`qb_good`, `qbq_x_tsh`, `qbq_x_xtgt`, `om_qvol`) at λ/100 |
| K2 | `qblev` | QB | new `qbl_x` = `qb_good` × `om_xpts_cq` (QB quality × usage level) in L2 at λ/100 |
| K3 | `talfree` | talent | long-view columns already in L2 (`p_fantasy_points_ppr_ps`, `p_fantasy_points_ppr_c`, `p_ep_rec_eff_c`, `p_ep_tgt_share_c`, `p_ep_tgt_share_ps`, `om_pick`) at λ/100 |
| K4 | `shgap` | talent | new `shgap_x` = (career target share − healthy last-4 share) × team expected targets, λ/100 |
| K5 | `effx` | talent | new `effx` = (career receiving points over expected − 1) × `om_xpts_cq`, λ/100 |
| K6 | `both` | both | K1 + K3 + K5 at once |
| K7 | `tal_lean` | talent | lean 0.5 toward the champion on rows where served and champion differ by 1.5+ and the player's career PPR a game (`p_fantasy_points_ppr_c`) lies on the champion's side of the served number |
| K8 | `qb_lean` | QB | lean 0.5 toward the champion (or the line lean, if larger) on rows whose expected starter is in the low QB tercile (`qb_good` < −0.022, blendfix2's cut) |

Also run: K0, the control (the base refit reproduced; must equal `combo_WR` exactly).
