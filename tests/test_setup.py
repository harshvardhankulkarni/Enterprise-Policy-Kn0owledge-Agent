"""Synthetic-only tests for the local setup helper; no Zoho access."""

import csv
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("policy_setup", REPO / "scripts/setup.py")
setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(setup)


@unittest.skipUnless(shutil.which("git"), "Git is required for private-path checks")
class SetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        shutil.copytree(REPO / "templates", self.root / "templates")
        shutil.copy2(REPO / ".gitignore", self.root / ".gitignore")
        subprocess.run(["git", "init", "-q", str(self.root)], check=True, capture_output=True)
        setup.initialize(self.root)

    def config(self):
        return json.loads((self.root / "local/setup.json").read_text(encoding="utf-8"))

    def save_config(self, config):
        (self.root / "local/setup.json").write_text(json.dumps(config), encoding="utf-8")

    def valid_intake(self):
        config = self.config()
        config["intake_confirmed"] = True
        config["company"].update(legal_name="Fictional Test Ltd", short_name="Test", data_center="in")
        config["contacts"] = {key: "Test role" for key in config["contacts"]}
        config["policies"]["source_description"] = "Synthetic policy fixture"
        config["scope"]["audience"] = "Synthetic employees"
        self.save_config(config)
        path = self.root / "local/intake/policy-inventory.csv"
        fields = path.read_text(encoding="utf-8").strip().split(",")
        row = {field: "" for field in fields}
        row.update(policy_title="Test Policy", current_version="1.0", effective_date="2026-01-01",
                   owner="Test HR", applies_to="All synthetic employees", source_location="Fixture",
                   source_format="Markdown", is_latest_approved="Yes", confidential_sections_removed="N/A",
                   workdrive_file_name="Test Policy.md")
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerow(row)

    def valid_prepared(self):
        self.valid_intake()
        for name in ("Test Policy.md", "Company Profile.md"):
            (self.root / "local/policies" / name).write_text("# Synthetic approved content\n", encoding="utf-8")
        for field in ("role", "description", "instructions", "rules"):
            (self.root / "local/agent" / (field + ".txt")).write_text("Synthetic field\n", encoding="utf-8")

    def codes(self, stage="intake"):
        return {item["code"] for item in setup.validate(self.root, stage)["errors"]}

    def test_init_is_repeatable_and_never_overwrites(self):
        path = self.root / "local/setup-session.md"
        path.write_text("Existing progress", encoding="utf-8")
        result = setup.initialize(self.root)
        self.assertEqual([], result["created"])
        self.assertEqual("Existing progress", path.read_text(encoding="utf-8"))
        for relative in ("intake/policy-inventory.csv", "policy-register.csv"):
            self.assertEqual(1, len((self.root / "local" / relative).read_text(encoding="utf-8").splitlines()))

    def test_empty_setup_is_not_ready(self):
        self.assertTrue({"unconfirmed_intake", "required_value", "empty_inventory"} <= self.codes())

    def test_valid_intake_does_not_require_remote_ids(self):
        self.valid_intake()
        self.assertTrue(setup.validate(self.root, "intake")["ok"])
        self.assertIsNone(self.config()["target"]["organization_id"])

    def test_nonobject_json_and_wrong_types_are_rejected(self):
        self.valid_intake()
        saved = self.config()
        for invalid in (None, [], "invalid", 1):
            with self.subTest(invalid=invalid):
                self.save_config(invalid)
                self.assertIn("invalid_type", self.codes())
        saved["scope"]["live_data"] = "false"
        self.save_config(saved)
        self.assertIn("invalid_type", self.codes())

    def test_unknown_fields_do_not_echo_values(self):
        self.valid_intake()
        config = self.config()
        config["secret"] = "DO-NOT-PRINT-THIS"
        self.save_config(config)
        result = setup.validate(self.root, "intake")
        self.assertIn("unknown_fields", {item["code"] for item in result["errors"]})
        self.assertNotIn("DO-NOT-PRINT-THIS", json.dumps(result))

    def test_invalid_json_is_actionable_without_echo(self):
        (self.root / "local/setup.json").write_text('{"private": "DO-NOT-PRINT-THIS",}', encoding="utf-8")
        result = setup.validate(self.root, "intake")
        self.assertIn("invalid_json", {item["code"] for item in result["errors"]})
        self.assertNotIn("DO-NOT-PRINT-THIS", json.dumps(result))

    def test_unapproved_invalid_date_and_path_traversal_are_rejected(self):
        self.valid_intake()
        path = self.root / "local/intake/policy-inventory.csv"
        original = path.read_text(encoding="utf-8")
        path.write_text(original.replace("2026-01-01", "2026-02-30").replace(
            ",Yes,", ",No,").replace("Test Policy.md", "../outside.md"), encoding="utf-8")
        self.assertTrue({"invalid_date", "unapproved_policy", "unsafe_filename"} <= self.codes())

    def test_malformed_csv_and_duplicate_policies_are_rejected(self):
        self.valid_intake()
        path = self.root / "local/intake/policy-inventory.csv"
        original = path.read_text(encoding="utf-8")
        path.write_text(original + original.splitlines()[1] + "\n", encoding="utf-8")
        self.assertIn("duplicate_policy", self.codes())
        path.write_text(original + "bad,row\n", encoding="utf-8")
        self.assertIn("csv_columns", self.codes())

    def test_prepared_requires_artifacts(self):
        self.valid_intake()
        self.assertTrue({"missing_file", "upload_inventory"} <= self.codes("prepared"))

    def test_prepared_validates_structure_not_live_behavior(self):
        self.valid_prepared()
        result = setup.validate(self.root, "prepared")
        self.assertTrue(result["ok"], result)
        self.assertIn("not verified", result["scope"])

    def test_unresolved_uploads_and_extra_files_are_rejected(self):
        self.valid_prepared()
        path = self.root / "local/policies/Test Policy.md"
        path.write_text("<!-- internal -->\n{{UNFILLED}}", encoding="utf-8")
        (self.root / "local/policies/Private Notes.md").write_text("Never upload", encoding="utf-8")
        self.assertTrue({"unfinished_upload", "upload_inventory"} <= self.codes("prepared"))

    def test_inline_unknown_and_unclosed_placeholders_are_rejected(self):
        self.valid_prepared()
        path = self.root / "local/policies/Test Policy.md"
        for content in ("Owner: UNKNOWN", "Date: {{unclosed"):
            with self.subTest(content=content):
                path.write_text(content, encoding="utf-8")
                self.assertIn("unfinished_upload", self.codes("prepared"))

    def test_redaction_is_required_after_preparation_not_before(self):
        self.valid_prepared()
        path = self.root / "local/intake/policy-inventory.csv"
        path.write_text(path.read_text(encoding="utf-8").replace(",N/A,", ",Pending,"), encoding="utf-8")
        self.assertTrue(setup.validate(self.root, "intake")["ok"])
        self.assertIn("redaction_review", self.codes("prepared"))

    def test_cli_reports_exit_codes_and_machine_readable_results(self):
        scripts = self.root / "scripts"
        scripts.mkdir()
        shutil.copy2(REPO / "scripts/setup.py", scripts / "setup.py")

        def cli(*args):
            result = subprocess.run([sys.executable, str(scripts / "setup.py"), *args],
                                    capture_output=True, text=True, timeout=30)
            return result.returncode, json.loads(result.stdout)

        code, result = cli("init")
        self.assertEqual(0, code)
        self.assertTrue(result["ok"])
        code, result = cli("validate", "--stage", "intake")
        self.assertEqual(1, code)
        self.assertFalse(result["ok"])
        self.valid_intake()
        code, result = cli("validate", "--stage", "intake")
        self.assertEqual(0, code)
        self.assertTrue(result["ok"])
        (self.root / ".gitignore").write_text("", encoding="utf-8")
        code, result = cli("validate")
        self.assertEqual(2, code)
        self.assertFalse(result["ok"])

    def test_unfinished_prompt_and_duplicate_tests_are_rejected(self):
        self.valid_prepared()
        (self.root / "local/agent/role.txt").write_text("{{COMPANY_NAME}}", encoding="utf-8")
        path = self.root / "local/tests/test-questions.csv"
        original = path.read_text(encoding="utf-8")
        path.write_text(original + original.splitlines()[1] + "\n", encoding="utf-8")
        self.assertTrue({"unfinished_prompt", "invalid_test"} <= self.codes("prepared"))

    def test_tracked_private_data_is_rejected(self):
        subprocess.run(["git", "-C", str(self.root), "add", "-f", "local/setup.json"], check=True, capture_output=True)
        with self.assertRaises(setup.SetupError):
            setup.initialize(self.root)
        with self.assertRaises(setup.SetupError):
            setup.validate(self.root, "intake")

    def test_missing_ignore_rule_is_rejected(self):
        (self.root / ".gitignore").write_text("", encoding="utf-8")
        with self.assertRaises(setup.SetupError):
            setup.initialize(self.root)

    def test_redirected_file_is_rejected(self):
        outside = self.root / "outside.txt"
        outside.write_text("Must not change", encoding="utf-8")
        path = self.root / "local/setup.json"
        path.unlink()
        try:
            path.symlink_to(outside)
        except OSError:
            self.skipTest("Symlink permission unavailable on this host")
        with self.assertRaises(setup.SetupError):
            setup.initialize(self.root)
        self.assertEqual("Must not change", outside.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
