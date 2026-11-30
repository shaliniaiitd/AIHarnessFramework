"""Abstract repository connector contract and repository file metadata."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class RepositoryFile:
    """A repository file's path, size, and optional source revision identifier."""

    path: str
    size_bytes: int
    sha: str = ""


class RepositoryConnector(ABC):
    """Interface implemented by each supported repository source."""

    @abstractmethod
    def connect(self) -> None:
        """Validate the repository connection and load its metadata."""

    @abstractmethod
    def list_files(self) -> List[RepositoryFile]:
        """Return files available in the connected repository."""

    @abstractmethod
    def read_file(self, path: str) -> bytes:
        """Read a repository file as bytes."""

    @abstractmethod
    def repository_metadata(self) -> Dict[str, Any]:
        """Return safe, serializable metadata about the repository."""

    def scan_repository(self) -> List[RepositoryFile]:
        """Connect to the repository and return its files."""
        self.connect()
        return self.list_files()
