import { defineConfig } from 'vitepress'
import { courseSidebar } from '../course/sidebar'

export default defineConfig({
  title: 'VLA Manipulation',
  description: '在 LIBERO 复现 SmolVLA、训练 ACT，按控制步和回合记录核对结果。',
  lang: 'zh-CN',
  base: process.env.DOCS_BASE || '/',
  themeConfig: {
    nav: [
      { text: '项目文档', link: '/project/', activeMatch: '^/project/(?!commands|batch-commands|results)' },
      { text: '命令速查', link: '/project/commands', activeMatch: '^/project/(commands|batch-commands)' },
      { text: '环境部署', link: '/deployment/', activeMatch: '^/deployment/' },
      { text: '实验结果', link: '/project/results' }
    ],
    sidebar: {
      ...courseSidebar,
      '/project/': [
        {
          text: '运行与查阅',
          items: [
            { text: '项目总览与阅读路线', link: '/project/' },
            { text: '第一次运行', link: '/project/quickstart' },
            { text: '命令速查与单次运行', link: '/project/commands' },
            { text: '批量实验命令', link: '/project/batch-commands' },
            { text: '归档、复跑与迁移', link: '/project/reproduction' }
          ]
        },
        {
          text: '控制原理与实现',
          collapsed: false,
          items: [
            { text: '桌面抓取与闭环控制', link: '/project/control' },
            { text: '观测、动作与推理接口', link: '/project/policy' },
            { text: '工程架构与 Python 接口', link: '/project/architecture' },
            { text: '配置、路径与优先级', link: '/project/configuration' }
          ]
        },
        {
          text: '基线与训练',
          collapsed: false,
          items: [
            { text: 'SmolVLA 单回合与基准', link: '/project/baseline' },
            { text: 'ACT 示范下载与数据划分', link: '/project/dataset' },
            { text: 'ACT 训练、恢复与选模', link: '/project/act' },
            { text: '指令处理与动作调度', link: '/project/improvement' }
          ]
        },
        {
          text: '实验与证据',
          collapsed: false,
          items: [
            { text: '评测协议与配对统计', link: '/project/protocol' },
            { text: '单任务结果与超时对照', link: '/project/results' },
            { text: '从回合包逐帧复算', link: '/project/evidence' },
            { text: '论文四维对照', link: '/project/reading' },
            { text: '研究依据与软件来源', link: '/project/references' }
          ]
        }
      ],
      '/deployment/': [
        {
          text: '训练环境',
          items: [
            { text: '环境选择与安装验收', link: '/deployment/' },
            { text: 'Linux GPU 与数据盘初始化', link: '/deployment/local-gpu' },
            { text: 'AutoDL 单卡运行与接续', link: '/deployment/autodl' },
            { text: 'Google Colab 总览', link: '/deployment/colab' },
            { text: 'SwanLab 实验记录', link: '/deployment/tracking' }
          ]
        },
        {
          text: 'Colab 操作指南',
          collapsed: false,
          items: [
            { text: '连接 Colab GPU', link: '/deployment/colab/connect-gpu' },
            { text: '挂载 Google Drive', link: '/deployment/colab/mount-drive' },
            { text: '运行 SmolVLA 与训练 ACT', link: '/deployment/colab/robot-training' },
            { text: '核验归档与断点续训', link: '/deployment/colab/resume-training' },
            { text: 'Notebook 与历史预实验', link: '/deployment/colab/notebooks' }
          ]
        },
        {
          text: '开始实验',
          items: [
            { text: '第一次运行', link: '/project/quickstart' },
            { text: '批量实验命令', link: '/project/batch-commands' },
            { text: '归档、复跑与迁移', link: '/project/reproduction' }
          ]
        }
      ]
    },
    socialLinks: [{ icon: 'github', link: 'https://github.com/NayukiChiba/VLA-Manipulation' }],
    outline: { label: '本页目录', level: [2, 3] },
    docFooter: { prev: '上一页', next: '下一页' },
    sidebarMenuLabel: '目录',
    returnToTopLabel: '返回顶部',
    darkModeSwitchLabel: '外观',
    lightModeSwitchTitle: '切换到浅色模式',
    darkModeSwitchTitle: '切换到深色模式',
    search: {
      provider: 'local',
      options: {
        miniSearch: {
          options: {
            // 连续汉字按相邻两字建索引，保留 SmolVLA 等完整英文词。
            tokenize: (text: string) => {
              const terms = text.match(/\p{Script=Han}+|[a-z0-9]+/giu) || []
              return terms.flatMap(term => {
                if (term.length < 3 || !/\p{Script=Han}/u.test(term)) return [term]
                return Array.from({ length: term.length - 1 }, (_, i) => term.slice(i, i + 2))
              })
            }
          },
          searchOptions: { combineWith: 'AND' }
        },
        translations: {
          button: { buttonText: '搜索文档', buttonAriaLabel: '搜索文档' },
          modal: {
            displayDetails: '显示详情',
            resetButtonTitle: '清除搜索',
            backButtonTitle: '返回',
            noResultsText: '没有找到相关内容',
            footer: { selectText: '选择', navigateText: '切换', closeText: '关闭' }
          }
        }
      }
    }
  }
})
