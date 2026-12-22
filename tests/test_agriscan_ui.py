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
                    "welcome_upi_help", "see_crops", "change_location",
                    "search_heading", "search_help", "search_placeholder",
                    "search_no_results", "search_min_chars"):
            self.assertIn(key, UI.LABELS["rw"])
            self.assertIn(key, UI.LABELS["en"])


class SearchPlacesTests(unittest.TestCase):
    INDEX = json.loads((ROOT / "boundary_index.json").read_text())

    def search(self, query, villages=()):
        return UI.search_places(query, self.INDEX["district_sectors"],
                                self.INDEX["sector_cells"], villages)

    def test_sector_result_has_full_path(self):
        results = self.search("gashora")
        self.assertTrue(any(r["level"] == "sector"
                            and r["path"] == "Gashora › Bugesera"
                            for r in results))

    def test_duplicate_names_disambiguated_by_path(self):
        results = self.search("remera")
        paths = [r["path"] for r in results]
        self.assertGreater(len(paths), 1)
        self.assertEqual(len(paths), len(set(paths)))

    def test_village_record_included_and_ranked(self):
        villages = [{"district": "Bugesera", "sector": "Gashora",
                     "cell": "Kagomasi", "village": "Kagomasi",
                     "village_id": "123"}]
        results = self.search("kagomasi", villages)
        self.assertEqual(results[0]["level"], "village")
        self.assertEqual(results[0]["path"],
                         "Kagomasi › Kagomasi › Gashora › Bugesera")

    def test_short_query_returns_nothing(self):
        self.assertEqual(self.search("ga"), [])
