"""SHA-256 helpers and content-addressed path derivation."""

import hashlib
from pathlib import Path, PurePosixPath

_CHUNK = 1 << 20


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def content_relpath(method: str, sha256: str, ext: str = "") -> PurePosixPath:
    suffix = f".{ext.lstrip('.')}" if ext else ""
    return PurePosixPath("recovered") / method / sha256[:2] / f"{sha256}{suffix}"


def hash_tree(root: Path) -> dict[str, str]:
    """Map of posix path relative to root's parent -> sha256, sorted for stable diffs."""
    files = sorted(p for p in root.rglob("*") if p.is_file())
    return {p.relative_to(root.parent).as_posix(): sha256_file(p) for p in files}
