import { defineConfig } from 'vitepress'

export default defineConfig({
  title: 'VLA Manipulation',
  description: 'SmolVLA 桌面操作、ACT 训练与 LIBERO 闭环评测',
  lang: 'zh-CN',
  base: process.env.DOCS_BASE || '/',
  themeConfig: {
    nav: [
      { text: '项目文档', link: '/project/', activeMatch: '^/project/' },
      { text: '环境部署', link: '/deployment/', activeMatch: '^/deployment/' },
      { text: '实验协议', link: '/project/protocol' }
    ],
    sidebar: {
      '/project/': [
        { text: '复现设计', items: [
          { text: '项目与选型', link: '/project/' },
          { text: '运行、路径与恢复', link: '/project/reproduction' },
          { text: '工程架构与配置', link: '/project/architecture' },
          { text: '模型与动作接口', link: '/project/policy' }
        ] },
        { text: '研究与评测', items: [
          { text: '论文四维对照', link: '/project/reading' },
          { text: '改进假设', link: '/project/improvement' },
          { text: '四任务示范', link: '/project/dataset' },
          { text: '无语言 ACT 对照', link: '/project/act' },
          { text: '实验协议', link: '/project/protocol' },
          { text: '文献、权重与软件', link: '/project/references' }
        ] }
      ],
      '/deployment/': [
        { text: '环境部署', items: [
          { text: '环境与验收', link: '/deployment/' },
          { text: 'Google Colab', link: '/deployment/colab' },
          { text: 'SwanLab 实验记录', link: '/deployment/tracking' },
          { text: 'Linux GPU 与 AutoDL', link: '/deployment/local-gpu' }
        ] }
      ]
    },
    socialLinks: [{ icon: 'github', link: 'https://github.com/NayukiChiba/VLA-Manipulation' }],
    outline: { label: '本页目录', level: [2, 3] },
    docFooter: { prev: '上一页', next: '下一页' },
    search: { provider: 'local' }
  }
})
