# Roadmap

Each release is publishable on its own, useful on its own, and adds exactly one
new hard capability. Nothing here is a placeholder milestone that only makes
sense once the next one lands.

Dates are deliberately absent. The sequence is the commitment; the schedule is not.

## v0.1 — walking skeleton: iOS deleted photos

**The narrowest end-to-end path that proves the whole pipeline works.**

```
recoverkit ios import <backup-dir> --authorization owner-self --out ./cases/phone
```

It starts from a MobileSync backup **already on disk** — the ones Finder and
iTunes create — rather than from device acquisition. That takes hardware out of
the development loop and makes the decryption chain testable from the first
commit. Device acquisition (`recoverkit ios acquire`) lands in the same release,
once the analysis path already works.

The chain: `Manifest.plist` and its backup keybag, PBKDF2 to unwrap the class
keys, the manifest key to decrypt `Manifest.db`, the `SHA1(domain-relativePath)`
mapping to find files, then `Photos.sqlite` for `ZTRASHEDSTATE=1` and the
Syndication library, into the ledger, out as HTML and a manifest.

Ships: the core layer (model, case bundle, manifest, hashing, the single
subprocess seam), the CLI with `doctor` and the authorisation guard, the iOS
import and acquire paths, the trash sweeper, two artifact modules, and the HTML
report.

Not in scope: Android, carving, correlation, the GUI, and plugin discovery —
modules are called directly until there are enough of them to justify a registry.

**Known risk.** This path puts full cryptography in the first release. The
mitigation is starting from an existing backup and committing a synthetic
encrypted-backup fixture from the first commit, so the decryption chain is
covered by tests rather than by hope.

## v0.2 — negative evidence, Android without root, triage, first GUI

The release that makes the tool useful to people who do not have a jailbroken
iPhone and a cable.

Gap analysis lands here — the deliverable that is never empty, and on modern iOS
frequently the only messaging result at all. Alongside it, the non-root Android
path: trashed media on shared storage, vendor trash directories, MediaStore, and
unredacted recent notification text.

`recoverkit triage` arrives in this release and is close to free, because the
trash sweeper and gap analyser already exist. Read-only, a few minutes, and it
answers the only question that matters at the start: what is still recoverable,
and how long do I have. That is the difference between recovering data and
reading about why you cannot.

The plugin convention goes live here too, once there are four or more modules to
justify it. Image import lands, which decouples analysis from devices entirely
and unlocks the full testing strategy.

A minimal desktop wizard also ships in this release — the first one where
someone who will never open a terminal can recover their files: import or
connect, scan, browse what is recoverable, export. It is a thin pywebview shell
over the same engine, reusing the report templates as its frontend, with no
recovery logic of its own. The full GUI experience matures in v0.3.

## v0.3 — carving, WhatsApp, correlation, GUI

The release people will talk about.

SQLite freelist carving, orphaned media detection, and thumbnail recovery.
WhatsApp on both platforms, including crypt decryption, the rooted Android path,
and notification history parsing.

Cross-source correlation lands here rather than earlier, because only now are
there three or more independent source classes to fuse. Correlation with two
sources is a join; with five it is the feature that justifies the project.

The desktop GUI matures in this release, along with PyInstaller packaging for
Linux, macOS and Windows. The report gains the corroboration view and the
confidence appendix; the GUI shares its frontend with the report, so the v0.2
wizard gains both in the same stroke, plus progress for long scans.

## v1.0 — completeness, trust, packaging

Filesystem carving through PhotoRec and The Sleuth Kit, on images and live
decrypted mounts. The remaining artifact modules: iOS Biome and notification
streams, Google Photos local trash, Samsung trash databases.

iLEAPP and ALEAPP integration by subprocess, with their output ingested into the
ledger for thread context around deleted items. Google Takeout archive import —
import only, with no OAuth and no credential handling, permanently.

Then the things that make it trustworthy rather than merely capable: the Docker
image, an SPDX SBOM per release, automated third-party licence reporting, signed
releases, and `schema_version` 1 frozen with the confidence mapping alongside it.

## Explicitly not planned

Not a backlog, not "PRs welcome". These are permanent decisions, and the
reasoning is in [SECURITY.md](SECURITY.md) and
[docs/LIMITATIONS.md](docs/LIMITATIONS.md).

No exploits, jailbreaking, rooting, or lockscreen and FRP bypass. No brute
forcing of passcodes, backup passwords or encryption keys. No cloud account
authentication on the user's behalf — RecoverKit reads an archive you downloaded
yourself.

Raw image acquisition through EDL or mtkclient stays out of tree. Under mandatory
file-based encryption such an image yields ciphertext, so building the
acquisition would be mostly theatre. Analysing an image someone else acquired is
supported and always will be.

Expect these to be requested repeatedly. They will be declined consistently, and
that consistency is what keeps the project installable, packageable and
defensible.
