import hashlib
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, computed_field, field_validator, model_validator

SCHEMA_VERSION = 1
CONFIDENCE_MAPPING_VERSION = 1


class ItemKind(StrEnum):
    PHOTO = "photo"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"
    MESSAGE = "message"
    ATTACHMENT = "attachment"
    CONTACT = "contact"
    CALL = "call"
    NOTE = "note"
    TOMBSTONE = "tombstone"


class Platform(StrEnum):
    IOS = "ios"
    ANDROID = "android"


class RecoveryMethod(StrEnum):
    INTACT_TRASH = "intact_trash"
    INTACT_ORPHAN = "intact_orphan"
    CLOUD_TRASH = "cloud_trash"
    CARVED_WAL = "carved_wal"
    CARVED_FREELIST = "carved_freelist"
    CARVED_UNALLOCATED = "carved_unallocated"
    ORPHAN_INODE = "orphan_inode"
    CARVED_FILESYSTEM = "carved_filesystem"
    THUMBNAIL_ONLY = "thumbnail_only"
    DERIVATIVE_ONLY = "derivative_only"
    NOTIFICATION_BODY = "notification_body"
    TOMBSTONE_METADATA_ONLY = "tombstone_metadata_only"
    GAP_INFERRED = "gap_inferred"
    LIVE_ROW = "live_row"


class MethodClass(StrEnum):
    INTACT = "intact"
    DATABASE_CARVING = "database_carving"
    FILESYSTEM_CARVING = "filesystem_carving"
    DERIVATIVE = "derivative"
    NOTIFICATION = "notification"
    METADATA_ONLY = "metadata_only"


class Confidence(StrEnum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


METHOD_CLASS: dict[RecoveryMethod, MethodClass] = {
    RecoveryMethod.INTACT_TRASH: MethodClass.INTACT,
    RecoveryMethod.INTACT_ORPHAN: MethodClass.INTACT,
    RecoveryMethod.CLOUD_TRASH: MethodClass.INTACT,
    RecoveryMethod.LIVE_ROW: MethodClass.INTACT,
    RecoveryMethod.CARVED_WAL: MethodClass.DATABASE_CARVING,
    RecoveryMethod.CARVED_FREELIST: MethodClass.DATABASE_CARVING,
    RecoveryMethod.CARVED_UNALLOCATED: MethodClass.DATABASE_CARVING,
    RecoveryMethod.ORPHAN_INODE: MethodClass.FILESYSTEM_CARVING,
    RecoveryMethod.CARVED_FILESYSTEM: MethodClass.FILESYSTEM_CARVING,
    RecoveryMethod.THUMBNAIL_ONLY: MethodClass.DERIVATIVE,
    RecoveryMethod.DERIVATIVE_ONLY: MethodClass.DERIVATIVE,
    RecoveryMethod.NOTIFICATION_BODY: MethodClass.NOTIFICATION,
    RecoveryMethod.TOMBSTONE_METADATA_ONLY: MethodClass.METADATA_ONLY,
    RecoveryMethod.GAP_INFERRED: MethodClass.METADATA_ONLY,
}

_BASE_TIER: dict[RecoveryMethod, Confidence] = {
    RecoveryMethod.INTACT_TRASH: Confidence.HIGH,
    RecoveryMethod.INTACT_ORPHAN: Confidence.HIGH,
    RecoveryMethod.CLOUD_TRASH: Confidence.HIGH,
    RecoveryMethod.CARVED_WAL: Confidence.HIGH,
    RecoveryMethod.ORPHAN_INODE: Confidence.HIGH,
    RecoveryMethod.LIVE_ROW: Confidence.HIGH,
    RecoveryMethod.TOMBSTONE_METADATA_ONLY: Confidence.NONE,
    RecoveryMethod.GAP_INFERRED: Confidence.NONE,
    RecoveryMethod.CARVED_FREELIST: Confidence.MEDIUM,
    RecoveryMethod.CARVED_FILESYSTEM: Confidence.MEDIUM,
    RecoveryMethod.THUMBNAIL_ONLY: Confidence.MEDIUM,
    RecoveryMethod.DERIVATIVE_ONLY: Confidence.MEDIUM,
    RecoveryMethod.NOTIFICATION_BODY: Confidence.MEDIUM,
    RecoveryMethod.CARVED_UNALLOCATED: Confidence.LOW,
}

_TIERS = (Confidence.NONE, Confidence.LOW, Confidence.MEDIUM, Confidence.HIGH)


def derive_confidence(
    method: RecoveryMethod,
    *,
    content_valid: bool = True,
    corroborating_classes: frozenset[MethodClass] = frozenset(),
) -> Confidence:
    tier = _BASE_TIER[method]
    # A metadata-only tier describes absent content; corroboration cannot
    # conjure content, so `none` never moves.
    if tier is Confidence.NONE:
        return tier
    if not content_valid:
        # orphan_inode keeps filename and timestamps from the inode, so failed
        # content validation degrades it to medium, not low. See CONFIDENCE.md.
        tier = (
            Confidence.MEDIUM
            if method is RecoveryMethod.ORPHAN_INODE
            else Confidence.LOW
        )
    if any(c is not METHOD_CLASS[method] for c in corroborating_classes):
        tier = _TIERS[min(_TIERS.index(tier) + 1, len(_TIERS) - 1)]
    return tier


class RecoveredItem(BaseModel):
    @model_validator(mode="after")
    def _validate_corroboration(self) -> Self:
        if self.corroborated_classes and not self.corroborations:
            raise ValueError("corroborated_classes requires non-empty corroborations")
        return self

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal[1] = 1
    run_id: str

    kind: ItemKind
    platform: Platform
    app: str
    method: RecoveryMethod

    content_sha256: str | None = None
    content_path: str | None = None
    content_text: str | None = None
    size_bytes: int | None = None
    mime: str | None = None
    mime_valid: bool | None = None

    event_time_utc: AwareDatetime | None = None
    deleted_time_utc: AwareDatetime | None = None
    expires_utc: AwareDatetime | None = None
    recovered_time_utc: AwareDatetime

    thread_key: str | None = None
    sender: str | None = None
    recipients: list[str] = []

    source_artifact: str
    source_sha256: str
    source_locator: str
    module: str
    module_version: str

    corroborations: list[str] = []
    corroborated_classes: frozenset[MethodClass] = frozenset()
    notes: str | None = None
    raw: dict[str, Any] = {}

    @field_validator("event_time_utc", "deleted_time_utc", "expires_utc", "recovered_time_utc")
    @classmethod
    def _to_utc(cls, value: datetime | None) -> datetime | None:
        return value.astimezone(UTC) if value is not None else None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def item_id(self) -> str:
        parts = [self.module, self.source_sha256, self.source_locator, self.content_sha256 or ""]
        basis = "|".join(parts)
        return hashlib.sha256(basis.encode()).hexdigest()[:32]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def confidence(self) -> Confidence:
        return derive_confidence(
            self.method,
            content_valid=self.mime_valid is not False,
            corroborating_classes=self.corroborated_classes,
        )
