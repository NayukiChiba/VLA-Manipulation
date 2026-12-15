# AGENTS.md

《具身智能与机器人VLA模型》研究生课程项目，选择赛道 A，在 LIBERO 中研究自然语言指令下的桌面操作。项目使用 Python 3.12 和 uv，Ruff 负责代码检查与格式化，课程文档使用 VitePress。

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

当前已有 M1 单回合入口、课程文档和独立论文模板。以下是按阶段实现的目标结构，使用前先核对文件和命令是否已经存在。

```text
main.py                   # 唯一运行入口
src/vla_manipulation/
├── domain/               # 观测、动作、指令、评测规则
├── application/          # 数据准备、训练、推理、评测及依赖接口
├── infrastructure/       # LeRobot、LIBERO、日志与存储适配
├── api/                  # 公开接口与依赖组装
└── launchers/            # 启动适配与 args/ 参数定义
configs/                  # 按模块维护运行配置
├── __init__.py           # 显式导出公共路径与各模块配置
├── _loader.py            # YAML 加载、环境覆盖和路径解析
├── paths.yaml            # 配置目录、dotenv 文件和公共路径
├── model.yaml            # 基座、处理器与动作约定
├── dataset.yaml          # 数据来源、版本、划分与混比
├── training.yaml         # 训练参数与检查点
├── evaluation.yaml       # 任务、测试条件、回合数与种子
├── inference.yaml        # 指令处理与动作执行
├── swanlab.yaml          # 非敏感实验记录配置
├── experiments/          # 各组相对默认值的差异
└── snapshots/            # 实际生效的配置归档
docs/
├── index.md              # 项目文档首页
├── course/               # 课程全流程、要求、阶段计划与核对表
├── project/              # 技术选型、架构与实验协议
├── deployment/           # Colab 与本地 Linux GPU
└── .vitepress/           # 站点配置与文档导航
notebooks/colab/          # 交互环境
tests/                    # 单测及环境验证
├── colab/                # GPU、仿真渲染与存储验证
└── swanlab/              # 登录及指标上传验证
outputs/                  # 运行记录、权重、图表、视频和评测清单
```

- 根目录 `README.md` 提供简介和已验证入口。项目使用和复现说明放在 `docs/project/`，从[架构设计](docs/project/architecture.md)定位功能。
- 从[课程全流程](docs/course/index.md)进入课程资料。按[作业要求](docs/course/requirements/index.md)核对原件，按[阶段计划](docs/course/plan/index.md)记录进度。配置 Colab、挂载 Drive 或恢复运行时查阅[部署指南](docs/deployment/colab.md)。
- `VLA-Manipulation-reports/` 是独立私有仓库，在其中工作先阅读它自己的 `AGENTS.md`。不要把论文仓库、署名、课程原件或密钥提交到公开项目。

## 配置管理

- 运行参数按职责分别写入模块 YAML。字段和非敏感默认值在 YAML 中维护。给现有模块新增字段时编辑对应的 YAML。
- `configs/__init__.py` 负责加载和公开导出。调用方直接使用 `from configs import paths` 或导入对应模块的 `*_config`。
- 配置目录、dotenv 文件和公共路径由 `configs/paths.yaml` 管理，相对路径基于仓库根目录解析。
- 模块参数按默认 YAML、选定的实验 YAML、`.env`、进程环境变量和显式启动参数的顺序覆盖。个人账号和 API Key 等凭据由环境或被 Git 忽略的 `.env` 提供。

## 运行与复现

- 本项目的仿真、训练、模型推理和实际评测只在 Colab GPU 运行。Mac 只做开发、轻量测试、文档和论文编译。优先免费 GPU，额度不足先归档并询问用户，未经确认不产生付费算力消耗。
- 每次 Colab 启动成功后，立即用输入框提醒用户挂载 Google Drive。确认授权后核对真实挂载点，禁止向未挂载的同名目录写入。只向 MyDrive 下的 VLA-Manipulation 项目归档，按运行编号复核摘要，结束后同步、卸载并释放本项目的会话。
- 工作空间可沿用 Go2 的私有配置，SwanLab 使用独立项目。禁止将整个环境文件上传到云盘、笔记本、公开仓库或实验日志。脱敏复核包与本地 `outputs/course/` 分开维护，课程压缩包和发送由用户处理。
- 从根目录以 `python main.py <command>` 启动已实现的流程。依赖由外层指向内层，仿真和模型实现置于基础设施层。
- 每次正式运行固定代码、权重、数据版本和种子，保存实际配置与逐回合日志。SwanLab 用于比较实验，本地记录须能单独复算。遵守[实验协议](docs/project/protocol.md)。
- 区分论文数字、上游结果、本项目实测和计划。记录第三方许可与复现边界，不把单回合验证写成正式结果。

## 开发与验证

- 在仓库根目录用 `uv sync` 同步依赖。运行依赖声明在 `pyproject.toml` 的 `[project].dependencies`，开发工具维护在 `[dependency-groups].dev`。
- Python 导入使用仓库根目录下的绝对路径，如 `from src.vla_manipulation.api import study` 与 `from configs import paths`。测试、notebook 和文档示例遵循相同规则。
- 新功能同步更新测试和说明。运行 `uv run ruff check .`、`uv run ruff format --check .`，有测试后运行 `uv run pytest`。检查 Python、notebook 和 Markdown 中的 Python 示例。
- 使用 Node.js 22 或更新版本运行 `npm --prefix docs ci` 和 `npm --prefix docs run docs:build`。按 GitHub Pages 的 DOCS_BASE 复核站内链接。部署由 GitHub Pages 工作流处理。
- Colab 和 SwanLab notebook 按单元格顺序交互验证，记录实际经过的步骤。上传前检查源码和输出中的个人信息及凭据。配置变更后重启 kernel。仅将实际验证的环境步骤标为通过。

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
docs(course): 补全仿真复现与课程提交要求

- 按课程原件区分必做项和建议项，避免误读评测预算
- 将每类提交物关联到验收步骤，便于复核材料
```
