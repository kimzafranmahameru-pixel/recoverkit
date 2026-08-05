# Acquisition matrix

What you can get depends almost entirely on the state the device is in when you
start. This page maps device state to realistic outcome. It is the page to read
before promising anyone a result.

For why each "no" is a no, see [LIMITATIONS.md](LIMITATIONS.md). For how a
recovery method becomes a confidence tier, see [CONFIDENCE.md](CONFIDENCE.md).

## Device states

Three properties determine everything. Get them straight first, because most
disappointment comes from assuming the wrong one.

**BFU vs AFU.** Before First Unlock means the device has booted and nobody has
entered the passcode since. Credential-encrypted storage is sealed and the keys
are not in memory. After First Unlock means the passcode has been entered at least
once since boot, so the keys are live even if the screen is now locked. On
Android, BFU means nothing is recoverable. On iOS, BFU means no backup can be
taken at all.

**Trusted and unlocked.** iOS requires the device to be unlocked and to have
trusted this computer before any service will respond. Android requires USB
debugging to be enabled and the RSA fingerprint accepted. Neither is something
RecoverKit can arrange for you, and neither is something it will try to work
around.

**Root or jailbreak.** Already present, or not. RecoverKit uses root if it is
there and will not help you obtain it.

## iOS

| Device state | Access available | Realistically recoverable |
|---|---|---|
| Locked, BFU | None | Nothing |
| Unlocked, untrusted | None | Nothing until trust is established on the device |
| Unlocked, trusted, unencrypted backup | Backup + AFC | Photos, most app data, media directory. **Missing keychain, Health, call history, Safari history, Wi-Fi** |
| Unlocked, trusted, encrypted backup | Backup + AFC | Everything above, plus keychain, Health, call history, Safari. **This is the correct baseline** |
| A5–A11 with checkm8 jailbreak | Full filesystem | Everything above, plus Biome and notification streams, KnowledgeC, Spotlight indexes, all app containers, live WAL files |
| A12 and newer (2018+) | Backup + AFC only | Permanently. There is nothing below this layer |

Always take an **encrypted** backup. The difference is not marginal: an
unencrypted backup silently omits entire categories of data, and there is no
warning that it did so. If no backup password is set, RecoverKit refuses to set
one by default, because setting a backup password mutates the device and a
forgotten password permanently destroys the owner's ability to restore. It
requires an explicit flag and an interactive confirmation, and records the change
in the manifest.

The media directory at `/var/mobile/Media/PhotoData` is **not in the backup**. It
is pulled separately over AFC, and it holds the `.ithmb` thumbnail files that are
frequently the only surviving trace of a photo whose original has been purged. A
backup-only workflow misses this without saying so, which is why RecoverKit
always does both.

### iOS artifacts, by yield

| Artifact | What it gives you | Window |
|---|---|---|
| `Photos.sqlite` where `ZASSET.ZTRASHEDSTATE=1` | Full-resolution deleted photos and videos, intact | 30 days |
| `Syndication.photoslibrary` database | A second, separate photo library most tools never read | varies |
| `PhotoData/Thumbnails/*.ithmb` | Reduced-size copies of photos whose originals are gone | until cache rebuild |
| `sms.db` row-id gaps | Exact count and timing of deleted messages, no content | permanent |
| `sms.db` freelist and WAL | Deleted message content, at roughly 0.15% yield on iOS 12+ | until compaction |
| WhatsApp `ChatStorage.sqlite` + WAL | Deleted messages, and orphaned media whose rows are gone | until checkpoint |
| `.Trash` directories | Whole deleted files, unchanged | 30 days |
| `PLAssetDeletedRecord` tombstones | Proof an item existed, with filename and dates | long |
| DuetExpertCenter notification streams | Notification bodies outliving the messages | see LIMITATIONS |

## Android

