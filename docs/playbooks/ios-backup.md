# iOS: recovering from a backup

This playbook is for anyone working with an iPhone or iPad, whether that is your own device or one you have consent or a warrant to examine. You will end up with a case bundle containing recovered photos, thumbnails of photos whose originals are gone, WhatsApp content, and a defensible account of what was deleted from Messages even when the message text itself is unrecoverable.

There are two ways in. Either you point RecoverKit at a MobileSync backup that already exists on a computer, or you have the device in hand and acquire a fresh one. The analysis that follows is identical; only the acquisition step differs.

## Time-critical

**Photos deleted from an iPhone sit in "Recently Deleted" for 30 days and are then purged.** Inside that window you get the full-resolution original. Outside it you are usually looking at a thumbnail, if anything at all. If the deletion was recent, acquire the backup now and analyse later. The backup freezes the evidence; deliberating does not.

The same urgency applies to a device that is still in daily use. Every photo taken, every message received, every app update chips away at what is still recoverable.

## Before you start

Read [../../ACCEPTABLE_USE.md](../../ACCEPTABLE_USE.md) if the device is not yours. Every RecoverKit command requires `--authorization` and will refuse to run without it. Use `owner-self` when it is your own device, `consent:<name>` when someone has agreed to the examination, `warrant:<ref>` when you are operating under legal authority. The value you pass is written into `manifest.json` and stays there.

Check your environment first:

```
recoverkit doctor --authorization owner-self
```

This tells you whether `pymobiledevice3` is on your PATH, whether the device is visible, and whether the Python extras you need are installed. RecoverKit does not bundle `pymobiledevice3`. It is GPL-3.0 and RecoverKit is Apache-2.0, so it is invoked as a subprocess rather than imported. You install it yourself; `doctor` will tell you if it is missing.

## Where backups live

| Platform | Path |
|---|---|
| macOS | `~/Library/Application Support/MobileSync/Backup/<UDID>` |
| Windows | `%APPDATA%\Apple Computer\MobileSync\Backup\<UDID>` |

Each `<UDID>` directory is one device. If there are several and you are not sure which is which, run `recoverkit triage` against the parent directory; it reads the plaintext `Info.plist` from each and prints the device name, model, iOS version and backup date without decrypting anything.

## The encrypted backup requirement

**An unencrypted backup is close to useless for recovery work.** Apple deliberately omits the most valuable material from it: the keychain, Health data, call history, Safari history and saved Wi-Fi networks are all absent unless the backup is encrypted. This is not a RecoverKit limitation and there is no flag that works around it. If you have an unencrypted backup and nothing else, you can still recover photos and app containers, but you should know going in that entire categories of evidence are simply not in the file you are holding.

If the device has no backup password set, RecoverKit will **not** set one for you by default, and this is a deliberate refusal rather than a missing feature. Setting a backup password mutates the device. Worse, if the password is later forgotten, the owner permanently loses the ability to restore from any backup made with it. That is a real and irreversible harm to inflict on someone in the course of trying to help them.

If you have decided that the trade is worth it, you must say so explicitly:

```
recoverkit ios acquire --authorization owner-self --set-backup-password --out ./case-001
```

RecoverKit will prompt for interactive confirmation, will not accept the flag in a non-interactive session, and records the fact that it changed the device configuration in `manifest.json`. Write the password down somewhere the owner will still have it in five years. This is the single most common way a well-intentioned recovery attempt causes lasting damage.

## Acquiring a fresh backup

With the device connected, unlocked, and trusted:

```
recoverkit ios acquire --authorization consent:jordan --out ./case-001
```

The device must be unlocked and must have accepted the "Trust This Computer" prompt. If it has not, the pairing record does not exist and nothing will work. Unlock the device, unplug and replug, and tap Trust.

Acquisition pulls two things that a plain iTunes or Finder backup does not give you as a unit: the MobileSync backup itself, and the AFC-reachable media directory discussed below. Both land under `extraction/` in the case bundle, which RecoverKit treats as read-only from that point onward.

