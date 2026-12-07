"""blendfix2 round, gap 2 fallback at TE: on top of the adopted in-model forms (combo_TE2), a QB-change row takes
the line lean's full weight (0.5 toward the champion; registered after combo_TE/combo_TE2, before scoring).
QB-change rows: common2.affected('qb_change') (the audit's definition)."""
import numpy as np
import common2 as C
from eval2 import deltas, cand_series, weights

pos = "TE"
I, M, S = C.load(pos)
k = C.base_mask(M, S)
dl2, _ = deltas(pos, "combo_TE2")
wl2, _ = weights(I, pos)
raw = np.maximum(S["ship"] + wl2 * np.nan_to_num(dl2), 0.0)
inm = C.lean_series(pos, raw, S["champ"], S["implied"])
a = C.affected(M, "qb_change")
lean = np.where(a & ~np.isnan(S["champ"]), 0.5 * raw + 0.5 * S["champ"], inm)
print(C.HEADER)
print(C.row("control", C.evaluate(M, pos, S["shipL"], S["shipL"], k, a)))
print(C.row("combo_TE2 vs PR 64", C.evaluate(M, pos, S["shipL"], inm, k, a)))
print(C.row("combo_TE2 + QB-change lean vs PR 64", C.evaluate(M, pos, S["shipL"], lean, k, a)))
print(C.row("combo_TE2 + QB-change lean vs combo_TE2", C.evaluate(M, pos, inm, lean, k, a)))
print(C.row("combo_TE2 + QB-change lean vs PR 64, any-gap rows", C.evaluate(M, pos, S["shipL"], lean, k, C.affected(M, "any_gap"))))
np.save(C.OUT / "cand_TE_final_lean.npy", lean)
np.save(C.OUT / "cand_TE_final.npy", inm)
