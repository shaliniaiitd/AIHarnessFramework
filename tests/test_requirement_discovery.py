"""Tests for deterministic requirement discovery and classification."""

import tempfile
import unittest
from pathlib import Path

from connectors.filesystem.filesystem_connector import FilesystemConnector
from discovery.requirement_discovery import discover_requirements
from models.project_context import ProjectContext
from reports.report_writer import save_report


class RequirementDiscoveryTests(unittest.TestCase):
    """Verify stories, acceptance criteria, and requirement classifications."""

    def test_discovers_stories_requirements_policies_and_guardrails(self):
        """Parse structured PRD sections into classified requirement models."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            documents = root / "docs"
            documents.mkdir()
            (root / "README.md").write_text(
                "# Project\n\nThis overview is not a requirement list.\n",
                encoding="utf-8",
            )
            (root / "requirements.txt").write_text(
                "# dependencies\npip install -r requirements.txt\n",
                encoding="utf-8",
            )
            session_notes = root / "s04"
            session_notes.mkdir()
            (session_notes / "README.md").write_text(
                "## US-03: Working Notes\nActual. Tested, queryrates tool is called for.\n",
                encoding="utf-8",
            )
            (documents / "sample-prd.md").write_text(
                """# Sample PRD

## User Stories

### US-01: Sign In
As a customer, I want to sign in to my account.

Acceptance Criteria:
- Valid credentials open the account page.
- Invalid credentials display an error.

## Functional Requirements
- REQ-01: The system shall lock accounts after repeated failures.

## Non-Functional Requirements
- NFR-01: Account pages must load within two seconds.

## Policies
- POL-01: Customer data must be retained for seven years.

## Guardrails
- GRD-01: Never expose account credentials in logs.
""",
                encoding="utf-8",
            )

            connector = FilesystemConnector(str(root))
            connector.connect()
            context = ProjectContext.from_repository(
                connector.repository_metadata(),
                project_name="sample",
            )
            report = discover_requirements(connector, context)
            run_path, latest_path = save_report(
                "requirements",
                context,
                report,
                reports_root=str(root / "reports"),
            )
            latest = latest_path.read_text(encoding="utf-8")
            run_contents = run_path.read_text(encoding="utf-8")

        by_id = {requirement["id"]: requirement for requirement in report["requirements"]}
        self.assertEqual(report["summary"]["requirements"], 5)
        self.assertEqual(report["summary"]["source_files"], 1)
        self.assertEqual(
            report["summary"]["by_type"],
            {
                "user_story": 1,
                "requirement": 1,
                "non_functional_requirement": 1,
                "policy": 1,
                "guardrail": 1,
            },
        )
        self.assertEqual(by_id["US-01"]["title"], "Sign In")
        self.assertEqual(
            by_id["US-01"]["acceptance_criteria"],
            [
                "Valid credentials open the account page.",
                "Invalid credentials display an error.",
            ],
        )
        self.assertEqual(by_id["REQ-01"]["story_type"], "requirement")
        self.assertEqual(by_id["NFR-01"]["story_type"], "non_functional_requirement")
        self.assertEqual(by_id["POL-01"]["story_type"], "policy")
        self.assertEqual(by_id["GRD-01"]["story_type"], "guardrail")
        self.assertEqual(by_id["US-01"]["source_file"], "docs/sample-prd.md")
        self.assertEqual(run_path.name, "{}.json".format(context.run_id))
        self.assertEqual(latest, run_contents)

    def test_generates_stable_ids_for_unlabelled_requirement_bullets(self):
        """Assign deterministic IDs to otherwise unlabeled requirement entries."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "prd.md").write_text(
                "## Requirements\n- Users can export their reports.\n",
                encoding="utf-8",
            )
            connector = FilesystemConnector(str(root))
            context = ProjectContext.from_repository(
                connector.repository_metadata(),
                project_name="sample",
            )

            first_report = discover_requirements(connector, context)
            second_report = discover_requirements(connector, context)

        first_requirement = first_report["requirements"][0]
        second_requirement = second_report["requirements"][0]
        self.assertEqual(first_requirement["id"], second_requirement["id"])
        self.assertTrue(first_requirement["id"].startswith("REQ-"))
        self.assertEqual(first_requirement["title"], "Users can export their reports.")

    def test_discovers_story_narrative_under_a_descriptive_heading(self):
        """Recognize user-story phrasing even without a US identifier heading."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "stories.md").write_text(
                "## Export Reports\n"
                "As a manager, I want to export reports so I can share results.\n",
                encoding="utf-8",
            )
            connector = FilesystemConnector(str(root))
            context = ProjectContext.from_repository(
                connector.repository_metadata(),
                project_name="sample",
            )
            report = discover_requirements(
                connector, context, source_globs=["stories.md"]
            )

        story = report["requirements"][0]
        self.assertEqual(story["story_type"], "user_story")
        self.assertEqual(story["title"], "Export Reports")

    def test_duplicate_ids_are_qualified_by_source_file(self):
        """Keep same-ID stories from separate PRDs uniquely addressable."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "first-prd.md").write_text(
                "## US-03: Document Search\nAs a user, I want to search documents.\n",
                encoding="utf-8",
            )
            (root / "second-prd.md").write_text(
                "## US-03: Document Search\nAs a user, I want to search documents.\n",
                encoding="utf-8",
            )
            connector = FilesystemConnector(str(root))
            context = ProjectContext.from_repository(
                connector.repository_metadata(),
                project_name="sample",
            )

            with self.assertLogs("discovery.requirement_discovery", level="WARNING"):
                report = discover_requirements(connector, context)

        requirements = report["requirements"]
        requirement_ids = [item["id"] for item in requirements]
        self.assertEqual(len(requirement_ids), 2)
        self.assertEqual(len(set(requirement_ids)), 2)
        self.assertIn("US-03::first-prd.md", requirement_ids)
        self.assertIn("US-03::second-prd.md", requirement_ids)

    def test_acceptance_criteria_stop_at_non_list_content_and_parse_nfr_tables(self):
        """Exclude notes and tables from AC while splitting NFR table rows."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "sample-prd.md").write_text(
                """# Sample PRD

