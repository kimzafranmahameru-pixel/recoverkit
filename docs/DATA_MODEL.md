# Data model

Everything RecoverKit finds becomes a `RecoveredItem`, whatever the platform,
whatever the artifact, whatever the recovery method. One shape for a photo pulled
intact from a trash directory, a message fragment carved from a database freelist,
and a row-id gap that proves a deletion happened without recovering a byte of it.

The model is defined in `src/recoverkit/model.py` and that file is the single
source of truth. This page explains what the fields mean and why they exist.

## RecoveredItem

### Identity

| Field | Type | Notes |
|---|---|---|
| `schema_version` | int | Frozen at 1 for the 1.0 line. Changes are additive only |
| `item_id` | str | `sha256(module + source_locator + content_sha256)[:32]`. Stable across re-runs of the same input, which is what makes results diffable and corroboration links durable |
| `run_id` | str | The run that produced this item |

`item_id` is deliberately derived rather than random. Running RecoverKit twice
over the same backup produces the same identifiers, so two runs can be compared,
and a corroboration link written in one run still resolves in the next.

### Classification

| Field | Type | Notes |
|---|---|---|
| `kind` | enum | `photo`, `video`, `audio`, `document`, `message`, `attachment`, `contact`, `call`, `note`, `tombstone` |
| `platform` | enum | `ios`, `android` |
| `app` | str | `com.whatsapp`, `MobileSMS`, `Photos`, `MediaStore`, and so on |
| `method` | `RecoveryMethod` | How it was recovered. This is the provenance |
| `confidence` | enum | `none`, `low`, `medium`, `high`. **Derived from `method`, never set by a module.** See [CONFIDENCE.md](CONFIDENCE.md) |

### Content

| Field | Type | Notes |
|---|---|---|
| `content_sha256` | str or None | None means this is a metadata-only item |
| `content_path` | str or None | `recovered/<method>/<ab>/<sha256>.<ext>` |
| `content_text` | str or None | For messages and text fragments |
| `size_bytes` | int or None | |
| `mime` | str or None | Determined from magic bytes, never from the file extension |

Recovered content is stored **content-addressed**: the path is derived from the
SHA-256 of the bytes. Deduplication is therefore free, which matters more than it
sounds, because the same photograph is routinely recovered from a trash directory,
a thumbnail cache and a carved block in the same run. Three items, three
provenances, one stored file.

Determining MIME from magic bytes rather than the extension is not pedantry.
Carved files have no extension to trust, and a mismatch between claimed and actual
type is a signal that downgrades confidence.

### Time

| Field | Type | Notes |
|---|---|---|
| `event_time_utc` | datetime or None | When the thing happened: photo taken, message sent |
| `deleted_time_utc` | datetime or None | When it was deleted, where the source records it |
| `expires_utc` | datetime or None | When it stops being recoverable. Drives the countdown |
| `recovered_time_utc` | datetime | When RecoverKit found it |

All times are stored as UTC. Device-local time is a display concern and is
reconstructed from the device timezone recorded in the manifest, because storing
local times invites exactly the class of error that makes a timeline wrong by an
hour twice a year.

`expires_utc` is the field that makes the trash sweep useful rather than merely
interesting. An item with four days left is a different situation from an item
with four hours left, and the report sorts on it.

### Attribution

| Field | Type | Notes |
|---|---|---|
| `thread_key` | str or None | Conversation identifier, normalised per app |
| `sender` | str or None | |
| `recipients` | list[str] | |

### Provenance

| Field | Type | Notes |
|---|---|---|
| `source_artifact` | str | Path relative to `extraction/` |
| `source_sha256` | str | Hash of the source file the item came from |
| `source_locator` | str | Where inside it. `page=412 cell=7 off=0x1a3`, `rowid=8812`, `inode=1234` |
| `module` | str | Which artifact module produced it |
| `module_version` | str | |

These five fields are what let a third party check the work. `source_locator` is
specific enough to point at the exact page and cell in the exact database, so an
independent examiner can open the same source with a different tool and see the
same bytes. A recovered item that cannot be traced back to a specific offset in a
specific hashed file is not evidence, it is an assertion.

### Correlation

| Field | Type | Notes |
|---|---|---|
| `corroborations` | list[str] | `item_id`s of independent items describing the same event |
| `notes` | str or None | |
| `raw` | dict | Module-specific extras |

`raw` exists so modules can carry app-specific detail without the core model
growing a field for every quirk of every messaging app. Anything genuinely
cross-cutting graduates into a real field in a later schema version; everything
else stays in `raw` where it belongs.

## RecoveryMethod

The method *is* the provenance, and it determines the confidence tier. Modules
must set it on every row.

| Method | Meaning | Content recovered |
|---|---|---|
| `intact_trash` | Still in a trash or Recently Deleted area, byte-complete | full |
| `intact_orphan` | File present on disk, database row gone | full |
| `cloud_trash` | From a cloud trash, using the owner's own credentials | full |
| `carved_wal` | Record from a write-ahead log or journal frame | full record |
| `carved_freelist` | Record from a SQLite freelist page | full or partial |
| `carved_unallocated` | Record from unallocated space inside a live page | usually partial |
| `orphan_inode` | Deleted-but-named inode via TSK, blocks intact | full or partial |
| `carved_filesystem` | PhotoRec or TSK from unallocated blocks. **No filename, no timestamps** | full or partial |
| `thumbnail_only` | Thumbnail cache entry; the original is purged | reduced |
| `derivative_only` | A reduced-quality render survives | reduced |
| `notification_body` | Notification history, SEGB stream, or dumpsys | text fragment |
| `tombstone_metadata_only` | A record proving the item existed | none |
| `gap_inferred` | Row-id gap. Count and range only | none |
| `live_row` | Not deleted; ingested for thread context | full |

Method classes, used by the corroboration rule in [CONFIDENCE.md](CONFIDENCE.md):
intact recovery, database carving, filesystem carving, derivative, notification,
metadata-only. Corroboration only counts across classes, because two records
parsed out of the same database are one source counted twice.

## Storage

### ledger.db

Plain SQLite with hand-written DDL mirroring the model. No ORM: the schema is
about twenty columns that change rarely, and an ORM would add a dependency, a
migration framework and an abstraction layer to save perhaps forty lines.

Three tables. `items` holds the model. `corroboration` holds `(item_id, other_id,
relation, score)`. `runs` holds one row per run, joining to the manifest.

### Content store

`recovered/<method>/<ab>/<sha256>.<ext>`, where `<ab>` is the first two hex
characters of the hash. The method appears in the path so that a human browsing
the bundle can see at a glance what came from where, and the two-character fanout
keeps directory sizes reasonable on filesystems that care.

The ledger stores only the hash. Nothing in the ledger points at a mutable path.

### Case bundle layout

```
cases/my-phone/
├── manifest.json          # the run record. See MANIFEST.md
├── ledger.db              # every RecoveredItem
├── report.html            # self-contained, opens anywhere
├── extraction/            # the source, READ-ONLY, never written to after acquisition
└── recovered/             # content-addressed recovered files
```

`extraction/` is written once during acquisition and never again. Every downstream
stage treats it as immutable and its hashes are verified before and after each
run. That invariant is asserted by the test suite, not merely documented.
