# ledger

## ADDED Requirements

### Requirement: Plain SQLite schema
`ledger.py` SHALL use plain SQLite with hand-written DDL and no ORM. Three
tables: `items` (mirrors `RecoveredItem`), `corroboration`
(`item_id, other_id, relation, score`), `runs` (one row per run, joining to the
manifest).

#### Scenario: Schema matches the model
- **WHEN** a `RecoveredItem` is written and read back
- **THEN** every field round-trips losslessly

### Requirement: Header-mapped ingestion
`ingest(headers, rows)` SHALL map columns to `RecoveredItem` fields by header
name (the iLEAPP-convention tuple with `RecoveredItem` field names). Headers
that match no model field SHALL be preserved in `raw`, never dropped.

#### Scenario: Unknown header lands in raw
- **WHEN** `ingest` receives a header not present on the model
- **THEN** the value is stored under that key inside the item's `raw` dict

#### Scenario: Known headers map to fields
- **WHEN** `ingest` receives headers matching model field names
- **THEN** the resulting rows populate those fields directly
