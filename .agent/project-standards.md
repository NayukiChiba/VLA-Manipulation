# 项目架构与组织

根入口 `main.py` 委托 `src/vla_manipulation/launchers/cli.py`。依赖向内，平台细节只在外层出现。安装环境时由 `launchers/download.py` 读取路径、同步依赖并调用平台适配器，普通业务启动只调用公开 API。新增功能前对照[架构设计](../docs/project/control/architecture.md)核对职责与调用方。

| 位置 | 职责 | 现有例子 |
| --- | --- | --- |
| `domain/` | 数据约束和纯规则 | `evaluation/study.py` 定义 Case 和状态分配 |
| `application/` | 组织步骤，通过 ports 访问外部能力 | `use_cases/training/optimization.py` 编排更新、验证和保存 |
| `infrastructure/` | 读写外部格式、模型与设备操作 | `simulation/rollout.py` 按需创建环境与策略 |
| `api/` | 只在包入口显式导出公开函数，组装细节放在 `_wiring.py` | `study`、`train`、`audit` |
| `launchers/` | 参数分级注册、分派、进程退出和引导安装 | `args/training/act.py` 定义 ACT 命令组 |
| `configs/` | 解析 YAML、路径和模块覆盖 | `from configs import paths` |
| `scripts/` | 接收解析后的配置，完成平台专用绑定、挂载检查和归档同步 | `scripts/autodl/`、`scripts/colab/` |

## 依赖和调用方向

- `domain` 保持独立。`application` 依赖 `domain`，并在应用层声明存储、时钟或外部服务接口。`infrastructure` 依赖接口定义并实现它们。
- `api` 的组装代码从根目录 `configs` 获取配置，创建基础设施实现并注入用例。领域和应用层通过参数或依赖接口获得所需的数据和能力。
- 启动层负责启动方式，接口层负责边界转换，用例负责执行流程。例如，CLI 解析套件和种子，API 组装策略与环境，`run_episode` 编排回合，归档适配器保存结果。
- 启动层只有 `download.py` 可导入通用的 `scripts` 平台接口。具体平台名、驱动绑定和挂载约束保留在 `scripts/` 与配置包。所有依赖安装、可选组回退和资源自检调度都在源码中维护。
- 启动层只注册 `download`、`baseline`、`act`、`ablate`、`reproduce` 五个顶层命令。ACT 示范操作由 `args/training/act.py` 调用同目录下的 `data.register` 注册。`act data check` 校验示范，`act check ACT_RUN` 核验训练选出的权重。
- 离线分析、归档复核、推理集成与补传使用 Python 接口。参数放在 `launchers/args/` 下按功能维护，覆盖值由启动适配传给应用接口。仿真、训练和评估流程放在应用层及对应的基础设施实现中。安装与平台脚本也必须从路径配置取值。可配置的目录与归档内部格式分开管理。环境安装、依赖同步和云端配置在 `docs/deployment/` 中维护。

详见 [对外接口与兼容性](interfaces.md) 和 [配置管理](configuration.md)。

## 变更与验证

领域规则不依赖 Torch、仿真器或文件系统。优先复用 LeRobot 的训练与评测能力。Notebook 只串联已有操作。实际结构见[架构设计](../docs/project/control/architecture.md)。

新能力先明确输入输出和失败条件。纯规则使用固定样本测试，外部依赖用替身验证应用流程，最后在目标设备验证完整回合。GPU 测试与普通单测分开。只将已核验的匿名小样本放入 `tests/fixtures/`，文档插图放入对应文档目录。原始批量归档和权重另行保存。
