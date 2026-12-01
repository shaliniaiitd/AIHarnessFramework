"""Tests for artifact discovery, classification, and report persistence."""

import tempfile
import unittest
from pathlib import Path

from connectors.filesystem.filesystem_connector import FilesystemConnector
from discovery.artifact_scanner import discover_artifacts
from models.project_context import ProjectContext
from reports.report_writer import save_report


class ArtifactDiscoveryTests(unittest.TestCase):
    """Verify repository artifacts are classified and stored by project."""

    def test_discovers_supported_types_and_persists_artifact_inventory(self):
        """Classify evaluation assets and write timestamped and latest reports."""
        files = {
            "README.md": "# Sample\n",
            "s04/README.md": "# Session notes\n",
            "docs/sample-prd.md": "# PRD\n",
            "stories/US-01.md": "# User story\n",
            "datasets/golden_dataset.json": "[]\n",
            "data/evals/probes.csv": "input,expected\n",
            "tests/test_login.py": "def test_login():\n    pass\n",
            "evaluation/evaluate.py": "def evaluate():\n    pass\n",
            "reports/coverage_report.json": "{}\n",
            "reports/report_writer.py": "def save_report():\n    pass\n",
            "reports/project_context.py": "class ProjectContext:\n    pass\n",
            "configs/app.yaml": "setting: value\n",
            "requirements.txt": "pytest\n",
            "src/app.py": "def run():\n    pass\n",
            "src/retrieval.py": "def retrieve():\n    pass\n",
        }

        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            for relative_path, content in files.items():
                file_path = root / relative_path
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_text(content, encoding="utf-8")

            connector = FilesystemConnector(str(root))
            readme_size = (root / "README.md").stat().st_size
            context = ProjectContext.from_repository(
                connector.repository_metadata(),
                project_name="sample",
            )
            report = discover_artifacts(connector, context)
            repeated_report = discover_artifacts(connector, context)
            run_path, latest_path = save_report(
                "artifacts",
                context,
                report,
                reports_root=str(root / "reports-output"),
            )
            latest = latest_path.read_text(encoding="utf-8")
            run_contents = run_path.read_text(encoding="utf-8")

        by_path = {artifact["path"]: artifact for artifact in report["artifacts"]}
        self.assertEqual(report["summary"]["repository_files"], len(files))
        self.assertEqual(report["summary"]["artifacts"], 15)
        self.assertEqual(
            report["summary"]["by_type"],
            {
                "README": 2,
                "PRD": 1,
                "USER_STORY": 1,
                "GOLDEN_DATASET": 1,
                "EVALUATION_DATASET": 1,
                "TEST": 1,
                "EVALUATION_SCRIPT": 1,
                "REPORT": 1,
                "CONFIG": 2,
                "SOURCE_FILE": 4,
            },
        )
        self.assertEqual(by_path["src/app.py"]["artifact_type"], "SOURCE_FILE")
        self.assertEqual(by_path["src/retrieval.py"]["artifact_type"], "SOURCE_FILE")
        self.assertEqual(by_path["reports/report_writer.py"]["artifact_type"], "SOURCE_FILE")
        self.assertEqual(by_path["reports/project_context.py"]["artifact_type"], "SOURCE_FILE")
        self.assertEqual(by_path["requirements.txt"]["artifact_type"], "CONFIG")
        self.assertEqual(by_path["s04/README.md"]["artifact_type"], "README")
        self.assertEqual(by_path["README.md"]["source"], "filesystem")
        self.assertEqual(by_path["README.md"]["metadata"]["size_bytes"], readme_size)
        self.assertEqual(
            [item["artifact_id"] for item in report["artifacts"]],
            [item["artifact_id"] for item in repeated_report["artifacts"]],
        )
        self.assertEqual(run_path.name, "{}.json".format(context.run_id))
        self.assertEqual(latest, run_contents)
        self.assertIn('"project_name": "sample"', latest)


if __name__ == "__main__":
    unittest.main()