## Importing a backup that already exists

```
recoverkit ios import ~/Library/Application\ Support/MobileSync/Backup/<UDID> \
  --authorization owner-self --password --out ./case-001
```

`--password` prompts interactively rather than taking the password on the command line, which keeps it out of your shell history and out of the process table.

Add `--dry-run` first if you want an inventory of what the backup contains before committing to a full extraction. On a large backup the full run takes a while, and knowing in advance that the WhatsApp app group is absent saves you the wait.

## What is inside a backup

A modern MobileSync backup is not a filesystem tree. It is a flat content-addressed store with a SQLite index.

| Item | Contents |
|---|---|
| `Info.plist` | Device metadata: name, model, iOS version, phone number. Plaintext even in an encrypted backup |
| `Status.plist` | Backup state and completion flag |
| `Manifest.plist` | `BackupKeybag`, `IsEncrypted`, `ManifestKey` |
| `Manifest.db` | SQLite index. The `Files` table holds `fileID`, `domain`, `relativePath`, `flags` and a file blob |
| `00/` .. `ff/` | The files themselves, in 2-hex-character fanout directories |

Each stored file is named `SHA1(domain + '-' + relativePath)`, which is why a backup directory looks like an undifferentiated pile of hex filenames. `Manifest.db` is the only thing that maps those names back to meaning, and in an encrypted backup `Manifest.db` is itself encrypted.

## How decryption actually works

It is worth understanding the chain, because it explains why a forgotten password is genuinely fatal.

The user's password goes through PBKDF2. Since iOS 10.2 this is a double round: SHA256 first, then SHA1. The result unwraps the `BackupKeybag`, which yields per-protection-class keys. The `ManifestKey` from `Manifest.plist` decrypts `Manifest.db` under AES-CBC. Only then can you read the `Files` table. Each row's file blob is an NSKeyedArchiver bplist holding the wrapped per-file key and that file's protection class, and each file is AES-CBC decrypted with the key you unwrap from its own row.

There is no shortcut anywhere in that chain. No password means no data. RecoverKit does not brute-force backup passwords and will not gain the ability to; see [../../ACCEPTABLE_USE.md](../../ACCEPTABLE_USE.md) for why that boundary exists. If the owner cannot remember the password, the honest answer is that this backup is not recoverable and you should look for an older one.

## The thing a backup-only workflow silently misses

`/var/mobile/Media/PhotoData` **is not in the backup.** It is reachable over AFC from a trusted device, separately, and RecoverKit's `ios acquire` pulls it as part of the same run. It contains `Thumbnails/*.ithmb`, and those thumbnails are frequently the only surviving trace of a photo whose full-resolution original was purged months ago.

This matters more than it sounds. A tool that only reads a MobileSync backup will report "not found" for a photo whose thumbnail is sitting on the device, and will do so without telling you that it never looked. If you are importing a backup rather than acquiring from a live device, you are working with this blind spot, and RecoverKit will say so in the report rather than quietly omitting it.

## What is worth looking at, in order

RecoverKit works through these automatically. The ordering reflects yield, not effort.

**`Photos.sqlite`, rows where `ZASSET.ZTRASHEDSTATE = 1`.** This is Recently Deleted. Inside the 30-day window these are full-resolution originals with intact metadata. This is by a wide margin the highest-value artifact on an iOS device and the reason the time-critical warning is at the top of this page.

**The Syndication library.** There is a second, separate photo library at `Syndication.photoslibrary/database/Photos.sqlite` holding media received through Messages and shared albums. Most tools never read it. It routinely contains images the user believes are gone because they deleted them from the main library.

**`.ithmb` thumbnails.** Low resolution, but they establish that an image existed, when, and roughly what it depicted. For a photo deleted a year ago this is usually the whole recovery.

**`sms.db` ROWID-gap analysis.** See the reality check below. This is negative evidence rather than content, and it is the reliable messaging deliverable on modern iOS.

