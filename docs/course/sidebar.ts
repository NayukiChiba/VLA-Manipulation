import type { DefaultTheme } from 'vitepress'

// 只在本目录页面展示专用资料，不占用项目与部署导航。
export const courseSidebar: DefaultTheme.SidebarMulti = {
  '/course/': [
    {
      text: '课程资料',
      items: [
        { text: '从选题到提交', link: '/course/' },
        { text: '论文与素材索引', link: '/course/reports' },
        { text: '论文与提交核对表', link: '/course/checklist' }
      ]
    },
    {
      text: '作业要求',
      collapsed: false,
      items: [
        { text: '原件导航与总任务', link: '/course/requirements/' },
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
}
