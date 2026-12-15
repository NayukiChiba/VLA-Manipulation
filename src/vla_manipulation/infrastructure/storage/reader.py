"""按需读取单个评测包。"""

from dataclasses import dataclass
from pathlib import Path

from src.vla_manipulation.infrastructure.storage.study_store import unpack


@dataclass(frozen=True)
class DirectoryReader:
    """从包含 plan.json 的目录提供回合读取操作。"""

    directory: Path

    @property
    def name(self) -> str:
        return self.directory.name

    def plan(self) -> bytes:
        return (self.directory / "plan.json").read_bytes()

    def keys(self) -> set[str]:
        return {f.stem for f in self.directory.glob("*.zip")}

    def episode(self, key: str, digest: str) -> dict:
        return unpack((self.directory / (key + ".zip")).read_bytes(), key, digest)

    def error_count(self) -> int:
        return len(list((self.directory / "errors").glob("*.json")))
