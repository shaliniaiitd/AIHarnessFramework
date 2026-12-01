# Known Issues and Technical Debt

## BUG-001
Title: Filesystem Connector Scans Virtual Environments

Description:
Filesystem connector incorrectly inventories
virtual-environment and dependency files.

Observed:

GitHub Inventory
- 66 files

Filesystem Inventory
- 35,064 files

Root Cause:
Filesystem traversal includes virtual environment folders such as:

- myenv/
- .venv/
- Lib/site-packages/

Impact:
- Inflated file counts
- Inflated source file counts
- Inflated test counts
- Future Traceability Analysis may include third-party libraries

Priority:
High

Resolution Criteria:
Filesystem Connector excludes:

- .git
- .venv
- venv
- env
- myenv
- site-packages
- __pycache__
- .pytest_cache
- node_modules
- dist
- build

Expected Outcome:
Filesystem inventory count should closely match GitHub inventory count.