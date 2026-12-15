"""基座权重命名或架构变化时拒绝沿用原分组。"""

import pytest

from src.vla_manipulation.infrastructure.policies.model_card import category


def test_category():
    assert (
        category("model.vlm_with_expert.vlm.model.vision_model.embed") == "vision_model"
    )
    assert category("model.action_out_proj.bias") == "action"
    with pytest.raises(ValueError):
        category("other")