| Device state | Access available | Realistically recoverable |
|---|---|---|
| Locked, BFU | None | **Nothing.** FBE keys are not in the keystore |
| Locked, AFU, no USB debugging | None | Nothing RecoverKit can reach |
| Unlocked, AFU, USB debugging, no root | Shared storage, MediaStore, dumpsys | Trashed media, vendor trash bins, recent notification text, cloud trash with the owner's own credentials |
| Unlocked, AFU, USB debugging, rooted | Everything above, plus `/data` | App databases with their WAL files, WhatsApp keys, full notification history, vendor trash databases, live-mount carving |
| Raw image from EDL / mtkclient / chip-off | Block device | **Nothing by carving.** FBE means ciphertext with encrypted filenames |

The non-root path is the one most people need, and it is better than its
reputation. Trashed media on Android is renamed **in place**, not moved:
`.trashed-<expiry_epoch>-<original_name>`, sitting in the same directory it always
was, readable by the shell user. That single fact is the highest-yield non-root
recovery available and it needs no special access at all.

### Android sources, by access level

| Source | Root needed | What it gives you | Window |
|---|---|---|---|
| `.trashed-*` files on shared storage | No | Full-resolution deleted media, intact | 30 days |
| `/storage/*/Android/.Trash/` | No | Vendor trash blobs | varies |
| MediaStore via `content query` | No | Metadata for trashed entries | 30 days |
| `dumpsys notification --noredact` | No | Unredacted text of recent notifications | recent only |
| Google Photos cloud trash | No, needs owner credentials | Full-resolution, from the account | 60 days backed up, 30 otherwise |
| Google Takeout archive | No, user downloads it | Account data. **Does not include trash** | link expires in 7 days |
| `msgstore.db` + `-wal` + `-shm` | **Yes** | WhatsApp deleted messages | until checkpoint |
| `/data/data/com.whatsapp/files/key` | **Yes** | crypt12/14 decryption key | n/a |
| `/data/system_ce/*/notification_history/` | **Yes** | Historical notification bodies, independent of any app database | days to weeks |
| Google Photos `local_trash.db` | **Yes** | Local trash index with original paths | 30 days |
| Samsung `trash.db`, Gallery `local.db` | **Yes** | Vendor trash index with original paths and expiry | 30 days |
| Live decrypted mount carving | **Yes** | Unallocated space, minus whatever TRIM already zeroed | minutes |

## Timing

Deleted data expires, and the windows differ by an order of magnitude. Run
`recoverkit triage` first: it is read-only, takes minutes, and tells you what is
still there and what expires soonest.

| Window | What it governs |
|---|---|
| Minutes | TRIM zeroing freed blocks on modern storage. The practical limit on carving |
| Until checkpoint | WAL frames holding pre-delete page images. Opening the database can end this |
| 30 days | Local trash on both platforms, both photo libraries on iOS |
| 60 days | Google Photos cloud trash for backed-up items |
| Days to months | SQLite freelist pages, depending entirely on device activity |
| Permanent | Row-id gaps and tombstone records. Metadata only, but always there |

The WAL window deserves emphasis because it is the one people destroy by accident.
Always pull `.db`, `-wal` and `-shm` together, and never open the database or let
SQLite checkpoint it. A checkpoint folds the WAL into the main database and
discards exactly the pre-delete page images you came for. RecoverKit opens
databases read-only through helpers that prevent this; a casual `sqlite3
msgstore.db` at a shell prompt does not.

## Choosing a path

Start with `recoverkit doctor` to see what tooling you have, then
`recoverkit triage` to see what is still recoverable and how long you have.

For photos deleted recently, the trash sweep is almost always the answer and needs
neither root nor a jailbreak. For messages on iOS, expect gap analysis rather than
content, and treat any recovered content as a bonus. For WhatsApp on Android,
root is the difference between a real result and nothing, and there is no way
around that. For anything already purged past its window, expect thumbnails,
tombstones, and cloud copies rather than originals.
