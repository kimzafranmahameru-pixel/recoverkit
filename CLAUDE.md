# Project context

Context for anyone working on RecoverKit, including with an AI assistant. This
file is tracked deliberately: a contributor using an assistant should start from
the same constraints the maintainers do, rather than rediscovering them by
breaking something.

Working notes and session scratch belong in `.ai/`, which is gitignored.

## What this is

A CLI tool that recovers deleted photos, videos and messages from Android and
iOS, and records how each item was recovered so the result can be checked.

The design thesis: almost everything needed already exists and is maintained by
somebody else. RecoverKit orchestrates those tools and adds three things none of
them have. **Most changes should reduce the amount of code here, not increase it.**

## Rules that are not up for negotiation

Breaking any of these is a rejected change regardless of how well it works.

**GPL dependencies are subprocess-only.** Never `import pymobiledevice3`,
`wa_crypt_tools` or `pyiosbackup`, and never add them to `dependencies` in
`pyproject.toml`. Two reasons: importing GPL code into a distributed Apache-2.0
work is not permissible, and The Sleuth Kit's core is under IPL/CPL which is
*incompatible with the GPL*, so going GPL would create an unresolvable conflict.
This is why Autopsy is Apache-2.0. Every subprocess call goes through
`external.py` — that is also the single seam the test harness fakes.

**`acquire/` is the only code that touches a device.** Everything downstream
operates exclusively on a case bundle on disk. This is what makes the project
testable without hardware, lets a foreign image use the whole pipeline for free,
and keeps the fake-binary harness to one interception point.

**`extraction/` is immutable after acquisition.** Opened read-only, hashed before
and after, never written to. Asserted by tests, not merely documented.

**Confidence is derived, never assigned.** A module sets `method`; the tier
follows from the table in `model.py` and `docs/CONFIDENCE.md`. A module that sets
`confidence` directly is a bug. The mapping is versioned and changing it alters
how older reports must be read.

**Databases are never opened casually.** Always acquire `.db` together with
`-wal` and `-shm`, and use the helpers in `sqlite_ro.py`. A stray
`sqlite3.connect()` can checkpoint a WAL and destroy exactly the deleted records
the run exists to recover. This has ended real investigations.

**No exploits, jailbreaks, root tooling, lockscreen or FRP bypass, passcode or
key brute-forcing, or cloud authentication on the user's behalf.** Permanent, not
a roadmap gap. See `SECURITY.md`.

**Never commit evidence.** No real backups, databases, screenshots of messages,
or case bundles — not in fixtures, not in issues, not in test output. Fixtures are
synthetic and generated. See `docs/TEST_CORPUS.md`.

## Do not reimplement these

| Need | Use | Mode |
|---|---|---|
| iOS client, iOS 17+ tunnel | `pymobiledevice3` | subprocess |
| iOS backup decryption | `pyiosbackup` | subprocess |
| SQLite freelist / WAL carving | `sqlite-dissect` | import |
| Filesystem carving | `photorec` | subprocess |
| Orphan inode recovery | `pytsk3` | import (extra) |
| WhatsApp crypt12/14/15 | `wa-crypt-tools` | subprocess |
| WhatsApp chat parsing | `WhatsApp-Chat-Exporter` | subprocess |
| iOS SEGB streams | `ccl_segb` | import |
| Protobuf without schema | `blackboxprotobuf` | import |
| ~700 live-artifact parsers | iLEAPP / ALEAPP | subprocess + convention |
| ADB protocol | the real `adb` binary | subprocess (`exec-out`) |

Blocked by licence, never vendor: `whapa`, `iOSbackup`, `iphone_backup_decrypt`
(no licence or unresolvable licence). MVT code is off limits too; its design is
referenced, its source is not.

## Verified constraints — do not re-research

These are settled. Contradicting them in code or docs is an error.

**iOS.** Raw carving is impossible: per-file AES keys plus effaceable storage
mean unallocated space is indistinguishable from noise. Apple has force-VACUUMed
`sms.db` since iOS 12, so freelist yield on Messages is around 0.15% — which is
why gap analysis, not content carving, is the messaging deliverable. A12 and
newer (iPhone XS, 2018+) will never have a jailbreak, so backup plus AFC is the
whole story. Encrypted backups are mandatory; unencrypted ones silently omit
keychain, Health, call history and Safari. `/var/mobile/Media/PhotoData` is not
in a backup and must come over AFC.

**Android.** FBE has been mandatory since Android 10, so a raw `userdata` image
is AES-XTS ciphertext with encrypted filenames and carving it returns literally
zero. Before first unlock, nothing is recoverable at any price. TRIM zeroes freed
blocks within minutes. `adb backup` is dead for app data since API 31. The best
non-root win is `.trashed-<expiry_epoch>-<name>` files renamed in place on shared
storage. WhatsApp's modern schema is `message`/`chat`/`jid`/`message_media` —
never query `message_view`, which is a compatibility view that silently omits data.

## Where things are documented

`docs/ARCHITECTURE.md` for layers and the licence boundary. `docs/DATA_MODEL.md`
for `RecoveredItem` and the method vocabulary. `docs/CONFIDENCE.md` for the
tier mapping. `docs/LIMITATIONS.md` for what is impossible and why.
`docs/ACQUISITION.md` for device state versus realistic outcome.
`docs/UPSTREAM.md` for the iLEAPP relationship. `ROADMAP.md` for sequencing.

Update the relevant document in the same change as the code. Docs that drift from
behaviour are worse than no docs, because people act on them.

## Conventions

Python 3.11 floor, single language, no Rust or Go or C in this repository. Files
200–400 lines, 800 hard maximum; functions under 50. `pathlib` everywhere, never
string path joins, never assume `/` or case sensitivity, never `shell=True` —
Windows is supported. `mypy --strict` passes. Type annotations on everything
public.

Modules follow the iLEAPP `__artifacts_v2__` convention verbatim so they are
portable in both directions. Every new module ships a golden test or CI fails it.

## Comments

**Keep them close to nonexistent.** Most code should carry none at all. Clear
names and small functions replace nearly every comment anyone is tempted to write.

Write one only where a section is genuinely complex and the code cannot show why
it is the way it is: a retention window, a schema quirk, a non-obvious byte
offset, why a database must not be checkpointed. The test is whether a competent
reader would otherwise be left guessing at intent.

Never restate what the next line does. Never narrate a change or justify why an
edit is correct — that is a note to a reviewer, and it turns into noise the
moment the change merges.

**No module docstrings or file-header comments.** Files start at the first
import. What a module is for belongs in `docs/`, not in a banner at the top of
the file.

All comments, docstrings and identifiers are written in **English**, whatever
language the surrounding discussion happened in.

**No AI attribution anywhere.** No `Co-Authored-By` trailers, no "generated by"
headers, no tool banners or watermarks — not in source files, not in commit
messages, not in documentation.

## Failure modes to avoid

**Silently wrong output is the worst outcome in this project.** A message body
attributed to the wrong person is far more damaging than a gap, because someone
may rely on it. When a field cannot be parsed, report it as unparsed. When a
module fails, record the failure in the manifest — an empty result and a crashed
module must never look the same in a report.

**Do not overclaim.** Hashing a source before and after proves non-modification
for static files; a live device mutates continuously and RecoverKit says so
rather than presenting a hash pair that would look rigorous and mean nothing. The
same instinct applies everywhere: a 256-pixel thumbnail is reported as a
thumbnail, not as a recovered photograph.

**Do not add speculative abstraction.** No interface with one implementation, no
plugin registry before there are modules to register, no configuration for a
value that never changes.
