# case-bundle

## ADDED Requirements

### Requirement: Bundle layout
`case.py` SHALL create a case bundle with the layout in `docs/DATA_MODEL.md`:
`manifest.json`, `ledger.db`, `extraction/`, `recovered/` (and later
`report.html`). All paths SHALL use `pathlib`; no `/` or case-sensitivity
assumptions (Windows is supported).

#### Scenario: Create bundle via API
- **WHEN** a bundle is created programmatically
- **THEN** the directory structure exists on disk with the documented layout

### Requirement: extraction/ is immutable after acquisition
`extraction/` SHALL be written only during acquisition. Every file SHALL be
hashed (SHA-256) at acquisition and re-hashed after each run; the manifest
records `sha256` and `post_sha256`, which MUST be equal for static sources —
inequality SHALL fail the run loudly. Downstream code SHALL have no write path
into `extraction/`.

#### Scenario: Write attempt blocked
- **WHEN** recovery-side code attempts to write inside `extraction/`
- **THEN** it fails, and a test asserts this invariant

#### Scenario: Hash mismatch fails loudly
- **WHEN** a file in `extraction/` differs between pre and post hash
- **THEN** the run reports failure; the mismatch is recorded in the manifest

### Requirement: Content-addressed store
Recovered content SHALL be stored at `recovered/<method>/<ab>/<sha256>.<ext>`
where `<ab>` is the first two hex characters of the content hash. The ledger
SHALL reference content by hash only, never by mutable path.

#### Scenario: Same bytes stored once
- **WHEN** identical bytes are recovered twice by the same method
- **THEN** exactly one file exists in the store, and both items reference the same hash

### Requirement: Run manifest
`manifest.py` SHALL write a `manifest.json` per run with the fields in
`docs/MANIFEST.md`: tool/version/schema_version/confidence_mapping_version,
run_id, case_id, examiner, authorization (verbatim), target, timestamps,
modules, external_tools (name, version, path, sha256), inputs (sha256 +
post_sha256), outputs (sha256 + size), counts_by_method, and errors.

#### Scenario: Independently verifiable
- **WHEN** the verification snippets from `docs/MANIFEST.md` run against a bundle produced by an empty run
- **THEN** they print OK — every declared hash matches disk, no source was modified

#### Scenario: Outputs match disk both ways
- **WHEN** a run completes
- **THEN** every file in `recovered/` appears in `outputs` and every `outputs` entry exists on disk, asserted by test

### Requirement: Failures are recorded, never silent
An empty result and a failed module SHALL be distinguishable: every module
failure, skipped artifact and unparsed record SHALL appear in the manifest
`errors` list with a reason.

#### Scenario: Module crash visible
- **WHEN** a module raises during a run
- **THEN** the run completes, and the manifest records the failure with the module name and reason
