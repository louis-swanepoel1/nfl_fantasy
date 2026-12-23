"""Stage 11 of reports/constants_inventory.md (reports/stage11_base_priors.md): the Base model's prior and shape
constants stand at the values the report measured (level across each grid, no nested pick beats today's value).
They shape fields the Blend's feature store reads too, so a new value is a field change: it needs a new
FIELDS_VERSION (and rebuilt stores), never a silent edit. Standard library, no network."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import own_model as OM  # noqa: E402

MEASURED_AT = 18     # the FIELDS_VERSION the report's walks ran on
MEASURED = {
    "SHRINK_K": 3.0, "PREV_W": 0.5, "PRIOR_PPG": {"QB": 10.0, "RB": 5.0, "WR": 5.0, "TE": 4.0},
    "PPC_PRIOR": {"RB": 0.6, "WR": 0.7, "TE": 0.6, "QB": 0.6}, "PPT_PRIOR": {"RB": 1.5, "WR": 1.8, "TE": 1.6, "QB": 1.0},
    "FORM_HL": (1, 2, 3, 4), "LEVEL_K": 1.0, "COND_K": 3.0, "COND_CORE_TGT": 0.10, "COND_CORE_CAR": 0.30, "PART_N": 4,
}


def moved(mod=OM) -> list:
    return sorted(k for k, v in MEASURED.items() if getattr(mod, k) != v)


class ThePriorsStand(unittest.TestCase):
    def test_values_are_the_measured_ones_or_the_fields_version_moved(self):
        if OM.FIELDS_VERSION == MEASURED_AT:
            self.assertEqual(moved(), [], "a Base prior changed at the same FIELDS_VERSION: the Blend's stores "
                                          "would read different fields under the same version")

    def test_a_changed_prior_is_caught(self):
        class Fake:
            pass
        for k, v in MEASURED.items():
            setattr(Fake, k, v)
        self.assertEqual(moved(Fake), [])
        Fake.SHRINK_K = 4.5
        Fake.PRIOR_PPG = dict(MEASURED["PRIOR_PPG"], WR=2.5)
        self.assertEqual(moved(Fake), ["PRIOR_PPG", "SHRINK_K"])

    def test_the_report_is_on_file(self):
        text = (ROOT / "reports" / "stage11_base_priors.md").read_text()
        for name in MEASURED:
            self.assertIn(name, text)


if __name__ == "__main__":
    unittest.main()
