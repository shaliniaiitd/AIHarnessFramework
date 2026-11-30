"""Repository discovery and inventory reporting."""

from discovery.repo_inventory import generate_inventory
from discovery.requirement_discovery import discover_requirements

__all__ = ["discover_requirements", "generate_inventory"]
