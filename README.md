# AIHarnessFramework
Harness Framework for AI Systems

## Vision

AIHarnessFramework is a reusable framework for evaluating, tracing, observing, governing and validating AI systems and AI-generated assets.

The framework is intentionally independent of any specific AI application.

Instead of embedding evaluation logic into an application, AIHarnessFramework connects to an existing repository and performs:

- Repository Discovery
- Artifact Discovery & Classification
- Requirement Discovery & Classification
- Traceability Recovery
- Coverage Analysis
- Evaluation
- Governance
- Observability
- Reporting

The first target system is WealthDesk.

Future targets may include:

- TrainingPortal
- QAWorkflow
- Healthcare Agents
- Insurance Systems
- Enterprise Agentic Applications

---

# Design Principles

## Repository Agnostic

The framework evaluates repositories.

It does not require copying application code into the framework.

The target application remains the source of truth.

Examples:

- WealthDesk
- TrainingPortal
- Any GitHub Repository

---

## Multi-Project and Historical Runs

AIHarnessFramework evaluates repositories rather than owning or copying their
application code. Each configured project gets its own report directory, so
WealthDesk, TrainingPortal, QAWorkflow, and future repositories can be scanned
independently.

Every execution has a project context containing the project name, run ID,
connector type, source location, and timestamp. Timestamped reports preserve
history across repeated runs. This supports comparisons such as coverage growth,
inventory drift analysis, and repository evolution tracking.

---

## Connector Architecture

All repository access must happen through connectors.

The framework must never directly access repository-specific implementations.

Current connectors support:

- Filesystem repositories
- GitHub repositories

The connector architecture is prepared for future extensions to:

- GitHub MCP
- Filesystem MCP
- GitLab
- Azure DevOps

These future connectors are documentation targets only; the existing connector
contract and factory behavior remain unchanged.

---

## Open/Closed Principle

Connectors must be extendable without modifying existing framework logic.

New repository sources should require only:

- New connector implementation
- Optional configuration

No changes to evaluation modules.

---

# High Level Architecture

Repository
↓
Connector
↓
Repository Discovery
↓
Artifact Discovery & Classification
↓
Requirement Discovery & Classification
↓
Traceability Engine
↓
Coverage Engine
↓
Evaluation Engine
↓
Governance Engine
↓
Reporting

---

# Repository Structure

```text
AIHarnessFramework
│
├── configs
│   ├── wealthdesk.yaml
│   └── trainingportal.yaml
│
├── connectors
│   │
│   ├── base
│   │   └── connector.py
│   │
│   ├── filesystem
│   │   └── filesystem_connector.py
│   │
│   ├── github
│   │   └── github_connector.py
│   │
│   └── factory.py
│
├── models
│   ├── project_context.py
│   ├── requirement.py
│   ├── artifact.py
│   ├── inventory.py
│   └── report_metadata.py
│
├── discovery
│   ├── repo_inventory.py
│   ├── artifact_scanner.py
│   ├── requirement_extractor.py
│   └── test_asset_extractor.py
│
├── ingestion
│
├── traceability
│
├── coverage
│
├── evaluators
│
├── governance
│
├── observability
│
├── reports
│   └── <project_name>
│       ├── inventory
│       │   ├── latest.json
│       │   └── <run_id>.json
│       ├── artifacts
│       │   ├── latest.json
│       │   └── <run_id>.json
│       ├── requirements
│       │   ├── latest.json
│       │   └── <run_id>.json
│       ├── coverage
│       ├── traceability
│       ├── evaluation
│       ├── governance
│       └── observability
│
├── docs
│
├── tests
│
├── app.py
│
└── requirements.txt
```

## Report Structure

The report tree shown above is partitioned by project and report type. Inventory
runs and artifact inventories are stored as timestamped JSON files, while the
corresponding `latest.json` is a copy of the most recently generated report for
quick access. The remaining report directories are reserved for coverage,
traceability, evaluation, governance, and observability outputs.

---

# Connector Interface

Every connector must implement:

```python
class RepositoryConnector:

    def connect(self):
        pass

    def list_files(self):
        pass

    def read_file(self, path):
        pass

    def repository_metadata(self):
        pass

    def scan_repository(self):
        pass
```

This is a mandatory contract.

---

# Filesystem Connector

Purpose:

Connect to repositories available on local disk.

Example:

C:/wealthdesk

Capabilities:

- Scan folders
- Read files
- Discover artifacts
- Generate repository inventory

---

# GitHub Connector

Purpose:

Connect directly to GitHub repositories.

Example:

https://github.com/shaliniaiitd/wealthdesk

Capabilities:

- Repository discovery
- File discovery
- README extraction
- PRD extraction
- Test asset discovery

Authentication must support GitHub token configuration.

---

# Connector Factory

Framework runtime selects connector through configuration.

Example:

```yaml
project_name: wealthdesk

connector_type: filesystem

root_path: C:/wealthdesk
```

Example:

```yaml
project_name: wealthdesk

connector_type: github

repo_url: https://github.com/shaliniaiitd/wealthdesk
```

Framework code must not change when switching connectors.

---

# Running Repository Discovery

