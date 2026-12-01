"""Configuration loading and repository connector construction."""

from pathlib import Path
from typing import Any, Dict, Mapping

import yaml

from connectors.base.connector import RepositoryConnector
from connectors.filesystem.filesystem_connector import FilesystemConnector
from connectors.github.github_connector import GitHubConnector


def create_connector(config: Mapping[str, Any]) -> RepositoryConnector:
    """Create the configured connector or raise for invalid configuration."""
    connector_type = config.get("connector_type")
    if not isinstance(connector_type, str):
        raise ValueError("Configuration must include connector_type")

    connector_type = connector_type.lower()
    if connector_type == "filesystem":
        root_path = config.get("path") or config.get("root_path")
        if not isinstance(root_path, str) or not root_path:
            raise ValueError("Filesystem configuration must include path")
        return FilesystemConnector(root_path)
    if connector_type == "github":
        repo_url = config.get("path") or config.get("repo_url")
        if not isinstance(repo_url, str) or not repo_url:
            raise ValueError("GitHub configuration must include path")
        branch = config.get("branch")
        token_env = config.get("token_env", "GITHUB_TOKEN")
        if branch is not None and not isinstance(branch, str):
            raise ValueError("GitHub branch must be a string")
        if not isinstance(token_env, str) or not token_env:
            raise ValueError("GitHub token_env must be a non-empty string")
        return GitHubConnector(repo_url=repo_url, branch=branch, token_env=token_env)

    raise ValueError(
        "Unsupported connector_type {!r}; expected 'filesystem' or 'github'".format(
            connector_type
        )
    )


def load_config(config_path: str) -> Dict[str, Any]:
    """Load a YAML mapping from the given configuration file."""
    with Path(config_path).open("r", encoding="utf-8") as config_file:
        config = yaml.safe_load(config_file)
    if not isinstance(config, dict):
        raise ValueError("Configuration file must contain a YAML mapping")
    return config
