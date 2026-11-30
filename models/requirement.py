"""Domain model for a discovered or classified requirement."""

from dataclasses import dataclass, field
from typing import List


@dataclass
class Requirement:
    """Represent a requirement discovered from a repository source."""

    id: str
    title: str
    description: str = ""
    source_file: str = ""
    story_type: str = "requirement"
    acceptance_criteria: List[str] = field(default_factory=list)
