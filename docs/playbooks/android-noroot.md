# Android without root

This playbook is for the largest group of people who come to a recovery tool: an ordinary Android phone, no root, USB debugging is the most invasive thing anyone is willing to do to it. You will end up with a case bundle containing recovered photos and videos from the local trash, vendor trash blobs, unredacted recent notification text, and whatever the owner's own cloud trash still holds.

This gets meaningfully less than a rooted device does, and this page says exactly where the line falls. It is also, in practice, the path that recovers most people's photos, because the most common real-world scenario is "I deleted it last week" and last week's deletions are still sitting on disk under a different filename.

## Time-critical

**Two clocks are running and neither of them stops for you.**

Local trashed media expires 30 days after deletion. On expiry the file is unlinked for real.

More urgently: TRIM zeroes freed blocks within minutes on modern UFS storage. Once a file is genuinely unlinked and TRIM has run, the blocks are physically zero and no tool at any price recovers them. This is why "I'll get to it next weekend" is a materially worse plan than it sounds. If the deletion has already passed the 30-day mark, the trash sweep will find nothing and carving will find nothing, and that is the whole answer.

Cloud trash has its own clocks, covered below.

## Before you start

Read [../../ACCEPTABLE_USE.md](../../ACCEPTABLE_USE.md) if the device is not yours. Every command needs `--authorization`, and the value is recorded permanently in `manifest.json`.

On the device: enable Developer Options (tap the build number seven times in About Phone), enable USB debugging, connect the cable, and accept the RSA fingerprint prompt when it appears. The prompt only appears when the device is unlocked. If you never see it, unlock the phone and replug.

Then check the environment:

```
recoverkit doctor --authorization owner-self
```

One practical note that bites people: use `adb exec-out` rather than `adb shell` whenever you are moving a binary stream. `adb shell` allocates a pty, and the pty helpfully translates newlines, which corrupts every JPEG and every SQLite file it touches. RecoverKit does this correctly internally, but if you are poking around by hand alongside it, this is the mistake you are about to make.

## Do not build anything on `adb backup`

`adb backup` is effectively dead and you should not plan a workflow around it. Android 12, API level 31, excludes app data from `adb backup` for any app targeting API 31 or higher. The Play Store now requires `targetSdk >= 34` for updates, so essentially every app on a current phone is excluded. On top of that it needs an on-device confirmation dialog that a lot of devices no longer render correctly.

You will find plenty of guides that still recommend it. They were written before 2021.

## The best non-root win: trashed media

This is the single most productive thing you can do without root, and it works because of an implementation detail that is genuinely fortunate.

When Android's MediaStore trashes a media file, **it renames the file in place.** It does not move it, and it does not touch the contents. The file stays in `/sdcard/DCIM`, `/sdcard/Pictures`, or wherever it was, under a new name:

```
.trashed-<expiry_epoch_seconds>-<original_name>
```

For example, `.trashed-1753080431-IMG_20250621_154512.jpg`. The leading dot hides it from gallery apps and from most file managers, which is why the owner believes it is gone. The epoch timestamp in the name is the `DATE_EXPIRES` value, 30 days after deletion, and it is the precise moment the file will actually be unlinked.

Files that are mid-write use the `.pending-` prefix under the same scheme.

The shell UID can list and pull these directly. No root required, no permissions dialog, nothing mutated on the device.

```
recoverkit android trash --authorization owner-self --out ./case-001
```

Add `--dry-run` to inventory what is there before pulling. The original filename and the exact expiry are both recoverable from the name alone, so RecoverKit restores the real filename in `recovered/` and records the expiry in the ledger.

## Other things reachable without root

**Vendor trash blobs.** Several manufacturers keep their own trash area at `/storage/*/Android/.Trash/`, with retention rules that do not necessarily match the 30-day MediaStore default. Worth sweeping because it is free.

**MediaStore metadata**, which gives you rows for files whose bytes may or may not still exist:

```
adb shell content query --uri content://media/external/file \
  --projection _id:_data:is_trashed:date_expires:mime_type:date_added
```

One important caveat, and it is the reason RecoverKit does not treat this as the authoritative trash enumerator: MediaProvider filters out `is_trashed=1` rows by default unless the caller passes `QUERY_ARG_MATCH_TRASHED` in the query bundle, and the `content` CLI has no clean way to pass a bundle argument. So this query will often show you *fewer* trashed rows than actually exist. Use it for context and cross-referencing, never as your only source of truth about what is in the trash. The filesystem sweep for `.trashed-` names is the reliable enumerator.

