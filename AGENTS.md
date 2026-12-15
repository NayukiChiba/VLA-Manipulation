# AGENTS.md

使用 SmolVLA 在 LIBERO 环境执行语言指令，训练 ACT 对照并进行配对评测。使用 Python 3.12、uv、Ruff、pytest 和 VitePress。

开始处理任务前，先阅读与改动相关的规范。目录、运行入口和命令以本仓库的实际实现为准。

| 规范 | 适用事项 |
| --- | --- |
| [项目架构与组织](.agent/project-standards.md) | 模块职责、依赖方向、功能归属和应用入口 |
| [对外接口与兼容性](.agent/interfaces.md) | 公开入口、输入输出、错误处理和接口变更 |
| [配置管理](.agent/configuration.md) | 模块配置、加载顺序、路径解析和密钥来源 |
| [命名规范](.agent/naming.md) | 代码标识符、目录、配置键和外部字段 |
| [文档与代码注释](.agent/documentation.md) | 项目文档、公开成员、文档字符串和注释 |
| [Git 提交规范](.agent/git-commits.md) | 类型、作用域、中文主题、正文、页脚与命令示例 |

## 项目技能

项目技能放在 `.agent/skills/`。处理相关任务前，阅读对应的 `SKILL.md`，再按需查看其中引用的说明和脚本。

| 技能 | 适用事项 |
| --- | --- |
| [SwanLab Skill](.agent/skills/swanlab-skill/SKILL.md) | 用 SDK 记录实验，用 CLI 查询指标及日志，以及绘制和比较实验曲线 |

## 项目结构

从 [README](README.md) 查看命令，从[架构设计](./docs/project/control/architecture.md)定位代码，从[部署指南](docs/deployment/index.md)检查设备环境。

```text
main.py                       # 唯一业务入口
src/vla_manipulation/
├── launchers/                # cli.py 分派，args/ 分级注册命令
│   └── download.py           # uv 安装、依赖回退和 GPU 资源自检
├── api/                      # __init__.py 公开导出，_wiring.py 组装依赖
├── application/              # ports 定义接口，use_cases 组织步骤
├── domain/                   # learning、evaluation、policy、reporting 规则
└── infrastructure/           # 数据、模型、仿真、训练、存储、进程和图表
configs/                      # 统一路径、模块 YAML 和实验差异
data/libero/                  # 本机生成的训练示范，默认不提交
data/simulator/               # 本机仿真配置，默认不提交
scripts/                      # AutoDL、Colab 专有检查和 Drive 同步
docs/project/                 # 项目文档总览
├── usage/                    # 运行与查阅
├── control/                  # 控制原理与实现
└── experiments/              # 实验与证据
docs/deployment/              # 安装、设备与实验记录
notebooks/colab/              # 交互验证
tests/                        # 单元测试、真实回放样例和设备检查
outputs/runs/                 # 单次运行用 episodes/，批量评测用 eval/
├── eval/                     # 基准、曲线、联调和受控回合
├── training/                 # ACT 训练状态、权重和选模结果
├── swanlab/                  # 指标、回执与同步进度
├── logs/                     # 手动保留的运行日志
└── diagnostics/              # 环境、语言与调度检查
outputs/figures/              # 分析图表和回放
```

- `VLA-Manipulation-reports/` 是独立私有仓库，在其中工作先阅读它自己的 `AGENTS.md`。不要把私有仓库、署名、私人文件或密钥提交到公开项目。
- `outputs/` 只跟踪目录说明。已审查的匿名小样本放在 `tests/fixtures/`。换机验证见[运行与复现](./docs/project/usage/reproduction.md)。大文件与私有交付另行备份。公开 Git 不提交整批日志、训练断点或身份信息。SwanLab 使用经过筛选的训练指标与运行日志。

## 配置管理

- 运行参数按职责分别写入模块 YAML。字段和非敏感默认值在 YAML 中维护。给现有模块新增字段时编辑对应的 YAML。
- `configs/__init__.py` 负责加载和公开导出。调用方直接使用 `from configs import paths` 或导入对应模块的 `*_config`。
- 只在 `configs/platform.yaml` 选择 `local`、`autodl` 或 `colab`。默认保留 local。测试和部署可用进程变量 `VLA_PLATFORM` 临时覆盖。切换设备不修改模型、数据和训练参数。
- 配置目录、dotenv 文件和公共路径由 `configs/paths.yaml` 管理，相对路径基于仓库根目录解析。机器覆盖写入被忽略的 `configs/paths.local.yaml`。业务代码与平台脚本使用 `paths.root` 和相应字段，不推断目录层级，不散落机器路径。
- 模块参数按默认 YAML、选定的实验 YAML、`.env`、进程环境变量和显式启动参数的顺序覆盖。个人账号和 API Key 等凭据由环境或被 Git 忽略的 `.env` 提供。

## 运行与复现

