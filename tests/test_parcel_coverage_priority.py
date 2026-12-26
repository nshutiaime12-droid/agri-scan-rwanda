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


class ParcelTitleAndZoomTests(unittest.TestCase):
    """Parcel card titles localised + zoom-to-parcel helpers
    (Nshuti preview test, 23-24 Dec 2026)."""

    def test_title_labels_both_languages(self):
        for key in ("parcel_analytics_title", "field_analytics_title",
                    "drawn_plot_title"):
            self.assertIn(key, LABELS["rw"])
            self.assertIn(key, LABELS["en"])
        self.assertNotIn("Selected Parcel Analytics",
                         LABELS["rw"]["parcel_analytics_title"])
        self.assertEqual(set(LABELS["rw"]), set(LABELS["en"]))

    def _feature(self, coords, props=None):
        return {"type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [coords]},
                "properties": props or {}}

    def test_bounds_lat_lon_order(self):
        from agriscan_ui import parcel_bounds
        f = self._feature([[30.0, -2.0], [30.01, -2.0],
                           [30.01, -1.99], [30.0, -2.0]])
        self.assertEqual(parcel_bounds(f), [[-2.0, 30.0], [-1.99, 30.01]])

    def test_tiny_parcel_expanded_to_min_span(self):
        from agriscan_ui import parcel_bounds
        f = self._feature([[30.0, -2.0], [30.0001, -2.0],
                           [30.0001, -1.9999], [30.0, -2.0]])
        (south, west), (north, east) = parcel_bounds(f)
        self.assertAlmostEqual(east - west, 0.0004)
        self.assertAlmostEqual(north - south, 0.0004)

    def test_bounds_none_without_coords(self):
        from agriscan_ui import parcel_bounds
        self.assertIsNone(parcel_bounds({"geometry": {}, "properties": {}}))
        self.assertIsNone(parcel_bounds({}))

    def test_identity_upi_id_and_bounds(self):
        from agriscan_ui import parcel_identity
        ring = [[30.0, -2.0], [30.01, -2.0], [30.01, -1.99], [30.0, -2.0]]
        self.assertEqual(
            parcel_identity(self._feature(ring, {"upi": "3/03/04/01/123"})),
            "parcel:3/03/04/01/123")
        self.assertEqual(
            parcel_identity(self._feature(
                ring, {"id": 42, "source": "ftw_backup"})),
            "ftw_backup:42")
        a = parcel_identity(self._feature(ring))
        b = parcel_identity(self._feature(ring))
        self.assertEqual(a, b)
        other = [[31.0, -2.0], [31.01, -2.0], [31.01, -1.99], [31.0, -2.0]]
        self.assertNotEqual(a, parcel_identity(self._feature(other)))


class ParcelViewTests(unittest.TestCase):
    """One-shot st_folium center/zoom framing (zoom bug, 24 Dec 2026)."""

    def _feature(self, coords):
        return {"type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [coords]},
                "properties": {}}

    def test_tiny_parcel_centre_and_max_zoom(self):
        from agriscan_ui import parcel_view
        f = self._feature([[30.0, -2.0], [30.0002, -2.0],
                           [30.0002, -1.9998], [30.0, -2.0]])
        center, zoom = parcel_view(f)
        self.assertAlmostEqual(center[0], -1.9999, places=4)
        self.assertAlmostEqual(center[1], 30.0001, places=4)
        # Stronger zoom (Nshuti, 27 Dec 2026): cap raised 18 -> 19.
        self.assertEqual(zoom, 19)

    def test_larger_parcel_lower_zoom_capped(self):
        from agriscan_ui import parcel_view
        f = self._feature([[30.0, -2.0], [30.02, -2.0],
                           [30.02, -1.98], [30.0, -2.0]])
        _center, zoom = parcel_view(f)
        self.assertEqual(zoom, 15)

    def test_none_without_coords(self):
        from agriscan_ui import parcel_view
        self.assertIsNone(parcel_view({}))

    def test_scanning_label_both_languages(self):
        self.assertIn("parcel_scanning", LABELS["rw"])
        self.assertIn("parcel_scanning", LABELS["en"])


class SelectedParcelViewTest(unittest.TestCase):
    """Regression: one-shot pending view was consumed before an extra
    rerun/remount, so clicking a parcel did not zoom (27 Dec 2026)."""

    def test_view_returned_on_every_render_not_consumed(self):
        from agriscan_ui import selected_parcel_view
        stored = ("parcel:1/2/3", [-2.1, 30.1], 18)
        for _ in range(3):  # repeated renders / extra reruns
            self.assertEqual(
                selected_parcel_view(stored, "parcel:1/2/3"),
                ([-2.1, 30.1], 18))

    def test_other_parcel_and_no_selection_get_no_view(self):
        from agriscan_ui import selected_parcel_view
        stored = ("parcel:1/2/3", [-2.1, 30.1], 18)
        self.assertIsNone(selected_parcel_view(stored, "parcel:9/9/9"))
        self.assertIsNone(selected_parcel_view(stored, None))
        self.assertIsNone(selected_parcel_view(None, "parcel:1/2/3"))


class BoundedCacheTest(unittest.TestCase):
    """Regression: reselecting a scanned parcel recomputed (~1 min)."""

    def test_hit_refreshes_recency_and_survives_eviction(self):
        from agriscan_ui import bounded_cache_get, bounded_cache_put
        cache = {}
        for i in range(32):
            bounded_cache_put(cache, f"parcel_stats|p{i}", {"i": i},
                              cap=32, prefix="parcel_stats|")
        # Reselect p0: hit, no recompute, becomes most-recent.
        self.assertEqual(
            bounded_cache_get(cache, "parcel_stats|p0"), {"i": 0})
        bounded_cache_put(cache, "parcel_stats|new", {"i": 99},
                          cap=32, prefix="parcel_stats|")
        self.assertIn("parcel_stats|p0", cache)       # protected
        self.assertNotIn("parcel_stats|p1", cache)    # oldest evicted

    def test_prefix_families_do_not_evict_each_other(self):
        from agriscan_ui import bounded_cache_put
        cache = {}
        for i in range(5):
            bounded_cache_put(cache, f"parcel_z30|p{i}", i, cap=3,
                              prefix="parcel_z30|")
            bounded_cache_put(cache, f"parcel_stats|p{i}", i, cap=3,
                              prefix="parcel_stats|")
        self.assertEqual(len(cache), 6)
