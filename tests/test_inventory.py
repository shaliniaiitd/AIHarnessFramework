"""Tests for repository inventory generation and connector file access."""

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from connectors.filesystem.filesystem_connector import FilesystemConnector
from connectors.github.github_connector import GitHubConnector
from discovery.repo_inventory import generate_inventory


class RepositoryInventoryTests(unittest.TestCase):
    """Verify inventory contents for local and GitHub connector results."""

    def test_filesystem_inventory_counts_categories_and_excludes_git_data(self):
        """Count local files by category and omit generated repository folders."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "src").mkdir()
            (root / "tests").mkdir()
            (root / ".git").mkdir()
            (root / ".venv" / "Lib").mkdir(parents=True)
            (root / "venv").mkdir()
            (root / "env").mkdir()
            (root / "myenv").mkdir()
            (root / "site-packages").mkdir()
            (root / "node_modules").mkdir()
            (root / "__pycache__").mkdir()
            (root / ".pytest_cache").mkdir()
            (root / "dist").mkdir()
            (root / "build").mkdir()
            (root / "README.md").write_text("Project docs", encoding="utf-8")
            (root / "src" / "app.py").write_text("print('hello')", encoding="utf-8")
            (root / "tests" / "test_app.py").write_text("def test_app(): pass", encoding="utf-8")
            (root / "notes.txt").write_text("Notes", encoding="utf-8")
            (root / ".git" / "config").write_text("internal", encoding="utf-8")
            (root / ".venv" / "Lib" / "site-packages.txt").write_text(
                "environment", encoding="utf-8"
            )
            for excluded_directory in (
                "venv",
                "env",
                "myenv",
                "site-packages",
                "node_modules",
                "__pycache__",
                ".pytest_cache",
                "dist",
                "build",
            ):
                (root / excluded_directory / "ignored.txt").write_text(
                    "ignored", encoding="utf-8"
                )

            inventory = generate_inventory(
                FilesystemConnector(str(root)), project_name="sample"
            )
            connector = FilesystemConnector(str(root))
            with self.assertRaisesRegex(ValueError, "excluded directory"):
                connector.read_file("myenv/ignored.txt")

        self.assertEqual(
            inventory["counts"],
            {
                "total_files": 4,
                "documents": 2,
                "source_files": 1,
                "tests": 1,
                "other_files": 0,
            },
        )
        self.assertEqual(inventory["project_name"], "sample")
        self.assertEqual(
            inventory["summary"],
            {"files": 4, "documents": 2, "tests": 1, "source_files": 1},
        )
        self.assertEqual(inventory["connector_type"], "filesystem")
        self.assertEqual(inventory["source_location"], str(root.resolve()))
        self.assertTrue(inventory["run_id"])
        self.assertIsInstance(datetime.fromisoformat(inventory["generated_at"]), datetime)
        self.assertNotIn(".git/config", [item["path"] for item in inventory["files"]])
        self.assertNotIn(
            ".venv/Lib/site-packages.txt", [item["path"] for item in inventory["files"]]
        )
        self.assertEqual(json.loads(json.dumps(inventory))["counts"]["tests"], 1)

    def test_github_connector_lists_files_and_reads_blob_bytes(self):
        """List GitHub tree entries and decode their blob content."""
        connector = GitHubConnector("https://github.com/example/project.git")
        responses = [
            {
                "name": "project",
                "full_name": "example/project",
                "html_url": "https://github.com/example/project",
                "private": False,
                "description": None,
                "default_branch": "main",
            },
            {
                "truncated": False,
                "tree": [
                    {
                        "path": "README.md",
                        "type": "blob",
                        "size": 5,
                        "sha": "blob-sha",
                    }
                ],
            },
            {"encoding": "base64", "content": "aGVsbG8="},
        ]

        with patch.object(connector, "_request_json", side_effect=responses):
            files = connector.scan_repository()
            content = connector.read_file("README.md")

        self.assertEqual([(item.path, item.size_bytes) for item in files], [("README.md", 5)])
        self.assertEqual(content, b"hello")
        self.assertEqual(connector.repository_metadata()["default_branch"], "main")

    def test_github_url_must_identify_a_repository_on_github(self):
        """Reject repository URLs that do not use github.com over HTTPS."""
        with self.assertRaisesRegex(ValueError, "HTTPS GitHub repository URL"):
            GitHubConnector("https://example.com/example/project")


if __name__ == "__main__":
    unittest.main()
