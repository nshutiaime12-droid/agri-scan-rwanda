"""Focused tests for EE secret parsing. Fake credentials only."""
import importlib.util
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "precompute_watchlists", ROOT / "scripts" / "precompute_watchlists.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

FAKE_KEY = {
    "type": "service_account",
    "project_id": "fake-project",
    "private_key_id": "fake-key-id",
    "private_key": "-----BEGIN PRIVATE KEY-----\nFAKE\n-----END PRIVATE KEY-----\n",
    "client_email": "fake@example.invalid",
    "client_id": "000000000000000000000",
}


class SecretFormatTests(unittest.TestCase):
    def test_raw_json(self):
        parsed = MODULE.parse_service_account_secret(json.dumps(FAKE_KEY))
        self.assertEqual(parsed["client_email"], FAKE_KEY["client_email"])
        self.assertEqual(parsed["private_key"], FAKE_KEY["private_key"])

    def test_streamlit_toml_with_other_keys_and_literal_newlines(self):
        # Single-quoted TOML literal string keeps \n as two characters;
        # the parser must normalize those to real newlines.
        toml = (
            'EE_PROJECT = "fake-project"\n'
            'OTHER_SECRET = "not-used"\n\n'
            "[gcp_service_account]\n"
            'type = "service_account"\n'
            'project_id = "fake-project"\n'
            'private_key_id = "fake-key-id"\n'
            "private_key = '-----BEGIN PRIVATE KEY-----\\nFAKE\\n"
            "-----END PRIVATE KEY-----\\n'\n"
            'client_email = "fake@example.invalid"\n'
            'client_id = "000000000000000000000"\n'
        )
        parsed = MODULE.parse_service_account_secret(toml)
        self.assertEqual(parsed["client_email"], FAKE_KEY["client_email"])
        self.assertEqual(parsed["private_key"], FAKE_KEY["private_key"])
        self.assertNotIn("OTHER_SECRET", parsed)

    def test_ee_project_normalization(self):
        self.assertEqual(MODULE.normalize_ee_project("fake-project"), "fake-project")
        self.assertEqual(MODULE.normalize_ee_project('"fake-project"'), "fake-project")
        self.assertEqual(
            MODULE.normalize_ee_project('EE_PROJECT = "fake-project"'),
            "fake-project")
        self.assertEqual(
            MODULE.normalize_ee_project("EE_PROJECT = 'fake-project'"),
            "fake-project")
        self.assertIsNone(MODULE.normalize_ee_project("  "))

    def test_invalid_input_error_does_not_leak_content(self):
        marker = "DO-NOT-LEAK-THIS-FAKE-MARKER"
        with self.assertRaises(SystemExit) as ctx:
            MODULE.parse_service_account_secret(f"not json or toml {marker}")
        self.assertNotIn(marker, str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
