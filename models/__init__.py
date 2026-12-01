"""Core domain models shared across framework modules.

Its primary utility is to define the core data structures, schemas, and entities (likely using Python dataclasses or Pydantic models) that standardize how data flows across the framework. Specifically, each file maps to a distinct domain entity:

init.py: Exposes the domain models as a clean Python package for easy importing across other modules in the harness.

project_context.py: Captures global configuration, environment details, and shared state for the active project or test run.

requirement.py: Models input specifications, user stories, or acceptance criteria that drive the AI harness or test generation.

inventory.py: Tracks available assets, discovered components, tools, or target system elements (such as page objects, endpoints, or test suites).

artifact.py: Represents generated outputs produced during execution—such as test scripts, logs, traces, or intermediate agent deliverables.

report_metadata.py: Structures execution summaries, evaluation metrics, timestamps, and pass/fail telemetry for final reporting.


"""

from models.artifact import Artifact
from models.inventory import Inventory
from models.project_context import ProjectContext
from models.report_metadata import ReportMetadata
from models.requirement import Requirement
from models.traceability import MappingMethod, TraceabilityLink, TraceabilityReport

__all__ = [
    "Artifact",
    "Inventory",
    "ProjectContext",
    "ReportMetadata",
    "Requirement",
    "MappingMethod",
    "TraceabilityLink",
    "TraceabilityReport",
]
