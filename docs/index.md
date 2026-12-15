---
layout: home
hero:
  name: VLA Manipulation
  text: 在两只黑碗中抓对目标
  tagline: 把盘子与小瓷碗之间的黑碗放到盘上。跟着双视角回放，在 LIBERO 中复现 SmolVLA、训练 ACT，再检验换个说法和提前观察会怎样影响操作。
  actions:
    - theme: brand
      text: 阅读项目文档
      link: /project/
    - theme: alt
      text: 第一次运行
      link: /project/usage/quickstart
    - theme: alt
      text: 命令速查
      link: /project/usage/commands
features:
  - title: 如何对照两段回放？
    details: 用同一任务的两个初态练习逐帧定位，比较夹爪何时闭合。完整评测仍在进行。
    link: /project/experiments/sample
  - title: 第 42 步用的是哪一帧？
    details: 打开真实回合包，从动作块查到第 40 帧，逐项复算 83 个控制步、9 次推理与 84 帧视频。
    link: /project/experiments/evidence
  - title: 环境如何判断抓对了碗？
    details: 从物体身份、接触和相对位置理解成功条件，再用六步小实验观察策略何时重新看向桌面。
    link: /project/control/control
  - title: 如何训练无语言 ACT？
    details: 准备四个任务的示范，重建训练批次，读取损失，恢复优化器与随机数状态，用验证误差选模。
    link: /project/control/act
  - title: 如何分阶段跑完实验？
    details: 查清 1,200 个基准回合和 900 个受控回合的执行顺序、预算上限、配对方式和断点。
    link: /project/usage/batch-commands
  - title: 换机器后从哪里继续？
    details: 选择本地、AutoDL 或 Colab。检查磁盘、设备与渲染，找回原实验归档和 SwanLab 记录。
    link: /deployment/
---
