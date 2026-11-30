"""Discover and classify requirement-like content in repository documents."""

import fnmatch
import hashlib
import logging
import re
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import PurePosixPath
from typing import Any, Dict, List, Optional, Sequence, Tuple

from connectors.base.connector import RepositoryConnector
from models.project_context import ProjectContext
from models.requirement import Requirement


DEFAULT_SOURCE_GLOBS = ("*prd*.md", "*prd*.markdown")
_HEADING_PATTERN = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
_LIST_PATTERN = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)(.+)$")
_IDENTIFIER_PATTERN = re.compile(r"\b(US|REQ|NFR|POL|GRD)[-_ ]?(\d{2,})\b")
_USER_STORY_PATTERN = re.compile(
    r"\bas\s+(?:a|an|the)\s+.+?\bi\s+want\b", re.IGNORECASE
)
_STORY_DESCRIPTION_PATTERN = re.compile(
    r"^(?:as\s+(?:a|an|the)\b|i want\b|so that\b)", re.IGNORECASE
)
_BEHAVIORAL_CRITERION_PATTERN = re.compile(
    r"^(?:given|when|then)\b", re.IGNORECASE
)
_LOGGER = logging.getLogger(__name__)


@dataclass
class _Section:
    """Represent a Markdown heading and its nested content range."""

    level: int
    title: str
    start: int
    end: int
    parent: Optional["_Section"] = None
    children: List["_Section"] = field(default_factory=list)


