"""Tests for project context and historical report persistence."""

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from models.project_context import ProjectContext
from reports.report_writer import save_report


class ReportPersistenceTests(unittest.TestCase):
    """Verify project-scoped report paths and latest-run behavior."""

    def test_saves_run_history_and_updates_latest_report(self):
        """Retain earlier reports while latest reflects the newest execution."""
        repository_metadata = {
            "connector_type": "github",
            "name": "wealthdesk",
            "html_url": "https://github.com/ketanvj/wealthdesk",
        }

        with tempfile.TemporaryDirectory() as temporary_directory:
            reports_root = Path(temporary_directory) / "reports"
            first_context = ProjectContext.from_repository(
                repository_metadata,
                project_name="wealthdesk",
                now=datetime(2026, 11, 25, 18, 5, tzinfo=timezone.utc),
                reports_root=reports_root,
            )
            first_run_path, latest_path = save_report(
                "inventory",
                first_context,
                {"summary": {"files": 10}},
                reports_root=str(reports_root),
            )

            second_context = ProjectContext.from_repository(
                repository_metadata,
                project_name="wealthdesk",
                now=datetime(2026, 11, 25, 20, 10, tzinfo=timezone.utc),
                reports_root=reports_root,
            )
            second_run_path, latest_path = save_report(
                "inventory",
                second_context,
                {"summary": {"files": 12}},
                reports_root=str(reports_root),
            )

            first_report = json.loads(first_run_path.read_text(encoding="utf-8"))
            second_report = json.loads(second_run_path.read_text(encoding="utf-8"))
            latest_report = json.loads(latest_path.read_text(encoding="utf-8"))
            project_directory = reports_root / "wealthdesk"
            self.assertTrue((project_directory / "artifacts").is_dir())
            self.assertTrue((project_directory / "classification").is_dir())
            self.assertTrue((project_directory / "coverage").is_dir())
            self.assertTrue((project_directory / "requirements").is_dir())
            self.assertTrue((project_directory / "traceability").is_dir())
            self.assertTrue((project_directory / "evaluation").is_dir())
            self.assertTrue((project_directory / "governance").is_dir())
            self.assertTrue((project_directory / "observability").is_dir())

        self.assertEqual(first_run_path.name, "20261125_180500.json")
        self.assertEqual(second_run_path.name, "20261125_201000.json")
        self.assertEqual(first_report["summary"]["files"], 10)
        self.assertEqual(second_report["summary"]["files"], 12)
        self.assertEqual(latest_report["run_id"], second_context.run_id)
        self.assertEqual(latest_report["source_location"], "https://github.com/ketanvj/wealthdesk")

    def test_saves_named_classification_report(self):
        """Write the US-03 deliverable alongside the standard history files."""
        repository_metadata = {
            "connector_type": "filesystem",
            "name": "sample",
            "root_path": "C:/sample",
        }

        with tempfile.TemporaryDirectory() as temporary_directory:
            reports_root = Path(temporary_directory) / "reports"
            context = ProjectContext.from_repository(
                repository_metadata, reports_root=reports_root
            )
            run_path, latest_path = save_report(
                "classification",
                context,
                {"summary": {"requirements_found": 0}},
                reports_root=str(reports_root),
            )
            named_path = latest_path.with_name("classification_report.json")

            self.assertTrue(run_path.is_file())
            self.assertTrue(latest_path.is_file())
            self.assertTrue(named_path.is_file())
            self.assertEqual(
                json.loads(named_path.read_text(encoding="utf-8"))["run_id"],
                context.run_id,
            )

    def test_run_id_collision_does_not_replace_an_existing_run(self):
        """Select a unique ID when multiple executions start within one second."""
        repository_metadata = {
            "connector_type": "filesystem",
            "name": "sample",
            "root_path": "C:/sample",
        }

        with tempfile.TemporaryDirectory() as temporary_directory:
            reports_root = Path(temporary_directory) / "reports"
            timestamp = datetime(2026, 11, 25, 18, 5, tzinfo=timezone.utc)
            first_context = ProjectContext.from_repository(
                repository_metadata, now=timestamp, reports_root=reports_root
            )
            save_report(
                "requirements",
                first_context,
                {"summary": {"requirements": 1}},
                str(reports_root),
            )
            second_context = ProjectContext.from_repository(
                repository_metadata, now=timestamp, reports_root=reports_root
            )

        self.assertEqual(first_context.run_id, "20261125_180500")
        self.assertEqual(second_context.run_id, "20261125_180500_01")


if __name__ == "__main__":
    unittest.main()
