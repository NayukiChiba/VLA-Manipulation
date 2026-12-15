# 工程架构

从仓库根目录运行 `python main.py <命令>`。定位一个功能时，先看启动参数，再看应用用例，最后看具体的模型、环境和存储实现。

```text
main.py
configs/                           # 模块 YAML、路径与实验覆盖
src/vla_manipulation/
├── launchers/
│   ├── cli.py                     # 分派命令，显示结果和错误
│   ├── download.py                # 由 uv 引导依赖安装与资源检查
│   └── args/
│       ├── runtime.py             # download、reproduce
│       ├── evaluation/            # baseline、ablate
│       └── training/              # data、act
├── api/
│   ├── __init__.py                # 公开 Python 函数和 __all__
│   └── _wiring.py                 # 绑定配置与具体依赖
├── application/
│   ├── ports/                     # 训练、回合执行与归档读取接口
│   └── use_cases/
│       ├── execution/             # 资源自检和多阶段顺序
│       ├── training/              # 预算、训练分段、验证和选模
│       ├── evaluation/            # 评测设计、回合、对照与复算
│       ├── policy/                # 指令选择与动作执行
│       └── reporting/             # 结果组织和报告数据
├── domain/                        # 可独立测试的规则
│   ├── learning/                  # 示范划分和采样
│   ├── evaluation/                # 成功判定、配对、指标
│   ├── policy/                    # 观测和动作约定
│   └── reporting/                 # 曲线与图表数据规则
└── infrastructure/
    ├── datasets/                  # 读取视频与轨迹、构造批次
    ├── policies/                  # SmolVLA、ACT、指令检索
    ├── training/                  # Torch 更新、验证与检查点
    ├── simulation/                # LIBERO、双相机、回合记录
    ├── storage/                   # 归档、签名与完整性校验
    ├── reporting/                 # 绘图、媒体编码、SwanLab
    └── runtime/                   # 解释器、版本与进程锁
scripts/                           # 平台适配、设备校验和 Drive 同步
tests/                             # 单元测试、离线复核和设备检查
```

## 从命令定位代码

| 入口 | 应用层处理 | 外部实现 |
| --- | --- | --- |
| `baseline plan` | `evaluation/plans.py` 构造套件、任务、种子和初态组合 | 只读取配置 |
| `baseline run` | `evaluation/study.py` 校验协议，逐项跳过已验收的样本 | `simulation/rollout.py` 首次需要时加载策略，`storage/studies.py` 保存回合 |
| `act train`、`act resume` | `training/session.py` 核对预算与数据，`optimization.py` 安排更新、验证和保存 | `training/act_training.py` 管理模型和优化器，`reporting/training.py` 记录曲线 |
| `ablate run` | `evaluation/ablation.py` 绑定验证集选中的权重 | 五组共用场景、控制接口和存储 |
| `reproduce` 阶段核验 | `evaluation/audit.py` 核对清单后调用领域统计 | `storage/reader.py` 逐个读取回合，内存中无需保留整批视频 |

## 安装与平台配置

`launchers/download.py` 读取配置，调用 uv 按锁文件安装依赖，并在目标解释器中执行资源自检。`configs/platform.yaml` 选择平台，`configs/paths.yaml` 提供路径。安装器把解析结果传给 `scripts`，由 AutoDL 适配器绑定数据盘与 GPU，或由 Colab 适配器核验 Drive。后续运行时重新检查，避免跨进程丢失渲染设置。查看帮助、预览计划和只安装依赖都不会初始化归档。

## 依赖边界

领域层只处理数据与规则。应用层通过参数和 `ports` 接口使用外部能力。基础设施层实现接口。启动层只从公开 API 调用业务功能。离线统计、视频加工和外部服务只提供 Python 接口。新增训练命令时，在对应的 `launchers/args/` 子包注册参数，在 `cli.py` 转发，在应用层实现步骤。依赖方向与离线导入由 `tests/test_architecture.py` 检查。

`configs/paths.yaml` 管理目录。训练数据默认放在 `data/libero/`，仿真器配置放在 `data/simulator/`，实验记录放在 `outputs/runs/`，图表和选出的回放放在 `outputs/figures/`。详见[换机与恢复](./reproduction.md)、[配置与部署](../deployment/index.md)及[实验协议](./protocol.md)。