## US-00: Data Design
**As the** bank IT team,
**I want** realistic seeded data,
**So that** capabilities can be built consistently.

**What gets built:**
This implementation detail is not part of the story description.

**Acceptance criteria:**
- Data tables exist.
- Seed data is repeatable.
Given the database is reset,
When the seed script runs,
Then the same data is created.

**Test inputs:**
| Input | Expected |
|---|---|
| "sample query" | "sample answer" |

**Out of scope:** Production data.
---

## 4. Non-functional Requirements
| Requirement | Target |
|---|---|
| Response time | Under five seconds |
| Availability | Best effort |
""",
                encoding="utf-8",
            )
            connector = FilesystemConnector(str(root))
            context = ProjectContext.from_repository(
                connector.repository_metadata(),
                project_name="sample",
            )
            report = discover_requirements(connector, context)

        requirements = report["requirements"]
        story = next(item for item in requirements if item["id"] == "US-00")
        nfrs = [item for item in requirements if item["story_type"] == "non_functional_requirement"]
        self.assertEqual(
            story["description"],
            "As the bank IT team, I want realistic seeded data, So that capabilities can be built consistently.",
        )
        self.assertEqual(
            story["acceptance_criteria"],
            [
                "Data tables exist.",
                "Seed data is repeatable.",
                "Given the database is reset,",
                "When the seed script runs,",
                "Then the same data is created.",
            ],
        )
        self.assertEqual(len(nfrs), 2)
        self.assertEqual(
            [(item["title"], item["description"]) for item in nfrs],
            [
                ("Response time", "Under five seconds"),
                ("Availability", "Best effort"),
            ],
        )

    def test_acceptance_criteria_stop_at_non_gwt_lines(self):
        """Only bare Given/When/Then lines qualify as behavioral criteria."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "sample-prd.md").write_text(
                """## US-02: Search
As a customer, I want to search documents.

Acceptance Criteria:
Given a document exists,
When I search for it,
Then it is returned.
And unrelated prose is not collected.
Then this later line is not collected.
""",
                encoding="utf-8",
            )
            connector = FilesystemConnector(str(root))
            context = ProjectContext.from_repository(
                connector.repository_metadata(),
                project_name="sample",
            )
            report = discover_requirements(connector, context)

        self.assertEqual(
            report["requirements"][0]["acceptance_criteria"],
            [
                "Given a document exists,",
                "When I search for it,",
                "Then it is returned.",
            ],
        )

    def test_non_utf8_sources_warn_and_txt_requires_an_explicit_glob(self):
        """Skip invalid UTF-8 PRDs with a warning and permit explicit text inputs."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "bad-prd.md").write_bytes(b"\xff\xfe")
            (root / "good-prd.md").write_text(
                "## Requirements\n- Users can export reports.\n",
                encoding="utf-8",
            )
            (root / "requirements.txt").write_text(
                "## Requirements\n- Install with pip.\n",
                encoding="utf-8",
            )
            connector = FilesystemConnector(str(root))
            context = ProjectContext.from_repository(
                connector.repository_metadata(),
                project_name="sample",
            )

            with self.assertLogs("discovery.requirement_discovery", level="WARNING") as logs:
                default_report = discover_requirements(connector, context)
            txt_report = discover_requirements(
                connector, context, source_globs=["requirements.txt"]
            )

        self.assertIn("bad-prd.md", logs.output[0])
        self.assertEqual(default_report["summary"]["source_files"], 1)
        self.assertEqual(default_report["summary"]["skipped_files"], 1)
        self.assertNotIn(
            "Install with pip.",
            [item["description"] for item in default_report["requirements"]],
        )
        self.assertEqual(txt_report["summary"]["source_files"], 1)
        self.assertEqual(txt_report["requirements"][0]["source_file"], "requirements.txt")

    def test_identifiers_are_case_sensitive_and_require_two_digits(self):
        """Do not treat lowercase or one-digit prose as an explicit ID."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "stories-prd.md").write_text(
                "## us 2: Export Reports\n"
                "As a manager, I want to export reports.\n",
                encoding="utf-8",
            )
            connector = FilesystemConnector(str(root))
            context = ProjectContext.from_repository(
                connector.repository_metadata(),
                project_name="sample",
            )
            report = discover_requirements(connector, context)

        self.assertNotEqual(report["requirements"][0]["id"], "US-2")
        self.assertTrue(report["requirements"][0]["id"].startswith("US-"))


if __name__ == "__main__":
    unittest.main()
