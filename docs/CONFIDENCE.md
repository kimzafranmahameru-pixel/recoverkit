# Confidence

**Mapping version: 1. Frozen alongside ledger `schema_version` 1.**

Every recovered item carries a confidence tier. This page defines exactly how that
tier is derived. It is reproduced verbatim in the appendix of every HTML report,
so that a report can be interpreted by someone who has never seen this repository.

## Why this is written down

A confidence tier is a claim other people may act on, possibly in proceedings.
"Medium confidence" has to mean the same thing in a report generated today and one
generated eighteen months ago, or it means nothing at all.

So the mapping is deterministic, versioned, and never changes silently. It changes
only in a tagged release, only with the rationale written into this file, and only
with a prominent entry in the changelog. If it ever changes, reports generated
under an older mapping must be read under that older mapping, which is why the
version number is stamped into every manifest.

Confidence is **derived, never assigned**. A module sets the recovery method and
supplies the data; the tier follows from the rules below. No module may hand-set a
confidence value, and code review rejects any attempt to.

## What the tiers mean

The tiers describe confidence that **the recovered content is authentic and
correctly attributed** — that these bytes really are the deleted file, that this
text really was in that conversation, sent by that person at that time.

They say nothing about whether the item is relevant, and nothing about whether the
recovery was complete.

| Tier | Meaning |
|---|---|
| **high** | The content is intact and its attribution comes from surviving structure, not inference. Treat as reliable |
| **medium** | The content is very likely authentic but some attribution is inferred, or the content is a reduced-quality derivative of the original |
| **low** | Fragmentary or partially parsed. Treat as a lead requiring corroboration, not as a finding |
| **none** | No content was recovered. The item records that something existed, or how much was deleted. The *existence* claim may still be entirely solid |

The `none` tier repays attention. A tombstone record or a row-id gap carries no
content at all, and yet the existence claim behind it can be as certain as
anything in the report. RecoverKit separates "how sure are we this content is
real" from "how sure are we this thing existed", because merging them would either
overstate an empty item or understate a solid one.

## Base tier by method

| Method | Base tier | Reasoning |
|---|---|---|
| `intact_trash` | high | The file was never unlinked. It sits in a trash area with its original metadata |
| `intact_orphan` | high | The file is byte-complete on disk; only its database row is gone |
| `cloud_trash` | high | Retrieved intact from the provider, with provider-side metadata |
| `carved_wal` | high | A complete pre-delete page image from the write-ahead log. Structurally whole, not reassembled |
| `orphan_inode` | high *(conditional)* | Filename, timestamps and block pointers survived. Downgraded to medium if content fails magic-byte validation |
| `live_row` | high | Not deleted. Ingested for thread context |
| `tombstone_metadata_only` | none *(content)* | No content by definition. The existence and metadata claim is high |
| `gap_inferred` | none *(content)* | No content by definition. The count and range are arithmetic and exact |
| `carved_freelist` | medium | A whole record from an unlinked page, when every declared column parses to its declared type |
| `carved_filesystem` | medium | Content validated by signature, but **the filename and all timestamps are lost** — carving recovers bytes, not identity |
| `thumbnail_only` | medium | Authentic but reduced. It is not the original photograph and must not be presented as one |
| `derivative_only` | medium | As above |
| `notification_body` | medium | Genuine text captured at delivery, but it is the notification preview and may be truncated or differ from the final message |
| `carved_unallocated` | low | Recovered from within a live page. Usually partial, with boundaries that are inferred |
| `carved_freelist` *(degraded)* | low | Columns missing or type-inconsistent. The record parsed, but not cleanly |

The two carving methods deserve a note. `carved_filesystem` yields content with no
identity: PhotoRec can hand back a perfect JPEG and cannot tell you its name, when
it was taken, or which album it was in. `carved_freelist` yields identity with
imperfect content: the row structure tells you which table and which columns, but
individual fields may be gone. They fail in opposite directions, which is exactly
why corroboration between them is informative.

## Adjustments

Two rules apply after the base tier, in this order.

**Downgrade on validation failure.** If content is present and fails magic-byte
validation against its declared MIME type, the tier drops to `low` regardless of
method. A file claiming to be a JPEG that does not begin like one is a fragment or
a misidentification, and no recovery method is trustworthy enough to override the
bytes.

**Escalate on independent corroboration.** An item gains one tier, capped at
`high`, if at least one other item corroborates it **from a different method
class**. The classes are: intact recovery, database carving, filesystem carving,
derivative, notification, and metadata-only.

The different-class requirement is the whole point. Two freelist records agreeing
is one source parsed twice and proves very little. A freelist record agreeing with
a notification-history body is two genuinely independent traces of the same event,
recorded by different subsystems at different times, and that is real evidence.
An item can escalate only once; corroboration by three sources is stronger than by
two, and the report shows the full `corroborations` list for exactly that reason,
but the tier does not keep climbing.

## Worked examples

**A photo deleted four days ago on Android.** Found as `.trashed-1767225600-IMG_0001.jpg`
on shared storage. Method `intact_trash`, base **high**, no adjustment. The file is
byte-identical to the original and its expiry timestamp is in the filename.

**A WhatsApp message deleted last week, rooted device.** The text is found in a
`msgstore.db` freelist page with all columns parsing, giving `carved_freelist` at
**medium**. The same text with the same sender and a timestamp two seconds earlier
is found in the notification history, giving `notification_body` at **medium**.
Different method classes, so they corroborate: the merged item escalates to
**high** and carries both source locators.

**A photo deleted eight months ago on iPhone.** The original is long purged. A
192-pixel render survives in an `.ithmb` file. Method `thumbnail_only`, **medium**,
reported as a thumbnail and never as a recovered photograph. A `PLAssetDeletedRecord`
tombstone supplies the original filename and capture date as a separate item at
`none` for content, high for existence.

**Deleted iMessages on iOS 18.** Compaction destroyed the freelist. Row-id analysis
shows 1,412 missing identifiers clustered in a nine-minute span. Method
`gap_inferred`: **none** for content, and an exact, unarguable count. This is
frequently the entire messaging result, and it is worth more than a page of
low-confidence fragments.

**A carved JPEG from unallocated space.** PhotoRec returns a valid image with no
filename and no timestamps. Method `carved_filesystem`, **medium**. If a thumbnail
elsewhere hashes to a matching perceptual fingerprint, the two corroborate across
classes and the item escalates to **high** while still carrying no original
filename, because corroboration raises confidence in authenticity, not in metadata
that was never recovered.

## Reading a report

Filter by tier before anything else. `high` items are findings. `medium` items are
probably right and worth verifying against something independent. `low` items are
leads. `none` items are facts about deletion rather than about content, and on iOS
they are often the most useful thing in the report.

Then look at the corroboration column, because an item that escalated shows its
supporting sources and an item that did not shows why it stands alone.

## Change log for this mapping

| Version | Date | Change |
|---|---|---|
| 1 | 2026-08-05 | Initial mapping |
