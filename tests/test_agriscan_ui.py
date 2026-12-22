"""Tests for Kinyarwanda-first UI labels and display helpers.

Pure-module tests: agriscan_ui has no Streamlit/EE imports, so these run
anywhere. They pin the existing alert/confidence thresholds so the
interface redesign cannot silently change the numbers' meaning.
"""
import importlib.util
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
