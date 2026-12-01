"""Validate requirement and artifact classifications against US-03 categories."""

from collections import Counter
from typing import Any, Dict, List

from models.project_context import ProjectContext


_REQUIREMENT_CLASSIFICATIONS = {
    "user_story": "USER_STORY",
    "acceptance_criteria": "ACCEPTANCE_CRITERIA",
    "non_functional_requirement": "NFR",
    "nfr": "NFR",
    "policy": "POLICY",
    "guardrail": "GUARDRAIL",
}
_ARTIFACT_CLASSIFICATIONS = {
    "PRD",
    "README",
    "TEST",
    "GOLDEN_DATASET",
    "EVALUATION_DATASET",
    "EVALUATION_SCRIPT",
    "CONFIG",
    "REPORT",
    "USER_STORY",
    "SOURCE_FILE",
}
_BREAKDOWN_ORDER = (
    "USER_STORY",
    "ACCEPTANCE_CRITERIA",
    "NFR",
    "POLICY",
    "GUARDRAIL",
    "PRD",
    "README",
    "TEST",
    "GOLDEN_DATASET",
    "EVALUATION_DATASET",
    "EVALUATION_SCRIPT",
    "CONFIG",
    "REPORT",
    "SOURCE_FILE",
)


def _report_items(report: Dict[str, Any], key: str) -> List[Dict[str, Any]]:
    """Return a report's list of object records, rejecting malformed inputs."""
    items = report.get(key)
    if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
        raise ValueError("Expected {!r} to be a list of objects".format(key))
    return items


def validate_classifications(
    requirements_report: Dict[str, Any],
    artifacts_report: Dict[str, Any],
    context: ProjectContext,
) -> Dict[str, Any]:
    """Validate discovered records and return counts, category breakdown, and gaps."""
    requirements = _report_items(requirements_report, "requirements")
    artifacts = _report_items(artifacts_report, "artifacts")
    breakdown: Counter = Counter()
    unclassified_requirements: List[Dict[str, Any]] = []
    unclassified_artifacts: List[Dict[str, Any]] = []
    unclassified_acceptance_criteria: List[Dict[str, Any]] = []
    requirements_classified = 0
    artifacts_classified = 0

    for requirement in requirements:
        raw_category = requirement.get("story_type")
        category = (
            _REQUIREMENT_CLASSIFICATIONS.get(raw_category.strip().lower())
            if isinstance(raw_category, str)
            else None
        )
        if category:
            requirements_classified += 1
            breakdown[category] += 1
        else:
            unclassified_requirements.append(
                {
                    "id": requirement.get("id"),
                    "source_file": requirement.get("source_file"),
                    "classification": raw_category,
                }
            )

        criteria = requirement.get("acceptance_criteria", [])
        if not isinstance(criteria, list):
            unclassified_acceptance_criteria.append(
                {
                    "requirement_id": requirement.get("id"),
                    "source_file": requirement.get("source_file"),
                    "value": criteria,
                }
            )
            continue
        for index, criterion in enumerate(criteria):
            if isinstance(criterion, str) and criterion.strip():
                breakdown["ACCEPTANCE_CRITERIA"] += 1
            else:
                unclassified_acceptance_criteria.append(
                    {
                        "requirement_id": requirement.get("id"),
                        "source_file": requirement.get("source_file"),
                        "index": index,
                        "value": criterion,
                    }
                )

    for artifact in artifacts:
        raw_category = artifact.get("artifact_type")
        category = raw_category.strip().upper() if isinstance(raw_category, str) else ""
        if category in _ARTIFACT_CLASSIFICATIONS:
            artifacts_classified += 1
            breakdown[category] += 1
        else:
            unclassified_artifacts.append(
                {
                    "artifact_id": artifact.get("artifact_id"),
                    "path": artifact.get("path"),
                    "classification": raw_category,
                }
            )

    return {
        "schema_version": 1,
        **context.report_metadata(),
        "summary": {
            "requirements_found": len(requirements),
            "requirements_classified": requirements_classified,
            "artifacts_found": len(artifacts),
            "artifacts_classified": artifacts_classified,
        },
        "classification_breakdown": {
            category: breakdown[category]
            for category in _BREAKDOWN_ORDER
            if breakdown[category]
        },
        "unclassified": {
            "requirements": unclassified_requirements,
            "artifacts": unclassified_artifacts,
            "acceptance_criteria": unclassified_acceptance_criteria,
        },
    }
