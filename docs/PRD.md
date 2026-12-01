# AIHarnessFramework Product Requirements

This document contains the user stories and acceptance criteria for the
framework. US-00 through US-02 describe implemented capabilities; US-03 through
US-07 are roadmap items.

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

## US-03 Classification Validation

**User Story**

As an Evaluation Engineer, I want discovered artifacts and requirements to be
classified correctly so that traceability recovery is based on reliable inputs.

**Inputs**

- Requirements from US-01.
- Artifacts from US-02.

**Validation Categories**

Requirements:

- `USER_STORY`
- `ACCEPTANCE_CRITERIA`
- `NFR`
- `POLICY`
- `GUARDRAIL`

Artifacts:

- `PRD`
- `README`
- `TEST`
- `GOLDEN_DATASET`
- `EVALUATION_DATASET`
- `EVALUATION_SCRIPT`
- `CONFIG`
- `REPORT`
- `USER_STORY`
- `SOURCE_FILE`

**Acceptance Criteria**

- Generate a validation report with totals for requirements and artifacts found
  and classified. Example:

  ```json
  {
    "requirements_found": 17,
    "requirements_classified": 17,
    "artifacts_found": 42,
    "artifacts_classified": 42
  }
  ```

- Include a classification breakdown. Example:

  ```json
  {
    "USER_STORY": 18,
    "PRD": 1,
    "TEST": 12,
    "README": 1,
    "SOURCE_FILE": 25
  }
  ```

**Deliverable:** `reports/<project_name>/classification/classification_report.json`.
The report is also preserved as `<run_id>.json`, with `latest.json` refreshed for
the most recent run. Summary requirement totals count US-01 requirement records;
nested acceptance criteria are counted separately in the classification
breakdown. Unrecognized classes and malformed acceptance criteria appear under
`unclassified` and are excluded from the relevant breakdown.

## US-04 Traceability Recovery

**Goal:** Map discovered assets to requirements.

**Strategy:** v0.5.0 will use rule-based matching plus embeddings. Keywords
will be used only for explainability, and LLM-assisted matching is deferred. See [Traceability Design](traceability-design.md).

**Acceptance Criteria:**

- Embed requirements.
- Embed assets.
- Perform similarity matching.
- Provide a mapping confidence score.

**Output:** `traceability_report.json`.

## US-05 Coverage Analysis

**Goal:** Identify requirement coverage.

**Acceptance Criteria:**

- Identify covered requirements.
- Identify uncovered requirements.
- Calculate a coverage percentage.

**Output:** `coverage_report.json`.

## US-06 Gap Detection

**Goal:** Identify missing validation.

**Acceptance Criteria:**

- Identify missing requirements.
- Identify missing edge cases.
- Identify missing negative tests.

**Output:** `gap_report.json`.

## US-07 Completeness Evaluation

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
