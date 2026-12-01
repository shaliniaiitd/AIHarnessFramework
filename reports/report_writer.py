"""Persist project reports as timestamped history and a latest-run snapshot."""

import json
from pathlib import Path
from typing import Any, Dict, Tuple

from models.project_context import ProjectContext


REPORT_TYPES = (
    "inventory",
    "requirements",
    "artifacts",
    "classification",
    "coverage",
    "traceability",
    "evaluation",
    "governance",
    "observability",
)


def save_report(
    report_type: str,
    context: ProjectContext,
    report: Dict[str, Any],
    reports_root: str = "reports",
) -> Tuple[Path, Path]:
    """Write a timestamped report and refresh its project's latest snapshot."""
    if report_type not in REPORT_TYPES:
        raise ValueError(
            "Unsupported report_type {!r}; expected one of {}".format(
                report_type, ", ".join(REPORT_TYPES)
            )
        )

    project_directory = Path(reports_root) / context.project_name
    for report_directory in REPORT_TYPES:
        (project_directory / report_directory).mkdir(parents=True, exist_ok=True)

    report_directory = project_directory / report_type
    run_path = report_directory / "{}.json".format(context.run_id)
    latest_path = report_directory / "latest.json"
    if run_path.exists():
        raise FileExistsError("Report already exists for run {}".format(context.run_id))

    payload = dict(report)
    payload.update(context.report_metadata())
    serialized_report = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"

    run_path.write_text(serialized_report, encoding="utf-8", newline="\n")
    latest_path.write_text(serialized_report, encoding="utf-8", newline="\n")
    if report_type == "classification":
        (report_directory / "classification_report.json").write_text(
            serialized_report, encoding="utf-8", newline="\n"
        )
    return run_path, latest_path