def _clean_text(text: str) -> str:
    """Remove common Markdown formatting while preserving readable text."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[`*_~]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _clean_heading_title(title: str) -> str:
    """Remove a numeric section prefix from a heading title."""
    return re.sub(r"^\d+(?:\.\d+)*[.)]?\s+", "", _clean_text(title))


def _identifier(text: str) -> Optional[str]:
    """Return a normalized requirement identifier when one is present."""
    match = _IDENTIFIER_PATTERN.search(text)
    if not match:
        return None
    return "{}-{}".format(match.group(1).upper(), match.group(2))


def _category_for_identifier(identifier: Optional[str]) -> Optional[str]:
    """Map known identifier prefixes to requirement classifications."""
    if not identifier:
        return None
    prefix = identifier.split("-", 1)[0]
    return {
        "US": "user_story",
        "NFR": "non_functional_requirement",
        "POL": "policy",
        "GRD": "guardrail",
        "REQ": "requirement",
    }.get(prefix)


def _section_category(title: str) -> Optional[str]:
    """Classify a section title using explicit, deterministic text rules."""
    normalized = _clean_text(title).lower().replace("_", " ").replace("-", " ")
    identifier_category = _category_for_identifier(_identifier(title))
    if identifier_category:
        return identifier_category
    if "acceptance criteria" in normalized:
        return "acceptance_criteria"
    if "guardrail" in normalized:
        return "guardrail"
    if "policy" in normalized or "policies" in normalized:
        return "policy"
    if (
        "non functional" in normalized
        or "nonfunctional" in normalized
        or re.search(r"\bnfrs?\b", normalized)
    ):
        return "non_functional_requirement"
    if "user story" in normalized or normalized == "story":
        if normalized not in {"user stories", "stories"}:
            return "user_story"
    if "requirement" in normalized:
        return "requirement"
    return None


def _is_story_container(title: str) -> bool:
    """Identify headings that group stories but do not describe one story."""
    normalized = _clean_text(title).lower()
    return normalized in {"user stories", "stories"}


def _parse_sections(lines: List[str]) -> List[_Section]:
    """Build Markdown sections with parent-child relationships and ranges."""
    sections: List[_Section] = []
    stack: List[_Section] = []
    for line_number, line in enumerate(lines):
        match = _HEADING_PATTERN.match(line)
        if not match:
            continue

        level = len(match.group(1))
        while stack and stack[-1].level >= level:
            stack[-1].end = line_number
            stack.pop()

        parent = stack[-1] if stack else None
        section = _Section(
            level=level,
            title=_clean_text(match.group(2)),
            start=line_number,
            end=len(lines),
            parent=parent,
        )
        if parent:
            parent.children.append(section)
        sections.append(section)
        stack.append(section)

    for section in stack:
        section.end = len(lines)
    return sections


def _list_item(line: str) -> Optional[str]:
    """Extract a Markdown bullet or numbered-list item."""
    match = _LIST_PATTERN.match(line)
    if not match:
        return None
    item = re.sub(r"^\[[ xX]\]\s*", "", match.group(1))
    cleaned = _clean_text(item)
    return cleaned or None


def _explicit_acceptance_label(line: str) -> Tuple[bool, str]:
    """Identify inline acceptance-criteria labels and any same-line criterion."""
    match = re.match(
        r"^\s*(?:\*\*)?acceptance criteria(?:\*\*)?\s*:?\s*(.*)$",
        line,
        re.IGNORECASE,
    )
    if not match:
        return False, ""
    remainder = _clean_text(match.group(1))
    return True, remainder


def _is_table_separator(line: str) -> bool:
    """Check whether a Markdown table row is its alignment separator."""
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def _table_cells(line: str) -> Optional[List[str]]:
    """Split a Markdown table row into cleaned cells."""
    if "|" not in line or _is_table_separator(line):
        return None
    cells = [_clean_text(cell) for cell in line.strip().strip("|").split("|")]
    return cells if len(cells) > 1 and any(cells) else None


def _table_requirements(
    lines: List[str], start: int, end: int
) -> List[Tuple[int, str, str]]:
    """Return data rows from Markdown tables, excluding headers and separators."""
    table_rows: List[Tuple[int, str, str]] = []
    for line_number in range(start, end):
        cells = _table_cells(lines[line_number])
        if not cells:
            continue
        if line_number + 1 < end and _is_table_separator(lines[line_number + 1]):
            continue
        title = cells[0]
        description = "; ".join(cell for cell in cells[1:] if cell)
        if title and description:
            table_rows.append((line_number, title, description))
    return table_rows


def _is_behavioral_criterion(line: str) -> bool:
    """Accept an unbulleted Given/When/Then-style criterion line."""
    return bool(_BEHAVIORAL_CRITERION_PATTERN.match(_clean_text(line)))


def _story_details(section: _Section, lines: List[str]) -> Tuple[str, List[str]]:
    """Extract story description and acceptance criteria from its section."""
    description: List[str] = []
    acceptance_criteria: List[str] = []
    in_acceptance_criteria = False
    description_started = False
    description_closed = False

    for line in lines[section.start + 1 : section.end]:
        heading = _HEADING_PATTERN.match(line)
        if heading:
            if _section_category(heading.group(2)) == "acceptance_criteria":
                in_acceptance_criteria = True
                description_closed = True
            elif in_acceptance_criteria:
                in_acceptance_criteria = False
            else:
                description_closed = True
            continue

        is_acceptance_label, inline_criterion = _explicit_acceptance_label(line)
        if is_acceptance_label:
            in_acceptance_criteria = True
            description_closed = True
            if _list_item(inline_criterion):
                acceptance_criteria.append(_list_item(inline_criterion) or "")
            elif _is_behavioral_criterion(inline_criterion):
                acceptance_criteria.append(inline_criterion)
            continue

        item = _list_item(line)
        if in_acceptance_criteria:
            if item:
                acceptance_criteria.append(item)
            elif _is_behavioral_criterion(line):
                acceptance_criteria.append(_clean_text(line))
            elif not line.strip():
                continue
            else:
                in_acceptance_criteria = False
            continue

        if description_closed:
            continue
        if not line.strip():
            if description_started:
                description_closed = True
            continue
        if item:
            continue

        cleaned_line = _clean_text(line)
        if _STORY_DESCRIPTION_PATTERN.match(cleaned_line):
            description.append(cleaned_line)
            description_started = True
        elif _USER_STORY_PATTERN.search(cleaned_line):
            description.append(cleaned_line)
            description_started = True
        elif description_started:
            description_closed = True

    return " ".join(description).strip(), acceptance_criteria


def _generated_id(
    source_file: str, line_number: int, title: str, category: str
) -> str:
    """Create a stable ID for requirement content without a source ID."""
    prefix = {
        "user_story": "US",
        "non_functional_requirement": "NFR",
        "policy": "POL",
        "guardrail": "GRD",
    }.get(category, "REQ")
    signature = "{}:{}:{}".format(source_file, line_number, title).encode("utf-8")
    suffix = hashlib.sha1(signature).hexdigest()[:10].upper()
    return "{}-{}".format(prefix, suffix)


def _build_requirement(
    source_file: str,
    line_number: int,
    title: str,
    description: str,
    story_type: str,
    acceptance_criteria: Optional[List[str]] = None,
) -> Requirement:
    """Create a Requirement with a source ID or a stable generated ID."""
    identifier = _identifier(title) or _generated_id(
        source_file, line_number, title, story_type
    )
    clean_title = _clean_text(_IDENTIFIER_PATTERN.sub("", title, count=1)).strip(" :-")
    return Requirement(
        id=identifier,
        title=clean_title or _clean_text(title),
        description=description,
        source_file=source_file,
        story_type=story_type,
        acceptance_criteria=acceptance_criteria or [],
    )


def _story_sections(
    sections: List[_Section], lines: List[str]
) -> List[_Section]:
    """Select sections that contain an individual user story."""
    stories: List[_Section] = []
    for section in sections:
        if _is_story_container(section.title):
            continue
        category = _section_category(section.title)
        content_end = _direct_content_end(section)
        direct_body = "\n".join(lines[section.start + 1 : content_end])
        if category == "user_story" or _USER_STORY_PATTERN.search(direct_body):
            stories.append(section)
    return stories


def _section_requirement_category(
    section: _Section, source_file: str
) -> Optional[str]:
    """Resolve a requirement classification from a section or its ancestors."""
    current: Optional[_Section] = section
    while current is not None:
        category = _section_category(current.title)
        if category and category not in {"acceptance_criteria", "user_story"}:
            return category
        current = current.parent

    path_category = _section_category(PurePosixPath(source_file).stem)
    if path_category in {"policy", "guardrail", "non_functional_requirement"}:
        return path_category
    return None


def _item_title_description(text: str) -> Tuple[str, str]:
    """Split a concise title from a requirement list item's full text."""
    cleaned = _clean_text(text)
    cleaned = _IDENTIFIER_PATTERN.sub("", cleaned, count=1).strip(" :-")
    emphasized_title = re.match(r"^([^:]{1,100}):\s*(.+)$", cleaned)
    if emphasized_title:
        return emphasized_title.group(1).strip(), cleaned
    sentence = re.split(r"(?<=[.!?])\s+", cleaned, maxsplit=1)[0]
    title = sentence if len(sentence) <= 120 else sentence[:117].rstrip() + "..."
    return title or cleaned, cleaned


