"""Case bundle: the on-disk layout every downstream stage operates on.

extraction/ is written only during acquisition, then sealed. Permission bits
are best-effort defence; the authoritative invariant is hash equality recorded
in the manifest (see docs/MANIFEST.md).
"""

import contextlib
import shutil
from pathlib import Path
from typing import Self

from recoverkit.hashing import content_relpath, hash_tree, sha256_bytes, sha256_file
from recoverkit.manifest import FileRecord
from recoverkit.model import RecoveryMethod


class CaseBundle:
    def __init__(self, root: Path) -> None:
        self.root = root

    @classmethod
    def create(cls, root: Path) -> Self:
        root.mkdir(parents=True, exist_ok=True)
        (root / "extraction").mkdir(exist_ok=True)
        (root / "recovered").mkdir(exist_ok=True)
        return cls(root)

    @classmethod
    def open(cls, root: Path) -> Self:
        if not (root / "extraction").is_dir() or not (root / "recovered").is_dir():
            raise FileNotFoundError(f"not a case bundle: {root}")
        return cls(root)

    @property
    def extraction_dir(self) -> Path:
        return self.root / "extraction"

    @property
    def recovered_dir(self) -> Path:
        return self.root / "recovered"

    @property
    def manifest_path(self) -> Path:
        return self.root / "manifest.json"

    @property
    def ledger_path(self) -> Path:
        return self.root / "ledger.db"

    def add_source(self, source: Path, relative: str) -> FileRecord:
        """Acquisition-time only: copy a source file into extraction/."""
        dest = self.extraction_dir / relative
        if not dest.resolve().is_relative_to(self.extraction_dir.resolve()):
            raise ValueError(f"path escapes extraction/: {relative}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
        with contextlib.suppress(OSError):
            dest.chmod(0o444)
        return FileRecord(
            path=dest.relative_to(self.root).as_posix(),
            sha256=sha256_file(dest),
            size=dest.stat().st_size,
        )

    def seal_extraction(self) -> None:
        for path in self.extraction_dir.rglob("*"):
            with contextlib.suppress(OSError):
                path.chmod(0o444 if path.is_file() else 0o555)
        with contextlib.suppress(OSError):
            self.extraction_dir.chmod(0o555)

    def snapshot_extraction(self) -> dict[str, str]:
        return hash_tree(self.extraction_dir)

    def store(self, data: bytes, method: RecoveryMethod, ext: str = "") -> FileRecord:
        sha256 = sha256_bytes(data)
        relative = content_relpath(method.value, sha256, ext)
        dest = self.root / relative
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        return FileRecord(path=relative.as_posix(), sha256=sha256, size=len(data))