Install the framework dependency:

```shell
python -m pip install -r requirements.txt
```

Generate an inventory from a local repository:

```shell
python app.py --config configs/filesystem.example.yaml
```

Or use the GitHub connector:

```shell
python app.py --config configs/github.example.yaml
```

Generate a requirements report with the same connector configuration:

```shell
python app.py --config configs/github.example.yaml --report-type requirements
```

Generate an artifact inventory with the same connector configuration:

```shell
python app.py --config configs/github.example.yaml --report-type artifacts
```

US-02 classifies matching repository files as tests, evaluation and golden
datasets, evaluation scripts, reports, PRDs, standalone user stories, README
files, or configs. Unclassified files are omitted. Each artifact report is
stored at `reports/<project_name>/artifacts/latest.json` and
`reports/<project_name>/artifacts/<run_id>.json`.

US-01 currently uses deterministic Markdown headings and list structure to
discover and classify content; it does not use an LLM. By default, it scans
PRD Markdown files matching `*prd*.md` or `*prd*.markdown`. Set
`requirement_source_globs` in the YAML configuration to include other sources;
files such as `requirements.txt` are excluded unless explicitly matched.
Selected files that are not UTF-8 are skipped with a warning.
Reports are written to `reports/<project_name>/requirements/latest.json` and
the matching `reports/<project_name>/requirements/<run_id>.json`.

Reports are written under `reports/<project_name>/inventory/`. Each run is
preserved as `<run_id>.json`, and `latest.json` is refreshed to provide quick
access to the most recent report. Use `--reports-dir` to choose another reports
root. The timestamped report is the historical record; `latest.json` is a
convenient copy for tools and users that need the current inventory without
discovering the newest run ID.

Each inventory includes `project_name`, `run_id`, `connector_type`,
`source_location`, and `generated_at`, plus summary counts and the existing
detailed inventory.
By default, `source_location` comes from `repo_url` or the filesystem root; set
an optional `source_location` in the YAML configuration to retain a
branch-specific URL such as `https://github.com/ketanvj/wealthdesk/tree/main`.

The GitHub connector uses the repository's default branch unless `branch` is set
in the configuration. Public repositories can be scanned without authentication.
For private repositories or higher API limits, set the environment variable
named by `token_env` (defaults to `GITHUB_TOKEN`); do not put tokens in config
files.

The inventory report contains project/run metadata, repository metadata,
generation time, file paths and sizes, summary counts, and the existing detailed
file-category counts. The filesystem connector omits files inside
version-control, virtual-environment, dependency, build, and common cache
directories.

Run the focused tests with:

```shell
python -m unittest discover -s tests
```

---

# Story Roadmap

## US-00 Repository Discovery

Goal:

Connect to repository and generate inventory.

Acceptance Criteria:

- Connect to repository
- Scan files
- Count documents
- Count source files
- Count tests
- Generate inventory report

Output:

reports/<project_name>/inventory/latest.json and reports/<project_name>/inventory/<run_id>.json

---

## US-01 Requirement Discovery & Classification

Goal:

Discover and classify requirement-like content across repository documents.

Acceptance Criteria:

- Discover PRD requirements, user stories, and their acceptance criteria
- Discover policies, guardrails, and non-functional requirements
- Classify discovered requirements
- Export a requirements JSON report

Output:

reports/<project_name>/requirements/latest.json and reports/<project_name>/requirements/<run_id>.json

US-01 does not create a separate `requirements.json` file. Each run is saved
as `<run_id>.json`, and `latest.json` is refreshed with that run's report.

---

## US-02 Artifact Discovery & Classification

Goal:

Discover and classify repository artifacts available for evaluation.

Acceptance Criteria:

- Discover tests, evaluation datasets, reports, PRDs, README files, and configs
- Classify discovered artifacts by type
- Generate artifact inventory

Output:

reports/<project_name>/artifacts/latest.json and reports/<project_name>/artifacts/<run_id>.json

---

## US-03 Traceability Recovery

Goal:

Map discovered assets to requirements.

Acceptance Criteria:

- Embed requirements
- Embed assets
- Similarity matching
- Mapping confidence score

Outputs:

traceability_report.json

---

## US-04 Coverage Analysis

Goal:

Identify requirement coverage.

Acceptance Criteria:

- Covered requirements
- Uncovered requirements
- Coverage percentage

Outputs:

coverage_report.json

---

## US-05 Gap Detection

Goal:

Identify missing validation.

Acceptance Criteria:

- Missing requirements
- Missing edge cases
- Missing negative tests

Outputs:

gap_report.json

---

## US-06 Completeness Evaluation

Goal:

Evaluate coverage quality.

Acceptance Criteria:

- Rule-based checks
- LLM-as-Judge support
- Completeness score

Outputs:

evaluation_report.json

---

# Copilot Agent Instructions

Implement only:

- Repository Discovery
- Connector Infrastructure
- Filesystem Connector
- GitHub Connector
- Connector Factory
- Inventory Report

Do not implement:

- Evaluation
- Governance
- LLM Judge
- Traceability Engine

The objective of the first milestone is to establish a stable connector architecture and successfully inventory any target repository.
