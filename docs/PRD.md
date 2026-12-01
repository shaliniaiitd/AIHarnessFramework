# AIHarnessFramework Product Requirements

This document contains the user stories and acceptance criteria for the
framework. US-00 through US-02 describe implemented capabilities; US-03 through
US-06 are roadmap items.

## US-00 Repository Discovery

**Goal:** Connect to a repository and generate an inventory.

**Acceptance Criteria:**

- Connect to a repository.
- Scan files.
- Count documents, source files, and tests.
- Generate an inventory report.

**Output:** `reports/<project_name>/inventory/latest.json` and
`reports/<project_name>/inventory/<run_id>.json`.

## US-01 Requirement Discovery & Classification

**Goal:** Discover and classify requirement-like content across repository
documents.

**Acceptance Criteria:**

- Discover PRD requirements, user stories, and their acceptance criteria.
- Discover policies, guardrails, and non-functional requirements.
- Classify discovered requirements.
- Export a requirements JSON report.

**Output:** `reports/<project_name>/requirements/latest.json` and
`reports/<project_name>/requirements/<run_id>.json`.

Each run is saved as `<run_id>.json`; `latest.json` is refreshed with the most
recent report. No separate `requirements.json` file is generated.

## US-02 Artifact Discovery & Classification

**Goal:** Discover and classify repository artifacts available for evaluation.

**Acceptance Criteria:**

- Discover tests, evaluation datasets, reports, PRDs, README files, and configs.
- Classify discovered artifacts by type.
- Generate an artifact inventory.

**Output:** `reports/<project_name>/artifacts/latest.json` and
`reports/<project_name>/artifacts/<run_id>.json`.

## US-03 Traceability Recovery

**Goal:** Map discovered assets to requirements.

**Acceptance Criteria:**

- Embed requirements.
- Embed assets.
- Perform similarity matching.
- Provide a mapping confidence score.

**Output:** `traceability_report.json`.

## US-04 Coverage Analysis

**Goal:** Identify requirement coverage.

**Acceptance Criteria:**

- Identify covered requirements.
- Identify uncovered requirements.
- Calculate a coverage percentage.

**Output:** `coverage_report.json`.

## US-05 Gap Detection

**Goal:** Identify missing validation.

**Acceptance Criteria:**

- Identify missing requirements.
- Identify missing edge cases.
- Identify missing negative tests.

**Output:** `gap_report.json`.

## US-06 Completeness Evaluation

**Goal:** Evaluate coverage quality.

**Acceptance Criteria:**

- Run rule-based checks.
- Support LLM-as-Judge evaluation.
- Produce a completeness score.

**Output:** `evaluation_report.json`.

## Initial Milestone Scope

The initial milestone covers repository discovery, connector infrastructure,
the filesystem and GitHub connectors, the connector factory, and inventory
reports. Evaluation, governance, LLM Judge, and the traceability engine are
outside that initial scope.
