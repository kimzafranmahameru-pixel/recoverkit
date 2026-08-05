# Importing an image or a foreign extraction

This playbook is for anyone who already has the data and just needs it analysed: a disk image someone else acquired, the output of a commercial forensic suite, a tarball of a filesystem tree, or an iOS backup directory copied off a laptop. You will end up with a normal RecoverKit case bundle, indistinguishable from one produced by a live acquisition, with the source image's hash recorded so you can prove nothing was written to it.

The point of this path is that it decouples analysis from device access entirely. You do not need the phone, you do not need cables, and you do not need RecoverKit to have any opinion about how the image was obtained.

## Why this works

Everything in RecoverKit after the acquisition step operates only on a case bundle sitting on disk. Acquisition's whole job is to produce `extraction/` and then get out of the way; the parsers, the carvers, the correlation engine and the report generator never touch a device. Importing a foreign image simply populates `extraction/` from a different source.

That means an image acquired by a commercial tool, or by a colleague, or by a lab three years ago, gets the entire pipeline for free: the artifact parsers, the freelist and WAL recovery, the cross-source correlation, the confidence tiering in [../CONFIDENCE.md](../CONFIDENCE.md), and the same `report.html` and `ledger.db`.

It also means RecoverKit does not need to acquire raw images itself, which is deliberate. Acquisition via EDL, mtkclient or chip-off is out of scope for the same reason exploits are; see [../../SECURITY.md](../../SECURITY.md). Analysing what someone else lawfully acquired is a different activity with a different risk profile.

## Supported inputs

| Input | Notes |
|---|---|
| Raw `dd` image | Whole disk or single partition |
| EnCase E01 | Requires the `ewf` extra: `pip install recoverkit[ewf]` |
| `tar` archive | Filesystem tree, permissions and symlinks preserved |
| `zip` archive | Filesystem tree |
| Extracted directory tree | Already unpacked on disk |
| iOS MobileSync backup directory | Recognised and routed to the iOS path |

An iOS backup directory is detected automatically and handled as described in [ios-backup.md](ios-backup.md), including the encrypted-backup requirement and the password prompt. You can pass it to either `image import` or `ios import`; they converge.

## Running it

```
recoverkit image import ./evidence/userdata.dd \
  --authorization warrant:2026-CR-0184 --out ./case-001
```

Start with an inventory rather than a full run:

```
recoverkit image import ./evidence/userdata.dd \
  --authorization warrant:2026-CR-0184 --out ./case-001 --dry-run
```

`--dry-run` reads the partition table, identifies the filesystem, enumerates what artifacts it recognises, and estimates the work involved, without carving anything or writing to `recovered/`. On a large image this takes minutes where a full run takes hours, and it is usually enough to tell you whether the image contains what you were told it contains.

Add `--password` for an encrypted iOS backup. Add `--since` and `--until` to bound the analysis to a time window, which on a large image is the difference between a report you can read and one you cannot.

## Hashing and verification

The image is hashed on ingest and the hash is written into `manifest.json`. Hashes are compared again after analysis completes, which demonstrates that RecoverKit read the source and wrote nothing to it. Every item that lands in `recovered/` is content-addressed by its own SHA256, so the bundle is self-verifying: a recovered file's name is its hash.

One honest caveat about what that proves. **A pre/post hash comparison is only meaningful for static images and files.** An image on disk does not change while you read it, so matching hashes genuinely establish that you did not alter the evidence.

A live device does not work that way. It mutates continuously: timestamps update, caches fill, background jobs run, the operating system writes to `/data` while you are reading it. Hashing a live device before and after would produce a mismatch that means nothing, and matching hashes would be more suspicious than a mismatch. For live acquisition RecoverKit records a pre/post device-state snapshot instead, capturing what it observed about the device before and after the run, and states plainly in the report that **live acquisition is not bit-repeatable.** Anyone claiming otherwise about a running phone is either confused or overselling.

