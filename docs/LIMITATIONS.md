# Limitations

Read this before opening an issue titled "it didn't find my photos". Most of what
follows is not a gap in RecoverKit. It is cryptography, flash storage physics, or
a deliberate design decision by Apple or Google, and no tool at any price changes
it.

This page exists because "recovery tool" is a product category full of software
that promises otherwise. Being straight about the boundaries is the point.

## Permanently impossible

### Raw carving on iOS

Every file on an iOS device is encrypted with its own key, wrapped by a class key,
on storage that is itself encrypted with a key fused into the SoC and never
exported. When a file is deleted its key material is discarded, so the blocks that
held it become indistinguishable from random noise.

There is no PhotoRec for iOS and there never will be. This is not a tooling
limitation waiting for someone to write the code — the data is gone in the
information-theoretic sense. Any product claiming to carve unallocated space on a
modern iPhone is either describing something else or lying.

### Anything after "Erase All Content and Settings"

That operation destroys the key in effaceable storage. The entire flash becomes
ciphertext with no key anywhere in the universe. Zero recovery, at any budget,
forever. The same applies to a factory reset on a modern Android device.

### Android before first unlock

File-Based Encryption has been mandatory since Android 10. Credential-encrypted
storage is only decrypted after the user unlocks the device for the first time
since boot. Before that (the BFU state) the keys are not in the keystore, and they
are hardware-bound and rate-limited by the TEE or StrongBox.

A phone that has rebooted and not been unlocked yields nothing. Not with root, not
with chip-off, not with a commercial tool. The passcode is not a formality here;
it is the only path to the keys.

### Carving a raw Android userdata image

A consequence of FBE that surprises people who have done PC forensics. An image
pulled via EDL, mtkclient or chip-off is AES-XTS ciphertext, and filenames are
encrypted too. Searching it for JPEG or MP4 magic bytes returns **literally zero
hits**, and metadata recovery yields base64-looking garbage for every name.

Carving on Android only works against a live decrypted mount, meaning a booted and
unlocked rooted device, or against shared storage. RecoverKit will analyse an
image someone else acquired; it cannot make an encrypted one yield what is not
there.

### Encrypted iOS backups without the password

The backup keybag's class keys are wrapped with PBKDF2 over the user's password.
No password means no data. There is no shortcut, no recovery mechanism, and
RecoverKit will not brute-force it. See [ACCEPTABLE_USE.md](../ACCEPTABLE_USE.md).

### WhatsApp crypt14 and crypt15 without the key

crypt12 and crypt14 need the 158-byte `key` file from the app's private directory,
which requires root. crypt15 uses AES-256-GCM with a key held either in
`encrypted_backup.key` or as the user's 64-digit key or 64-word mnemonic.

Without one of those, a `.crypt15` file is cryptographically infeasible to open.
This is the most common disappointed expectation in the entire project.

### Devices with no jailbreak, below the backup layer

checkm8 is a BootROM bug affecting A5 through A11 chips, meaning iPhone 4S through
iPhone X. Everything from the A12 (iPhone XS, 2018) onward is immune, permanently,
because the bug is in silicon that cannot be patched or re-exploited.

For any iPhone from 2018 onward the complete picture is: encrypted backup, plus
AFC access to the media directory. There is nothing below that, and there will not
be. Anyone offering more is selling either a fiction or an unpublished
zero-day.

## Practically very limited

### Deleted iMessages and SMS on iOS 12 and newer

Apple increased database cleanup frequency in iOS 11 and began forcing a VACUUM
after bulk deletions in iOS 12. That compaction destroys the freelist pages where
deleted rows would otherwise linger.

A published benchmark against a 169 MB Messages database holding 220,261 live
messages recovered **342 deleted messages** with the best commercial tool
available, and between zero and 56 with everything else. That is roughly 0.15%,
and it is the realistic ceiling.

This is why RecoverKit leads with row-id gap analysis for iOS messaging. Gaps
always survive, are always accurate, and tell you exactly how many messages were
deleted and roughly when, even when not one word of content can be recovered. It
is a smaller claim, honestly made.

Third-party messaging apps do much better, because Apple's compaction applies to
its own databases. WhatsApp in particular is far more productive.

### Anything past the trash retention window

Once the 30-day purge runs, the full-resolution original is gone. What can remain
is a thumbnail or a reduced-size derivative, a database tombstone proving the item
existed with its filename and dates, or a copy in a cloud account or an older
backup.

RecoverKit reports these honestly as `thumbnail_only`, `derivative_only` and
`tombstone_metadata_only` rather than presenting a 256-pixel thumbnail as a
recovered photograph. See [CONFIDENCE.md](CONFIDENCE.md).

### The TRIM window is minutes, not days

Every modern Android device with UFS or eMMC storage runs discard. Blocks freed
more than a few minutes ago have often been physically zeroed by the storage
controller, before any overwriting happens at the filesystem level.

This is the real reason recovery windows are short, and it is why acting quickly
matters more than any tool choice. If a photo was deleted an hour ago and it is
not in a trash bin, carving is a long shot.

### f2fs

Many modern Android devices use f2fs rather than ext4. Open-source forensic
support for f2fs is substantially weaker. Check the filesystem before promising
anyone a result.

Even on ext4, deletion zeroes the extent pointers in the inode, so Sleuth Kit
metadata recovery of deleted large files frequently fails and you fall back to
signature carving, which loses the filename and every timestamp.

### `adb backup` is effectively dead

Android 12 (API 31) excludes app data from `adb backup` output for any app
targeting API 31 or above, and the Play Store now requires targetSdk 34 or higher.
In practice every app is excluded. It also requires an on-device confirmation
dialog, so it cannot run unattended.

Do not build a workflow on it. RecoverKit does not.

### Anything in an app's private storage, without root

Without root you cannot read `/data/data/<package>/` unless that specific APK was
built with `android:debuggable="true"`, which is never true for a Play Store
build. That rules out WhatsApp's message database and its key file, Signal's
database, and every other app's private data.

`/data/system_ce/` is likewise off limits, so the full notification history
database is unavailable. Only `dumpsys notification --noredact` works, and it
covers recent notifications rather than history.

## Deliberately out of scope

These are not limitations, they are decisions. See [SECURITY.md](../SECURITY.md).

RecoverKit contains no exploits, does not root or jailbreak devices, does not
bypass lockscreens or FRP, does not brute-force passcodes or backup passwords, and
does not authenticate to cloud accounts on your behalf.

Raw image acquisition via EDL or mtkclient is out of tree. Under mandatory FBE
such an image yields ciphertext anyway, so the capability would be mostly
theatre. RecoverKit will analyse an externally acquired image; it will not build
the acquisition. Expect this to be requested repeatedly and refused consistently.

## Things that are true today but may not last

Stated separately because they are moving targets, not permanent facts.

**iOS notification retention.** Notification bodies stored by DuetExpertCenter
survived far longer than intended, which made them an unusually productive source
for recovering the text of deleted messages. This was CVE-2026-28950, fixed in
iOS 18.7.8 and 26.4.2. The parser remains valuable on unpatched devices, but
nothing should be architected around it as a permanent capability.

**Android notification history field numbers.** The protobuf has no published
schema and field numbers shift between Android versions. RecoverKit's failure mode
here is deliberately "unparsed, and reported as unparsed" rather than a best
guess, because a message body attributed to the wrong person is worse than a gap.

**Apple's compaction behaviour.** It has become more aggressive with each release
and there is no reason to expect that to stop. Yields quoted here are from
published testing at a point in time, not a guarantee.
