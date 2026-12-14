# Git 提交规范

## 分支命名

使用 `<类型>/<功能描述>`，功能描述用英文小写和短横线，说明该分支交付的能力或文档。工程示例为 `feat/smolvla-libero-evaluation`，论文示例为 `docs/smolvla-environment-report`。分支名不加 issue 编号或课程阶段前缀，关联关系写入提交页脚和 PR。

## 从 Issue 到验收

1. 在对应仓库先查重再写 Issue。记录背景、目标、方案、产物、验证命令和验收项。向用户提供链接。研究任务登记基准条件、预算和证据位置。
2. 从最新 main 开功能分支，先写 PR 说明。首个有效提交推送后立即创建 Draft PR，关联 Issue。已有分支直接补齐 PR，注明包含的早期改动。
3. 每次只提交一个能独立审查的改动。逐步向用户说明做了什么、为何调整、如何验证。每次推送后将提交、失败尝试、修正、测量结果和待办同步到 PR 与 Issue，不写入敏感内容。
4. 验收前核对差异、检查项、CI 和审查意见。实验记录包含实际执行的提交、运行编号、样本数与失败条件。跨仓库工作分别验收，公开记录不依赖私有链接。
5. 验收通过后转为可审查 PR，在 GitHub 用 Rebase and merge 合入 main，保留各个提交。确认 PR 状态为 MERGED，记录合入后的提交号、与实验代码的对应关系及证据，再关闭已满足要求的 Issue。未完成项保持开放。
6. 同步本地 main，确认工作区干净。若存在未推送提交先核对并保留，禁止强推主线。按相同流程开始下一项。

## 按职责拆分

按职责拆分独立提交。配置功能、部署说明、环境验证和仓库规范分别归入对应的提交。主工程与课程论文仓库分别检查、暂存和提交。提交前用 `git status --short`、`git diff --cached --stat` 和 `git diff --cached --check` 复核范围、格式与敏感信息。

## 提交格式

遵循 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/)。作用域与页脚按需填写。

```text
<type>(<scope>): <主题>

<正文>

<页脚>
```

## 规则

- `type`：英文小写。常用 `feat` / `fix` / `docs` / `style` / `refactor` / `perf` / `test` / `build` / `ci` / `chore` / `revert`
- `scope`：英文小写，可选，表示改动范围，如 `data`、`model`、`docs`、`ci`
- 主题与正文：**中文**，简洁明确；主题不超过 50 字，结尾不加句号；主题与正文之间空一行
- 正文：用 Markdown 列表逐条说明改动点与原因，**至少 2 条**，每条一行保持简洁
- 页脚：关联 issue 用英文关键词，如 `Closes #123`、`Refs #45`；破坏性变更写 `BREAKING CHANGE: ...`

## 命令示例

以下两种写法都能保留段落和列表。示例中的问题编号仅供演示，未关联问题时省略页脚。

```bash
# 1. 多个 -m，每个 -m 是一个段落
git commit -m "feat(data): 整理 LIBERO 示范轨迹" -m "- 按套件和任务划分示范轨迹
- 记录数据版本，避免不同批次混用

Closes #12"

# 2. heredoc 写入完整 Markdown 格式
git commit -F - <<'EOF'
feat(data): 整理 LIBERO 示范轨迹

- 按套件和任务划分示范轨迹
- 记录数据版本，避免不同批次混用

Closes #12
EOF
```

## 修复示例

```text
fix(eval): 修正超时回合的成功率统计

- 将未成功的超时回合计入分母，防止高估成功率
- 补充全超时与提前成功的回归测试

Refs #34
```

正文用简短的句子交代改动及原因，避免逐行复述差异。
