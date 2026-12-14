# 工程架构与配置

训练、仿真、配对评测和交付验证共享一个命令入口。各项实验是否完成以运行记录为准。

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
│   ├── study.yaml              # 完整基准
│   ├── controlled.yaml         # 配对与扰动
│   ├── language.yaml           # 语言模型和选择阈值
│   ├── language_dev.yaml       # 开发用语
│   ├── schedule.yaml           # 执行前缀
│   └── snapshots/              # 去除凭据后的生效参数
├── notebooks/colab/
├── tests/
├── outputs/
│   ├── runs/                   # 原始日志
│   ├── dataset/                # 按示范划分的缓存
│   ├── studies/                # 评测清单和独立回合
│   ├── training/               # Drive 中的训练归档
│   ├── figures/
│   ├── videos/
│   └── evaluation/             # 逐组与逐回合记录
├── docs/
└── VLA-Manipulation-reports/   # 由主仓库忽略的独立私有仓库
```

## 如何执行一次评测

启动层解析参数，API 装配配置、策略、仿真器与日志适配器。应用层依次重置环境、获取观测、请求动作、执行并判定终止。领域层定义动作约束和指标，外层适配器负责读写第三方格式。训练和评测复用相同的观测转换和控制约定。

## 运行入口

入口形式为 `python main.py <command>`。首先阅读 [M1 环境记录](../course/plan/m1-environment.md)和[实验协议](./protocol.md)。

| 命令 | 职责 | 主要产物 |
| --- | --- | --- |
| `setup` | 验证运行环境和渲染 | 设备与版本记录 |
| `prepare-data` | 校验数据和划分 | 数据清单 |
| `train` | 训练共享 ACT | 权重、曲线、参数快照 |
| `eval` | 加载策略执行评测 | 原始记录与回放 |
| `serve` | 处理策略推理请求 | 带动作约定的动作块 |
| `study` | 完整基准及开发样本 | 分组结果和素材索引 |
| `ablate` / `audit` | 执行配对与消融、独立复算 | 归档与种子统计 |
| `check-language` / `check-schedule` | 开发集诊断 | 指令及动作调度记录 |
| `describe-model` / `export-model` | 核对基座、导出选定权重 | 推理包及文件摘要 |
| `verify-model` | [交付包的最小验证](./policy.md) | 一个独立回合及视频 |
| `verify` | 核对两次运行条件、轨迹与视频摘要 | 首个差异步和终止原因 |

## 参数与数据流

模块默认值 → 实验覆盖 → 本地 `.env` → 进程环境变量 → 显式启动参数。相对路径按仓库根目录解析。保存去除凭据的配置快照并绑定运行编号。原始日志在本地独立可读，SwanLab 用于观察过程。运行结果经校验后选取图表与统计量进入论文，论文无需启动仿真。
