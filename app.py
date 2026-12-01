"""Command-line entry point for project-scoped repository reports."""

import argparse
from typing import Optional, Sequence

from connectors.factory import create_connector, load_config
from discovery.artifact_scanner import discover_artifacts
from discovery.classification_validation import validate_classifications
from discovery.repo_inventory import generate_inventory
from discovery.requirement_discovery import discover_requirements
from models.project_context import ProjectContext
from reports.report_writer import save_report


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Generate a project-scoped repository report from the selected repository."""
    parser = argparse.ArgumentParser(description="Generate a project-scoped repository report")
    parser.add_argument(
        "--config",
        default="configs/project.yaml",
        help="Path to a YAML connector configuration (default: configs/project.yaml)",
    )
    parser.add_argument(
        "--report-type",
        choices=("inventory", "requirements", "artifacts", "classification"),
        default="inventory",
        help="Report to generate (default: inventory)",
    )
    parser.add_argument(
        "--reports-dir",
        default="reports",
        help="Root directory for project-scoped reports (default: reports)",
    )
    arguments = parser.parse_args(argv)

    config = load_config(arguments.config)
    connector = create_connector(config)
    connector.connect()
    repository_metadata = connector.repository_metadata()
    context = ProjectContext.from_repository(
        repository_metadata,
        project_name=config.get("project_name"),
        source_location=(
            config.get("source_location") or config.get("repo_url") or config.get("path")
        ),
        reports_root=arguments.reports_dir,
    )
    if arguments.report_type == "inventory":
        report = generate_inventory(connector, context=context)
        run_path, latest_path = save_report(
            "inventory", context, report, reports_root=arguments.reports_dir
        )
        counts = report["counts"]
        print(
            "Inventory written to {} and {} ({} files: {} documents, {} source files, {} tests)".format(
                run_path,
                latest_path,
                counts["total_files"],
                counts["documents"],
                counts["source_files"],
                counts["tests"],
            )
        )
    elif arguments.report_type == "requirements":
        report = discover_requirements(
            connector,
            context,
            source_globs=config.get("requirement_source_globs"),
        )
        run_path, latest_path = save_report(
            "requirements", context, report, reports_root=arguments.reports_dir
        )
        summary = report["summary"]
        print(
            "Requirements written to {} and {} ({} requirements from {} documents)".format(
                run_path,
                latest_path,
                summary["requirements"],
                summary["source_files"],
            )
        )
    elif arguments.report_type == "artifacts":
        report = discover_artifacts(connector, context)
        run_path, latest_path = save_report(
            "artifacts", context, report, reports_root=arguments.reports_dir
        )
        summary = report["summary"]
        print(
            "Artifacts written to {} and {} ({} artifacts from {} repository files)".format(
                run_path,
                latest_path,
                summary["artifacts"],
                summary["repository_files"],
            )
        )
    else:
        requirements_report = discover_requirements(
            connector,
            context,
            source_globs=config.get("requirement_source_globs"),
        )
        artifacts_report = discover_artifacts(connector, context)
        report = validate_classifications(
            requirements_report,
            artifacts_report,
            context,
        )
        run_path, latest_path = save_report(
            "classification", context, report, reports_root=arguments.reports_dir
        )
        summary = report["summary"]
        named_path = latest_path.with_name("classification_report.json")
        print(
            "Classification report written to {}, {}, and {} "
            "({}/{} requirements and {}/{} artifacts classified)".format(
                run_path,
                latest_path,
                named_path,
                summary["requirements_classified"],
                summary["requirements_found"],
                summary["artifacts_classified"],
                summary["artifacts_found"],
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
