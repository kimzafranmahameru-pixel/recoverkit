# WhatsApp

This playbook is for anyone trying to recover deleted WhatsApp messages or media, on either platform, whether from their own phone or a device they have consent or authority to examine. You will end up with a case bundle where each recovered message is assembled from every independent trace that survived, with a confidence tier reflecting how many of those traces agree.

WhatsApp is the highest-yield messaging target on both platforms, for a slightly grim reason: unlike Apple's own Messages app, WhatsApp's database is not aggressively compacted on delete, so deleted rows linger. On Android with root the yield is often very good. On iOS the app group is included in an encrypted backup, which means you do not need a jailbreak to get at it.

## Time-critical

**The write-ahead log is the fastest clock in this document.** Deleted message content survives in uncheckpointed WAL frames, and a checkpoint destroys it permanently. Checkpoints happen when WhatsApp runs. If the deletion was recent and the phone is still in use, every additional hour is a real reduction in what you will recover.

Freelist pages last longer but not indefinitely: days on a busy account, months on a quiet one, and once a freelist page is reused for new data the old content is overwritten.

Android notification history and iOS Recently Deleted media both have their own retention windows, covered below.

## Where the data lives

**iOS.** `/var/mobile/Containers/Shared/AppGroup/<GUID>/ChatStorage.sqlite`, with its `-wal` and `-shm`, alongside `CallHistory.sqlite` and `ContactsV2.sqlite`. The app group **is** included in an encrypted iOS backup, so no jailbreak is required. This matters a great deal given that no device from iPhone XS onward has a jailbreak or will get one. Follow [ios-backup.md](ios-backup.md) to get the backup, and note that the backup must be encrypted or the app group is not fully present.

**Android.** `/data/data/com.whatsapp/databases/msgstore.db` plus `-wal` and `-shm`, contacts in `wa.db`, and key material in `/data/data/com.whatsapp/files/`. All of this is inside the app's private directory, which means **root is required.** There is no non-root path to `msgstore.db` on a Play Store build; see [android-noroot.md](android-noroot.md) for what remains reachable without it, which is more than nothing but does not include the message database.

**Media** lives at `/sdcard/Android/media/com.whatsapp/WhatsApp/Media/...` since scoped storage. It used to be at `/sdcard/WhatsApp`, and plenty of documentation still says so. Media is readable without root either way, which is why orphaned media is such a useful non-root signal.

## The backup encryption question

This is the single most common disappointed expectation, so it goes near the top.

crypt12 and crypt14 backups are encrypted with the 158-byte `key` file at `/data/data/com.whatsapp/files/key`. Getting that file requires root.

crypt15, the end-to-end encrypted backup format introduced in 2021, uses `encrypted_backup.key`, or the user's 64-hex-digit key, or the 64-word mnemonic they were shown once and probably did not write down. AES-256-GCM with a protobuf header.

**There is no way to decrypt a bare `.crypt14` or `.crypt15` file without the key. No brute force, no shortcut, no service, no price.** The key is not derived from anything guessable and the ciphertext gives you no purchase. If someone has a backup file and no key, the honest answer is that the file is not recoverable, and you should redirect the effort toward the live database, the notification history, or the media directory.

RecoverKit imports an already-downloaded Google Drive backup archive. It will never ask for a Google password and will never authenticate to a cloud service on the user's behalf. The reasoning is simple: a forensic tool that asks for cloud credentials is phishing-shaped, it teaches users a habit that gets them robbed, and it puts the tool one bug away from being an account-takeover kit. The owner downloads their own backup through Google's own interface, and RecoverKit reads the file. See [../../ACCEPTABLE_USE.md](../../ACCEPTABLE_USE.md).

## Schema, and the view that trips up every parser

The post-2021 schema is normalised across several tables:

| Table | Key columns |
|---|---|
| `message` | `_id`, `chat_row_id`, `from_me`, `timestamp`, `received_timestamp`, `text_data`, `message_type`, `sender_jid_row_id` |
| `chat` | `_id`, `jid_row_id` |
| `jid` | `_id`, `raw_string`, `user`, `server` |
| `message_media` | `message_row_id`, `file_path`, `file_size` |
| `message_location` | per-message coordinates |
| `message_quoted` | quoted-reply source text |
| `message_thumbnail` | inline thumbnails |
| `message_add_on` | reactions |
| `receipt_user` | per-recipient delivery and read state |

Contacts are in a **separate database**, `wa.db`, with `wa_contacts` holding jid, `wa_name` and number, and `group_participants` holding group membership. Without joining `wa.db` you get phone numbers instead of names, which makes a report much harder to read.

Now the trap. **`message_view` is a backwards-compatibility VIEW** that reshapes the new tables into the old `messages` layout. It exists so that code written against the pre-2021 schema keeps working. A parser targeting the legacy schema will find something called `messages`-shaped, read it happily, and never report an error, while silently missing reactions, quoted messages, per-recipient receipts, and anything else the view does not project.

