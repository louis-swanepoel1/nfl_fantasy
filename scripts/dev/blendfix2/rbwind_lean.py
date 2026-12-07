"""blendfix2 round: RB wind 15+ fallback lean (registered before scoring: no RB in-model wind form passed; the
line lean's full weight, 0.5, toward the champion on wind 15+ rows, PR 64's line lean elsewhere). Offline; numpy."""
import numpy as np
import common2 as C
import blend_model as BM

I, M, S = C.load("RB")
k = C.base_mask(M, S)
aff = C.affected(M, "wind")
c = S["shipL"].copy()
for i in np.where(aff & k)[0]:
    c[i] = BM.lean(float(S["ship"][i]), None, float(S["champ"][i]), None, BM.LEAN_MAX)[0]
print("### RB: wind 15+ lean (fallback reference)\n")
print(C.HEADER)
print(C.row("control", C.evaluate(M, "RB", S["shipL"], S["shipL"], k, aff)))
print(C.row("lean 0.5 on wind 15+ rows", C.evaluate(M, "RB", S["shipL"], c, k, aff)))
