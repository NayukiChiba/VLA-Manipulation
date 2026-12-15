# 命名规范

## Python 标识符

| 对象 | 格式 | 示例 |
| --- | --- | --- |
| 项目包、子包和模块文件 | `snake_case` | `vla_manipulation`、`evaluation`、`episode_store.py` |
| 公开函数和方法 | `snake_case` | `create_evaluator()`、`get_episode()` |
| 内部函数、方法和模块 | 单个前导下划线加 `snake_case` | `_parse_episode_id()`、`_reload_settings()`、`_loader.py` |
| 参数、变量和属性 | `snake_case` | `episode_id`、`active_episodes`、`self.data_dir` |
| 类、异常类和类型别名 | `PascalCase` | `EpisodeStore`、`EpisodeNotFoundError`、`EpisodeId` |
| 常量 | `UPPER_SNAKE_CASE` | `API_VERSION`、`CONFIG_DIR` |
| 项目维护的配置键、数据目录和缓存目录 | `snake_case` | `request_timeout_seconds`、`raw_episodes/`、`episode_cache/` |

- 函数名写动作，类型名写所代表的对象。例如，`load_settings()` 表示读取配置，`AppSettings` 表示读取后的配置对象。
- 带单位的值在命名中标明单位，例如 `retry_delay_seconds` 和 `max_file_size_bytes`。可由配置调整的值在配置文件中用同样明确的键名维护。
- `__init__.py`、`__main__.py` 和 `__init__()` 等 Python 约定名称按语言规则书写。

## HTTP 和外部字段

- HTTP 路由名称和路径占位符使用 `snake_case`。路由名称默认沿用处理函数名。例如，`GET /api/v1/episodes/{episode_id}` 对应 `get_episode()`，路由名称为 `get_episode`。
- 接口已发布时，继续使用契约规定的 HTTP 参数名、JSON 字段和文件格式字段。外部字段为 `episodeId` 时，在接口层显式映射到 Python 的 `episode_id`。

## 实验、指标和素材

| 对象 | 约定 | 示例 |
| --- | --- | --- |
| 有单位的值 | 标明单位与统计方式 | `latency_ms`、`control_hz`、`success_rate_pct` |
| 实验组 | 描述可复核差异 | `smolvla_base`、`language_only`、`adaptive_only`、`combined` |
| SwanLab 实验名 | `Platform-Model-Stage-Hash`，末段取来源 SHA-256 的前 8 位，显卡型号留在环境信息中 | `AutoDL-SmolVLA-Benchmark-b6ca1929` |
| 运行编号 | 组别、套件、种子、批次 | `combined_libero_goal_s42_r01` |
| 素材 | 任务、条件、回合与视角或内容 | `goal_t03_rewrite_s42_e07_wrist.mp4` |

GitHub 项目名为 `VLA-Manipulation`，Python 分发名为 `vla-manipulation`。命令使用短横线分词。上游模型标识、相机名称、任务套件、字段和历史日志保持原名，在适配层显式映射。区分训练种子与评测种子，保留实验组、条件、初始状态编号等独立字段，不依赖解析文件名计算结果。
