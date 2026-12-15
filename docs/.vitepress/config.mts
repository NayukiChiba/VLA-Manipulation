import { writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { defineConfig } from 'vitepress'

export default defineConfig({
  title: 'VLA Manipulation',
  description: '在 LIBERO 复现 SmolVLA、训练 ACT，按控制步和回合记录核对结果。',
  lang: 'zh-CN',
  base: process.env.DOCS_BASE || '/',
  // 分目录前已发布的链接仍需保留查询参数和章节锚点。
  async buildEnd({ outDir, pages }) {
    for (const page of pages) {
      const match = /^project\/(usage|control|experiments)\/([a-z-]+)\.md$/.exec(page)
      if (!match || match[2] === 'index') continue
      const [, group, name] = match
      const old = name === 'sample' ? 'results' : name
      const target = `${group}/${name}.html`
      await writeFile(join(outDir, 'project', old + '.html'),
        `<!doctype html><meta charset="utf-8"><title>文档已迁移</title>` +
        `<script>location.replace('${target}' + location.search + location.hash)</script>` +
        `<a href="${target}">打开新页面</a>`)
    }
  },
  themeConfig: {
    nav: [
      { text: '项目文档', link: '/project/', activeMatch: '^/project/(?!usage/(commands|batch-commands))' },
      { text: '命令速查', link: '/project/usage/commands', activeMatch: '^/project/usage/(commands|batch-commands)' },
      { text: '环境部署', link: '/deployment/', activeMatch: '^/deployment/' },
      { text: '课程资料', link: '/course/', activeMatch: '^/course/' }
    ],
    sidebar: {
      '/project/': [
        {
          text: '运行与查阅',
          items: [
            { text: '项目总览', link: '/project/' },
            { text: '快速开始', link: '/project/usage/quickstart' },
            { text: '命令速查', link: '/project/usage/commands' },
            { text: '批量实验', link: '/project/usage/batch-commands' },
            { text: '续跑与迁移', link: '/project/usage/reproduction' }
          ]
        },
        {
          text: '控制原理与实现',
          collapsed: false,
          items: [
            { text: '桌面抓取与闭环控制', link: '/project/control/control' },
            { text: '策略输入输出', link: '/project/control/policy' },
            { text: 'SmolVLA 基线', link: '/project/control/baseline' },
            { text: 'ACT 示范与数据划分', link: '/project/control/dataset' },
            { text: 'ACT 训练与选模', link: '/project/control/act' },
            { text: '代码结构与 API', link: '/project/control/architecture' },
            { text: '配置与路径', link: '/project/control/configuration' }
          ]
        },
        {
          text: '实验与证据',
          collapsed: false,
          items: [
            { text: '实验协议', link: '/project/experiments/protocol' },
            { text: '指令处理与动作调度', link: '/project/experiments/improvement' },
            { text: '单任务回放示例', link: '/project/experiments/sample' },
            { text: '逐帧复算', link: '/project/experiments/evidence' },
            { text: '论文对照', link: '/project/experiments/reading' },
            { text: '研究依据与软件来源', link: '/project/experiments/references' }
          ]
        }
      ],
      '/deployment/': [
        {
          text: '训练环境',
          items: [
            { text: '环境选择与安装验收', link: '/deployment/' },
            { text: '本地 Linux GPU', link: '/deployment/local-gpu' },
            { text: 'AutoDL 单卡运行与接续', link: '/deployment/autodl' },
            { text: 'SwanLab 实验记录', link: '/deployment/tracking' },
            { text: 'Google Colab 总览', link: '/deployment/colab' }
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
        }
      ],
      '/course/': [
        {
          text: '课程资料',
          items: [
            { text: '从选题到提交', link: '/course/' },
            { text: '论文与素材索引', link: '/course/reports' },
            { text: '提交核对表', link: '/course/checklist' }
          ]
        },
        {
          text: '作业要求',
          collapsed: false,
          items: [
            { text: '课程要求', link: '/course/requirements/' },
            { text: '赛道与选题', link: '/course/requirements/tracks' },
            { text: '技术与实验要求', link: '/course/requirements/technical' },
            { text: '进度与评分', link: '/course/requirements/schedule' },
            { text: '提交与学术规范', link: '/course/requirements/submission' },
            { text: '常见问题', link: '/course/requirements/faq' },
            { text: '参考论文', link: '/course/requirements/references' },
            { text: '术语表', link: '/course/requirements/glossary' }
          ]
        },
        {
          text: '阶段计划',
          collapsed: false,
          items: [
            { text: '进度与路线图', link: '/course/plan/' },
            { text: '环境与首个回合', link: '/course/plan/environment' },
            { text: '基线与改进方案', link: '/course/plan/baseline' },
            { text: '改进、消融与冻结', link: '/course/plan/experiments' },
            { text: '最终提交', link: '/course/plan/submission' }
          ]
        }
      ]
    },
    sidebarMenuLabel: '目录',
    socialLinks: [{ icon: 'github', link: 'https://github.com/NayukiChiba/VLA-Manipulation' }],
    outline: { label: '本页目录', level: [2, 3] },
    docFooter: { prev: '上一页', next: '下一页' },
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
