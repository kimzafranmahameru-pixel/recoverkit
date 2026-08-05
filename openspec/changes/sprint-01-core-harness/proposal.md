# Sprint 01 — core + test harness

## Why

The repository is documentation-only: `pyproject.toml` declares a `recoverkit`
package that does not exist. Everything this sprint builds is already specified
in `docs/DATA_MODEL.md`, `docs/CONFIDENCE.md`, `docs/MANIFEST.md` and
`docs/ARCHITECTURE.md` — this change implements the documented core, it does not
design anything new. Every later sprint (iOS import, artifacts, CLI) depends on
this foundation existing and being testable without hardware.

## What Changes

- New package `src/recoverkit/` making the existing `pyproject.toml` installable.
- `model.py`: `RecoveredItem`, `RecoveryMethod` enum, confidence derived from
  the versioned mapping (identical to `docs/CONFIDENCE.md` v1). Hand-assigning
  confidence is impossible by construction.
- `case.py` + `manifest.py` + `hashing.py`: case bundle creation, `manifest.json`
  writing/verification, SHA-256 helpers, content-addressed store,
  `extraction/` read-only invariant.
- `external.py`: the single subprocess seam — binary discovery, version, hash,
  timeout, manifest recording. No `subprocess.*` anywhere else.
- `ledger.py`: plain SQLite (no ORM), tables `items` / `corroboration` / `runs`,
  `ingest(headers, rows)` mapping by name, unknown headers into `raw`.
- `tests/fakebin/`: replay shims injected via `PATH` so the full suite runs
  green with zero external binaries installed.
- Synthetic fixture generators: SQLite with known ground truth (exact deleted
  rows) and a trash-directory tree. (Encrypted iOS backup fixture deferred to
  Sprint 02.)
- `tests/` markers `needs_external` / `slow`; minimal CI
  (`.github/workflows/ci.yml`): ruff + `mypy --strict` + pytest.

Out of scope: anything iOS (S2), artifact modules (S3), CLI beyond the
entrypoint (S4), `registry.py` / `context.py` (v0.2).

## Capabilities

### New Capabilities

- `recovered-item-model`: the `RecoveredItem` data model, `RecoveryMethod`
  vocabulary and the derived-confidence rules (mapping version 1).
- `case-bundle`: case bundle layout, run manifest, hashing, content-addressed
  store and the `extraction/` immutability invariant.
- `external-tools`: the single subprocess seam for every external binary.
- `ledger`: SQLite ledger schema and header-mapped ingestion.
- `test-harness`: fakebin replay shims, synthetic fixture generators, test
  markers and CI gates.

### Modified Capabilities

None — there are no existing specs.

## Impact

- New code: `src/recoverkit/{model,case,manifest,hashing,external,ledger}.py`.
- New tests: `tests/` including `tests/fakebin/` and fixture generators.
- New CI: `.github/workflows/ci.yml`.
- Dependencies: pydantic v2 (already implied by the backlog); dev deps ruff,
  mypy, pytest. No GPL packages anywhere near `dependencies`.
