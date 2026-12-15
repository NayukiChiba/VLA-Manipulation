# 对外接口与兼容性

下述接口用回合查询演示分层与错误映射，属于设计示例。M1 起按需实现，已发布入口以实际代码为准。

## API 分类与存放位置

以下路径以 `src/vla_manipulation/` 为基准。

| 类别 | 位置 | 示例与调用方 |
| --- | --- | --- |
| 对外 Python API | `api/__init__.py` | 显式导出 `create_episode_service`、`EpisodeResult`、`EpisodeNotFoundError`，供其他包或工具导入 |
| 对外 HTTP API | `api/http/routes/` | `episodes.py` 中的 `GET /api/v1/episodes/{episode_id}`，供客户端调用 |
| HTTP 请求和响应模型 | `api/http/schemas/` | `episodes.py` 中的 `CreateEpisodeRequest` 和 `EpisodeResponse` |
| 仅项目内部使用的应用 API | `application/use_cases/`、`application/ports/` | `GetEpisode` 供项目入口调用，`EpisodeRepository` 供基础设施层实现 |
| 仅接口层使用的组装代码 | `api/_wiring.py` | 读取配置，创建回合存储和用例，供 Python 工厂和 HTTP 应用复用 |

内部 API 通常以 Python 接口供本项目调用。确有内部 HTTP 消费方时，将路由放在 `api/http/internal/`，使用独立路由前缀和访问控制，只向授权的内部调用方开放。

## 调用示例

外部 Python 调用方从包的公开入口导入服务与异常。

```python
from src.vla_manipulation.api import EpisodeNotFoundError, create_episode_service

service = create_episode_service()
try:
    result = service.get_episode(episode_id="episode_123")
except EpisodeNotFoundError:
    print("回合记录不存在")
else:
    print(result.episode_id)
```

同一能力通过 HTTP 暴露时，请求为 `GET /api/v1/episodes/episode_123`。API 层校验 `episode_id` 后调用同一用例。找到回合记录时返回约定的响应字段，缺失时将 `EpisodeNotFoundError` 映射为 HTTP 404。若既有 JSON 契约使用 `episodeId`，由响应模型从内部的 `episode_id` 映射到该字段。

内部接口可以写在 `application/ports/episode_repository.py`，供用例和基础设施之间调用。应用层使用以下协议，基础设施层可以分别提供数据库实现和用于测试的内存实现。

```python
from typing import Protocol

from src.vla_manipulation.domain.episode import Episode


class EpisodeRepository(Protocol):
    """定义查找回合记录所需的存储能力。"""

    def get(self, episode_id: str) -> Episode | None:
        """按编号查找回合记录。

        Args:
            episode_id: 用例已校验的回合记录编号。

        Returns:
            匹配的回合记录。编号不存在时返回 None。
        """
        ...
```

## 变更规则

- 对外导出通过 `api/__init__.py` 明确维护。内部用例、存储接口和组装细节保留在各自模块。
- 在接口层校验参数类型、必填字段和协议格式。涉及业务状态的约束交给用例或领域模型。
- 修改公开接口前核对参数名、默认值、响应结构和错误语义。必须引入破坏性变更时，按项目版本约定提供迁移说明，并同时更新调用示例。

## 策略、环境与评测约定

| 边界 | 输入输出与必要说明 |
| --- | --- |
| 环境 → 策略 | 任务指令、相机帧、本体状态。说明视角、颜色通道、形状、数据类型、单位与时间步 |
| 策略 → 控制器 | 动作块及执行长度。说明坐标系、绝对或增量控制、归一化、夹爪方向与控制频率 |
| 评测 → 记录 | 运行编号、条件、任务、种子、初始状态编号、成功标记、结束原因、步数、计时口径和素材位置 |
| 权重 → 推理 | 基座与适配器版本、预处理器、归一化统计和动作配置须配套 |

## 校验与错误

进入回合前检查特征名称、维度、有限值、控制模式和版本。错误包含出错字段与可操作的原因，屏蔽令牌。模型加载、环境初始化和记录失败时让命令以非零状态退出。任务失败、超时和基础设施异常分开记录。回合重置时清空动作队列与历史状态。

## 兼容性

上游字段在适配器显式转换，禁止隐式调整单位和维度顺序。变更已发布的参数、日志字段、指标分母或错误语义前核对读写方，补充回归样例、版本说明和迁移方式。
