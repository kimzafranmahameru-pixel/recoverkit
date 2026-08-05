## 1. Package skeleton

- [x] 1.1 Create `src/recoverkit/__init__.py` so the existing `pyproject.toml` installs; verify `uv sync && uv pip install -e .`
- [x] 1.2 Configure `tests/` with `needs_external` / `slow` markers in `pyproject.toml`; default run excludes `needs_external`
- [x] 1.3 Add dev tooling config (ruff, mypy strict) if not already in `pyproject.toml`

## 2. Model (H1.1)

- [ ] 2.1 `model.py`: `RecoveryMethod` enum + method-class mapping
- [ ] 2.2 `model.py`: `RecoveredItem` (pydantic v2, frozen), derived `item_id`, `schema_version = 1`
- [ ] 2.3 `model.py`: versioned confidence table (mapping v1) + derivation function (base tier, magic-byte downgrade, cross-class escalation, single step, capped at high)
- [ ] 2.4 Tests: confidence table matches `docs/CONFIDENCE.md` verbatim; hand-setting confidence impossible; item_id stable; worked examples from CONFIDENCE.md as cases

## 3. Case bundle (H1.2)

- [ ] 3.1 `hashing.py`: SHA-256 helpers, content-addressed path derivation `recovered/<method>/<ab>/<sha256>.<ext>`
- [ ] 3.2 `case.py`: bundle creation, layout, `extraction/` read-only handling (pathlib everywhere)
- [ ] 3.3 `manifest.py`: manifest write/read per `docs/MANIFEST.md`, pre/post input hashes, outputs, errors list
- [ ] 3.4 Tests: extraction immutability asserted; hash mismatch fails loudly; store dedups identical bytes; outputs↔disk both directions; `docs/MANIFEST.md` verification snippets pass on an empty run

## 4. Subprocess seam (H1.3)

- [ ] 4.1 `external.py`: locate binary, version, path, sha256, timeout, no `shell=True`; typed error when missing
- [ ] 4.2 Manifest recording of every invocation (`external_tools`)
- [ ] 4.3 Tests: repo scan asserts no `subprocess` outside `external.py`; no GPL package imported or in `dependencies`; missing tool → clear error, no traceback

## 5. Ledger (H1.4)

- [ ] 5.1 `ledger.py`: DDL for `items` / `corroboration` / `runs`
- [ ] 5.2 `ingest(headers, rows)`: map by name, unknown headers → `raw`
- [ ] 5.3 Tests: RecoveredItem round-trips losslessly; unknown header preserved in `raw`

## 6. Test harness (H2.1, H2.2 partial)

- [ ] 6.1 `tests/fakebin/`: replay shim mechanism (recorded stdout/stderr) + PATH injection fixture
- [ ] 6.2 Generator: SQLite with known ground truth (exact deleted rows)
- [ ] 6.3 Generator: trash-directory tree (`.trashed-<expiry_epoch>-<name>`)
- [ ] 6.4 Verify full suite green with zero external binaries installed

## 7. CI

- [ ] 7.1 `.github/workflows/ci.yml`: ruff check + `mypy --strict src/` + pytest
- [ ] 7.2 Sprint verification: run the block from `.ai/scrum/sprint-01.md` end to end (sync, install, ruff, mypy, pytest; bundle + empty run + manifest snippets)
