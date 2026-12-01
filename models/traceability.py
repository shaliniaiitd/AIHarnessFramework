"""Domain models for requirement-to-artifact traceability links."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List

from models.project_context import ProjectContext


class MappingMethod(str, Enum):
    """Supported US-04 traceability mapping mechanisms."""

    RULE_BASED = "rule_based"
    EMBEDDING = "embedding"


@dataclass(frozen=True)
class TraceabilityLink:
    """Represent a mapping between a requirement and an artifact."""

    requirement_id: str
    artifact_id: str
    confidence: float
    mapping_method: MappingMethod
    evidence: str = ""

    def __post_init__(self) -> None:
        """Normalize mapping method strings to the supported enum."""
        object.__setattr__(
            self,
            "mapping_method",
            MappingMethod(self.mapping_method),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize a traceability link."""
        return {
            "requirement_id": self.requirement_id,
            "artifact_id": self.artifact_id,
            "confidence": self.confidence,
            "mapping_method": self.mapping_method.value,
            "evidence": self.evidence,
        }


@dataclass(frozen=True)
class TraceabilityReport:
    """Represent traceability mappings and project execution context."""

    context: ProjectContext
    links: List[TraceabilityLink] = field(default_factory=list)
    summary: Dict[str, int] = field(default_factory=dict)
    schema_version: int = 1

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the traceability report using the framework report shape."""
        return {
            "schema_version": self.schema_version,
            **self.context.report_metadata(),
            "summary": self.summary,
            "links": [link.to_dict() for link in self.links],
        }