This distinction belongs in your report, not just in your head. It is the kind of thing that gets a finding challenged.

## What an image gives you that a logical extraction does not

A logical extraction hands you live files. An image hands you the whole volume, which opens three things:

**Unallocated space carving.** RecoverKit drives PhotoRec over unallocated regions to recover files whose directory entries are gone. You get the bytes; you do not get filenames, paths or original timestamps, because those lived in metadata that is no longer there.

**Orphan inode recovery.** Sleuth Kit can find inodes that still describe file content but are no longer referenced by any directory entry. When it works, you get the metadata too, which is worth considerably more than raw carved bytes.

**Slack space.** Content in the tail of the last allocated block of a file, left over from whatever occupied that block previously. Fragmentary by nature, occasionally decisive.

## The caveat that cancels most of the above

Now read this before promising anyone results from an Android image.

File-Based Encryption has been mandatory since Android 10. **A raw `userdata` image from an encrypted Android device is AES-XTS ciphertext with encrypted filenames. Carving it returns literally zero hits**, because the JPEG and MP4 magic bytes you would be searching for do not exist in the ciphertext. Not few hits, not fragments. Zero.

Carving only produces results against a decrypted mount, which in practice means a booted and unlocked rooted device, or against shared storage which is less strongly protected. If someone hands you a userdata image from an EDL dump and asks for the deleted photos, the answer is that the image is not usable for that purpose, regardless of how it was acquired or what it cost. The full explanation is in [android-root.md](android-root.md) and the permanent-impossibility list is in [../LIMITATIONS.md](../LIMITATIONS.md).

Two further filesystem-level realities apply to decrypted images as well. ext4 zeroes extent pointers on unlink, so Sleuth Kit metadata recovery of deleted large files often fails and you fall back to signature carving, losing filenames and timestamps. And many modern devices use f2fs, where open-source forensic support is considerably weaker than on ext4. `--dry-run` reports the detected filesystem, which is the moment to calibrate what you tell whoever is waiting on the result.

## Plan for the time

Carving a large image is slow. It is IO-bound and single-image, and a 128 GB userdata partition is a multi-hour job on ordinary hardware even when everything goes right. Run `--dry-run` first, decide whether carving is worth it given the filesystem and encryption situation, and bound the run with `--since` and `--until` where you can.

If the image turns out to be encrypted, you have just saved yourself an overnight run that would have returned nothing.

## Output

The case bundle is identical to one from a live run: `extraction/` holding the read-only source, `recovered/` content-addressed by SHA256, `ledger.db` with the provenance chain, `report.html` and `manifest.json`. The manifest records the source path, the ingest hash, the verification hash, and the `--authorization` value you supplied.

```
recoverkit report --authorization warrant:2026-CR-0184 --out ./case-001
```

Items carved from unallocated space are tiered lower than items recovered with intact metadata, because a JPEG with no filename and no timestamp supports a weaker claim than the same JPEG recovered with its original path and creation time. See [../CONFIDENCE.md](../CONFIDENCE.md) and [../ACQUISITION.md](../ACQUISITION.md).

## When it goes wrong

**E01 import fails immediately.** The `ewf` extra is not installed. `recoverkit doctor` will confirm.

**No filesystem detected.** The image may be a partition rather than a whole disk, or vice versa, or it may be encrypted. Check the offset and check whether you are looking at ciphertext before assuming corruption.

**Carving runs for hours and finds nothing.** On an Android userdata image, this is FBE and the run was never going to work. Confirm the filesystem with `--dry-run` before the next attempt.

**Post-analysis hash mismatch on a static image.** Something wrote to the source. Investigate before relying on any of the output; RecoverKit does not write to `extraction/`, so the cause is external.

**Truncated archive.** A `tar` or `zip` that was interrupted during transfer imports partially and RecoverKit flags it as incomplete rather than failing silently. Expect gaps, and prefer re-transferring over analysing a partial tree.
