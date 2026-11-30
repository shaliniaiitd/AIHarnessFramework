"""Project and execution context for framework operations."""

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional, Union


@dataclass(frozen=True)
class ProjectContext:
    """Identify a project and one report-generation run."""

    project_name: str
    run_id: str
    connector_type: str
    source_location: str
    generated_at: str

    def __post_init__(self) -> None:
        """Validate context values used in report metadata and paths."""
        if not self.project_name or self.project_name in {".", ".."}:
            raise ValueError("project_name must be a non-empty path component")
        if "/" in self.project_name or "\\" in self.project_name:
            raise ValueError("project_name must not contain path separators")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", self.run_id):
            raise ValueError("run_id must contain only letters, numbers, underscores, and hyphens")
        if not self.connector_type:
            raise ValueError("connector_type must be non-empty")
        if not self.source_location:
            raise ValueError("source_location must be non-empty")
        if not self.generated_at:
            raise ValueError("generated_at must be non-empty")

    @classmethod
    def from_repository(
        cls,
        metadata: Mapping[str, Any],
        project_name: Optional[str] = None,
        source_location: Optional[str] = None,
        reports_root: Optional[Union[str, Path]] = None,
        now: Optional[datetime] = None,
    ) -> "ProjectContext":
        """Build context from connector metadata and a unique timestamp ID."""
        resolved_name = project_name or metadata.get("name")
        if not isinstance(resolved_name, str) or not resolved_name:
            raise ValueError("A project_name or repository name is required")

        connector_type = metadata.get("connector_type")
        if not isinstance(connector_type, str) or not connector_type:
            raise ValueError("Repository metadata must include connector_type")

        resolved_source = (
            source_location or metadata.get("html_url") or metadata.get("root_path")
        )
        if not isinstance(resolved_source, str) or not resolved_source:
            raise ValueError("A source_location or connector repository location is required")

        run_time = now or datetime.now(timezone.utc)
        if run_time.tzinfo is None:
            run_time = run_time.replace(tzinfo=timezone.utc)
        run_time = run_time.astimezone(timezone.utc)
        base_run_id = run_time.strftime("%Y%m%d_%H%M%S")
        run_id = base_run_id
        if reports_root is not None:
            project_directory = Path(reports_root) / resolved_name
            suffix = 1
            while any(project_directory.glob("*/{}.json".format(run_id))):
                run_id = "{}_{:02d}".format(base_run_id, suffix)
                suffix += 1

        return cls(
            project_name=resolved_name,
            run_id=run_id,
            connector_type=connector_type,
            source_location=resolved_source,
            generated_at=run_time.isoformat(timespec="seconds"),
        )

    @property
    def timestamp(self) -> str:
        """Preserve the previous timestamp attribute for existing callers."""
        return self.generated_at

    def report_metadata(self) -> dict[str, str]:
        """Return the common metadata fields used in report JSON."""
        return {
            "project_name": self.project_name,
            "run_id": self.run_id,
            "connector_type": self.connector_type,
            "source_location": self.source_location,
            "generated_at": self.generated_at,
        }
