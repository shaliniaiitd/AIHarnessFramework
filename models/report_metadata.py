"""Domain model for metadata shared by generated reports."""

from dataclasses import dataclass

from models.project_context import ProjectContext


@dataclass(frozen=True)
class ReportMetadata:
    """Identify the project and framework run that produced a report."""

    project_name: str
    run_id: str
    connector_type: str
    generated_at: str
    framework_version: str

    @classmethod
    def from_context(
        cls, context: ProjectContext, framework_version: str
    ) -> "ReportMetadata":
        """Create report metadata from project context and framework version."""
        return cls(
            project_name=context.project_name,
            run_id=context.run_id,
            connector_type=context.connector_type,
            generated_at=context.generated_at,
            framework_version=framework_version,
        )
