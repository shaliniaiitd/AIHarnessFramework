# AIHarnessFramework

## Overview

AIHarnessFramework connects to existing application repositories and discovers
repository files, requirements, and artifacts. It keeps target application code
as the source of truth and generates project-scoped reports for repeated runs.

## Architecture Diagram

```mermaid
flowchart TD
    Repo[Target repository] --> Connector[Connector factory]
    Connector --> Discovery[Repository discovery]
    Discovery --> Inventory[Inventory report]
    Connector --> Requirements[Requirement discovery and classification]
    Connector --> Artifacts[Artifact discovery and classification]
    Inventory --> Reports[Project-scoped reports]
    Requirements --> Reports
    Artifacts --> Reports
```

## Features

- Filesystem and GitHub repository connectors.
- Inventory, requirement, and artifact discovery.
- Classification validation across discovered requirements and artifacts.
- Project/run metadata with timestamped report history and a `latest.json` copy.
- Configurable repository selection without changing framework code.

## Installation

From the repository root, install the dependencies:

```shell
python -m pip install -r requirements.txt
```

## Configuration

Create a project-specific configuration by copying the template:

```shell
cp configs/example.yaml configs/project.yaml
```

Edit `configs/project.yaml` to set `project_name`, `connector_type`, and `path`. The
`path` value is a local repository directory when `connector_type` is
`filesystem`, or a GitHub repository URL when it is `github`. For example:

```yaml
project_name: wealthdesk
connector_type: github
path: https://github.com/owner/repository
```

The GitHub connector uses the repository's default branch unless `branch` is
set. Public repositories can be scanned without authentication. For private
repositories or higher API limits, set the environment variable named by
`token_env` (defaults to `GITHUB_TOKEN`); do not store tokens in YAML files.

## How to Get an Inventory Report

1. From the framework repository root, copy the example configuration and set
   `project_name`, `connector_type`, and `path` for the repository to scan:

   ```shell
   copy configs\example.yaml configs\project.yaml
   ```

2. Generate the inventory report:

   ```shell
   python app.py --report-type inventory
   ```

   Inventory is the default report type, so `python app.py` generates the same
   report. To use a configuration file with another name, pass
   `--config <path-to-config>`.

The CLI prints the paths of both generated files. By default, the timestamped
report and `latest.json` are saved under
`reports/<project_name>/inventory/`. The report lists repository files with
their sizes and categories (documents, source files, tests, and other files).

## Other Reports

Run commands from the framework repository root. Generate another report type
from the same configuration:

```shell
python app.py --report-type requirements
python app.py --report-type artifacts
python app.py --report-type classification
```

Use `--config <path>` to process a configuration file other than `configs/project.yaml`.
Each command writes a timestamped report and refreshes `latest.json` under
`reports/<project_name>/<report_type>/`. Use `--reports-dir` to choose another
output root. Classification also writes
`reports/<project_name>/classification/classification_report.json`.
Classification validation checks labels against the supported vocabulary and
reports unknown or malformed entries; it does not verify semantic correctness.

## Sample Outputs

Sanitized examples:

- [Inventory report](docs/examples/sample_inventory.json)
- [Requirements report](docs/examples/sample_requirements.json)

Runtime reports, Python caches, and virtual environments are ignored by Git.
Report-generation Python modules remain tracked source code; the examples above
are retained in source control for reference.

## Current Status

- **US-00 Repository Discovery:** implemented.
- **US-01 Requirement Discovery & Classification:** implemented with
  deterministic Markdown discovery.
- **US-02 Artifact Discovery & Classification:** implemented.
- **US-03 Classification Validation:** implemented.
- **US-04 Traceability Recovery:** strategy and domain models defined; matching implementation pending.
- Run the test suite with `python -m unittest discover -s tests`.

## Roadmap (summary)

See [docs/PRD.md](docs/PRD.md) for all user stories and acceptance criteria.
Upcoming: US-04 Traceability Recovery implementation, US-05 Coverage Analysis,
US-06 Gap Detection, and US-07 Completeness Evaluation.
