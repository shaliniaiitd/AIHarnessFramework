"""Discover and classify repository artifacts used for evaluation."""

import hashlib
import re
from collections import Counter
from dataclasses import asdict
from pathlib import PurePosixPath
from typing import Any, Dict, List, Optional

from connectors.base.connector import RepositoryConnector, RepositoryFile
from discovery.repo_inventory import is_source_file, is_test_file
from models.artifact import Artifact
from models.project_context import ProjectContext


_DOCUMENT_EXTENSIONS = {".doc", ".docx", ".md", ".markdown", ".pdf", ".rst", ".txt"}
_DATASET_EXTENSIONS = {
    ".csv",
    ".json",
    ".jsonl",
    ".parquet",
    ".tsv",
    ".xlsx",
    ".yaml",
    ".yml",
}
_EVALUATION_SCRIPT_EXTENSIONS = {".js", ".py", ".sh", ".ts"}
_CONFIG_EXTENSIONS = {".cfg", ".conf", ".ini", ".toml", ".yaml", ".yml"}
_REPORT_EXTENSIONS = {
    ".csv",
    ".htm",
    ".html",
    ".json",
    ".jsonl",
    ".markdown",
    ".md",
    ".pdf",
    ".txt",
}
_CONFIG_FILENAMES = {
    ".env",
    ".env.example",
    ".env.template",
    "dockerfile",
    "docker-compose.yml",
    "package-lock.json",
    "package.json",
    "pipfile",
    "pyproject.toml",
    "pytest.ini",
    "requirements.txt",
    "setup.cfg",
    "tox.ini",
}
_REPORT_NAME_PATTERN = re.compile(r"(?:^|[_-])reports?(?:[_-]|$)", re.IGNORECASE)
_EVALUATION_NAME_PATTERN = re.compile(
    r"(?<![a-z0-9])(?:evals?|evaluate|evaluation|evaluator)(?![a-z0-9])",
    re.IGNORECASE,
)


def _is_readme(path: PurePosixPath) -> bool:
    """Recognize README files regardless of extension or letter casing."""
    return path.stem.lower() == "readme"


def _is_prd(path: PurePosixPath) -> bool:
    """Recognize PRD documents by filename and supported document format."""
    return "prd" in path.stem.lower() and path.suffix.lower() in _DOCUMENT_EXTENSIONS


def _is_user_story(path: PurePosixPath) -> bool:
    """Recognize standalone user-story documents by path or filename."""
    parts = {part.lower().replace("_", "-") for part in path.parts[:-1]}
    name = path.stem.lower().replace("_", "-")
    return (
        path.suffix.lower() in _DOCUMENT_EXTENSIONS
        and (
            bool(parts.intersection({"story", "stories", "user-story", "user-stories"}))
            or "user-story" in name
            or name in {"story", "stories"}
        )
    )


def _dataset_type(path: PurePosixPath) -> Optional[str]:
    """Classify a structured evaluation dataset as golden or general evaluation data."""
    if path.suffix.lower() not in _DATASET_EXTENSIONS:
        return None
    labels = [part.lower().replace("-", "_") for part in path.parts]
    if any("golden" in label for label in labels):
        return "GOLDEN_DATASET"

    if any("dataset" in label for label in labels):
        return "EVALUATION_DATASET"
    if any(label in {"datasets", "evals", "evaluations"} for label in labels[:-1]):
        return "EVALUATION_DATASET"
    if (
        path.suffix.lower() in {".csv", ".json", ".jsonl", ".parquet", ".tsv", ".xlsx"}
        and any(label in {"eval", "evaluation"} for label in labels[:-1])
    ):
        return "EVALUATION_DATASET"
    return None


def _is_evaluation_script(path: PurePosixPath) -> bool:
    """Recognize source files whose path or name identifies evaluation logic."""
    if path.suffix.lower() not in _EVALUATION_SCRIPT_EXTENSIONS:
        return False
    parts = {part.lower() for part in path.parts[:-1]}
    name = path.stem.lower()
    return (
        bool(parts.intersection({"eval", "evals", "evaluation", "evaluations"}))
        or bool(_EVALUATION_NAME_PATTERN.search(name))
    )


def _is_report(path: PurePosixPath) -> bool:
    """Recognize report documents and data files, not source code."""
    if path.suffix.lower() not in _REPORT_EXTENSIONS:
        return False
    parts = {part.lower() for part in path.parts[:-1]}
    return bool(
        parts.intersection({"report", "reports"})
        or _REPORT_NAME_PATTERN.search(path.stem)
    )


def _is_config(path: PurePosixPath) -> bool:
    """Recognize common application, dependency, and tooling configuration files."""
    name = path.name.lower()
    parts = {part.lower() for part in path.parts[:-1]}
    return (
        name in _CONFIG_FILENAMES
        or path.suffix.lower() in _CONFIG_EXTENSIONS
        or bool(parts.intersection({"config", "configs"}))
    )


def _artifact_type(repository_file: RepositoryFile) -> Optional[str]:
    """Return the most specific supported artifact type for a repository file."""
    path = PurePosixPath(repository_file.path)
    if _is_readme(path):
        return "README"
    if _is_prd(path):
        return "PRD"
    if _is_user_story(path):
        return "USER_STORY"
    dataset_type = _dataset_type(path)
    if dataset_type:
        return dataset_type
    if is_test_file(repository_file.path):
        return "TEST"
    if _is_evaluation_script(path):
        return "EVALUATION_SCRIPT"
    if _is_report(path):
        return "REPORT"
    if _is_config(path):
        return "CONFIG"
    if is_source_file(repository_file.path):
        return "SOURCE_FILE"
    return None


def _artifact_id(project_name: str, path: str) -> str:
    """Create a stable project-scoped identifier from an artifact path."""
    signature = "{}:{}".format(project_name, path).encode("utf-8")
    return "ART-{}".format(hashlib.sha1(signature).hexdigest()[:10].upper())


def _build_artifact(
    repository_file: RepositoryFile, artifact_type: str, context: ProjectContext
) -> Artifact:
    """Create an artifact record with connector and file metadata."""
    metadata: Dict[str, Any] = {
        "size_bytes": repository_file.size_bytes,
        "extension": PurePosixPath(repository_file.path).suffix.lower(),
    }
    if repository_file.sha:
        metadata["sha"] = repository_file.sha
    return Artifact(
        artifact_id=_artifact_id(context.project_name, repository_file.path),
        artifact_type=artifact_type,
        path=repository_file.path,
        source=context.connector_type,
        metadata=metadata,
    )


def discover_artifacts(
    connector: RepositoryConnector, context: ProjectContext
) -> Dict[str, Any]:
    """Scan repository paths and return a classified artifact inventory."""
    repository_files = sorted(
        connector.scan_repository(), key=lambda repository_file: repository_file.path
    )
    artifacts: List[Artifact] = []
    for repository_file in repository_files:
        artifact_type = _artifact_type(repository_file)
        if artifact_type:
            artifacts.append(_build_artifact(repository_file, artifact_type, context))

    return {
        "schema_version": 1,
        **context.report_metadata(),
        "summary": {
            "repository_files": len(repository_files),
            "artifacts": len(artifacts),
            "by_type": dict(Counter(artifact.artifact_type for artifact in artifacts)),
        },
        "artifacts": [asdict(artifact) for artifact in artifacts],
    }
