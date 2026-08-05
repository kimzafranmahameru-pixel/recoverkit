# external-tools

## ADDED Requirements

### Requirement: Single subprocess seam
`external.py` SHALL be the only module in the codebase that invokes
subprocesses. It SHALL locate the binary, capture its version, resolved path
and SHA-256, enforce a timeout, and never use `shell=True`.

#### Scenario: No subprocess outside the seam
- **WHEN** the test suite scans `src/` for `subprocess` usage
- **THEN** the only match is `external.py`

#### Scenario: Invocation is recorded
- **WHEN** an external binary is invoked during a run
- **THEN** its name, version, resolved path and SHA-256 appear in the manifest `external_tools` list

### Requirement: Missing tool yields a clear error
A missing external binary SHALL produce a clear, actionable error naming the
tool — never a raw traceback.

#### Scenario: Binary not on PATH
- **WHEN** a required binary cannot be located
- **THEN** the caller receives a typed error with the tool name, and no traceback reaches the user

### Requirement: GPL tools stay at arm's length
GPL-licensed tools SHALL only ever be reached through this seam as
subprocesses (`pymobiledevice3`, `pyiosbackup`, `wa-crypt-tools`, `photorec`) —
never imported, never added to `dependencies` in `pyproject.toml`.

#### Scenario: No GPL imports
- **WHEN** the test suite scans imports and `pyproject.toml` dependencies
- **THEN** none of the GPL-only packages appear
