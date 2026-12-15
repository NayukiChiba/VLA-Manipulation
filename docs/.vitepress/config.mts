import { defineConfig } from 'vitepress'

export default defineConfig({
  title: 'VLA Manipulation',
  description: '在 LIBERO 复现 SmolVLA、训练 ACT，按控制步和回合记录核对结果。',
  lang: 'zh-CN',
  base: process.env.DOCS_BASE || '/',
  themeConfig: {
    nav: [
      { text: '项目文档', link: '/project/', activeMatch: '^/project/(?!commands|batch-commands)' },
      { text: '命令速查', link: '/project/commands', activeMatch: '^/project/(commands|batch-commands)' },
      { text: '环境部署', link: '/deployment/', activeMatch: '^/deployment/' },
      { text: '课程资料', link: '/course/', activeMatch: '^/course/' }
    ],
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
