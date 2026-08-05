# test-harness

## ADDED Requirements

### Requirement: Fakebin replay shims
`tests/fakebin/` SHALL provide replay shims (recorded stdout/stderr) injected
via `PATH`, so every test that exercises the subprocess seam runs against a
fake binary.

#### Scenario: Suite green with no external binaries
- **WHEN** `pytest` runs on a machine with none of the external tools installed
- **THEN** the full default suite passes

### Requirement: Synthetic fixtures only
Fixture generators SHALL produce a SQLite database with known ground truth
(exactly M deleted rows, contents known in advance) and a trash-directory tree.
Every fixture SHALL be reproducible from its generator or committed with script
plus hash per `docs/TEST_CORPUS.md`. Real user data SHALL never appear in
fixtures, issues or test output. The encrypted iOS backup fixture is explicitly
deferred to Sprint 02.

#### Scenario: Known-truth SQLite fixture
- **WHEN** the SQLite generator runs
- **THEN** it emits a database where the exact set of deleted rows is known and machine-checkable

#### Scenario: Trash tree fixture
- **WHEN** the trash-tree generator runs
- **THEN** it emits `.trashed-<expiry_epoch>-<name>` files with known expiries

### Requirement: Test markers
`tests/` SHALL configure `needs_external` (requires a real binary) and `slow`
markers; the default run excludes `needs_external`.

#### Scenario: Default run skips external
- **WHEN** `pytest` runs with no marker selection
- **THEN** tests marked `needs_external` are not executed

### Requirement: Minimal CI gate
`.github/workflows/ci.yml` SHALL run `ruff check`, `mypy --strict src/` and
`pytest`, and fail the build on any error.

#### Scenario: CI runs the three gates
- **WHEN** a commit is pushed
- **THEN** CI executes ruff, mypy --strict and pytest, and a failure in any one fails the build