**Always query the base tables. Never the view.** RecoverKit does, and flags it in the report when a database's schema version does not match what the base tables suggest.

`message_thumbnail` deserves a specific mention: thumbnails frequently outlive the full media file, so a message whose image is long gone may still have a legible preview attached to it.

## How deleted messages survive

There are five independent mechanisms, and understanding them is most of the skill in this kind of recovery.

**1. SQLite freelist pages.** When rows are deleted, SQLite may unlink the page holding them and add it to the freelist rather than zeroing it. The content persists until that page is reused for new data. On a busy account this is days; on a quiet one it can be months. Because WhatsApp does not force a VACUUM the way iOS Messages does since iOS 12, freelist yield here is dramatically better than on iMessage, where the published benchmark is roughly 0.15%.

**2. The `-wal` file.** Uncheckpointed WAL frames hold pre-delete images of the pages that were modified. This is often the cleanest source, because the recovered pages are structurally intact rather than fragmentary. It is also the most fragile; see the timing warning above and the pull-all-three rule in [android-root.md](android-root.md).

**3. Revoked message placeholders.** When someone deletes a message for everyone, WhatsApp does not remove the row. It retains it, changes `message_type`, and clears `text_data`, which is what produces the "This message was deleted" placeholder. The row itself is therefore a reliable record that a message existed, who sent it, and exactly when, even though the text field is empty. The original text may still be in a freelist page or in the WAL, because clearing a column is a page write like any other. Matching a placeholder row to a recovered page image is one of the more satisfying results this tool produces.

**4. Android notification history.** `/data/system_ce/<u>/notification_history/history/*` with root, or `dumpsys notification --noredact` for recent items without it. This is the highest-value non-database source, and the reason is structural: the notification was captured by the system at delivery time and lives entirely outside WhatsApp's control. Deleting the message, deleting the chat, even uninstalling the app does not touch it. When someone deletes a message for everyone, this is very often where the text is.

**5. Orphaned media on disk.** Files still sitting in the media directory whose `message_media` rows are gone. Readable without root. The file's own EXIF and filesystem timestamps let you place it in time even with no surviving database row.

## Cross-source correlation, concretely

A single deleted message typically leaves several of the traces above, and conventional tooling reports each one separately: a carved freelist fragment in one output, a notification protobuf in another, an unreferenced JPEG in a third. Three files, no connection drawn, and the analyst does the joining by hand.

RecoverKit joins them into one item. A revoked placeholder row supplies the timestamp, the sender and the chat. A freelist page image supplies candidate text. The notification history supplies text captured at delivery. An orphaned media file supplies the attachment. Where these agree, the item is presented once, with all four sources listed as its provenance.

Agreement between independent sources raises the confidence tier, and this is not decoration. Text carved from a freelist page with nothing to corroborate it is a claim resting on one fragile mechanism. The same text appearing in the notification history, at a timestamp matching a retained placeholder row, is a much stronger claim, because the two mechanisms have nothing to do with each other and would not fail into agreement by accident. Disagreement is reported rather than resolved silently. What the tiers mean and how they are assigned is in [../CONFIDENCE.md](../CONFIDENCE.md).

## Running it

```
recoverkit whatsapp --authorization owner-self --out ./case-001
```

This operates on whatever is already in the case bundle, so acquire first. On iOS that means `recoverkit ios import` or `ios acquire` per [ios-backup.md](ios-backup.md). On Android it means `recoverkit android acquire` on a rooted device per [android-root.md](android-root.md).

Narrow the scope with `--since` and `--until` when you know the window, and with `--thread` when you only care about one conversation. Use `--dry-run` to see what the tool believes it can extract before committing to a full run.

If you are importing a downloaded `.crypt15` archive, supply the key material when prompted by `--password`. Without it, see the section above; there is nothing to try.

## When it goes wrong

**No `msgstore.db` on Android.** Either the device is not rooted, or WhatsApp is not installed under `com.whatsapp` (the business client is `com.whatsapp.w4b` and has its own directory).

**Database present, but no deleted content recovered.** The WAL was checkpointed and the freelist has been reused. If the phone stayed in daily use for weeks after the deletion, this is the expected outcome rather than a malfunction. Move to the notification history and orphaned media.

**A `.crypt14` or `.crypt15` file and no key.** Not recoverable. See above.

**Recovered text that does not match the placeholder timestamp.** Freelist pages can hold content from any point in the database's history, so a carved fragment is not automatically the message you were looking for. RecoverKit reports the mismatch and tiers the item down rather than asserting a join it cannot support.

**Names missing from the report.** `wa.db` was not acquired. Pull it alongside `msgstore.db`; without it you get raw jids.

**Everything looks empty on iOS.** Check that the backup was encrypted. An unencrypted backup omits large amounts of app data, and the WhatsApp app group is affected.