def _direct_content_end(section: _Section) -> int:
    """Return the first child section boundary or the section end."""
    if section.children:
        return min(child.start for child in section.children)
    return section.end


def _discover_document_requirements(
    source_file: str, text: str
) -> List[Requirement]:
    """Extract stories, criteria, and classified requirements from Markdown text."""
    lines = text.splitlines()
    sections = _parse_sections(lines)
    requirements: List[Requirement] = []
    seen_source_ids = set()

    for section in _story_sections(sections, lines):
        title = section.title
        identifier = _identifier(title)
        body = "\n".join(lines[section.start + 1 : section.end])
        category = _section_category(title)
        if category != "user_story" and not _USER_STORY_PATTERN.search(body):
            continue

        description, acceptance_criteria = _story_details(section, lines)
        line_number = section.start + 1
        story = _build_requirement(
            source_file=source_file,
            line_number=line_number,
            title=title,
            description=description,
            story_type="user_story",
            acceptance_criteria=acceptance_criteria,
        )
        if identifier is None and not description:
            story.description = title
        key = (story.id, source_file)
        if key not in seen_source_ids:
            requirements.append(story)
            seen_source_ids.add(key)

    for section in sections:
        if _section_category(section.title) in {"user_story", "acceptance_criteria"}:
            continue
        category = _section_requirement_category(section, source_file)
        if not category:
            continue

        content_end = _direct_content_end(section)
        table_rows = _table_requirements(lines, section.start + 1, content_end)
        for line_number, title, description in table_rows:
            item_category = _category_for_identifier(title) or category
            requirement = _build_requirement(
                source_file,
                line_number + 1,
                title,
                description,
                item_category,
            )
            key = (requirement.id, source_file)
            if key not in seen_source_ids:
                requirements.append(requirement)
                seen_source_ids.add(key)

        items = [
            (line_number, _list_item(lines[line_number]))
            for line_number in range(section.start + 1, content_end)
        ]
        items = [(line_number, item) for line_number, item in items if item]
        if items:
            for line_number, item in items:
                item_category = _category_for_identifier(_identifier(item)) or category
                title, description = _item_title_description(item)
                requirement = _build_requirement(
                    source_file,
                    line_number + 1,
                    item,
                    description,
                    item_category,
                )
                requirement.title = title
                key = (requirement.id, source_file)
                if key not in seen_source_ids:
                    requirements.append(requirement)
                    seen_source_ids.add(key)
            continue
        if table_rows:
            continue

        paragraph_lines = [
            _clean_text(lines[line_number])
            for line_number in range(section.start + 1, content_end)
            if lines[line_number].strip()
            and not _HEADING_PATTERN.match(lines[line_number])
        ]
        if paragraph_lines:
            description = " ".join(paragraph_lines)
            title = _clean_heading_title(section.title)
            requirement = _build_requirement(
                source_file,
                section.start + 1,
                title,
                description,
                category,
            )
            key = (requirement.id, source_file)
            if key not in seen_source_ids:
                requirements.append(requirement)
                seen_source_ids.add(key)

    if not sections:
        path_category = _section_category(PurePosixPath(source_file).stem)
        if path_category in {"policy", "guardrail", "non_functional_requirement"}:
            for line_number, line in enumerate(lines):
                item = _list_item(line)
                if not item:
                    continue
                title, description = _item_title_description(item)
                requirements.append(
                    _build_requirement(
                        source_file,
                        line_number + 1,
                        title,
                        description,
                        path_category,
                    )
                )

    return requirements


