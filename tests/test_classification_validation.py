"""Tests for US-03 classification validation and CLI report generation."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from app import main
from discovery.classification_validation import validate_classifications
from models.project_context import ProjectContext


class ClassificationValidationTests(unittest.TestCase):
    """Verify category validation and the project-scoped US-03 output."""

    def test_validates_counts_categories_and_unclassified_items(self):
        """Count valid categories, criteria, and preserve invalid classifications."""
        context = ProjectContext.from_repository(
            {
                "connector_type": "filesystem",
                "name": "sample",
                "root_path": "C:/sample",
            },
            project_name="sample",
        )
        requirements_report = {
            "requirements": [
                {
                    "id": "US-01",
                    "source_file": "prd.md",
                    "story_type": "user_story",
                    "acceptance_criteria": ["Can save a report.", "Can open a report."],
                },
                {
                    "id": "NFR-01",
                    "source_file": "prd.md",
                    "story_type": "non_functional_requirement",
                    "acceptance_criteria": [],
                },
                {
                    "id": "REQ-01",
                    "source_file": "prd.md",
                    "story_type": "requirement",
                    "acceptance_criteria": [],
                },
            ]
        }
        artifacts_report = {
            "artifacts": [
                {"artifact_id": "ART-1", "path": "docs/prd.md", "artifact_type": "PRD"},
                {
                    "artifact_id": "ART-2",
                    "path": "src/main.py",
                    "artifact_type": "SOURCE_FILE",
                },
                {
                    "artifact_id": "ART-3",
                    "path": "reports/output.json",
                    "artifact_type": "REPORT",
                },
                {
                    "artifact_id": "ART-4",
                    "path": "datasets/eval/input.json",
                    "artifact_type": "EVALUATION_DATASET",
                },
                {
                    "artifact_id": "ART-5",
                    "path": "stories/export.md",
                    "artifact_type": "USER_STORY",
                },
                {
                    "artifact_id": "ART-6",
                    "path": "custom/file.bin",
                    "artifact_type": "UNRECOGNIZED",
                },
            ]
        }

        report = validate_classifications(
            requirements_report,
            artifacts_report,
            context,
        )

        self.assertEqual(
            report["summary"],
            {
                "requirements_found": 3,
                "requirements_classified": 2,
                "artifacts_found": 6,
                "artifacts_classified": 5,
            },
        )
        self.assertEqual(
            report["classification_breakdown"],
            {
                "USER_STORY": 1,
                "ACCEPTANCE_CRITERIA": 2,
                "NFR": 1,
                "PRD": 1,
                "EVALUATION_DATASET": 1,
                "REPORT": 1,
                "USER_STORY": 2,
                "SOURCE_FILE": 1,
            },
        )
        self.assertEqual(report["unclassified"]["requirements"][0]["id"], "REQ-01")
        self.assertEqual(
            report["unclassified"]["artifacts"][0]["artifact_id"], "ART-6"
        )
        self.assertEqual(report["project_name"], "sample")

    def test_rejects_malformed_discovery_report(self):
        """Raise an explicit error when a discovery report has no item list."""
        context = ProjectContext.from_repository(
            {
                "connector_type": "filesystem",
                "name": "sample",
                "root_path": "C:/sample",
            },
            project_name="sample",
        )

        with self.assertRaisesRegex(ValueError, "requirements"):
            validate_classifications(
                {"requirements": None},
                {"artifacts": []},
                context,
            )
    def test_reports_malformed_acceptance_criteria_without_aborting(self):
        """Keep malformed criteria visible in the report rather than failing the run."""
        context = ProjectContext.from_repository(
            {
                "connector_type": "filesystem",
                "name": "sample",
                "root_path": "C:/sample",
            },
            project_name="sample",
        )

        report = validate_classifications(
            {
                "requirements": [
                    {
                        "id": "US-01",
                        "source_file": "prd.md",
                        "story_type": "user_story",
                        "acceptance_criteria": ["Valid criterion.", "", None],
                    }
                ]
            },
            {"artifacts": []},
            context,
        )

        self.assertEqual(
            report["classification_breakdown"],
            {"USER_STORY": 1, "ACCEPTANCE_CRITERIA": 1},
        )
        self.assertEqual(
            report["unclassified"]["acceptance_criteria"],
            [
                {
                    "requirement_id": "US-01",
                    "source_file": "prd.md",
                    "index": 1,
                    "value": "",
                },
                {
                    "requirement_id": "US-01",
                    "source_file": "prd.md",
                    "index": 2,
                    "value": None,
                },
            ],
        )

    def test_cli_writes_classification_report_and_history(self):
        """Generate US-03 from the two discovery reports through the CLI."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            repository = root / "repository"
            (repository / "docs").mkdir(parents=True)
            (repository / "src").mkdir()
            (repository / "tests").mkdir()
            (repository / "README.md").write_text("# Sample\n", encoding="utf-8")
            (repository / "docs" / "sample-prd.md").write_text(
                "## US-01: Export\n"
                "As a user, I want to export reports.\n\n"
                "Acceptance Criteria:\n"
                "- The report downloads.\n",
                encoding="utf-8",
            )
            (repository / "src" / "app.py").write_text(
                "def run():\n    return True\n", encoding="utf-8"
            )
            (repository / "tests" / "test_app.py").write_text(
                "def test_run():\n    assert True\n", encoding="utf-8"
            )
            configs_directory = root / "configs"
            configs_directory.mkdir()
            config_path = configs_directory / "project.yaml"
            config_path.write_text(
                "project_name: sample\n"
                "connector_type: filesystem\n"
                "path: {}\n".format(repository.as_posix()),
                encoding="utf-8",
            )
            reports_root = root / "reports"

            previous_directory = Path.cwd()
            try:
                os.chdir(root)
                result = main(
                    [
                        "--report-type",
                        "classification",
                        "--reports-dir",
                        str(reports_root),
                    ]
                )
            finally:
                os.chdir(previous_directory)
            report_directory = reports_root / "sample" / "classification"
            report_path = report_directory / "classification_report.json"
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertTrue((report_directory / "latest.json").is_file())
            self.assertTrue(
                (report_directory / "{}.json".format(report["run_id"])).is_file()
            )

        self.assertEqual(result, 0)
        self.assertEqual(report["summary"]["requirements_found"], 1)
        self.assertEqual(report["summary"]["requirements_classified"], 1)
        self.assertEqual(report["summary"]["artifacts_found"], 4)
        self.assertEqual(report["summary"]["artifacts_classified"], 4)


if __name__ == "__main__":
    unittest.main()
