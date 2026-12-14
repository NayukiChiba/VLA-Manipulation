"""不启动 GPU，检查分阶段停止、异常中断和冻结签名。"""

from hashlib import sha256

import pytest

from configs import reproduction_config
from src.vla_manipulation.api import study
from src.vla_manipulation.application.reproduction import sequence
from src.vla_manipulation.infrastructure.study_store import canonical


def test_stop_and_reject():
    assert sequence("training", lambda name, done: len(done)) == {
        "benchmark": 0,
        "training": 1,
    }
    seen = []

    def fail(stage, done):
        seen.append(stage)
        if stage == "pilot":
            raise ValueError("无效")

    with pytest.raises(ValueError):
        sequence("controlled", fail)
    assert seen == ["benchmark", "training", "curve", "pilot"]


def test_signature():
    protocol = {**study(plan=True), "commit": reproduction_config["benchmark"]}
    assert (
        sha256(canonical(protocol)).hexdigest()
        == reproduction_config["benchmark_signature"]
    )
