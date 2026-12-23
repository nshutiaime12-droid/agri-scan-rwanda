"""Parcel coverage honesty + nightly priority-district selection.

Parcel mode (app.py cropland_only=False) removes only cloud/shadow
inside a selected parcel; these tests pin the coverage arithmetic and
the no-firm-verdict rule below half clear, plus the exact nightly
district set. No Earth Engine / Streamlit imports.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from agriscan_ui import LABELS, parcel_coverage  # noqa: E402
import precompute_watchlists as pw  # noqa: E402


class ParcelCoverageTests(unittest.TestCase):
    def test_full_coverage(self):
        cov = parcel_coverage(50, 0.5)  # 0.5 ha ~= 50 pixels
        self.assertEqual(cov["total_pixels_est"], 50)
        self.assertEqual(cov["coverage_pct"], 100.0)
        self.assertTrue(cov["enough_clear"])

    def test_half_is_enough_below_half_is_not(self):
        self.assertTrue(parcel_coverage(25, 0.5)["enough_clear"])
        cov = parcel_coverage(24, 0.5)
        self.assertEqual(cov["coverage_pct"], 48.0)
        self.assertFalse(cov["enough_clear"])

    def test_edge_pixels_capped_at_100(self):
        self.assertEqual(parcel_coverage(80, 0.5)["coverage_pct"], 100.0)

    def test_missing_inputs_no_verdict(self):
        for clear, area in [(None, 0.5), (10, None), (10, 0), (0, 0.5)]:
            cov = parcel_coverage(clear, area)
            self.assertFalse(cov["enough_clear"], (clear, area))

    def test_labels_exist_both_languages(self):
        for key in ("parcel_coverage", "parcel_not_enough"):
            self.assertIn(key, LABELS["rw"])
            self.assertIn(key, LABELS["en"])


class PriorityDistrictTests(unittest.TestCase):
    def test_exact_agreed_districts(self):
        self.assertEqual(
            pw.PRIORITY_DISTRICTS,
            ("Bugesera", "Kayonza", "Kirehe", "Ngoma",
             "Gatsibo", "Nyagatare", "Rwamagana"))

    def test_targets_from_real_boundary_index(self):
        index = json.loads((ROOT / "boundary_index.json").read_text())
        targets = pw.select_priority_targets(index["sector_cells"])
        self.assertEqual(len(targets), 95)
        self.assertEqual({d for d, _ in targets},
                         set(pw.PRIORITY_DISTRICTS))
        self.assertIn(("Bugesera", "Gashora"), targets)

    def test_missing_district_fails_loudly(self):
        with self.assertRaises(SystemExit):
            pw.select_priority_targets({"Bugesera|Gashora": ["Kagomasi"]})

    def test_nightly_max_age_refreshes(self):
        self.assertLess(pw.PRIORITY_MAX_AGE_DAYS, 1)


if __name__ == "__main__":
    unittest.main()


class ParcelTimeFillTests(unittest.TestCase):
    """Stronger parcel time fill (Nshuti, 23 Dec 2026): 30-day
    lookback, age shown, confidence falls as the fill ages."""

    def test_parcel_window_is_30_area_stays_20(self):
        from agriscan_ui import (LATEST_CLEAR_WINDOW_DAYS,
                                 PARCEL_LATEST_CLEAR_WINDOW_DAYS)
        self.assertEqual(PARCEL_LATEST_CLEAR_WINDOW_DAYS, 30)
        self.assertEqual(LATEST_CLEAR_WINDOW_DAYS, 20)

    def test_confidence_falls_with_age(self):
        from agriscan_ui import parcel_confidence_level as lvl
        self.assertEqual(lvl(100, median_age_days=3, coverage_pct=95),
                         "moderate")
        self.assertEqual(lvl(100, median_age_days=15, coverage_pct=95),
                         "low")
        self.assertEqual(lvl(100, median_age_days=25, coverage_pct=95),
                         "indicative")
        # Few pixels start low; ageing drops them to indicative.
        self.assertEqual(lvl(20, median_age_days=3, coverage_pct=90),
                         "low")
        self.assertEqual(lvl(20, median_age_days=15, coverage_pct=90),
                         "indicative")

    def test_confidence_coverage_and_unknowns(self):
        from agriscan_ui import parcel_confidence_level as lvl
        self.assertEqual(lvl(100, median_age_days=2, coverage_pct=40),
                         "indicative")
        self.assertEqual(lvl(5), "indicative")
        self.assertEqual(lvl(None), "indicative")
        # Unknown age/coverage changes nothing (back-compat).
        self.assertEqual(lvl(100), "moderate")
        self.assertEqual(lvl(20), "low")

    def test_age_labels_both_languages(self):
        for key in ("parcel_last_clear", "parcel_oldest_clear"):
            self.assertIn(key, LABELS["rw"])
            self.assertIn(key, LABELS["en"])
