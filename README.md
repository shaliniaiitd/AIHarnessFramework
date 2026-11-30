# AIHarnessFramework
Harness Framework for AI Systems

## Vision

AIHarnessFramework is a reusable framework for evaluating, tracing, observing, governing and validating AI systems and AI-generated assets.

The framework is intentionally independent of any specific AI application.

Instead of embedding evaluation logic into an application, AIHarnessFramework connects to an existing repository and performs:

- Repository Discovery
- Artifact Discovery
- Requirement Extraction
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

## Connector Architecture

All repository access must happen through connectors.

The framework must never directly access repository-specific implementations.

This allows future support for:

- Filesystem repositories
- GitHub repositories
- GitHub MCP
- GitLab
- Bitbucket

without impacting evaluation modules.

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
Artifact Discovery
↓
Requirement Extraction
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
│
├── docs
│
├── tests
│
├── app.py
│
└── requirements.txt
```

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

inventory.json

---

## US-01 Requirement Extraction

Goal:

Extract requirements from PRDs and documentation.

Acceptance Criteria:

- Discover PRD files
- Parse stories
- Parse acceptance criteria
- Export requirements.json

Output:

requirements.json

---

## US-02 Artifact Discovery

Goal:

Discover generated assets available for evaluation.

Acceptance Criteria:

- Locate tests
- Locate evaluation datasets
- Locate reports
- Generate artifact inventory

Output:

artifacts.json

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
