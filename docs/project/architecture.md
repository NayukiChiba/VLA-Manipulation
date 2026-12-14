# 工程架构与配置

已实现 M1 的统一入口、模型与评测配置、仿真适配和本地记录。下方保留后续训练、数据与服务模块的设计。

## 目录布局

```text
VLA-Manipulation/
├── main.py
├── src/vla_manipulation/
│   ├── domain/                 # 指令、观测、动作与指标规则
│   ├── application/            # 用例及策略、环境和记录接口
│   ├── infrastructure/         # LeRobot、LIBERO、CSV、SwanLab
│   ├── api/                    # 依赖组装与公开操作
│   └── launchers/args/         # 启动适配与参数注册
├── configs/
│   ├── __init__.py             # 显式导出只读配置
│   ├── _loader.py              # 读取、合并与解析路径
│   ├── paths.yaml
│   ├── model.yaml
│   ├── dataset.yaml
│   ├── training.yaml
│   ├── evaluation.yaml
│   ├── inference.yaml
│   ├── swanlab.yaml
│   ├── experiments/            # 实验组的差异
│   └── snapshots/              # 去除凭据后的生效参数
├── notebooks/colab/
├── tests/
├── datasets/
├── outputs/
│   ├── runs/                   # 原始日志
│   ├── checkpoints/            # 策略与预处理器
│   ├── figures/
│   ├── videos/
│   └── evaluation/             # 逐组与逐回合记录
├── docs/
└── VLA-Manipulation-reports/   # 由主仓库忽略的独立私有仓库
```

## 如何执行一次评测

启动层解析参数，API 装配配置、策略、仿真器与日志适配器。应用层依次重置环境、获取观测、请求动作、执行并判定终止。领域层定义动作约束和指标，外层适配器负责读写第三方格式。训练和评测复用相同的观测转换和控制约定。

## 已实现与规划中的命令

入口形式为 `python main.py <command>`。M1 实现了 `setup`、`eval` 和 `verify`，其余为规划。运行条件和验收状态见 [M1](../course/plan/m1-environment.md)。

| 命令 | 职责 | 主要产物 |
| --- | --- | --- |
| `setup` | 验证运行环境和渲染 | 设备与版本记录 |
| `prepare-data` | 校验数据和划分 | 数据清单 |
| `train` | 训练 ACT 或微调策略 | 权重、曲线、参数快照 |
| `eval` | 加载策略执行评测 | 原始记录与回放 |
| `serve` | 处理策略推理请求 | 带动作约定的动作块 |
| `study` | 批量执行配对与消融 | 分组结果和素材索引 |
| `verify` | 核对两次运行条件、轨迹与视频摘要 | 首个差异步和终止原因 |

## 参数与数据流

模块默认值 → 实验覆盖 → 本地 `.env` → 进程环境变量 → 显式启动参数。相对路径按仓库根目录解析。保存去除凭据的配置快照并绑定运行编号。原始日志在本地独立可读，SwanLab 用于观察过程。运行结果经校验后选取图表与统计量进入论文，论文无需启动仿真。
