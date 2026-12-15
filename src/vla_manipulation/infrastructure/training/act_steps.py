"""ACT 模型的单批优化和离线动作验证。"""

import torch

from src.vla_manipulation.domain.learning.training import sample_batch


def optimize(policy, optimizer, demos, train, cfg, step):
    """按全局步号采样并执行一次带梯度裁剪的 ACT 更新。"""
    seed, size = cfg["seed"], cfg["batch_size"]
    policy.train()
    batch = demos.batch(sample_batch(train, seed, step, size))
    optimizer.zero_grad(set_to_none=True)
    loss, metrics = policy(batch)
    if not torch.isfinite(loss):
        raise RuntimeError(f"非有限损失，更新步 {step}")
    loss.backward()
    grad = torch.nn.utils.clip_grad_norm_(
        policy.parameters(), cfg["clip_norm"], error_if_nonfinite=True
    )
    optimizer.step()
    return {
        "step": step,
        "loss": float(loss.detach()),
        "norm": float(grad),
        **{k: float(v) for k, v in metrics.items()},
    }


@torch.inference_mode()
def evaluate_actions(policy, demos, val, size):
    """只累加固定验证帧中未填充动作元素的绝对误差。"""
    policy.eval()
    policy.reset()
    total = count = 0
    for i in range(0, len(val), size):
        batch = demos.batch(val[i : i + size])
        target = batch.pop("action")
        valid = ~batch.pop("action_is_pad")
        error = (policy.predict_action_chunk(batch) - target).abs()
        total += error[valid].sum().item()
        count += int(valid.sum()) * target.shape[-1]
    return total, count
