"""Derive-input-shapes, task 1 step B: the ideas the sweep added, registered BEFORE any score, and the registered idea
found to have no served reader recorded as MOOT. Run once: python scripts/dev/inshapes/register.py
The OBJECTIVE and RULE text is copied from the file's existing lines (L2_WINDOW: Base; VET_YEARS: Blend and proxy)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

REG = ROOT / "reports" / "registry" / "derive_input_shapes_20270102.jsonl"
lines = [json.loads(x) for x in REG.read_text().splitlines() if x.strip()]
spec_of = lambda idea, primary: next(e["spec"] for e in lines if e["idea"] == idea and e["kind"] == "register"  # noqa: E731
                                     and e["primary"] is primary)
BASE = spec_of("L2_WINDOW", True)
BASE = BASE[BASE.index("OBJECTIVE:"):]
BLEND = spec_of("VET_YEARS", True)
BLEND = BLEND[BLEND.index("OBJECTIVE:"):]
PROXY = spec_of("VET_YEARS", False)
PROXY = PROXY[PROXY.index("DIAGNOSTIC"):]
NAME = "{}: derived per position, by cell, nested path"
PNAME = "{}: proxy (Base + the columns as inputs)"
MATRIX = ("The matrix fields are rebuilt under the value through matrix.week_rows (reports/research_key_role.md's method) "
          "before the walk; if the rows cannot be rebuilt in scratch the primary is recorded NOT RUN, never 'stands'. ")

# Ranked by how many served numbers the constant reaches (reports/derive_input_shapes.md section 2).
IDEAS = [
    ("TREND_L3_WINDOW", "base", "CONSTANT: the last-3 window, and the 3-games gate moved with it, of own_model.trend's "
     "b_step, b_snap_step and b_form (own_model.py:1040-1041; inline 3), behind om_b_step, om_b_snap_step and "
     "om_t_form_hot(_x): Base inputs at RB, WR and TE and Blend columns. Today 3. Grid 1, 2, 3, 4, 5, 6, 8. BOUND: rows "
     "whose control om_b_snap_step is non-zero. "),
    ("MATRIX_TEAM4", "matrix", "CONSTANT: the last-four-team-games window of matrix.vacated (matrix.py:382) and "
     "matrix.committee (matrix.py:452; inline [:4], moved together; the 0.6 cap and the 55% cut held at today's): Base "
     "inputs at RB, WR and TE and Blend columns. Today 4. Grid 1, 2, 3, 4, 5, 6, 8, 10. BOUND: rows with the control's "
     "vacated above 0 or committee 1. "),
    ("FSG_FORM_WINDOWS", "blend", "CONSTANT: the feature store's own form windows, which the Blend reads in place of "
     "own_model's om_dev2 / om_odev2 / om_hot (those have no reader): p_form_dev2 and p_form_odev2, the last two games "
     "(fsg/player.py:672-676; today 2; grid 1, 2, 3, 4, 5, 6, 8), and p_form_hot, the last three (fsg/player.py:677; "
     "today 3; grid 1, 2, 3, 4, 5, 6, 8), each with the other at today's, each its own derived value. BOUND: the "
     "two-game window: rows whose control om_l2 is 3+ points from om_shr; hot: rows with |hot| equal to the window. "),
    ("LEVEL_SHAPES", "blend", "CONSTANT: two windows inside own_model.level_fields, which builds the Blend's p_lvl_* "
     "columns (no Base input reads them): the last-4 usage-stability window of om_rel / om_pl_rel (own_model.py:964; "
     "today 4; grid 2, 3, 4, 5, 6, 8, 10) and the last-40 window of the career level om_car (own_model.py:967; today "
     "40; grid 16, 24, 32, 40, 48, 64, 96), one at a time, each its own derived value. BOUND: the 4: his games this "
     "season 1-4; the 40: players with om_yrs >= 3. "),
    ("BLEND_WEATHER_CUTS", "blend", "CONSTANT: the cuts of the Blend's two weather inputs, both served through L2: wind "
     "15.0 mph in w15_x (WR, TE; blend_model.py:59) and rw15i_x (RB; blend_model.py:88), moved together (today 15; grid "
     "8, 10, 12, 15, 18, 20, 22, 25), and RAIN_X_MM 1.0 mm in rn1_x / rn1t_x (WR, TE; blend_model.py:114; today 1; grid "
     "0.1, 0.25, 0.5, 1, 1.5, 2, 3, 5), one at a time, each its own derived value. RAIN_X_POS is (WR, TE) (owner, 19 "
     "Dec 2026: 'Build switch-on now (Recommended)'), so this input is not switched off; own_model.W15_MPH is a "
     "different, off, constant. BOUND: outdoor rows at or over today's cut. "),
    ("HIST_CAPS", "base", "CONSTANT: two caps in History.features: om_miss at 8 games missed in a row (own_model.py:882; "
     "today 8; grid 2, 3, 4, 6, 8, 10, 12, 17) and om_yrs at 12 seasons (own_model.py:885; today 12; grid 4, 6, 8, 10, "
     "12, 14, 16, 20), one at a time, each its own derived value; Base inputs at RB, WR and TE and Blend columns. BOUND: "
     "miss: rows with the control's om_miss >= 2; years: rows with om_yrs >= 5. "),
]


def main():
    reg = P.Registry(REG)
    for idea, kind, const in IDEAS:
        if reg.primary(idea) is not None:
            continue
        if kind == "blend":
            reg.register(idea, NAME.format(idea), const + BLEND, primary=True, refits=True)
            reg.register(idea, PNAME.format(idea), const + PROXY + (
                " The rain cut's proxy needs rain_mm joined to the Base rows from data/training/rain_hist.json.gz; "
                "without it that half is NOT RUN." if idea == "BLEND_WEATHER_CUTS" else ""), primary=False)
        else:
            reg.register(idea, NAME.format(idea), const + (BASE.replace("OBJECTIVE: ", "OBJECTIVE: " + MATRIX, 1)
                                                           if kind == "matrix" else BASE), primary=True)
    hot = NAME.format("HOT_WINDOW")
    if reg.entry("HOT_WINDOW", hot)["result"] is None:
        reg.record("HOT_WINDOW", hot, {
            "status": "MOOT", "scored": False,
            "evidence": "own_model.py:907 builds om_hot only. om_hot is in no own_model.FEATURES list (every position) "
                        "and in no Blend export's columns (data/models/blend_RB|WR|TE/export.json): no served reader, "
                        "so the registered Base MAE is exactly 0 at every grid value. The served column is p_form_hot, "
                        "built by fsg/player.py:677's own literal: registered as FSG_FORM_WINDOWS.",
            "by": "scripts/dev/inshapes/inventory.py row HOT_WINDOW; scripts/dev/inshapes/readers.py 'om_hot'"})
    print(P.registry_table(REG))


if __name__ == "__main__":
    main()
