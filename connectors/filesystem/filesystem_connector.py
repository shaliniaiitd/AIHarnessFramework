"""Connector for scanning and reading repositories on the local filesystem."""

import os
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List

from connectors.base.connector import RepositoryConnector, RepositoryFile


class FilesystemConnector(RepositoryConnector):
    """Read files from a local repository while excluding common generated folders."""

    _EXCLUDED_DIRECTORIES = {
        ".git",
        ".hg",
        ".mypy_cache",
        ".pytest_cache",
        ".svn",
        "__pycache__",
        "build",
        "dist",
        "env",
        "myenv",
        "node_modules",
        "site-packages",
        "venv",
        ".venv",
    }

    def _is_excluded_relative_path(self, relative_path: PurePosixPath) -> bool:
        """Return whether a relative path contains an excluded directory."""
        return any(
            part.lower() in self._EXCLUDED_DIRECTORIES
            for part in relative_path.parts[:-1]
        )

    def __init__(self, root_path: str) -> None:
        """Initialize the connector with a repository root directory."""
        self.root_path = Path(root_path).expanduser().resolve()
        self._connected = False

    def connect(self) -> None:
        """Validate that the configured root exists and is a directory."""
        if not self.root_path.exists():
            raise FileNotFoundError("Repository path does not exist: {}".format(self.root_path))
        if not self.root_path.is_dir():
            raise NotADirectoryError("Repository path is not a directory: {}".format(self.root_path))
        self._connected = True

    def list_files(self) -> List[RepositoryFile]:
        """Return sorted file metadata relative to the repository root."""
        self.connect()
        files: List[RepositoryFile] = []

        def raise_walk_error(error: OSError) -> None:
            """Propagate filesystem traversal errors to the caller."""
            raise error

        for current_root, directories, filenames in os.walk(
            self.root_path, topdown=True, followlinks=False, onerror=raise_walk_error
        ):
            directories[:] = sorted(
                name
                for name in directories
                if name.lower() not in self._EXCLUDED_DIRECTORIES
                and not (Path(current_root) / name).is_symlink()
            )
            for filename in sorted(filenames):
                file_path = Path(current_root) / filename
                relative_path = file_path.relative_to(self.root_path).as_posix()
                files.append(
                    RepositoryFile(
                        path=relative_path,
                        size_bytes=file_path.lstat().st_size,
                    )
                )

        return sorted(files, key=lambda item: item.path)

    def read_file(self, path: str) -> bytes:
        """Read a file while preventing paths from escaping the repository root."""
        self.connect()
        relative_path = PurePosixPath(path)
        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise ValueError("File path must be relative to the repository root")
        if self._is_excluded_relative_path(relative_path):
            raise ValueError("File path is in an excluded directory")

        file_path = (self.root_path / Path(*relative_path.parts)).resolve(strict=True)
        try:
            file_path.relative_to(self.root_path)
        except ValueError as error:
            raise ValueError("File path resolves outside the repository root") from error
        if not file_path.is_file():
            raise IsADirectoryError("Repository path is not a file: {}".format(path))
        return file_path.read_bytes()

    def repository_metadata(self) -> Dict[str, Any]:
        """Return metadata identifying the local repository."""
        self.connect()
        return {
            "connector_type": "filesystem",
            "name": self.root_path.name,
            "root_path": str(self.root_path),
        }
