"""Tests for framework domain model defaults and report serialization."""

import unittest

from models import (
    Artifact,
    Inventory,
    MappingMethod,
    ProjectContext,
    ReportMetadata,
    Requirement,
    TraceabilityLink,
    TraceabilityReport,
)
from reports.project_context import ProjectContext as ReportsProjectContext


class DomainModelTests(unittest.TestCase):
    """Verify domain model construction without adding evaluation behavior."""

    def test_requirement_and_artifact_models_have_independent_metadata(self):
        """Create requirements from minimal story fields and isolate collections."""
        first_requirement = Requirement(
            id="US-05",
            title="Baseline Evaluation",
            source_file="wealthdesk-prd.md",
            acceptance_criteria=["Report a baseline score"],
        )
        second_requirement = Requirement(id="US-06", title="Coverage")
        artifact = Artifact(
            artifact_id="README",
            artifact_type="README",
            path="README.md",
            source="filesystem",
        )

        first_requirement.acceptance_criteria.append("Keep the report history")

        self.assertEqual(second_requirement.acceptance_criteria, [])
        self.assertEqual(first_requirement.story_type, "requirement")
        self.assertEqual(artifact.metadata, {})

    def test_inventory_and_report_metadata_use_project_context(self):
        """Serialize inventory and report metadata from one project context."""
        self.assertIs(ReportsProjectContext, ProjectContext)
        context = ProjectContext(
            project_name="wealthdesk",
            run_id="20261125_180500",
            connector_type="github",
            source_location="https://github.com/ketanvj/wealthdesk",
            generated_at="2026-11-25T18:05:00+00:00",
        )
        inventory = Inventory(
            context=context,
            repository={"name": "wealthdesk"},
            summary={"files": 1, "documents": 0, "tests": 0, "source_files": 1},
            counts={
                "total_files": 1,
                "documents": 0,
                "tests": 0,
                "source_files": 1,
                "other_files": 0,
            },
            files=[{"path": "app.py", "size_bytes": 1, "category": "source"}],
        )
        report_metadata = ReportMetadata.from_context(context, framework_version="0.1.0")

        report = inventory.to_dict()
        self.assertEqual(report["project_name"], "wealthdesk")
        self.assertEqual(report["run_id"], "20261125_180500")
        self.assertEqual(report["summary"]["files"], 1)
        self.assertEqual(report_metadata.generated_at, context.generated_at)
        self.assertEqual(report_metadata.framework_version, "0.1.0")

    def test_traceability_models_serialize_links_and_summary(self):
        """Represent a traceability link and report without running matching."""
        context = ProjectContext(
            project_name="wealthdesk",
            run_id="20261125_180500",
            connector_type="filesystem",
            source_location="C:/wealthdesk",
            generated_at="2026-11-25T18:05:00+00:00",
        )
        link = TraceabilityLink(
            requirement_id="US-04",
            artifact_id="TEST:tests/test_traceability.py",
            confidence=0.82,
            mapping_method=MappingMethod.EMBEDDING,
            evidence="Semantic similarity with test and source descriptions",
        )
        traceability = TraceabilityReport(
            context=context,
            links=[link],
            summary={"requirements": 1, "artifacts": 1, "links": 1},
        )

        report = traceability.to_dict()
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["summary"]["links"], 1)
        self.assertEqual(report["links"][0]["requirement_id"], "US-04")
        self.assertEqual(link.mapping_method, MappingMethod.EMBEDDING)
        self.assertEqual(report["links"][0]["mapping_method"], "embedding")
        self.assertEqual(
            report["links"][0]["evidence"],
            "Semantic similarity with test and source descriptions",
        )


if __name__ == "__main__":
    unittest.main()
