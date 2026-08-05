# Android with root

This playbook is for a device that already has working root, whether that is your own daily driver with Magisk on it or a consented examination of a device someone else rooted. You will end up with a case bundle containing app private databases with their write-ahead logs intact, the full notification history, vendor trash databases, and, if the filesystem cooperates, carved content from unallocated space.

Root is where Android recovery gets genuinely good, because the private data directories that hold every messaging app's database become readable. It is also where the most damage gets done by well-meaning people, so the operational rules below are not stylistic preferences.

## RecoverKit does not root your device

It uses root if root is already present. It does not obtain root, does not bundle an exploit, does not recommend one, and will not gain the ability to. This is a permanent scope boundary rather than a roadmap item, and the reasoning is in [../../SECURITY.md](../../SECURITY.md).

The same boundary covers raw image acquisition through EDL, mtkclient, or chip-off. RecoverKit does not perform those acquisitions. It will happily **analyse** an image someone else acquired; see [image-import.md](image-import.md).

## Time-critical

The clocks from the non-root path still apply and root does not pause them. Local trashed media expires 30 days after deletion. Google Photos trash expires at 60 days for backed-up items and 30 for the rest. TRIM zeroes freed blocks within minutes on UFS storage.

Root adds one clock of its own that is faster than all of them: **the write-ahead log.** A `-wal` file holds pre-delete images of database pages, which is exactly where deleted messages survive, and it is discarded on the next checkpoint. Checkpoints happen when the app runs. Every minute WhatsApp spends in the foreground is a minute the WAL might get rolled into the main database and the deleted rows lost. If deleted messages are what you are after, pull the databases first and do everything else second.

## Verify you actually have root

Before planning around it:

```
adb shell su -c id
```

You want `uid=0(root)`. If you get `su: not found`, there is no root. If the command hangs, there is probably a Magisk prompt waiting on the device screen; unlock it and grant the request.

There are two shapes of root and the difference matters:

**Magisk-style `su`** on a stock userdebug or user build. SELinux is usually still enforcing. You get uid 0, but SELinux policy can still deny specific reads, and you may see permission errors on paths that root "should" be able to read. Magisk generally patches around this well enough for the paths in this playbook.

**A permissive-SELinux userdebug build**, where policy is not enforced at all. Everything works, but you are on a build that is not what the user normally runs, which means the state you are examining may not be the state you think it is if the device was reflashed to get there. Reflashing to gain root destroys data. If someone is proposing it as a recovery step, they have the causality backwards.

RecoverKit's `doctor` checks for both and reports which one it found.

```
recoverkit doctor --authorization owner-self
```

## The one rule that matters most

**Always pull `.db`, `-wal` and `-shm` together, and never open the database or let anything checkpoint it.**

Here is why. SQLite in WAL mode does not write changes into the main database file immediately. It appends them to the `-wal` file, and the main file keeps the older page images until a checkpoint folds the WAL contents in. When a row is deleted, the WAL ends up holding the pre-delete image of the affected pages. That pre-delete image is the deleted message. It is the whole reason WAL recovery works.

A checkpoint destroys it. And a checkpoint is triggered by almost anything: opening the database in `sqlite3` to "just have a look", letting a viewer tool auto-connect, copying only the `.db` and letting SQLite decide the WAL is missing and the file needs recovery. Opening the database read-only is not sufficient protection, because SQLite may still checkpoint on close.

So: pull all three files, treat them as an immutable set, and let RecoverKit read them from `extraction/`, which it mounts read-only. If you want to inspect them by hand, copy them out of `extraction/` first and inspect the copy.

```
recoverkit android acquire --authorization consent:jordan --out ./case-001
```

RecoverKit pulls the triple for every database it touches, hashes each file on arrival, and records the hashes in `manifest.json` so you can show later that you did not alter them.

## What root gives you

**WhatsApp.** `/data/data/com.whatsapp/databases/msgstore.db` plus `-wal` and `-shm`, and the key material at `/data/data/com.whatsapp/files/key` and `/data/data/com.whatsapp/files/encrypted_backup.key`. This is the single largest recovery source on most phones. The detail is in [whatsapp.md](whatsapp.md).

**Notification history.** `/data/system_ce/<userid>/notification_history/history/*`, stored as protobuf. This is where deleted WhatsApp message text most often survives, because the notification was captured at delivery and is completely independent of the app's own database. A message deleted for everyone leaves no text in `msgstore.db` and full text here. Without root you only get `dumpsys notification --noredact` for recent items; with root you get the whole history database.

