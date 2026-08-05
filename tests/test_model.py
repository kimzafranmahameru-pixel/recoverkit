import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from recoverkit.model import (
    _BASE_TIER,
    Confidence,
    ItemKind,
    MethodClass,
    Platform,
    RecoveredItem,
    RecoveryMethod,
    derive_confidence,
)

REPO_ROOT = Path(__file__).parents[1]


def make_item(**overrides: Any) -> RecoveredItem:
    fields: dict[str, Any] = {
        "run_id": "run-1",
        "kind": ItemKind.PHOTO,
        "platform": Platform.ANDROID,
        "app": "MediaStore",
        "method": RecoveryMethod.INTACT_TRASH,
        "recovered_time_utc": datetime(2026, 8, 5, 12, 0, tzinfo=UTC),
        "source_artifact": "DCIM/.trashed-1767225600-IMG_0001.jpg",
        "source_sha256": "a" * 64,
        "source_locator": "path",
        "module": "android.trashed_files",
        "module_version": "1.0",
    }
    fields.update(overrides)
    return RecoveredItem(**fields)


def test_base_tiers_match_confidence_doc() -> None:
    text = (REPO_ROOT / "docs" / "CONFIDENCE.md").read_text(encoding="utf-8")
    section = text.split("## Base tier by method")[1].split("## Adjustments")[0]
    documented: dict[str, str] = {}
    for m in re.finditer(r"^\| `(\w+)`[^|]*\| (\w+)", section, re.MULTILINE):
        documented.setdefault(m.group(1), m.group(2))
    assert documented == {method.value: tier.value for method, tier in _BASE_TIER.items()}


def test_every_method_has_class_and_tier() -> None:
    for method in RecoveryMethod:
        assert derive_confidence(method) in Confidence


def test_confidence_cannot_be_hand_set() -> None:
    with pytest.raises(ValidationError):
        make_item(confidence=Confidence.HIGH)
    item = make_item()
    with pytest.raises(ValidationError):
        item.confidence = Confidence.HIGH  # type: ignore[misc]


def test_item_id_is_stable_and_derived() -> None:
    a = make_item(content_sha256="b" * 64)
    b = make_item(content_sha256="b" * 64)
    assert a.item_id == b.item_id
    assert len(a.item_id) == 32
    assert a.item_id != make_item(source_locator="rowid=8812").item_id


def test_method_is_required() -> None:
    with pytest.raises(ValidationError):
        RecoveredItem(run_id="r")  # type: ignore[call-arg]


def test_metadata_only_item_is_valid() -> None:
    item = make_item(
        kind=ItemKind.TOMBSTONE,
        method=RecoveryMethod.GAP_INFERRED,
        content_sha256=None,
        content_path=None,
        content_text=None,
        size_bytes=None,
    )
    assert item.confidence is Confidence.NONE


def test_naive_datetime_rejected_and_aware_normalised_to_utc() -> None:
    with pytest.raises(ValidationError):
        make_item(recovered_time_utc=datetime(2026, 8, 5, 12, 0))
    from datetime import timedelta, timezone

    madrid = timezone(timedelta(hours=2))
    item = make_item(recovered_time_utc=datetime(2026, 8, 5, 14, 0, tzinfo=madrid))
    assert item.recovered_time_utc == datetime(2026, 8, 5, 12, 0, tzinfo=UTC)


def test_base_tier_intact_trash_is_high() -> None:
    assert make_item().confidence is Confidence.HIGH


def test_validation_failure_downgrades_to_low() -> None:
    assert make_item(mime_valid=False).confidence is Confidence.LOW


def test_orphan_inode_validation_failure_downgrades_to_medium() -> None:
    assert derive_confidence(RecoveryMethod.ORPHAN_INODE, content_valid=False) is Confidence.MEDIUM


def test_cross_class_corroboration_escalates_once() -> None:
    assert (
        derive_confidence(
            RecoveryMethod.CARVED_FREELIST,
            corroborating_classes=frozenset({MethodClass.NOTIFICATION}),
        )
        is Confidence.HIGH
    )
    assert (
        derive_confidence(
            RecoveryMethod.CARVED_UNALLOCATED,
            corroborating_classes=frozenset(
                {MethodClass.NOTIFICATION, MethodClass.DERIVATIVE, MethodClass.INTACT}
            ),
        )
        is Confidence.MEDIUM
    )


def test_same_class_corroboration_does_not_escalate() -> None:
    assert (
        derive_confidence(
            RecoveryMethod.CARVED_FREELIST,
            corroborating_classes=frozenset({MethodClass.DATABASE_CARVING}),
        )
        is Confidence.MEDIUM
    )


def test_escalation_capped_at_high() -> None:
    assert (
        derive_confidence(
            RecoveryMethod.INTACT_TRASH,
            corroborating_classes=frozenset({MethodClass.NOTIFICATION}),
        )
        is Confidence.HIGH
    )


def test_none_tier_never_escalates() -> None:
    assert (
        derive_confidence(
            RecoveryMethod.GAP_INFERRED,
            corroborating_classes=frozenset({MethodClass.INTACT}),
        )
        is Confidence.NONE
    )


def test_worked_example_carved_jpeg_corroborated_by_thumbnail() -> None:
    assert (
        derive_confidence(
            RecoveryMethod.CARVED_FILESYSTEM,
            corroborating_classes=frozenset({MethodClass.DERIVATIVE}),
        )
        is Confidence.HIGH
    )


def test_downgrade_then_escalation_order() -> None:
    assert (
        derive_confidence(
            RecoveryMethod.INTACT_TRASH,
            content_valid=False,
            corroborating_classes=frozenset({MethodClass.NOTIFICATION}),
        )
        is Confidence.MEDIUM
    )