**Notification history, unredacted.** This one is underrated:

```
adb shell dumpsys notification --noredact
```

This prints recent notification content including full message bodies. Because a notification is captured at delivery time and lives outside the originating app's database, **the text survives the deletion of the message it announced.** If someone sent a WhatsApp message and then deleted it for everyone, the notification text is frequently still here. It only covers recent notifications, since the full history database is in credential-encrypted storage that shell cannot read, but "recent" is exactly the window that matters for a fresh deletion.

**Cloud trash, using the owner's own credentials.** Google Photos and Google Drive both keep a trash the owner can browse and restore from in a browser they are already signed into. RecoverKit does not authenticate to Google on anyone's behalf and never will; a forensic tool that asks for cloud passwords is phishing-shaped regardless of intent. What it does is import an archive the owner has already downloaded.

**Google Takeout archives**, same principle: the owner exports, RecoverKit imports.

| Source | Retention |
|---|---|
| Google Photos trash, backed-up items | 60 days |
| Google Photos trash, items never backed up | 30 days |
| Takeout export download link | 7 days from generation |

Note that **Takeout does not export trash.** If the goal is deleted items, Takeout is the wrong instrument; use the Photos trash directly while the window is open.

## What you cannot reach without root

Stated plainly, because half-truths here waste people's time.

**Any app's private storage under `/data/data/<pkg>/`.** This includes WhatsApp's `msgstore.db` and its `key` file. There is exactly one exception: an APK built with `android:debuggable="true"` exposes its private directory to `adb`. No Play Store build is ever debuggable. If you are examining an app someone sideloaded from a debug build, try it; otherwise do not.

**`/data/system_ce/*`**, which means the full notification history database is off limits. You get `dumpsys notification --noredact` for recent notifications and nothing more.

**Any block-level access to `/data`.** No imaging, no carving of unallocated space, no orphan inode recovery. Everything in this playbook is file-level access to shared storage.

**Anything already purged from the trash bins.** Once the 30 days elapse and the file is unlinked, non-root has no path to the blocks, and TRIM has probably zeroed them anyway.

If you need any of the above, [android-root.md](android-root.md) describes what root adds and [../LIMITATIONS.md](../LIMITATIONS.md) explains which of those things remain impossible even with it. RecoverKit does not root devices and does not help you root one; see [../../SECURITY.md](../../SECURITY.md) for why that boundary is permanent.

## A working sequence

```
recoverkit doctor --authorization owner-self
recoverkit triage --authorization owner-self --out ./case-001
recoverkit android trash --authorization owner-self --out ./case-001
recoverkit android acquire --authorization owner-self --out ./case-001
recoverkit report --authorization owner-self --out ./case-001
```

`triage` gives you a fast picture of what is present before you commit to a full acquisition: how many trashed files, how far back they go, whether a vendor trash exists, which messaging apps are installed. On a phone where nothing is left, triage tells you in under a minute rather than after an hour of pulling.

`android acquire` does the broader sweep including notifications, vendor trash and MediaStore metadata. Narrow it with `--since` and `--until` if you know the window.

Everything lands in the case bundle: `extraction/` holds the untouched pulled data, `recovered/` holds recovered content addressed by SHA256, `ledger.db` records how each item was found, and `report.html` and `manifest.json` are the human and machine summaries. Each item carries a confidence tier; see [../CONFIDENCE.md](../CONFIDENCE.md).

## When it goes wrong

**No RSA prompt on the device.** The device must be unlocked when you plug in. Also check that the cable carries data; a surprising number of charging cables do not.

**`device unauthorized`.** The prompt was dismissed or the host key changed. Revoke USB debugging authorisations in Developer Options and reconnect.

**Trash sweep finds nothing.** Either the deletions are older than 30 days, or the app that deleted them bypassed MediaStore trash entirely and did a hard delete. Some third-party gallery and cleaner apps do exactly that, and there is no recovery path from it without root. Check `dumpsys notification --noredact` and cloud trash before concluding the data is gone.

**Files pulled but corrupt.** Almost always the `adb shell` pty newline problem. Re-pull with `adb exec-out`.

**Multiple devices attached.** `adb` will refuse to guess. Detach the others or pass the serial through.
