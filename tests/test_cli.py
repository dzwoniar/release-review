import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class CliTest(unittest.TestCase):
    def run_cli(self, *arguments):
        return subprocess.run(
            [sys.executable, "-m", "release_review.cli", *map(str, arguments)],
            capture_output=True,
            encoding="utf-8",
            check=False,
            timeout=10,
        )

    def test_reviewed_report_matches_example(self):
        result = self.run_cli(
            EXAMPLES / "portal.sarif", "--review", EXAMPLES / "portal-review.json"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (EXAMPLES / "portal-report.md").read_text("utf-8"))

    def test_scanner_level_does_not_block_release(self):
        result = self.run_cli(EXAMPLES / "portal.sarif")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("## Fix before release\n\nNone.", result.stdout)
        self.assertEqual(result.stdout.count("Review pending."), 3)

    def test_empty_export_is_described_as_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty.sarif"
            path.write_text('{"version":"2.1.0","runs":[]}', encoding="utf-8")
            result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No alerts in the supplied export.", result.stdout)

    def test_invalid_input_does_not_create_output(self):
        cases = [
            ("not json", "invalid JSON"),
            ('{"version":"1.0","runs":[]}', "expected SARIF version"),
            ('{"version":"2.1.0","runs":{}}', "runs must be an array"),
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.sarif"
            output = Path(folder) / "report.md"
            for source, error in cases:
                with self.subTest(source=source):
                    path.write_text(source, encoding="utf-8")
                    result = self.run_cli(path, "--output", output)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(error, result.stderr)
                    self.assertFalse(output.exists())

    def test_review_cannot_be_applied_to_changed_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "changed.sarif"
            path.write_bytes((EXAMPLES / "portal.sarif").read_bytes() + b"\n")
            result = self.run_cli(path, "--review", EXAMPLES / "portal-review.json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("does not match", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_review_ids_must_be_known_and_unique(self):
        scan = EXAMPLES / "portal.sarif"
        digest = hashlib.sha256(scan.read_bytes()).hexdigest()
        decision = {"id": "R1-1", "status": "block", "reason": "reason", "next_step": "action"}
        cases = [
            ([{**decision, "id": "R1-999"}], "must reference an alert"),
            ([decision, decision], "duplicate review decision"),
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "decisions.json"
            for decisions, error in cases:
                with self.subTest(error=error):
                    path.write_text(
                        json.dumps({"input_sha256": digest, "decisions": decisions}),
                        encoding="utf-8",
                    )
                    result = self.run_cli(scan, "--review", path)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(error, result.stderr)

    def test_report_omits_raw_messages_and_unusable_paths(self):
        data = json.loads((EXAMPLES / "portal.sarif").read_text("utf-8"))
        alert = data["runs"][0]["results"][0]
        alert["message"]["text"] = "scanner-message-placeholder"
        alert["ruleId"] = "<untrusted>[label](https://example.test)"
        alert["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] = "../private"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "local scan.sarif"
            path.write_text(json.dumps(data), encoding="utf-8")
            result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("&lt;untrusted&gt;", result.stdout)
        self.assertIn(r"\[label\]", result.stdout)
        self.assertIn("No supported relative location", result.stdout)
        self.assertNotIn("../private", result.stdout)
        self.assertNotIn("scanner-message-placeholder", result.stdout)

    def test_non_alert_records_do_not_change_alert_ids(self):
        data = json.loads((EXAMPLES / "portal.sarif").read_text("utf-8"))
        results = data["runs"][0]["results"]
        results[0]["kind"] = "pass"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "mixed.sarif"
            path.write_text(json.dumps(data), encoding="utf-8")
            result = self.run_cli(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("2 alert(s)", result.stdout)
        self.assertNotIn("R1-1", result.stdout)
        self.assertIn("R1-2", result.stdout)

    def test_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report with spaces.md"
            first = self.run_cli(EXAMPLES / "portal.sarif", "--output", path)
            self.assertEqual(first.returncode, 0, first.stderr)
            contents = path.read_bytes()
            second = self.run_cli(EXAMPLES / "portal.sarif", "--output", path)
            self.assertEqual(second.returncode, 1)
            self.assertEqual(path.read_bytes(), contents)


if __name__ == "__main__":
    unittest.main()
