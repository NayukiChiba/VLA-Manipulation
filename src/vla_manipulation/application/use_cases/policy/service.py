"""按行处理同一仿真客户端的显式回合请求。"""

import json
from base64 import b64decode
from collections.abc import Callable
from math import isfinite
from typing import TextIO

from src.vla_manipulation.domain.policy.episode import bounded_action
from src.vla_manipulation.domain.policy.observation import RGB_BYTES, STATE_DIM


def _image(value):
    if not isinstance(value, str) or len(value) != 4 * ((RGB_BYTES + 2) // 3):
        raise ValueError("需要原始 RGB 字节的 Base64")
    raw = b64decode(value, validate=True)
    if len(raw) != RGB_BYTES or min(raw) == max(raw):
        raise ValueError("无效图像")
    return raw


def _observation(packet):
    if set(packet) != {"op", "state", "external", "wrist"}:
        raise ValueError("无效请求字段")
    state = packet["state"]
    if (
        not isinstance(state, list)
        or len(state) != STATE_DIM
        or not all(
            type(x) in (int, float) and isfinite(x) and abs(x) <= 3.4e38 for x in state
        )
    ):
        raise ValueError("状态必须为八个有限浮点数")
    return _image(packet["external"]), _image(packet["wrist"]), state


def stream(source: TextIO, sink: TextIO, begin: Callable, language: bool) -> None:
    """一行一个请求，拒绝非法请求后须重新开始回合。

    Args:
        source: 输入 JSON 行。
        sink: 仅返回 JSON 行，不包含模型加载日志。
        begin: 接受任务文本或空值，返回一个回合的预测器。
        language: 无语言基线禁止传入文本。
    """
    predict = None
    limit = 540_000
    while line := source.readline(limit):
        try:
            if len(line) == limit:
                while not line.endswith("\n") and (line := source.readline(limit)):
                    pass
                raise ValueError("请求过长")
            packet = json.loads(line)
            if not isinstance(packet, dict):
                raise ValueError("需要对象")
            if packet.get("op") == "reset":
                if set(packet) != ({"op", "instruction"} if language else {"op"}):
                    raise ValueError("重置字段错误")
                text = packet.get("instruction")
                if language and (
                    not isinstance(text, str) or not text.strip() or len(text) > 512
                ):
                    raise ValueError("无效指令")
                predict = begin(text)
                result = {"ready": True}
            elif packet.get("op") == "predict" and predict is not None:
                actions = predict(*_observation(packet))
                if not 1 <= len(actions) <= 10:
                    raise ValueError("动作块长度错误")
                result = {"actions": [bounded_action(a) for a in actions]}
            else:
                raise ValueError("请先 reset")
        except (ValueError, OverflowError, RecursionError):
            predict = None
            result = {"error": "invalid_request_or_action", "reset_required": True}
        print(json.dumps(result, allow_nan=False), file=sink, flush=True)
