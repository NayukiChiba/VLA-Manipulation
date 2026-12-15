"""无需仿真依赖即可核验策略输入与批次归档。"""

import json
from dataclasses import replace
from hashlib import sha256

import pytest

from src.vla_manipulation.application.use_cases.policy.instruction import policy_input
from src.vla_manipulation.domain.evaluation.study import Case
from src.vla_manipulation.infrastructure.simulation.rollout import create_rollout
from src.vla_manipulation.infrastructure.storage import eval as eval_storage

CASE = Case("libero_object", 0, 42, 31, 280)


def test_instruction_isolation():
    case = replace(CASE, condition="paraphrase")

    def decide(group, retrieve=None):
        return policy_input(
            replace(case, group=group),
            "original",
            {"paraphrases": {case.suite: ["rewrite"]}},
            {},
            retrieve,
        )

    assert decide("act")["instruction"] is None
    assert decide("smolvla")["instruction"] == "rewrite"
    assert decide("combined", lambda text: {"received": text}) == {
        "received": "rewrite"
    }
    with pytest.raises(ValueError, match="检索器"):
        decide("language")


def test_archive_sessions(tmp_path, monkeypatch):
    monkeypatch.setattr(eval_storage, "archive_root", lambda: tmp_path / "remote")
    protocol = {"commit": "abc", "model": {}, "evaluation": {}}

    def open_archive():
        return eval_storage.StudyArchive.open(protocol, "benchmark", tmp_path / "local")

    archive = open_archive()
    assert archive.root == tmp_path / "remote" / "eval" / archive.name
    assert archive.local == tmp_path / "local" / "eval" / archive.name
    plan = (archive.root / "plan.json").read_bytes()
    assert plan == (archive.local / "plan.json").read_bytes()
    assert sha256(plan).hexdigest() == archive.signature
    assert not archive.existing(CASE)
    archive.failure(CASE, "RuntimeError")
    error = json.loads(next((archive.root / "errors").glob("*.json")).read_bytes())
    assert (error["session"], error["error"]) == (archive.session, "RuntimeError")
    retry = open_archive()
    assert retry.session != archive.session
    assert not retry.existing(CASE)
    assert callable(
        create_rollout(
            protocol, retry, lambda: pytest.fail("提前加载"), tmp_path, {}, {}, {}, {}
        )
    )
    (retry.root / "plan.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="归档冲突"):
        open_archive()
