import contextlib
import io
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from recoverkit.case import CaseBundle
from recoverkit.manifest import (
    FileRecord,
    IntegrityError,
    Manifest,
    ensure_intact,
    new_run_id,
    verify_bundle,
)
from recoverkit.model import RecoveryMethod

REPO_ROOT = Path(__file__).parents[1]


def make_manifest(**overrides: Any) -> Manifest:
    fields: dict[str, Any] = {
        "run_id": new_run_id(),
        "case_id": "test-case",
        "examiner": "tester",
        "authorization": "owner-self",
        "started_utc": datetime(2026, 8, 5, 9, 0, tzinfo=UTC),
        "ended_utc": datetime(2026, 8, 5, 9, 1, tzinfo=UTC),
    }
    fields.update(overrides)
    return Manifest(**fields)


@pytest.fixture
def bundle(tmp_path: Path) -> CaseBundle:
    return CaseBundle.create(tmp_path / "case")


@pytest.fixture
def source(tmp_path: Path) -> Path:
    src = tmp_path / "sms.db"
    src.write_bytes(b"sqlite pretend bytes")
    return src


def test_create_and_open_layout(bundle: CaseBundle) -> None:
    assert bundle.extraction_dir.is_dir()
    assert bundle.recovered_dir.is_dir()
    assert CaseBundle.open(bundle.root).root == bundle.root
    with pytest.raises(FileNotFoundError):
        CaseBundle.open(bundle.root / "nope")


def test_add_source_hashes_and_records(bundle: CaseBundle, source: Path) -> None:
    record = bundle.add_source(source, "backup/sms.db")
    assert record.path == "extraction/backup/sms.db"
    assert record.size == source.stat().st_size
    assert record.sha256 == bundle.snapshot_extraction()["extraction/backup/sms.db"]


def test_add_source_rejects_path_traversal(bundle: CaseBundle, source: Path) -> None:
    with pytest.raises(ValueError):
        bundle.add_source(source, "../outside.db")


def test_store_is_content_addressed_and_dedups(bundle: CaseBundle) -> None:
    first = bundle.store(b"jpeg bytes", RecoveryMethod.INTACT_TRASH, "jpg")
    second = bundle.store(b"jpeg bytes", RecoveryMethod.INTACT_TRASH, "jpg")
    assert first == second
    assert re.fullmatch(
        rf"recovered/intact_trash/{first.sha256[:2]}/{first.sha256}\.jpg", first.path
    )
    stored = [p for p in bundle.recovered_dir.rglob("*") if p.is_file()]
    assert len(stored) == 1


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission semantics")
def test_sealed_extraction_rejects_writes(bundle: CaseBundle, source: Path) -> None:
    record = bundle.add_source(source, "sms.db")
    bundle.seal_extraction()
    target = bundle.extraction_dir / "sms.db"
    try:
        with pytest.raises(PermissionError):
            target.open("wb")
        with pytest.raises(PermissionError):
            (bundle.extraction_dir / "new-file").write_bytes(b"x")
        assert bundle.snapshot_extraction()["extraction/sms.db"] == record.sha256
    finally:
        bundle.extraction_dir.chmod(0o755)
        target.chmod(0o644)


def test_tampered_source_fails_loudly(bundle: CaseBundle, source: Path) -> None:
    record = bundle.add_source(source, "sms.db")
    target = bundle.extraction_dir / "sms.db"
    target.chmod(0o644)
    target.write_bytes(b"tampered")
    record = record.model_copy(update={"post_sha256": bundle.snapshot_extraction()[record.path]})
    manifest = make_manifest(inputs=[record])
    with pytest.raises(IntegrityError, match="source modified|hash mismatch"):
        ensure_intact(manifest, bundle.root)


def test_outputs_must_match_disk_both_ways(bundle: CaseBundle) -> None:
    stored = bundle.store(b"recovered photo", RecoveryMethod.INTACT_TRASH, "jpg")
    ghost_path = "recovered/intact_trash/00/" + "0" * 64 + ".jpg"
    ghost = FileRecord(path=ghost_path, sha256="0" * 64, size=1)
    problems = verify_bundle(make_manifest(outputs=[ghost]), bundle.root)
    assert any("undeclared" in p and stored.sha256 in p for p in problems)
    assert any("not on disk" in p for p in problems)
    assert verify_bundle(make_manifest(outputs=[stored]), bundle.root) == []


def test_authorization_must_be_non_empty() -> None:
    with pytest.raises(ValidationError):
        make_manifest(authorization="")


def test_manifest_round_trips(bundle: CaseBundle) -> None:
    manifest = make_manifest()
    manifest.write(bundle.manifest_path)
    assert Manifest.read(bundle.manifest_path) == manifest


def test_empty_run_passes_doc_verification_snippets(
    bundle: CaseBundle, source: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    record = bundle.add_source(source, "sms.db")
    bundle.seal_extraction()
    record = record.model_copy(update={"post_sha256": record.sha256})
    make_manifest(inputs=[record]).write(bundle.manifest_path)

    doc = (REPO_ROOT / "docs" / "MANIFEST.md").read_text(encoding="utf-8")
    heredoc = re.search(r"python3 - <<'EOF'\n(.*?)\nEOF", doc, re.DOTALL)
    inline = re.search(r'python3 -c "\n(.*?)\n"', doc, re.DOTALL)
    assert heredoc and inline

    monkeypatch.chdir(bundle.root)
    for snippet in (heredoc.group(1), inline.group(1)):
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            exec(snippet, {})  # noqa: S102
        output = captured.getvalue()
        assert "MISSING" not in output
        assert "MISMATCH" not in output
        assert "SOURCE MODIFIED" not in output
        if "OK" in snippet:
            assert "OK" in output
