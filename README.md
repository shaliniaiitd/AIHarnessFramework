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
- Project/run metadata with timestamped report history and a `latest.json` copy.
- Configurable repository selection without changing framework code.

## Installation

From the repository root, install the dependencies:

```shell
python -m pip install -r requirements.txt
```

## Configuration

The YAML examples are templates with placeholders; fill in the values for each
run rather than relying on a hardcoded project or repository:

- [GitHub configuration](configs/github.example.yaml): set `project_name` and
  `repo_url`.
- [Filesystem configuration](configs/filesystem.example.yaml): set
  `project_name` and `root_path`.

The GitHub connector uses the repository's default branch unless `branch` is
set. Public repositories can be scanned without authentication. For private
repositories or higher API limits, set the environment variable named by
`token_env` (defaults to `GITHUB_TOKEN`); do not store tokens in YAML files.

## Running

Run commands from the framework repository root. Inventory is the default
report type:

```shell
python app.py --config configs/github.example.yaml
```

To use a local repository or generate another report type:

```shell
python app.py --config configs/filesystem.example.yaml
python app.py --config configs/github.example.yaml --report-type requirements
python app.py --config configs/github.example.yaml --report-type artifacts
```

Each command writes a timestamped report and refreshes `latest.json` under
`reports/<project_name>/<report_type>/`. Use `--reports-dir` to choose another
output root.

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
- Run the test suite with `python -m unittest discover -s tests`.

## Roadmap (summary)

See [docs/PRD.md](docs/PRD.md) for all user stories and acceptance criteria.
Upcoming: US-03 Traceability Recovery, US-04 Coverage Analysis, US-05 Gap
Detection, and US-06 Completeness Evaluation.
