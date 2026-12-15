"""受控比较只改变指令、光照和登记的策略因素。"""

from src.vla_manipulation.domain.evaluation.study import Case, benchmark

GROUPS = ("act", "smolvla", "language", "adaptive", "combined")
CONDITIONS = ("standard", "paraphrase", "lighting")


def controlled(
    study: dict, settings: dict, forbidden: list[str], development: bool = False
) -> list[Case]:
    """构造正式或仅状态 46 的开发矩阵。

    Args:
        study: 基准的共同时间上限和种子。
        settings: 固定的光照强度和改写。
        forbidden: 训练和开发用语，不得出现在正式改写中。
        development: 使用开发状态与开发表达。
    """
    samples = benchmark(study, True)
    phrases = settings["paraphrases"]
    if set(phrases) != set(study["limits"]) or not 0 < settings["lighting_scale"] < 1:
        raise ValueError("条件与套件配置不匹配")

    def normalized(text):
        return " ".join(text.strip(" .!").lower().split())

    words = {normalized(s) for s in forbidden}
    for group in phrases.values():
        if len(group) != 5:
            raise ValueError("各套件须提供五条改写")
        for s in group:
            if not normalized(s) or normalized(s) in words:
                raise ValueError("正式表达缺失、重复或与开发数据重合")
            words.add(normalized(s))
    return [
        Case(
            c.suite,
            0,
            seed,
            c.initial_state if development else 31 + 5 * i + k,
            c.max_steps,
            group,
            condition,
        )
        for c in samples
        for i, seed in enumerate(study["seeds"][:1] if development else study["seeds"])
        for k in range(1 if development else 5)
        for condition in CONDITIONS
        for group in GROUPS
    ]


def instruction(case: Case, original: str, settings: dict, dev: dict) -> str:
    """仅在改写工况选择固定文本，提交给策略的接口不含任务标签。"""
    if case.condition != "paraphrase":
        return original
    if case.initial_state == 46:
        return dev["positive"][case.suite][0]
    if not 31 <= case.initial_state <= 45:
        raise ValueError("改写初态未登记")
    return settings["paraphrases"][case.suite][(case.initial_state - 31) % 5]
