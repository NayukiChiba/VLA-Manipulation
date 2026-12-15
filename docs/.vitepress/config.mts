import { defineConfig } from 'vitepress'
import { courseSidebar } from '../course/sidebar'

export default defineConfig({
  title: 'VLA Manipulation',
  description: 'SmolVLA 桌面操作、ACT 训练与 LIBERO 闭环评测',
  lang: 'zh-CN',
  base: process.env.DOCS_BASE || '/',
  themeConfig: {
    nav: [
      { text: '项目文档', link: '/project/', activeMatch: '^/project/(?!commands|protocol)' },
      { text: '命令速查', link: '/project/commands' },
      { text: '环境部署', link: '/deployment/', activeMatch: '^/deployment/' },
      { text: '实验协议', link: '/project/protocol' }
    ],
    sidebar: {
      ...courseSidebar,
      '/project/': [
        { text: '开始复现', items: [
          { text: '路线与选型', link: '/project/' },
          { text: '第一次运行', link: '/project/quickstart' },
          { text: '命令速查', link: '/project/commands' },
          { text: '配置与路径', link: '/project/configuration' },
          { text: '分阶段执行与恢复', link: '/project/reproduction' }
        ] },
        { text: '训练与评测', items: [
          { text: 'SmolVLA 单回合与基准', link: '/project/baseline' },
          { text: '示范下载与划分', link: '/project/dataset' },
          { text: 'ACT 训练与选模', link: '/project/act' },
          { text: '指令处理与动作调度', link: '/project/improvement' },
          { text: '评测协议与统计复算', link: '/project/protocol' }
        ] },
        { text: '源码与论文', items: [
          { text: '工程架构与 Python 接口', link: '/project/architecture' },
          { text: '观测、动作与推理包', link: '/project/policy' },
          { text: '论文四维对照', link: '/project/reading' },
          { text: '文献、权重与软件', link: '/project/references' }
        ] }
      ],
      '/deployment/': [
        { text: '环境部署', items: [
          { text: '环境与验收', link: '/deployment/' },
          { text: 'Linux GPU 与 AutoDL', link: '/deployment/local-gpu' },
          { text: 'Google Colab', link: '/deployment/colab' },
          { text: 'SwanLab 实验记录', link: '/deployment/tracking' }
        ] },
        { text: '安装完成后', items: [
          { text: '第一次运行', link: '/project/quickstart' },
          { text: '命令速查', link: '/project/commands' },
          { text: '分阶段执行与恢复', link: '/project/reproduction' }
        ] }
      ]
    },
    socialLinks: [{ icon: 'github', link: 'https://github.com/NayukiChiba/VLA-Manipulation' }],
    outline: { label: '本页目录', level: [2, 3] },
    docFooter: { prev: '上一页', next: '下一页' },
    search: { provider: 'local' }
  }
})
