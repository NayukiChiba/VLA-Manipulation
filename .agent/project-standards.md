# 项目架构与组织

本项目采用洋葱架构。以下为 M1 起的设计，按需创建模块。仓库根目录的 `main.py` 是项目唯一启动入口，Python 源码放在 `src/vla_manipulation/`，运行配置放在根目录的 `configs/`。在所需环境中以 `python main.py <command>` 启动功能。

```text
.
├── main.py                          # 项目唯一启动入口
├── configs/
│   ├── __init__.py                   # 显式加载并导出模块配置
│   ├── _loader.py                    # 通用 YAML 加载与路径解析
│   ├── evaluation.yaml               # 任务、种子与回合数
│   └── paths.yaml                    # 配置目录、dotenv 和输入输出路径
└── src/
    └── vla_manipulation/
        ├── __init__.py
        ├── domain/                   # 领域模型、业务规则和领域异常
        ├── application/              # 用例、输入输出类型和依赖接口
        ├── infrastructure/           # 存储、文件和外部服务的实现
        ├── api/                      # 对外导出、协议适配和依赖组装
        └── launchers/                # 启动适配与进程生命周期
            ├── __init__.py
            ├── cli.py                # 命令行入口
            ├── tui.py                # 终端界面入口，按需添加
            ├── web.py                # Web 进程入口，按需添加
            └── args/                 # 按功能定义命令行参数
```

| 位置 | 职责 | 示例 |
| --- | --- | --- |
| `domain/` | 定义业务实体、值对象和自身必须满足的约束 | `ActionChunk` 约束生成步数与执行步数 |
| `application/` | 执行用例、协调业务步骤，并定义用例需要的依赖接口 | `EvaluateEpisode` 通过策略与环境接口运行回合 |
| `infrastructure/` | 实现应用层接口，处理文件、数据库和外部服务的协议及数据映射 | `LiberoEnvironment` 将双路相机帧和本体状态转换为 `Observation` |
| `api/` | 集中导出公开 Python 接口，定义 HTTP 路由及请求响应模型，并在组装处为用例注入依赖 | `create_evaluator()` 组装评测用例、模型和仿真环境 |
| 根目录 `main.py` | 提供统一启动入口，将启动交给 `launchers` | `python main.py serve` |
| `launchers/` | 仅放 CLI、TUI、Web 启动适配及 `args/` 参数定义 | `cli.py` 把解析后的参数交给应用接口 |
| 根目录 `configs/` | 按模块维护 YAML，集中解析路径，显式导出只读配置 | 通过 `from configs import evaluation_config, paths` 读取模块配置和公共路径 |

## 依赖和调用方向

- `domain` 保持独立。`application` 依赖 `domain`，并在应用层声明存储、时钟或外部服务接口。`infrastructure` 依赖接口定义并实现它们。
- `api` 的组装代码从根目录 `configs` 获取配置，创建基础设施实现并注入用例。领域和应用层通过参数或依赖接口获得所需的数据和能力。
- 启动层负责启动方式，接口层负责边界转换，用例负责执行流程。例如，CLI 解析套件和种子，API 组装策略与环境，`EvaluateEpisode` 编排回合，记录适配器写入 CSV。
- 启动层集中注册命令。参数放在 `launchers/args/` 下按功能维护，覆盖值由启动适配传给应用接口。仿真、训练和评估流程放在应用层及对应的基础设施实现中。环境安装、依赖同步和云端配置在 `docs/deployment/` 中维护。

详见 [对外接口与兼容性](interfaces.md) 和 [配置管理](configuration.md)。

## 变更与验证

领域规则不依赖 Torch、仿真器或文件系统。优先复用 LeRobot 的训练与评测能力。Notebook 只串联已有操作。目标结构见[架构设计](../docs/project/architecture.md)。

新能力先明确输入输出和失败条件。纯规则使用固定样本测试，外部依赖用替身验证应用流程，最后在目标设备验证完整回合。GPU 测试与普通单测分开。运行时数据和权重留在被忽略的目录中。
