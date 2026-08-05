# Relationship to iLEAPP and ALEAPP

[iLEAPP](https://github.com/abrignoni/iLEAPP) and
[ALEAPP](https://github.com/abrignoni/ALEAPP) are the reference open-source
artifact parsers for iOS and Android. Together they carry roughly 700 modules,
both are MIT licensed, and both are actively maintained.

RecoverKit is not a competitor to them and should never become one. They parse
**live** rows extremely well. RecoverKit recovers **deleted** data. The overlap is
small and the complement is large, so the design goal is for work to flow freely
in both directions.

## How the relationship works

**The module convention is adopted verbatim.** A module written for RecoverKit is
a valid iLEAPP module, and an iLEAPP module runs in RecoverKit. Same
`__artifacts_v2__` dictionary, same `@artifact_processor` decorator, same
`(data_headers, data_list, source_path)` return.

**iLEAPP is not imported as a library.** It has no stable public API and no PyPI
release story that a forensic tool should pin to. Instead `context.py` is our own
roughly 80-line implementation of the object their processors expect. Their
internals can be refactored without breaking our releases.

**Their CLIs run as subprocesses**, optionally, against the same `extraction/`
directory. The resulting LAVA output is ingested into our ledger as
`method=live_row` through a small pinned adapter, giving thread context around
deleted items for free.

**Their standalone sub-libraries are imported directly**, because they are proper
separate MIT packages: `ccl_segb` for iOS SEGB streams, `blackboxprotobuf` for
protobuf without schemas, `ccl_leveldb` for Chromium-derived stores.

Inventing a different module format would have bought nothing and forfeited all of
this permanently. That is the entire justification, and it is enough.

## Writing a module that runs in both

One file per artifact. Declare it, process it, return the tuple.

```python
__artifacts_v2__ = {
    "photos_trashed": {
        "name": "Photos - Recently Deleted",
        "description": "Assets flagged trashed but not yet purged",
        "author": "@yourhandle",
        "creation_date": "2026-08-05",
        "last_update_date": "2026-08-05",
        "requirements": "none",
        "category": "Photos",
        "notes": "30 day retention. ZTRASHEDDATE drives the expiry countdown.",
        "paths": ("*/PhotoData/Photos.sqlite*",),
        "output_types": "standard",
        "artifact_icon": "trash-2",
    }
}


@artifact_processor
def photos_trashed(context):
    db = context.get_source_file_path("Photos.sqlite")
    rows = get_sqlite_db_records(db, QUERY)
    ...
    return data_headers, data_list, str(db)
```

The dictionary key must match the function name. `paths` is a tuple of globs
matched against the extraction tree.

### The one difference

RecoverKit modules use `RecoveredItem` field names in `data_headers`, so the
ledger can map them by name. Anything unrecognised lands in `raw` rather than
being dropped.

That difference is deliberately small and non-breaking in both directions. An
iLEAPP module with its own header names still ingests: the unmapped columns go to
`raw` and the item is recorded as `method=live_row`. A RecoverKit module still
renders correctly in iLEAPP, because its headers are just column labels there.

The fields that matter for a deleted-data module: set `method` on every row, and
never set `confidence` — it is derived (see [CONFIDENCE.md](CONFIDENCE.md)). Set
`source_locator` precisely enough that someone can find the same bytes with a
different tool. Set `expires_utc` whenever a retention window applies, because it
drives the countdown that makes the report actionable.

## Upstreaming to LEAPP

If a module parses live rows and would be useful to iLEAPP or ALEAPP users, send
it there. Open a pull request on the relevant repository and, if you like, note it
in ours so we can track it.

Modules that are specific to deleted-data recovery — freelist carving, gap
analysis, cross-source correlation — belong here, because they need the ledger,
the confidence model and the correlation engine to mean anything. A gap-analysis
result with nowhere to record `gap_inferred` is just a number.

## Adopting from LEAPP

Copying a module in is one file and permitted by the MIT licence. Two
requirements, neither negotiable:

Keep the original copyright and attribution header intact, and note the source and
the commit you took it from. And record it in
[THIRD_PARTY_LICENSES.md](../THIRD_PARTY_LICENSES.md) under adopted conventions.

Do not silently rewrite an adopted module into "our" style. If it needs changes,
make them as clearly separate commits so the provenance stays legible, and
consider sending the improvement back upstream.

## Credit

The `__artifacts_v2__` convention, the `@artifact_processor` pattern, the
`sample_data` regression-corpus discipline, and the SEGB and protobuf helper
libraries are the work of Alexis Brignoni and the LEAPP contributors. RecoverKit's
module system is theirs, adopted rather than reinvented, and the project is
substantially better for it.
