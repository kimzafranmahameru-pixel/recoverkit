# recovered-item-model

## ADDED Requirements

### Requirement: Single item shape
Everything RecoverKit recovers SHALL be represented as a `RecoveredItem`
(pydantic v2, `model.py`), whatever the platform, artifact or recovery method.
The model SHALL carry `schema_version = 1` (additive changes only for the 1.0
line) and the field set defined in `docs/DATA_MODEL.md`: identity,
classification, content, time, attribution, provenance and correlation groups.

#### Scenario: Metadata-only item is valid
- **WHEN** a module produces an item with no recovered content (e.g. a row-id gap)
- **THEN** `content_sha256`, `content_path`, `content_text` and `size_bytes` are None and the item validates

#### Scenario: mypy strict passes
- **WHEN** `mypy --strict src/` runs
- **THEN** `model.py` passes with no errors

### Requirement: Derived item identity
`item_id` SHALL be `sha256(module + source_locator + content_sha256)[:32]`,
never random, so re-running over the same input yields the same identifiers.

#### Scenario: Stable across re-runs
- **WHEN** the same module processes the same source twice
- **THEN** both runs produce identical `item_id` values

### Requirement: RecoveryMethod vocabulary
`RecoveryMethod` SHALL be an enum with exactly the methods in
`docs/DATA_MODEL.md`: `intact_trash`, `intact_orphan`, `cloud_trash`,
`carved_wal`, `carved_freelist`, `carved_unallocated`, `orphan_inode`,
`carved_filesystem`, `thumbnail_only`, `derivative_only`, `notification_body`,
`tombstone_metadata_only`, `gap_inferred`, `live_row`. Each method SHALL belong
to one method class: intact recovery, database carving, filesystem carving,
derivative, notification, metadata-only.

#### Scenario: Module sets method on every item
- **WHEN** an item is constructed without a `method`
- **THEN** validation fails

### Requirement: Confidence is derived, never assigned
Confidence SHALL be computed from `method` (plus the adjustment rules) under
confidence mapping version 1, identical to the table in `docs/CONFIDENCE.md`.
The public API SHALL make hand-setting confidence impossible by construction —
no constructor argument, no writable attribute.

#### Scenario: Hand-assignment rejected
- **WHEN** code attempts to pass or set `confidence` directly
- **THEN** it fails (validation error or immutable attribute), asserted by a test

#### Scenario: Base tier follows the mapping
- **WHEN** an item has `method = intact_trash`
- **THEN** its derived confidence is `high`

#### Scenario: Metadata-only methods
- **WHEN** an item has `method = gap_inferred` or `tombstone_metadata_only`
- **THEN** its derived content confidence is `none`

### Requirement: Downgrade on validation failure
The tier SHALL drop to `low`, regardless of method, when content is present
and fails magic-byte validation against its declared MIME type. Exception per
the base-tier table in `docs/CONFIDENCE.md`: `orphan_inode` drops to `medium`,
because filename and timestamps survive in the inode.

#### Scenario: Claimed JPEG without JPEG magic
- **WHEN** an `intact_trash` item's content does not start with the magic bytes of its declared MIME
- **THEN** the derived confidence is `low`

### Requirement: Escalate on cross-class corroboration
An item SHALL gain exactly one tier, capped at `high`, when at least one item in
`corroborations` was recovered by a **different method class**. Corroboration
within the same class SHALL NOT escalate.

#### Scenario: Freelist + notification corroborate
- **WHEN** a `carved_freelist` item (medium) is corroborated by a `notification_body` item
- **THEN** the derived confidence is `high`

#### Scenario: Same-class corroboration does not escalate
- **WHEN** a `carved_freelist` item is corroborated only by another `carved_freelist` item
- **THEN** the derived confidence stays `medium`

#### Scenario: Escalation happens at most once
- **WHEN** an item is corroborated by three different classes
- **THEN** the tier rises one step only
