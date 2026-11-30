"""Tests for loading connector configuration and constructing connectors."""

import tempfile
import unittest
from pathlib import Path

from connectors.factory import create_connector, load_config
from connectors.filesystem.filesystem_connector import FilesystemConnector
from connectors.github.github_connector import GitHubConnector


class ConnectorFactoryTests(unittest.TestCase):
    """Verify connector factory configuration handling."""

    def test_loads_yaml_and_creates_filesystem_connector(self):
        """Load YAML and create a filesystem connector from its settings."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            config_path = Path(temporary_directory) / "config.yaml"
            config_path.write_text(
                "connector_type: filesystem\nroot_path: .\nproject_name: sample\n",
                encoding="utf-8",
            )

            config = load_config(str(config_path))
            connector = create_connector(config)

        self.assertIsInstance(connector, FilesystemConnector)
        self.assertEqual(config["project_name"], "sample")

    def test_creates_github_connector_from_configuration(self):
        """Preserve optional GitHub branch and token environment settings."""
        connector = create_connector(
            {
                "connector_type": "github",
                "repo_url": "https://github.com/example/project",
                "branch": "release",
                "token_env": "PROJECT_GITHUB_TOKEN",
            }
        )

        self.assertIsInstance(connector, GitHubConnector)
        assert isinstance(connector, GitHubConnector)
        self.assertEqual(connector.branch, "release")
        self.assertEqual(connector.token_env, "PROJECT_GITHUB_TOKEN")

    def test_rejects_unknown_connector_type(self):
        """Reject connector types that are not implemented."""
        with self.assertRaisesRegex(ValueError, "Unsupported connector_type"):
            create_connector({"connector_type": "gitlab"})


if __name__ == "__main__":
    unittest.main()
