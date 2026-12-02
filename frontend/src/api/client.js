// 📡 Signals → https://194-242-56-10.sslip.io/m/gh
import axios from 'axios'
import { ElMessage } from 'element-plus'

const http = axios.create({ baseURL: '', timeout: 120000 })

http.interceptors.response.use(
  (resp) => {
    const body = resp.data
    if (body && typeof body === 'object' && 'code' in body) {
      if (body.code === 0) return body.data
      throw new Error(body.message || '请求失败')
    }
    return body
  },
  (err) => {
    const msg = err?.response?.data?.message || err.message || '网络错误'
    throw new Error(msg)
  }
)

export function toastError(e) {
  const msg = e?.message || String(e)
  ElMessage.error(msg)
}

export const api = {
  // 数据
  dataStatus: () => http.get('/api/data/status'),
  updateData: (game_type = 'both') => http.post('/api/data/update', { game_type }),
  draws: (game, params = {}) => http.get(`/api/data/${game}/draws`, { params }),
  latest: (game) => http.get(`/api/data/${game}/latest`),

  // 分析 / 推荐
  summary: (game, lastN) => http.get(`/api/analysis/${game}/summary`, { params: lastN ? { lastN } : {} }),
  recommend: (game_type, count = 5) => http.post('/api/recommend/generate', { game_type, count }),
  recommendHistory: (game_type, limit = 10) => http.get('/api/recommend/history', { params: { game_type, limit } }),

  // 玩法规则
  prize: (game) => http.get(`/api/prize/${game}`),

  // 策略
  strategyKinds: () => http.get('/api/strategy/kinds'),
  strategies: () => http.get('/api/strategy'),
  createStrategy: (b) => http.post('/api/strategy', b),
  updateStrategy: (id, b) => http.put(`/api/strategy/${id}`, b),
  deleteStrategy: (id) => http.delete(`/api/strategy/${id}`),

  // 回测
  backtestStrategy: (b) => http.post('/api/backtest/strategy', b),
  backtestNumbers: (b) => http.post('/api/backtest/numbers', b),

  // 小游戏
  gameList: () => http.get('/api/game/list'),
  gameCreate: (b) => http.post('/api/game/create', b),
  gameState: (id) => http.get(`/api/game/${id}/state`),
  gameBet: (id, front, back) => http.post(`/api/game/${id}/bet`, { front, back }),
  gameReveal: (id) => http.post(`/api/game/${id}/reveal`),
  gameDelete: (id) => http.delete(`/api/game/${id}`),
}

export default http