// 通用格式化工具

// 时间戳 → 可读时间字符串
export function formatTime(ts) {
  if (!ts && ts !== 0) return '-'
  const num = typeof ts === 'number' ? ts : parseFloat(ts)
  if (isNaN(num)) return '-'
  const d = new Date(num * 1000)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

// 时间戳 → 日期
export function formatDate(ts) {
  if (!ts && ts !== 0) return '-'
  const num = typeof ts === 'number' ? ts : parseFloat(ts)
  if (isNaN(num)) return '-'
  const d = new Date(num * 1000)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

// 相对时间（如 "3 分钟前"）
export function relativeTime(ts) {
  if (!ts && ts !== 0) return '-'
  const num = typeof ts === 'number' ? ts : parseFloat(ts)
  if (isNaN(num)) return '-'
  const diff = Date.now() / 1000 - num
  if (diff < 60) return '刚刚'
  if (diff < 3600) return `${Math.floor(diff / 60)} 分钟前`
  if (diff < 86400) return `${Math.floor(diff / 3600)} 小时前`
  if (diff < 86400 * 30) return `${Math.floor(diff / 86400)} 天前`
  return formatDate(ts)
}

// 数字千分位
export function formatNumber(n) {
  if (n === null || n === undefined || isNaN(n)) return '0'
  return Number(n).toLocaleString('zh-CN')
}

// ISO 过期时间 → 剩余时间描述
export function expiresRemaining(isoStr) {
  if (!isoStr) return '永久'
  const target = new Date(isoStr).getTime()
  if (isNaN(target)) return isoStr
  const diff = target - Date.now()
  if (diff <= 0) return '已过期'
  const minutes = Math.floor(diff / 60000)
  if (minutes < 60) return `${minutes} 分钟后过期`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours} 小时后过期`
  const days = Math.floor(hours / 24)
  return `${days} 天后过期`
}
