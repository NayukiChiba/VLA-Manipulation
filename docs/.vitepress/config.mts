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
