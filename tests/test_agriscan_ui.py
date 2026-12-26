"""Tests for Kinyarwanda-first UI labels and display helpers.

Pure-module tests: agriscan_ui has no Streamlit/EE imports, so these run
anywhere. They pin the existing alert/confidence thresholds so the
interface redesign cannot silently change the numbers' meaning.
"""
import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "agriscan_ui", ROOT / "agriscan_ui.py")
UI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(UI)


class LabelTests(unittest.TestCase):
    def test_rw_and_en_have_same_keys(self):
        self.assertEqual(set(UI.LABELS["rw"]), set(UI.LABELS["en"]))

    def test_fallbacks(self):
        self.assertEqual(UI.label("rw", "district"), "Akarere (District)")
        self.assertEqual(UI.label("xx", "district"), "District (Akarere)")
        self.assertEqual(UI.label("rw", "no_such_key"), "no_such_key")


class VerdictTests(unittest.TestCase):
    def test_thresholds_match_existing_advisory(self):
        self.assertEqual(UI.verdict_keys(15.1, 5)[0], "verdict_high")
        self.assertEqual(UI.verdict_keys(15.0, 5)[0], "verdict_moderate")
        self.assertEqual(UI.verdict_keys(5.1, 5)[0], "verdict_moderate")
        self.assertEqual(UI.verdict_keys(5.0, 5)[0], "verdict_normal")

    def test_no_images_is_no_data(self):
        self.assertEqual(UI.verdict_keys(50.0, 0)[0], "verdict_no_data")


class ConfidenceTests(unittest.TestCase):
    def test_base_levels_unchanged(self):
        self.assertEqual(UI.confidence_level(8), "high")
        self.assertEqual(UI.confidence_level(3), "medium")
        self.assertEqual(UI.confidence_level(1), "low")
        self.assertEqual(UI.confidence_level(0), "none")

    def test_stale_or_patchy_drops_one_level(self):
        self.assertEqual(UI.confidence_level(10, median_age_days=15), "medium")
        self.assertEqual(UI.confidence_level(10, clear_coverage_pct=40), "medium")
        self.assertEqual(UI.confidence_level(4, median_age_days=15), "low")

    def test_never_below_low_with_scenes(self):
        self.assertEqual(
            UI.confidence_level(1, median_age_days=19,
                                clear_coverage_pct=5), "low")

    def test_fresh_and_clear_keeps_level(self):
        self.assertEqual(
            UI.confidence_level(10, median_age_days=3,
                                clear_coverage_pct=95), "high")


class CoverageWordingTests(unittest.TestCase):
    def test_plain_language_bands(self):
        self.assertEqual(UI.coverage_key(100), "coverage_most")
        self.assertEqual(UI.coverage_key(15), "coverage_part")
        self.assertEqual(UI.coverage_key(5), "coverage_much")
        self.assertEqual(UI.coverage_key(0), "coverage_much")
        self.assertEqual(UI.coverage_key(None), "coverage_much")

    def test_age_phrase(self):
        self.assertIsNone(UI.age_phrase("en", None))
        self.assertEqual(UI.age_phrase("en", 0.2), "today")
        self.assertEqual(UI.age_phrase("en", 6.4), "6 days ago")


if __name__ == "__main__":
    unittest.main()


class ProvinceTests(unittest.TestCase):
    def test_provinces_cover_all_30_districts_exactly_once(self):
        index = json.loads((ROOT / "boundary_index.json").read_text())
        mapped = [d for ds in UI.PROVINCES.values() for d in ds]
        self.assertEqual(sorted(mapped),
                         sorted(index["district_sectors"].keys()))
        self.assertEqual(len(mapped), 30)

    def test_province_of_district(self):
        self.assertEqual(UI.province_of_district("Bugesera"), "east")
        self.assertEqual(UI.province_of_district("Gasabo"), "kigali")
        self.assertIsNone(UI.province_of_district("Nowhere"))

    def test_tab_and_guided_labels_exist_both_languages(self):
        for key in ("tab_home", "tab_place", "tab_officer", "province",
                    "guided_heading", "no_account", "map_heading",
                    "upi_heading", "welcome_heading", "welcome_help",
                    "welcome_upi_help", "see_crops", "change_location"):
            self.assertIn(key, UI.LABELS["rw"])
            self.assertIn(key, UI.LABELS["en"])


