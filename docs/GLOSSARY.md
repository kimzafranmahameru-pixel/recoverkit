# Glossary

Plain-language definitions of the terms used throughout this documentation. If
you are recovering your own photos rather than doing forensic work for a living,
read this first — the rest of the docs assume these words.

## Device state

**AFU — After First Unlock.** The device has been unlocked at least once since it
last booted. The encryption keys are live in memory even if the screen is locked
again now. This is the state you need for anything to be recoverable.

**BFU — Before First Unlock.** The device has booted and nobody has entered the
passcode since. The keys are not in memory and are protected by hardware that
rate-limits guessing. Nothing is recoverable in this state, at any price. If a
phone has just restarted, unlock it before doing anything else.

**Trusted.** An iPhone will not talk to a computer until someone has tapped
"Trust This Computer" on the device itself while it was unlocked. There is no way
around this and RecoverKit will not try.

**Rooted / jailbroken.** Administrative access to the operating system, obtained
by the owner beforehand. It substantially increases what is reachable. RecoverKit
uses it when present and will not help you obtain it.

## Storage and encryption

**FBE — File-Based Encryption.** Android's scheme since version 10, where each
file gets its own encryption key rather than the whole disk sharing one. The
practical consequence: a raw copy of the storage chip is unreadable noise, and
even the filenames are encrypted.

**Effaceable storage.** A small area on iOS devices holding the master key.
"Erase All Content and Settings" destroys it, which instantly turns the entire
device into ciphertext nobody can decrypt. This is why a wiped iPhone is
genuinely unrecoverable rather than merely difficult.

**TRIM.** A command modern storage uses to physically erase blocks shortly after
a file is deleted, so writing to them later is faster. It also means the data is
often gone within minutes rather than lingering until overwritten. It is the main
reason recovery windows are short.

**Unallocated space.** Parts of the storage not currently holding a live file.
Deleted data may survive here until it is reused or TRIMmed.

## Recovery techniques

**Carving.** Searching raw storage for the recognisable start and end of a file —
the distinctive bytes at the beginning of every JPEG, for instance — and
extracting whatever lies between. It recovers content but not identity: a carved
photo comes back with no filename and no timestamps, because those lived in
filesystem structures that are gone.

**Freelist.** SQLite's list of database pages that are no longer in use. When
rows are deleted the page is often just unlinked rather than erased, so the old
content sits in the freelist until something reuses the page. This is where
deleted messages are found.

**WAL — Write-Ahead Log.** A file alongside a SQLite database (`something.db-wal`)
holding recent changes before they are folded into the main file. It contains
"before" images of pages, which makes it the cleanest source of deleted records —
and the most fragile.

**Checkpoint.** The operation that folds the WAL into the main database and
discards it. A checkpoint permanently destroys the deleted-record evidence in the
WAL, which is why databases must always be copied together with their `-wal` and
`-shm` files, and never simply opened.

**Tombstone.** A record an app keeps to remember that something was deleted,
typically holding the filename and dates but no content. It proves an item
existed without recovering it.

**Negative evidence.** Proving something was deleted without recovering it.
RecoverKit does this by looking for gaps in the sequential numbers databases
assign to rows: if the numbers jump from 4,100 to 5,512, then 1,412 records were
removed. It is arithmetic, so it is exact, and it works even when the content is
irrecoverable.

## Files and formats

**AFC — Apple File Conduit.** The service that lets a computer read the media
folder of an iPhone. It reaches things a backup does not, notably the thumbnail
caches.

**Backup keybag.** The encrypted bundle inside an iOS backup holding the keys
that unlock its files. Opened with the backup password, and by nothing else.

**`.ithmb`.** iOS thumbnail cache files. Frequently the only surviving trace of a
photo whose original was purged, which is why a small, low-resolution result is
sometimes the honest best answer.

**crypt12 / crypt14 / crypt15.** WhatsApp's backup formats. crypt15 is
end-to-end encrypted and requires the user's own 64-digit key or recovery phrase.
Without the key, none of them can be opened by anyone.

**E01.** A forensic image container that stores a copy of a device's storage
along with checksums. RecoverKit reads them.

**MediaStore.** Android's index of media files. It also runs the trash: deleted
photos are renamed in place with an expiry timestamp in the filename rather than
being erased, which is the single most useful fact in non-root Android recovery.

## Practice

**Acquisition.** Getting the data off the device and into a case bundle. The only
stage that touches hardware.

**Case bundle.** The output directory: the untouched source, the recovered
content, a database of findings, an HTML report, and a manifest recording
everything about the run.

**Chain of custody.** The documented history of who handled evidence and when.
Software cannot provide this. RecoverKit's manifest is an input to one, not a
substitute for it.

**Write blocker.** Hardware that physically prevents writing to a storage device.
RecoverKit opens sources read-only and proves it by hashing, which is a claim
about this tool and not about the rest of your setup. For work that has to hold
up, use both.

**DFIR.** Digital Forensics and Incident Response. The professional field this
tooling comes from.

**Data owner vs device owner.** The person whose personal data is on a phone is
not always the person who owns the phone. Recovering a conversation always
involves at least one person who was never asked. See
[../ACCEPTABLE_USE.md](../ACCEPTABLE_USE.md).