def _normalize_source_globs(source_globs: Optional[Sequence[str]]) -> Tuple[str, ...]:
    """Validate source patterns or use the conservative default PRD patterns."""
    if source_globs is None:
        return DEFAULT_SOURCE_GLOBS
    if isinstance(source_globs, str):
        patterns = (source_globs,)
    elif isinstance(source_globs, Sequence):
        patterns = tuple(source_globs)
    else:
        raise TypeError("source_globs must be a string or a sequence of glob patterns")
    if not patterns or any(
        not isinstance(pattern, str) or not pattern.strip() for pattern in patterns
    ):
        raise ValueError("source_globs must contain non-empty strings")
    return tuple(pattern.replace("\\", "/").lower() for pattern in patterns)


def _matches_source_globs(path: str, patterns: Sequence[str]) -> bool:
    """Match either the full relative path or the file name against a glob."""
    normalized_path = path.replace("\\", "/").lower()
    file_name = PurePosixPath(normalized_path).name
    for pattern in patterns:
        normalized_pattern = pattern.replace("\\", "/").lower()
        file_name_pattern = normalized_pattern.rsplit("/", 1)[-1]
        if fnmatch.fnmatchcase(normalized_path, normalized_pattern) or fnmatch.fnmatchcase(
            file_name, file_name_pattern
        ):
            return True
    return False


def _namespace_duplicate_ids(requirements: List[Requirement]) -> None:
    """Qualify duplicate IDs with source paths so report IDs stay unique."""
    grouped: Dict[str, List[Requirement]] = {}
    for requirement in requirements:
        grouped.setdefault(requirement.id, []).append(requirement)

    for identifier, matching in grouped.items():
        if len(matching) < 2:
            continue
        sources = sorted({requirement.source_file for requirement in matching})
        _LOGGER.warning(
            "Duplicate requirement ID %s found in %s; qualifying IDs by source path",
            identifier,
            ", ".join(sources),
        )
        for requirement in matching:
            requirement.id = "{}::{}".format(identifier, requirement.source_file)


def discover_requirements(
    connector: RepositoryConnector,
    context: ProjectContext,
    source_globs: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Scan PRD-like documents and return a classified requirements report."""
    patterns = _normalize_source_globs(source_globs)
    repository_files = connector.scan_repository()
    document_files = sorted(
        (
            repository_file
            for repository_file in repository_files
            if _matches_source_globs(repository_file.path, patterns)
        ),
        key=lambda repository_file: repository_file.path,
    )
    requirements: List[Requirement] = []
    skipped_files = 0
    scanned_files = 0
    for repository_file in document_files:
        content = connector.read_file(repository_file.path)
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            _LOGGER.warning(
                "Skipping non-UTF-8 requirement source %s: %s",
                repository_file.path,
                error,
            )
            skipped_files += 1
            continue
        scanned_files += 1
        requirements.extend(_discover_document_requirements(repository_file.path, text))

    _namespace_duplicate_ids(requirements)
    classification_counts = dict(Counter(item.story_type for item in requirements))
    report: Dict[str, Any] = {
        "schema_version": 1,
        **context.report_metadata(),
        "summary": {
            "requirements": len(requirements),
            "source_files": scanned_files,
            "skipped_files": skipped_files,
            "by_type": classification_counts,
        },
        "requirements": [asdict(requirement) for requirement in requirements],
    }
    return report