class LandingMapTests(unittest.TestCase):
    def test_simplify_ring_keeps_closed_valid_ring(self):
        ring = [[float(i), float(i % 3)] for i in range(50)]
        ring.append(list(ring[0]))
        out = UI.simplify_ring(ring, tolerance=0.01)
        self.assertGreaterEqual(len(out), 4)
        self.assertEqual(out[0], out[-1])
        self.assertLess(len(out), len(ring))

    def test_landing_features_group_by_district_with_province(self):
        sectors = {
            "Bugesera|Gashora": {"type": "Polygon", "coordinates": [[
                [30.0, -2.0], [30.1, -2.0], [30.1, -2.1], [30.0, -2.1],
                [30.0, -2.0]]]},
            "Gasabo|Kacyiru": {"type": "Polygon", "coordinates": [[
                [30.0, -1.9], [30.1, -1.9], [30.1, -2.0], [30.0, -2.0],
                [30.0, -1.9]]]},
            "Nowhere|X": {"type": "Point", "coordinates": [30.0, -2.0]},
        }
        fc = UI.landing_map_features(sectors)
        props = {f["properties"]["district"]: f["properties"]["province"]
                 for f in fc["features"]}
        self.assertEqual(props, {"Bugesera": "east", "Gasabo": "kigali"})
        for f in fc["features"]:
            self.assertEqual(f["geometry"]["type"], "MultiPolygon")

    def test_committed_landing_geojson_is_small_and_complete(self):
        path = ROOT / "rwanda_provinces_simplified.geojson"
        data = json.loads(path.read_text())
        self.assertEqual(len(data["features"]), 30)
        self.assertLess(path.stat().st_size, 200_000)
        provinces = {f["properties"]["province"]
                     for f in data["features"]}
        self.assertEqual(provinces, set(UI.PROVINCES))

    def test_apply_and_landing_labels_both_languages(self):
        for key in ("apply_location", "apply_location_help",
                    "landing_map_caption"):
            self.assertIn(key, UI.LABELS["rw"])
            self.assertIn(key, UI.LABELS["en"])


class PrecomputedSummaryTests(unittest.TestCase):
    ENTRIES = {
        "Bugesera|Gashora": {
            "computed_at": "2026-12-22T08:08:15+00:00",
            "window_start": "2026-10-01", "window_end": "2026-12-21",
            "rows": [
                {"name": "Mwendo", "stress_km2": 5.6, "total_km2": 8.7,
                 "n_images": 1},
                {"name": "Kagomasi", "stress_km2": 2.0, "total_km2": 4.0,
                 "n_images": 3},
            ]},
        "Bugesera|Juru": {
            "computed_at": "2026-12-22T08:09:18+00:00",
            "window_start": "2026-10-01", "window_end": "2026-12-21",
            "rows": [{"name": "Juru", "stress_km2": 3.7,
                      "total_km2": 5.7, "n_images": 2}]},
    }

    def _now(self):
        from datetime import datetime, timezone
        return datetime(2026, 12, 23, tzinfo=timezone.utc)

    def test_cell_row(self):
        out = UI.precomputed_summary(self.ENTRIES, "Bugesera", "Gashora",
                                     cell="Mwendo", now=self._now())
        self.assertEqual(out["stress_pct"], 64.4)
        self.assertEqual(out["computed_at"], "2026-12-22")

    def test_sector_and_district_aggregation(self):
        sector = UI.precomputed_summary(self.ENTRIES, "Bugesera",
                                        "Gashora", now=self._now())
        self.assertEqual(sector["stress_km2"], 7.6)
        self.assertEqual(sector["n_images"], 1)  # honest minimum
        district = UI.precomputed_summary(self.ENTRIES, "Bugesera",
                                          "All Sectors", now=self._now())
        self.assertEqual(district["coverage"], "2 of 2 sectors")
        self.assertAlmostEqual(district["total_km2"], 18.4)

    def test_village_falls_back_to_parent_cell_scoped(self):
        out = UI.precomputed_summary(
            self.ENTRIES, "Bugesera", "Gashora", cell="Mwendo",
            village_id="123", village_name="Rugarama", now=self._now())
        self.assertEqual(out["scope"], "cell_parent")
        self.assertEqual(out["coverage"], "cell Mwendo")
        self.assertEqual(out["stress_pct"], 64.4)

    def test_village_row_when_precomputed(self):
        entries = dict(self.ENTRIES)
        entries["Bugesera|Gashora|Mwendo"] = {
            "computed_at": "2026-12-22T08:08:15+00:00",
            "window_start": "2026-10-01", "window_end": "2026-12-21",
            "rows": [{"name": "Rugarama", "village_id": "123",
                      "stress_km2": 0.5, "total_km2": 1.0, "n_images": 2}]}
        out = UI.precomputed_summary(
            entries, "Bugesera", "Gashora", cell="Mwendo",
            village_id="123", village_name="Rugarama", now=self._now())
        self.assertEqual(out["scope"], "village")
        self.assertEqual(out["stress_pct"], 50.0)

    def test_stale_returns_none(self):
        from datetime import datetime, timezone
        stale = datetime(2027, 1, 15, tzinfo=timezone.utc)
        self.assertIsNone(UI.precomputed_summary(
            self.ENTRIES, "Bugesera", "Gashora", now=stale))
        self.assertIsNone(UI.precomputed_summary(
            {}, "Bugesera", "Gashora", now=self._now()))


