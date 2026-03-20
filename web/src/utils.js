/**
 * 工具函数
 */

/**
 * 格式化时间戳
 * @param {number|string} timestamp - 时间戳（毫秒）
 * @returns {string}
 */
export function formatTimestamp(timestamp) {
  if (!timestamp) return '未知'

  try {
    // 如果是字符串，尝试转换为数字
    const ms = typeof timestamp === 'string' ? parseInt(timestamp) : timestamp

    // 如果时间戳是秒单位（10位数字），转换为毫秒
    const date = new Date(ms < 10000000000 ? ms * 1000 : ms)

    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    const day = String(date.getDate()).padStart(2, '0')
    const hours = String(date.getHours()).padStart(2, '0')
    const minutes = String(date.getMinutes()).padStart(2, '0')
    const seconds = String(date.getSeconds()).padStart(2, '0')

    return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`
  } catch {
    return '未知'
  }
}

/**
 * 获取阵营标签类型
 * @param {string} side - 阵营
 * @returns {string}
 */
export function getSideTagType(side) {
  const sideLower = (side || '').toLowerCase()
  if (sideLower.includes('red') || sideLower.includes('红')) return 'danger'
  if (sideLower.includes('blue') || sideLower.includes('蓝')) return 'primary'
  return 'info'
}

/**
 * 获取类型标签
 * @param {string} type - 类型
 * @returns {string}
 */
export function getTypeLabel(type) {
  const typeMap = {
    'facility': '设施',
    'car': '车辆',
    'boat': '舰船',
    'fly': '飞行器',
    'satelite': '卫星',
    'missile': '导弹',
    'junb': '军车',
    'relationLine': '关系线'
  }
  return typeMap[type] || type || '未知类型'
}
