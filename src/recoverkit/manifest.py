"""Run manifest, mirroring docs/MANIFEST.md. Verifiable without RecoverKit."""

import secrets
import time
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_serializer

from recoverkit.hashing import sha256_file


class FileRecord(BaseModel):
    path: str
    sha256: str
    size: int
    post_sha256: str | None = None


class ExternalTool(BaseModel):
    name: str
    version: str
    path: str
    sha256: str


class ModuleRecord(BaseModel):
    name: str
    version: str


class Target(BaseModel):
    platform: str | None = None
    model: str | None = None
    os_version: str | None = None
    serial_sha256: str | None = None
    state: str | None = None
    timezone: str | None = None


class RunError(BaseModel):
    module: str
    reason: str


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool: Literal["recoverkit"] = "recoverkit"
    version: str = Field(default_factory=lambda: metadata.version("recoverkit"))
    schema_version: Literal[1] = 1
    confidence_mapping_version: Literal[1] = 1

    run_id: str
    case_id: str
    examiner: str
    authorization: str = Field(min_length=1)

    target: Target = Target()

    started_utc: AwareDatetime
    ended_utc: AwareDatetime | None = None

    modules: list[ModuleRecord] = []
    external_tools: list[ExternalTool] = []
    inputs: list[FileRecord] = []
    outputs: list[FileRecord] = []
    counts_by_method: dict[str, int] = {}

    device_state_pre: dict[str, Any] | None = None
    device_state_post: dict[str, Any] | None = None

    errors: list[RunError] = []

    @field_serializer("started_utc", "ended_utc")
    def _iso_z(self, value: datetime | None) -> str | None:
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z") if value else None

    def write(self, path: Path) -> None:
        path.write_text(self.model_dump_json(indent=2) + "\n", encoding="utf-8")

    @classmethod
    def read(cls, path: Path) -> "Manifest":
        return cls.model_validate_json(path.read_text(encoding="utf-8"))


class IntegrityError(Exception):
    pass


def new_run_id() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + secrets.token_hex(4)


def verify_bundle(manifest: Manifest, root: Path) -> list[str]:
    problems: list[str] = []
    for record in manifest.inputs + manifest.outputs:
        file = root / record.path
        if not file.is_file():
            problems.append(f"missing: {record.path}")
        elif sha256_file(file) != record.sha256:
            problems.append(f"hash mismatch: {record.path}")
    for record in manifest.inputs:
        if record.post_sha256 is not None and record.post_sha256 != record.sha256:
            problems.append(f"source modified during run: {record.path}")
    declared = {record.path for record in manifest.outputs}
    on_disk = {
        p.relative_to(root).as_posix() for p in (root / "recovered").rglob("*") if p.is_file()
    }
    problems += [f"undeclared file in recovered/: {p}" for p in sorted(on_disk - declared)]
    problems += [f"declared output not on disk: {p}" for p in sorted(declared - on_disk)]
    return problems


def ensure_intact(manifest: Manifest, root: Path) -> None:
    problems = verify_bundle(manifest, root)
    if problems:
        raise IntegrityError("; ".join(problems))