class LatestClearUnavailableTests(unittest.TestCase):
    """Empty trailing window mosaics to a no-band image; obs_ms select
    threw live (27 Dec). Guard must classify it before any select."""

    def test_empty_recent_collection(self):
        self.assertEqual(
            UI.latest_clear_unavailable_reason(0), "no_recent_scenes")
        self.assertEqual(
            UI.latest_clear_unavailable_reason(None), "no_recent_scenes")

    def test_scenes_but_no_clear_pixels(self):
        self.assertEqual(
            UI.latest_clear_unavailable_reason(3, 0), "no_clear_pixels")
        self.assertEqual(
            UI.latest_clear_unavailable_reason(3, None), None)

    def test_scenes_with_clear_pixels_runs(self):
        self.assertIsNone(UI.latest_clear_unavailable_reason(3, 120))

    def test_friendly_label_exists_both_languages(self):
        for lang in ("rw", "en"):
            text = UI.LABELS[lang]["latest_clear_unavailable"]
            self.assertNotIn("obs_ms", text)
            self.assertNotIn("Earth Engine", text)


class AreaCacheKeyTests(unittest.TestCase):
    """Parcel click must reuse village/area results: the area cache
    key has no parcel identity, so selecting/reselecting parcels in
    the same village+dates hits the same cached summary."""

    def test_same_location_dates_same_key(self):
        a = UI.area_cache_key("Bugesera", "Gashora", "Kagomasi", "v1",
                              "2026-10-01", "2026-12-20")
        b = UI.area_cache_key("Bugesera", "Gashora", "Kagomasi", "v1",
                              "2026-10-01", "2026-12-20")
        self.assertEqual(a, b)

    def test_location_or_date_change_changes_key(self):
        base = UI.area_cache_key("Bugesera", "Gashora", "Kagomasi", "v1",
                                 "2026-10-01", "2026-12-20")
        self.assertNotEqual(base, UI.area_cache_key(
            "Bugesera", "Gashora", "Kagomasi", "v2",
            "2026-10-01", "2026-12-20"))
        self.assertNotEqual(base, UI.area_cache_key(
            "Bugesera", "Gashora", "Kagomasi", "v1",
            "2026-10-01", "2026-12-21"))

    def test_roi_key_stable_per_location(self):
        self.assertEqual(
            UI.roi_cache_key("Bugesera", "Gashora", "Kagomasi", "v1"),
            UI.roi_cache_key("Bugesera", "Gashora", "Kagomasi", "v1"))
        self.assertNotEqual(
            UI.roi_cache_key("Bugesera", "Gashora", "Kagomasi", "v1"),
            UI.roi_cache_key("Bugesera", "Gashora", "Kagomasi", "v2"))


