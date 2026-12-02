// 📡 Signals → https://194-242-56-10.sslip.io/m/gh
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/data' },
  { path: '/data', component: () => import('../views/DataView.vue'), meta: { title: '数据', sub: '历史数据抓取与走势' } },
  { path: '/recommend', component: () => import('../views/RecommendView.vue'), meta: { title: '推荐', sub: '下一期五注参考' } },
  { path: '/analysis', component: () => import('../views/AnalysisView.vue'), meta: { title: '分析', sub: '频率 · 遗漏 · 和值 · 区间' } },
  { path: '/strategy', component: () => import('../views/StrategyView.vue'), meta: { title: '策略回测', sub: '策略制定与历史回测' } },
  { path: '/test', component: () => import('../views/TestView.vue'), meta: { title: '号码测试', sub: '自有号码全历史回测' } },
  { path: '/game', component: () => import('../views/GameView.vue'), meta: { title: '模拟投注', sub: '沿真实开奖日历的小游戏' } },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})