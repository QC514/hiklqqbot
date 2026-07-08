import client from './client'

// 仪表盘概览
export function getOverview() {
  return client.get('/overview')
}

// 时间序列趋势
export function getTrend(period, limit = 90) {
  return client.get('/stats/trend', { params: { period, limit } })
}

// 时段详情
export function getPeriod(period, key) {
  return client.get('/stats/period', { params: { period, key } })
}

// 命令排行
export function getCommandStats() {
  return client.get('/stats/commands')
}
