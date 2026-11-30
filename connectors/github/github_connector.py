"""Connector for discovering and reading repository files through GitHub's API."""

import base64
import json
import os
import re
from typing import Any, Dict, List, Mapping, Optional
from urllib.error import HTTPError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen

from connectors.base.connector import RepositoryConnector, RepositoryFile


class GitHubAPIError(RuntimeError):
    """Raised when a GitHub API request cannot be completed."""


class GitHubConnector(RepositoryConnector):
    """Connect to a GitHub repository and access files from one branch."""

    _API_ROOT = "https://api.github.com"

    def __init__(
        self,
        repo_url: str,
        branch: Optional[str] = None,
        token_env: str = "GITHUB_TOKEN",
        timeout: int = 30,
    ) -> None:
        """Initialize the connector from a repository URL and optional branch."""
        self.owner, self.repository = self._parse_repo_url(repo_url)
        self.branch = branch
        self.token_env = token_env
        self.timeout = timeout
        self._metadata: Optional[Dict[str, Any]] = None
        self._files: Optional[List[RepositoryFile]] = None
        self._file_by_path: Dict[str, RepositoryFile] = {}

    @staticmethod
    def _parse_repo_url(repo_url: str) -> tuple[str, str]:
        """Extract and validate the owner and repository from an HTTPS URL."""
        parsed = urlparse(repo_url)
        parts = [part for part in parsed.path.strip("/").split("/") if part]
        if (
            parsed.scheme != "https"
            or parsed.hostname != "github.com"
            or parsed.username
            or parsed.password
            or len(parts) != 2
        ):
            raise ValueError("repo_url must be an HTTPS GitHub repository URL")

        repository = re.sub(r"\.git$", "", parts[1])
        if not parts[0] or not repository:
            raise ValueError("repo_url must include an owner and repository name")
        return parts[0], repository

    def _request_json(self, url: str) -> Dict[str, Any]:
        """Request a JSON resource from GitHub and raise a useful API error."""
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "AIHarnessFramework",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        token = os.environ.get(self.token_env)
        if token:
            headers["Authorization"] = "Bearer {}".format(token)

        request = Request(url, headers=headers)
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return json.load(response)
        except HTTPError as error:
            detail = error.reason
            response_body = error.read()
            if response_body:
                try:
                    detail = json.loads(response_body.decode("utf-8")).get("message", detail)
                except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
                    pass
            raise GitHubAPIError(
                "GitHub API request failed (HTTP {}): {}".format(error.code, detail)
            ) from error

    def connect(self) -> None:
        """Load repository metadata and select its default branch if needed."""
        if self._metadata is not None:
            return
        repository_url = "{}/repos/{}/{}".format(
            self._API_ROOT, quote(self.owner, safe=""), quote(self.repository, safe="")
        )
        response = self._request_json(repository_url)
        self._metadata = {
            "connector_type": "github",
            "name": response.get("name", self.repository),
            "full_name": response.get("full_name", "{}/{}".format(self.owner, self.repository)),
            "html_url": response.get("html_url"),
            "private": response.get("private"),
            "description": response.get("description"),
            "default_branch": response.get("default_branch"),
        }
        if self.branch is None:
            self.branch = self._metadata["default_branch"]
        if not self.branch:
            raise GitHubAPIError("GitHub repository did not provide a default branch")

    def _fetch_tree(self) -> List[Mapping[str, Any]]:
        """Fetch the selected branch's recursive Git tree."""
        self.connect()
        branch = quote(self.branch or "", safe="")
        url = "{}/repos/{}/{}/git/trees/{}?recursive=1".format(
            self._API_ROOT,
            quote(self.owner, safe=""),
            quote(self.repository, safe=""),
            branch,
        )
        tree_response = self._request_json(url)
        if tree_response.get("truncated"):
            tree_sha = tree_response.get("sha")
            if not tree_sha:
                raise GitHubAPIError("GitHub returned a truncated tree without its root SHA")
            return self._walk_tree(tree_sha)
        return tree_response.get("tree", [])

    def _walk_tree(self, tree_sha: str, prefix: str = "") -> List[Mapping[str, Any]]:
        """Walk nested tree objects when GitHub truncates a recursive response."""
        url = "{}/repos/{}/{}/git/trees/{}".format(
            self._API_ROOT,
            quote(self.owner, safe=""),
            quote(self.repository, safe=""),
            quote(tree_sha, safe=""),
        )
        tree_response = self._request_json(url)
        if tree_response.get("truncated"):
            raise GitHubAPIError("GitHub returned a truncated non-recursive tree")

        entries: List[Mapping[str, Any]] = []
        for entry in tree_response.get("tree", []):
            entry_path = "{}/{}".format(prefix, entry["path"]) if prefix else entry["path"]
            if entry.get("type") == "tree":
                entries.extend(self._walk_tree(entry["sha"], entry_path))
            elif entry.get("type") == "blob":
                entries.append(dict(entry, path=entry_path))
        return entries

    def list_files(self) -> List[RepositoryFile]:
        """Return sorted metadata for all blobs in the selected branch."""
        tree = self._fetch_tree()
        files = [
            RepositoryFile(
                path=entry["path"],
                size_bytes=int(entry.get("size", 0)),
                sha=entry["sha"],
            )
            for entry in tree
            if entry.get("type") == "blob" and entry.get("path") and entry.get("sha")
        ]
        self._files = sorted(files, key=lambda item: item.path)
        self._file_by_path = {item.path: item for item in self._files}
        return list(self._files)

    def read_file(self, path: str) -> bytes:
        """Read the content of a file previously listed from the selected branch."""
        if self._files is None:
            self.list_files()
        file_info = self._file_by_path.get(path)
        if file_info is None:
            raise FileNotFoundError("File is not present in the selected GitHub branch: {}".format(path))

        url = "{}/repos/{}/{}/git/blobs/{}".format(
            self._API_ROOT,
            quote(self.owner, safe=""),
            quote(self.repository, safe=""),
            quote(file_info.sha, safe=""),
        )
        blob = self._request_json(url)
        if blob.get("encoding") != "base64" or not isinstance(blob.get("content"), str):
            raise GitHubAPIError("GitHub did not return base64 content for {}".format(path))
        encoded_content = "".join(blob["content"].split())
        return base64.b64decode(encoded_content, validate=True)

    def repository_metadata(self) -> Dict[str, Any]:
        """Return a copy of the loaded GitHub repository metadata."""
        if self._metadata is None:
            self.connect()
        return dict(self._metadata or {})
