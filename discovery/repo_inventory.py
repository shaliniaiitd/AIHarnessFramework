"""Categorize repository files and assemble a serializable inventory report."""

import re
from pathlib import PurePosixPath
from typing import Any, Dict, Optional, Set

from connectors.base.connector import RepositoryConnector, RepositoryFile
from models.inventory import Inventory
from models.project_context import ProjectContext


_DOCUMENT_EXTENSIONS: Set[str] = {
    ".adoc",
    ".asciidoc",
    ".doc",
    ".docx",
    ".md",
    ".odt",
    ".pdf",
    ".rst",
    ".rtf",
    ".txt",
}
_SOURCE_EXTENSIONS: Set[str] = {
    ".bash",
    ".c",
    ".cc",
    ".cpp",
    ".cs",
    ".css",
    ".cjs",
    ".go",
    ".h",
    ".hpp",
    ".html",
    ".java",
    ".js",
    ".jsx",
    ".kt",
    ".kts",
    ".mjs",
    ".php",
    ".ps1",
    ".py",
    ".pyi",
    ".rb",
    ".rs",
    ".scala",
    ".scss",
    ".sh",
    ".sql",
    ".swift",
    ".ts",
    ".tsx",
    ".vue",
    ".svelte",
}


def is_test_file(path: str) -> bool:
    """Determine whether a repository path follows common test naming patterns."""
    file_path = PurePosixPath(path)
    if any(part.lower() in {"test", "tests", "spec", "specs"} for part in file_path.parts[:-1]):
        return True

    name = file_path.name
    stem = file_path.stem
    if re.search(r"\.(?:test|spec)\.", name, re.IGNORECASE):
        return True
    if stem.lower().endswith(("_test", "_spec", ".test", ".spec")):
        return True
    return bool(re.match(r"^(?:test|spec)(?:$|[_.-]|[A-Z])", stem))


def is_source_file(path: str) -> bool:
    """Determine whether a repository path has a recognized source-code extension."""
    return PurePosixPath(path).suffix.lower() in _SOURCE_EXTENSIONS


def _file_category(repository_file: RepositoryFile) -> str:
    """Classify a repository file as a test, document, source, or other file."""
    if is_test_file(repository_file.path):
        return "test"
    suffix = PurePosixPath(repository_file.path).suffix.lower()
    if suffix in _DOCUMENT_EXTENSIONS:
        return "document"
    if is_source_file(repository_file.path):
        return "source"
    return "other"


def generate_inventory(
    connector: RepositoryConnector,
    project_name: Optional[str] = None,
    context: Optional[ProjectContext] = None,
) -> Dict[str, Any]:
    """Scan a repository and return file details, metadata, and category counts."""
    files = connector.scan_repository()
    repository_metadata = connector.repository_metadata()
    project_context = context or ProjectContext.from_repository(
        repository_metadata, project_name=project_name
    )
    categorized_files = [
        {
            "path": repository_file.path,
            "size_bytes": repository_file.size_bytes,
            "category": _file_category(repository_file),
        }
        for repository_file in files
    ]
    category_counts = {
        category: sum(item["category"] == category for item in categorized_files)
        for category in ("document", "source", "test", "other")
    }

    inventory = Inventory(
        context=project_context,
        repository=repository_metadata,
        summary={
            "files": len(categorized_files),
            "documents": category_counts["document"],
            "tests": category_counts["test"],
            "source_files": category_counts["source"],
        },
        counts={
            "total_files": len(categorized_files),
            "documents": category_counts["document"],
            "source_files": category_counts["source"],
            "tests": category_counts["test"],
            "other_files": category_counts["other"],
        },
        files=categorized_files,
    )
    return inventory.to_dict()