class ParcelZoomTests(unittest.TestCase):
    """Stronger zoom (Nshuti, 27 Dec): parcel fills the frame,
    about one level tighter than the old 15-18 ladder, capped."""

    def test_tiny_parcel_caps_at_19(self):
        self.assertEqual(UI.parcel_zoom(0.0004), 19)   # ~45 m min span
        self.assertEqual(UI.parcel_zoom(0), 19)
        self.assertEqual(UI.parcel_zoom(None), 19)

    def test_typical_parcel_one_level_tighter_than_old_ladder(self):
        # Old ladder: 0.0008->18, 0.0016->17, 0.0032->16, 0.0064->15.
        self.assertEqual(UI.parcel_zoom(0.0008), 19)
        self.assertEqual(UI.parcel_zoom(0.0016), 18)
        self.assertEqual(UI.parcel_zoom(0.0032), 17)
        self.assertEqual(UI.parcel_zoom(0.0064), 16)

    def test_huge_parcel_floors_at_15_not_cropped(self):
        self.assertEqual(UI.parcel_zoom(0.05), 15)
        self.assertEqual(UI.parcel_zoom(1.0), 15)

    def test_zoom_monotonic_in_span(self):
        spans = [0.0004, 0.001, 0.002, 0.004, 0.008, 0.02]
        zooms = [UI.parcel_zoom(s) for s in spans]
        self.assertEqual(zooms, sorted(zooms, reverse=True))

    def test_parcel_view_uses_stronger_zoom(self):
        feature = {"geometry": {"type": "Polygon", "coordinates": [[
            [30.0, -2.0], [30.0016, -2.0], [30.0016, -1.9984],
            [30.0, -1.9984], [30.0, -2.0]]]}, "properties": {}}
        center, zoom = UI.parcel_view(feature)
        self.assertEqual(zoom, 18)
        self.assertAlmostEqual(center[0], -1.9992)
        self.assertAlmostEqual(center[1], 30.0008)


class ParcelFocusStyleTests(unittest.TestCase):
    """Focus mode: selected parcel full colour + red border,
    neighbours and village layers fade, clear restores."""

    def test_no_focus_original_outline(self):
        style = UI.parcel_outline_style(False, focus_active=False)
        self.assertEqual(style["color"], "#111111")
        self.assertEqual(style["weight"], 2)
        self.assertEqual(style["fillOpacity"], 0)
        self.assertNotIn("opacity", style)

    def test_focus_neighbours_fade_but_stay_visible(self):
        style = UI.parcel_outline_style(False, focus_active=True)
        self.assertLess(style["opacity"], 1.0)
        self.assertGreater(style["opacity"], 0)
        self.assertEqual(style["weight"], 1)
        # Faint fill keeps the neighbour visible/clickable-looking.
        self.assertGreater(style["fillOpacity"], 0)
        self.assertLess(style["fillOpacity"], 0.2)

    def test_focus_dashed_backup_keeps_dash(self):
        self.assertEqual(
            UI.parcel_outline_style(False, True, dashed=True)["dashArray"],
            "4")
        self.assertEqual(
            UI.parcel_outline_style(False, False, dashed=True)["dashArray"],
            "4")

    def test_area_layers_dim_only_in_focus(self):
        self.assertEqual(UI.area_layer_opacity(False), 1.0)
        self.assertLess(UI.area_layer_opacity(True), 0.5)
        self.assertGreater(UI.area_layer_opacity(True), 0)

    def test_selected_red_border_near_transparent_fill(self):
        style = UI.selected_parcel_style()
        self.assertEqual(style["color"], "#ff0000")
        self.assertGreaterEqual(style["weight"], 3)
        self.assertLessEqual(style["fillOpacity"], 0.05)
