# VLA Manipulation

武汉大学《具身智能与机器人VLA模型》研究生课程项目，选择 **赛道 A · 桌面与通用操作**。在 LIBERO 中复现 SmolVLA，研究同一条指令换一种说法后，机械臂能否稳定完成任务。

**当前进度**　课程要求与实验设计已整理，下一步是在 Linux GPU 上验证官方权重。训练、评测和推理服务将在 M1 起逐步实现。

| 阅读目的 | 入口 |
| --- | --- |
| 了解作业与截止时间 | [课程全流程](docs/course/index.md) · [评分标准](docs/course/requirements/schedule.md) · [阶段计划](docs/course/plan/index.md) |
| 理解复现与改进 | [选型](docs/project/index.md) · [策略接口](docs/project/policy.md) · [改进假设](docs/project/improvement.md) · [实验协议](docs/project/protocol.md) |
| 准备开发环境 | [工程架构](docs/project/architecture.md) · [环境部署](docs/deployment/index.md) · [开发约定](AGENTS.md) |
| 整理课程论文 | [论文索引](docs/course/reports.md) · [提交核对表](docs/course/checklist.md) |

## 本地阅读

安装 Node.js 22 或更新版本，在仓库根目录运行以下命令。

```bash
npm --prefix docs ci
npm --prefix docs run docs:dev
```

用 `npm --prefix docs run docs:build` 构建，`npm --prefix docs run docs:preview` 预览。GitHub Pages 工作流根据仓库名设置 `DOCS_BASE`，首次部署需在 Pages 中选择 GitHub Actions。

## 实验与论文

主仓库使用 Python 3.12、uv、Ruff 和 pytest。复现以 [LeRobot](https://github.com/huggingface/lerobot)、[SmolVLA 权重](https://huggingface.co/lerobot/smolvla_libero)和 [LIBERO](https://github.com/Lifelong-Robot-Learning/LIBERO) 为起点。版本和许可证在[来源页](docs/project/references.md)登记。正式结论以本项目原始日志为准。

课程论文由独立私有仓库维护。查看本站无需访问论文源码。请勿将个人署名、课程原件、模型缓存或私有论文目录加入主仓库。
