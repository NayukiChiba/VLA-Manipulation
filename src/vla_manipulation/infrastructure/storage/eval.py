"""将清单和新回合放入同一个签名空间，独立保存无效尝试。"""

from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from src.vla_manipulation.domain.evaluation.study import Case
from src.vla_manipulation.infrastructure.storage.study_store import (
    archive_root,
    canonical,
    pack,
    publish,
    unpack,
)

EVAL_DIR = "eval"


@dataclass(frozen=True)
class StudyArchive:
    """在工作目录生成回合，校验成功后才发布到持久化目录。"""

    name: str
    root: Path
    local: Path
    signature: str
    session: str

    @classmethod
    def open(cls, protocol: dict, prefix: str, output: Path) -> "StudyArchive":
        """按完整协议的规范序列化摘要创建或核对两个清单。"""
        data = canonical(protocol)
        signature = sha256(data).hexdigest()
        name = prefix + "_" + signature[:16]
        root = archive_root() / EVAL_DIR / name
        local = output / EVAL_DIR / name
        print(f"study={name} commit={protocol['commit']}", flush=True)
        publish(root / "plan.json", data)
        publish(local / "plan.json", data)
        return cls(name, root, local, signature, uuid4().hex)

    def existing(self, case: Case) -> bool:
        """仅复用属于当前协议且回读完整的回合包。"""
        target = self.root / (case.key + ".zip")
        if not target.exists():
            return False
        unpack(target.read_bytes(), case.key, self.signature)
        return True

    def failure(self, case: Case, error: str) -> None:
        """记录尝试所属的会话和异常类型，不保存外部错误正文。"""
        record = {
            "case": asdict(case),
            "session": self.session,
            "error": error,
            "signature": self.signature,
        }
        publish(
            self.root / "errors" / f"{case.key}_{self.session}.json", canonical(record)
        )

    def save(self, case: Case, path: Path) -> None:
        """校验内存中的完整回合包后持久化。"""
        packet = pack(path)
        unpack(packet, case.key, self.signature)
        publish(self.root / (case.key + ".zip"), packet)
