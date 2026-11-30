"""Domain model for a discovered repository artifact."""

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class Artifact:
    """Represent a classified artifact and its source metadata."""

    artifact_id: str
    artifact_type: str
    path: str
    source: str
    metadata: Dict[str, Any] = field(default_factory=dict)
