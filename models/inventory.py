"""Domain model for a repository inventory report."""

from dataclasses import dataclass
from typing import Any, Dict, List

from models.project_context import ProjectContext


@dataclass(frozen=True)
class Inventory:
    """Represent the discovered files, counts, and project execution context."""

    context: ProjectContext
    repository: Dict[str, Any]
    summary: Dict[str, int]
    counts: Dict[str, int]
    files: List[Dict[str, Any]]
    schema_version: int = 1

    def to_dict(self) -> Dict[str, Any]:
        """Serialize inventory data using the existing report JSON shape."""
        return {
            "schema_version": self.schema_version,
            **self.context.report_metadata(),
            "repository": self.repository,
            "summary": self.summary,
            "counts": self.counts,
            "files": self.files,
        }
