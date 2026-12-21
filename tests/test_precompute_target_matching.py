"""Focused tests for precompute district/sector target matching."""
import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "precompute_watchlists", ROOT / "scripts" / "precompute_watchlists.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

SECTOR_CELLS = {
    "Bugesera|Gashora": ["Kagomasi"],
    "Bugesera|Juru": [],
    "Gasabo|Remera": [],
    "Ngoma|Remera": [],
    "Test District|Test Sector": [],
}


class TargetMatchingTests(unittest.TestCase):
    def test_exact_bugesera_gashora(self):
        self.assertEqual(
            MODULE.select_targets(
                SECTOR_CELLS, district="Bugesera", sector="Gashora"),
            [("Bugesera", "Gashora")])

    def test_lowercase_and_surrounding_spaces(self):
        self.assertEqual(
            MODULE.select_targets(
                SECTOR_CELLS, district="  bugesera ", sector=" gashora  "),
            [("Bugesera", "Gashora")])

    def test_collapsed_internal_whitespace(self):
        self.assertEqual(
            MODULE.select_targets(
                SECTOR_CELLS,
                district=" test   district ",
                sector=" test    sector "),
            [("Test District", "Test Sector")])

    def test_combined_district_input_variants(self):
        for value in ("Bugesera/Gashora", "Bugesera|Gashora",
                      "Bugesera, Gashora", " bugesera / gashora "):
            with self.subTest(value=value):
                self.assertEqual(
                    MODULE.select_targets(SECTOR_CELLS, district=value),
                    [("Bugesera", "Gashora")])

    def test_sector_only_unique_resolution(self):
        self.assertEqual(
            MODULE.select_targets(SECTOR_CELLS, sector="  gashora "),
            [("Bugesera", "Gashora")])

    def test_sector_only_ambiguous_error_lists_candidates(self):
        with self.assertRaises(SystemExit) as ctx:
            MODULE.select_targets(SECTOR_CELLS, sector="Remera")
        message = str(ctx.exception)
        self.assertIn("district=None", message)
        self.assertIn("sector='Remera'", message)
        self.assertIn("Gasabo", message)
        self.assertIn("Ngoma", message)

    def test_no_match_error_shows_received_values_and_available_sectors(self):
        with self.assertRaises(SystemExit) as ctx:
            MODULE.select_targets(
                SECTOR_CELLS, district=" Bugesera ", sector="Gashoraa")
        message = str(ctx.exception)
        self.assertIn("district=' Bugesera '", message)
        self.assertIn("sector='Gashoraa'", message)
        self.assertIn("Available sectors in Bugesera", message)
        self.assertIn("Gashora", message)

    def test_district_only_returns_all_sectors_in_district(self):
        self.assertEqual(
            MODULE.select_targets(SECTOR_CELLS, district=" bugesera "),
            [("Bugesera", "Gashora"), ("Bugesera", "Juru")])

    def test_github_actions_env_fallback_for_sector_only_run(self):
        district, sector = MODULE.resolve_target_inputs(
            None, None,
            environ={"INPUT_DISTRICT": "", "INPUT_SECTOR": " Gashora "})
        self.assertEqual(
            MODULE.select_targets(
                SECTOR_CELLS, district=district, sector=sector),
            [("Bugesera", "Gashora")])

    def test_all_targets_unchanged(self):
        self.assertEqual(
            MODULE.select_targets(SECTOR_CELLS, all_targets=True),
            sorted((tuple(key.split("|", 1)) for key in SECTOR_CELLS)))


if __name__ == "__main__":
    unittest.main()