**Google Photos local trash.** `local_trash.db`, whose `local` table carries `deleted_time`, `local_path`, `content_uri` and `trash_file_name`. This maps trash entries back to their original locations and deletion times, which is what turns a pile of recovered JPEGs into a timeline.

**Samsung trash providers**, on Samsung devices. `com.samsung.android.providers.trash/databases/trash.db` has a `trashes` table with `_data`, `original_path`, `date_deleted` and `date_expires`. Samsung Gallery keeps its own at `com.sec.android.gallery3d/databases/local.db`, `trash` table. Between them you get original paths and precise expiry for Samsung's separate trash implementation, which does not always agree with MediaStore's.

**Block-level access to `/data`**, which in principle enables carving unallocated space, orphan inode recovery and slack space analysis. Read the next section before getting excited about that.

## File-Based Encryption, and why carving usually returns nothing

This is the part that surprises people, so it is worth being precise.

File-Based Encryption has been mandatory since Android 10. Every file in `/data` is encrypted individually with AES-XTS, and filenames are encrypted too. The practical consequences:

**A raw `userdata` image pulled via EDL, mtkclient or chip-off is ciphertext.** Carving it for JPEG or MP4 magic bytes returns literally zero hits, not "a few", not "some fragments". The magic bytes are not there because the plaintext is not there. Anyone showing you carved photos from an encrypted userdata image acquired those photos some other way.

**Carving only works against a live decrypted mount.** That means a booted, unlocked, rooted device where the kernel is transparently decrypting on read, or it means shared storage which has weaker protection. If you are carving, you are carving through a live mount, and that is what RecoverKit does when you point it at a rooted running device.

**Before First Unlock, nothing is recoverable at any budget.** A device that has been powered on but never unlocked since boot has no credential-encrypted keys in the keystore. There is no key in memory to steal and no way to derive one. This is not a tooling gap and no commercial product changes it. See [../LIMITATIONS.md](../LIMITATIONS.md).

## Filesystem realities before you promise anything

Even on a decrypted live mount, deleted-file recovery is worse on Android than the ext4 literature suggests.

**ext4 zeroes extent pointers on unlink.** The inode survives the delete but the pointers to where the data actually lived are wiped, so Sleuth Kit metadata-based recovery of deleted large files frequently fails outright. You fall back to signature carving, which finds the bytes but loses the filename, the path and every timestamp. A carved photo with no metadata is worth much less as evidence than the same photo recovered with its original name and creation time, and [../CONFIDENCE.md](../CONFIDENCE.md) tiers it accordingly.

**Many modern devices use f2fs rather than ext4.** Open-source forensic support for f2fs is substantially weaker: Sleuth Kit's coverage is limited and the log-structured layout makes deleted-data reasoning harder than on ext4. Check the filesystem before telling anyone what you expect to find.

RecoverKit reports the detected filesystem during `triage` and adjusts what it claims accordingly. If you see f2fs, lower your expectations for anything beyond file-level artifacts.

## A working sequence

```
recoverkit doctor --authorization owner-self
recoverkit triage --authorization owner-self --out ./case-001
recoverkit android acquire --authorization owner-self --out ./case-001
recoverkit whatsapp --authorization owner-self --out ./case-001
recoverkit report --authorization owner-self --out ./case-001
```

Run `android trash` as well if you want the non-root sweep in the same bundle; it costs nothing and the `.trashed-` filesystem sweep catches things the trash databases sometimes miss. Everything from [android-noroot.md](android-noroot.md) still applies on a rooted device.

Narrow with `--since` and `--until` for a known window, `--thread` for a single conversation. Use `--dry-run` first on a device with a lot of data to see what will be pulled before committing to it.

The case bundle contains `extraction/` (read-only source), `recovered/` (content-addressed by SHA256), `ledger.db`, `report.html` and `manifest.json`.

## When it goes wrong

**`su: not found` or the command hangs.** No root, or a Magisk grant prompt is waiting on the device screen. Unlock and look.

**Permission denied on `/data/data/...` despite uid 0.** SELinux is enforcing and policy is denying the read. Check `adb shell getenforce`. Magisk usually handles this; a partially-configured root may not.

**Database opens but the deleted rows are gone.** Something checkpointed the WAL. Once that has happened it cannot be undone. This is the failure mode the rule above exists to prevent, and it is unrecoverable, which is why it is worth being paranoid about.

**Carving returns zero results on a raw image.** Almost certainly FBE. Confirm what you are looking at before spending hours on it; an encrypted userdata image will never yield carved media.

**`triage` reports f2fs.** Expect file-level artifacts to work normally and everything below the filesystem to be unreliable. Adjust what you tell the person waiting on the result.
