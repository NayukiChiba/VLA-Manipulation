---
layout: home
hero:
  name: VLA Manipulation
  text: 让机械臂按指令抓取
  tagline: 在 LIBERO 中复现 SmolVLA，训练无语言 ACT 对照。先用仓库里的双视角回放核对一次抓取，再换指令、光照和动作执行长度。
  actions:
    - theme: brand
      text: 第一次运行
      link: /project/quickstart
    - theme: alt
      text: 命令速查
      link: /project/commands
    - theme: alt
      text: 中断后继续
      link: /project/reproduction
features:
  - title: 准备运行环境
    details: 选择本地、AutoDL 或 Colab，预览安装计划，检查显卡、渲染、权重与归档位置。
    link: /deployment/
  - title: 读懂一次抓取
    details: 从相机首帧跟到夹爪闭合，复算真实记录里的 77 个控制步，定位两条轨迹的第一处差异。
    link: /project/baseline
  - title: 训练与恢复 ACT
    details: 核对示范划分，重建第 1,001 步的抽样，按检查点恢复训练，用留出集误差选权重。
    link: /project/act
  - title: 比较五组策略
    details: 按任务、种子和初态配对，区分指令改写与光照变化，复算成功率、延迟和控制频率。
    link: /project/protocol
  - title: 沿命令读源码
    details: 从参数解析跟到策略调用和回合归档，用纯 Python 验证程序如何跳过已完成的回合。
    link: /project/architecture
  - title: 在 SwanLab 核对曲线
    details: 根据实验名区分训练与评测，核对更新步、验证误差、环境日志和离线回执。
    link: /deployment/tracking
---