- 在本地开发和执行轻量测试。仿真、推理、训练与正式评测在用户授权的 GPU 上运行。禁止在训练服务器上开发或改动运行中的检出。优先免费资源，额外付费先询问用户。正式批次固定同一张卡，不拼接跨设备结果。
- 每次 Colab 启动成功后，立即用输入框提醒用户挂载 Google Drive。确认授权后核对真实挂载点，禁止向未挂载的同名目录写入。只向 MyDrive 下的 VLA-Manipulation 项目归档，按运行编号复核摘要，结束后先核对备份，按照用户指示保留或释放运行时。
- 工作空间可沿用 Go2 的私有配置，SwanLab 使用独立项目。禁止将整个环境文件上传到云盘、笔记本、公开仓库或实验日志。私有交付由用户打包和发送。
- 根入口只负责 `download`、`baseline`、`act`、`ablate`、`reproduce`。ACT 训练示范通过 `act data prepare` 准备、`act data check` 校验。归档检查、分析绘图、回放处理及推理集成使用 Python 接口。依赖由外层指向内层，仿真和模型实现置于基础设施层。
- 每次正式运行固定代码、权重、数据版本和种子，保存实际配置与逐回合日志。SwanLab 用于比较实验，本地记录须能单独复算。实验名采用 `Platform-Model-Stage-Hash`，设备型号留在环境字段。遵守[实验协议](./docs/project/experiments/protocol.md)。
- 区分论文数字、上游结果、本项目实测和计划。记录第三方许可与复现边界，不把单回合验证写成正式结果。

## 开发与验证

- 完整安装使用 `uv run --no-project --python 3.12 main.py download`。安装逻辑在源码中维护。平台适配器只处理环境、设备与归档，避免重复安装入口。
- 在仓库根目录用 `uv sync --locked --inexact` 同步开发依赖。仿真和 SwanLab 共用同一个虚拟环境。基础依赖、仿真与分组可选依赖、开发工具分别维护在 `pyproject.toml` 的 `[project].dependencies`、`[project.optional-dependencies]` 和 `[dependency-groups].dev`。
- Python 导入使用仓库根目录下的绝对路径，如 `from src.vla_manipulation.api import study` 与 `from configs import paths`。测试、notebook 和文档示例遵循相同规则。
- 新功能同步更新测试和说明。运行 `uv run --no-sync ruff check .`、`uv run --no-sync ruff format --check .`，运行 `uv run --no-sync pytest`。检查 Python、notebook 和 Markdown 中的 Python 示例。
- 使用 Node.js 22 或更新版本运行 `npm --prefix docs ci` 和 `npm --prefix docs run docs:build`。按 GitHub Pages 的 DOCS_BASE 复核站内链接。部署由 GitHub Pages 工作流处理。
- Colab notebook 按单元格顺序验证，记录实际经过的步骤。SwanLab 测试位于 `tests/swanlab/`，云端检查用 CLI 回读。上传前检查源码和输出中的个人信息及凭据。配置变更后重启 kernel。仅将实际验证的环境步骤标为通过。

## Issue 与 PR

- 先按[议题规范](.agent/git-commits.md#issue-规范)查重。一个主议题覆盖一个独立验收目标，允许多个小 PR。已有目标的进度、验证、失败及后续步骤写评论，保持验收清单最新。
- 新议题使用[项目任务模板](.github/ISSUE_TEMPLATE/task.yml)和 `type(scope): 中文目标` 标题。命令行与 API 同样填写背景与目标、方案与产物、验证方式、验收清单。
- 部分交付仅关联主议题，所有验收项通过后才关闭。起草、推送、审查、Rebase 合入和合并后核验见[完整流程](.agent/git-commits.md#从-issue-到验收)。

## Git 提交规范

两个仓库都遵循 [Issue、PR 与合并流程](.agent/git-commits.md)。按功能命名分支，最小颗粒度提交，提交后推送并同步记录。只能通过验收后的 Rebase and merge 合入 main。

提交前阅读 [Git 提交规范与命令示例](.agent/git-commits.md)。按职责拆分独立提交，仓库规范、配置功能、部署说明、环境验证和实验结果各自归入对应的提交。

- 使用 Conventional Commits，格式为 `<type>(<scope>): <主题>`。类型用英文小写，作用域可省略，填写时用英文小写。
- 主题和正文使用中文。主题不超过 50 字，结尾不加句号。主题和正文之间空一行。
- 正文使用 Markdown 列表，**至少两条**，每条独占一行，说明改动和原因。
- 页脚与正文之间空一行。按实际情况用 `Refs #45` 关联问题、`Closes #123` 关闭问题，破坏性变更用 `BREAKING CHANGE: ...`。

```text
docs(evaluation): 补全基线与配对评测说明

- 区分开发回合与正式清单，避免重复计数
- 按归档路径列出核验步骤，方便跨设备查看记录
```
