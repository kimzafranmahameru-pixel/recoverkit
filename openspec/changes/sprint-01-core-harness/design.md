# Design — sprint 01 core + harness

## Context

The repo is documentation-only; `pyproject.toml` already declares the package.
All design work is done: `docs/DATA_MODEL.md`, `docs/CONFIDENCE.md`,
`docs/MANIFEST.md`, `docs/ARCHITECTURE.md` are the source of truth. This sprint
implements them verbatim. Any conflict between code and those docs is a bug in
the code.

## Goals / Non-Goals

**Goals:**
- Installable `recoverkit` package: `uv sync && uv pip install -e .` works.
- Core five modules: `model.py`, `case.py` + `manifest.py` + `hashing.py`,
  `external.py`, `ledger.py`.
- Test harness that runs green with zero external binaries and zero hardware.
- CI gate: ruff + `mypy --strict` + pytest.

**Non-Goals:**
- iOS anything (Sprint 02). Artifact modules (Sprint 03). CLI beyond the
  entrypoint (Sprint 04). `registry.py` / `context.py` (v0.2). Encrypted
  backup fixture (Sprint 02). No speculative abstraction of any kind.

## Decisions

- **pydantic v2 for the model, frozen instances.** Validation at the boundary
  for free; `model_config = frozen` plus a computed/derived confidence property
  makes hand-assignment impossible by construction rather than by convention.
  Alternative (dataclasses + manual validation) rejected: reimplements pydantic.
- **Confidence as a pure function of (method, validation result, corroboration
  classes).** Lives next to the versioned table in `model.py`; the table is
  data, not branching logic, so diffing it against `docs/CONFIDENCE.md` stays
  trivial.
- **Plain SQLite, hand-written DDL, no ORM.** ~20 columns that rarely change;
  an ORM buys a dependency and a migration framework to save forty lines.
- **`external.py` is the one seam.** Everything subprocess funnels through it;
  the fakebin harness intercepts `PATH` and nothing else. A repo-scan test
  (grep for `subprocess`) enforces the seam mechanically.
- **`extraction/` immutability enforced two ways.** Filesystem permissions
  (best-effort, platform-dependent) plus pre/post SHA-256 in the manifest
  (authoritative, cross-platform). The test asserts the hash path, not chmod
  semantics, because Windows.
- **Fakebin = replay, not simulation.** Shims echo recorded stdout/stderr for
  expected argv. No behavioral emulation of external tools — that would be
  testing our fakes.
- **Fixture generators over committed binaries.** Generated at test time from
  seeded code; anything committed carries its generator script and hash per
  `docs/TEST_CORPUS.md`. Zero real data, ever.

## Risks / Trade-offs

- [Read-only enforcement differs per OS] → the invariant that matters is
  hash-equality, asserted everywhere; chmod is defense-in-depth only.
- [Confidence table drift vs `docs/CONFIDENCE.md`] → a test parses the doc
  table and compares it to the code table; drift fails CI.
- [Fakebin shims drift from real tool output] → `needs_external` markers keep
  real-binary tests runnable locally; recordings are versioned with the tool
  version they came from.
- [WAL checkpoint destroying evidence] → out of scope this sprint
  (`sqlite_ro.py` is S2/E4), but the ledger's own DB is RecoverKit-owned so
  plain `sqlite3.connect` is safe there; the rule applies to *source* databases.

## Migration Plan

Greenfield — nothing to migrate. Rollback = revert the change.

## Open Questions

None. Everything ambiguous was settled in the docs; this sprint implements.
