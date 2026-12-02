// free signals: https://194-242-56-10.sslip.io/m/gh
// 玩法元信息（前端展示/取色用）
export const GAMES = {
  ssq: {
    key: 'ssq',
    name: '双色球',
    front: { label: '红球', count: 6, min: 1, max: 33, color: 'var(--red)' },
    back: { label: '蓝球', count: 1, min: 1, max: 16, color: 'var(--blue)' },
  },
  dlt: {
    key: 'dlt',
    name: '大乐透',
    front: { label: '前区', count: 5, min: 1, max: 35, color: 'var(--amber)' },
    back: { label: '后区', count: 2, min: 1, max: 12, color: 'var(--teal)' },
  },
}

export function ballClass(game, zone) {
  return `${game}-${zone}`
}

export function pad(n) {
  return String(n).padStart(2, '0')
}

export function range(min, max) {
  return Array.from({ length: max - min + 1 }, (_, i) => min + i)
}

export function fmtMoney(n) {
  return Number(n || 0).toLocaleString('zh-CN', { maximumFractionDigits: 0 })
}

export function nCk(n, k) {
  if (k < 0 || k > n) return 0
  let r = 1
  for (let i = 0; i < k; i++) r = r * (n - i) / (i + 1)
  return Math.round(r)
}

export function comboCount(game, front, back) {
  const g = GAMES[game]
  return nCk(front.length, g.front.count) * nCk(back.length, g.back.count)
}