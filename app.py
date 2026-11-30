"""Command-line entry point for repository inventory generation."""

import argparse
from typing import Optional, Sequence

from connectors.factory import create_connector, load_config
from discovery.repo_inventory import generate_inventory
from reports.project_context import ProjectContext
from reports.report_writer import save_report


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Generate an inventory JSON file from the selected connector configuration."""
    parser = argparse.ArgumentParser(description="Generate a repository inventory report")
    parser.add_argument("--config", required=True, help="Path to a YAML connector configuration")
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
        source_location=config.get("source_location") or config.get("repo_url"),
        reports_root=arguments.reports_dir,
    )
    inventory = generate_inventory(connector, context=context)
    run_path, latest_path = save_report(
        "inventory", context, inventory, reports_root=arguments.reports_dir
    )

    counts = inventory["counts"]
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
