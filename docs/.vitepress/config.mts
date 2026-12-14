import { defineConfig } from 'vitepress'

export default defineConfig({
  title: 'VLA Manipulation',
  description: '机器人视觉语言动作模型论文精读、LIBERO 仿真复现与改进',
  lang: 'zh-CN',
  base: process.env.DOCS_BASE || '/',
  themeConfig: {
    nav: [
      { text: '项目文档', link: '/project/', activeMatch: '^/project/' },
      { text: '环境部署', link: '/deployment/', activeMatch: '^/deployment/' },
      { text: '课程资料', link: '/course/', activeMatch: '^/course/' },
      { text: '阶段计划', link: '/course/plan/' }
    ],
    sidebar: {
      '/project/': [
        { text: '复现设计', items: [
          { text: '项目与选型', link: '/project/' },
          { text: '工程架构与配置', link: '/project/architecture' },
          { text: '模型与动作接口', link: '/project/policy' }
        ] },
        { text: '研究与评测', items: [
          { text: '论文四维对照', link: '/project/reading' },
          { text: '改进假设', link: '/project/improvement' },
          { text: '四任务示范', link: '/project/dataset' },
          { text: '无语言 ACT 对照', link: '/project/act' },
          { text: '实验协议', link: '/project/protocol' },
          { text: '下载和复核', link: '/project/reproduction' },
          { text: '文献、权重与软件', link: '/project/references' }
        ] }
      ],
      '/deployment/': [
        { text: '环境部署', items: [
          { text: '环境与验收', link: '/deployment/' },
          { text: 'Google Colab', link: '/deployment/colab' },
          { text: 'SwanLab 实验记录', link: '/deployment/tracking' },
          { text: '本地 Linux GPU', link: '/deployment/local-gpu' }
        ] }
      ],
      '/course/': [
        { text: '课程资料', items: [
          { text: '课程全流程', link: '/course/' },
          { text: '论文与素材索引', link: '/course/reports' }
        ] },
        { text: '作业要求', collapsed: false, items: [
          { text: '一、二　背景、目标与基本要求', link: '/course/requirements/' },
          { text: '2.2　赛道与可选方向', link: '/course/requirements/tracks' },
          { text: '三　技术路线与实验要求', link: '/course/requirements/technical' },
          { text: '四　提交物要求', link: '/course/requirements/submission' },
          { text: '五、六　进度与评分', link: '/course/requirements/schedule' },
          { text: '七　课程论文索引', link: '/course/requirements/references' },
          { text: '八　学术规范与常见问题', link: '/course/requirements/faq' },
          { text: '九　提交前自查清单', link: '/course/checklist' },
          { text: '术语表', link: '/course/requirements/glossary' }
        ] },
        { text: '阶段计划', collapsed: false, items: [
          { text: '项目路线图', link: '/course/plan/' },
          { text: 'M1 环境跑通', link: '/course/plan/m1-environment' },
          { text: 'M2 基线与方案', link: '/course/plan/m2-baseline' },
          { text: 'M3 改进与消融', link: '/course/plan/m3-experiments' },
          { text: 'M4 最终提交', link: '/course/plan/m4-submission' }
        ] }
      ]
    },
    socialLinks: [{ icon: 'github', link: 'https://github.com/NayukiChiba/VLA-Manipulation' }],
    outline: { label: '本页目录', level: [2, 3] },
    docFooter: { prev: '上一页', next: '下一页' },
    search: { provider: 'local' }
  }
})