**WhatsApp `ChatStorage.sqlite` plus its `-wal`, and orphaned media.** The WhatsApp app group is inside an encrypted backup. This is often the richest messaging source on the device by an order of magnitude. See [whatsapp.md](whatsapp.md) for the detail.

**`.Trash` directories.** Various apps keep their own, with their own retention rules and no user-visible indication that they exist.

## Reality check on Messages

You should set expectations about iMessage and SMS before anyone gets their hopes up.

Apple has forced a VACUUM on `sms.db` since iOS 12. VACUUM rewrites the database file and discards the freelist, which is precisely where deleted rows would otherwise linger. The published benchmark is stark: a freelist recovery run against a 220,261-message database recovered 342 messages. That is roughly 0.15%.

So do not promise anyone their deleted texts. What you can reliably deliver is ROWID-gap analysis: `sms.db` uses monotonically increasing ROWIDs, and gaps in that sequence are deletions. RecoverKit reports how many messages were deleted, and bounds when, by interpolating against the timestamps of the surviving rows on either side of each gap. "Fourteen messages were deleted from this conversation between 14:02 and 14:31 on 3 June" is a defensible finding even when the content is unrecoverable. It is frequently the finding that matters.

Third-party messaging apps do not get the VACUUM treatment. WhatsApp, Signal and Telegram databases retain freelist content normally, which is why the WhatsApp playbook has a much more optimistic tone than this section.

## Devices with no jailbreak, which is most of them

Every device with an A12 chip or newer, meaning iPhone XS and everything since 2018, has no public jailbreak and will not get one. The checkm8 exploit that underpins most modern iOS forensic access is a BootROM bug, and BootROM is mask ROM that cannot be patched in the field, which is why checkm8 is permanent for the devices it affects and irrelevant for the ones it does not. It covers A5 through A11 and nothing else.

For an A12-or-newer device, the encrypted backup plus AFC media is the complete story. There is no filesystem-level acquisition, no keychain dump beyond what the backup carries, and no commercial tool that changes this for a price you would pay. Anyone who tells you otherwise is selling something. The full picture is in [../LIMITATIONS.md](../LIMITATIONS.md).

## Producing the report

```
recoverkit report --authorization owner-self --out ./case-001
```

The case bundle contains `extraction/` (the untouched source), `recovered/` (every recovered item, content-addressed by SHA256), `ledger.db` (the per-item provenance chain), `report.html` and `manifest.json`. Each recovered item carries a confidence tier explaining how strongly the evidence supports the claim being made about it; see [../CONFIDENCE.md](../CONFIDENCE.md) for what the tiers mean and why a photo recovered from Recently Deleted is not the same kind of claim as a fragment carved from a freelist page.

Filter by date with `--since` and `--until` when you only care about a window, and by conversation with `--thread`.

## When it goes wrong

**"Device not found" or a hang during acquisition.** The device must be unlocked, and it must have trusted this computer. A locked device presents a pairing record that AFC cannot use. Unlock it, replug, accept the Trust prompt.

**`pymobiledevice3` not found.** RecoverKit does not ship it. Install it separately; `recoverkit doctor` prints the exact command for your environment.

**Wrong backup password.** You get a specific failure at the keybag unwrap step, not a vague parse error. If you see it, the password is wrong. There is nothing to tune and retrying will not help. This failure is distinguishable from a corrupt backup, and RecoverKit says which one it is.

**Partial or missing `Status.plist`.** A backup that was interrupted, or one that is still being written while you copy it, produces an incomplete `Status.plist`. RecoverKit will flag the backup as partial and continue, but expect gaps. If the device is still in hand, take a fresh backup rather than fighting a truncated one.

**Backup present but tiny.** Check `Info.plist` for the device name and date. A 400 MB backup from a phone with 60 GB used is almost always an unencrypted backup with app data excluded, or a backup that was aborted early.
