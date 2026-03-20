/**
 * API 服务 - 处理所有后端接口调用
 */

const API_BASE_URL = 'http://localhost:8000'

/**
 * 从文本提取作战想定信息
 * @param {string} text - 作战想定文本
 * @returns {Promise}
 */
export async function extractFromText(text) {
  const response = await fetch(`${API_BASE_URL}/api/extract`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text })
  })
  return response.json()
}

/**
 * 创建场景并添加实体
 * @param {Object} scenario - 场景信息
 * @param {Array} fight_units - 作战单元列表
 * @returns {Promise}
 */
export async function createScenario(scenario, fight_units) {
  const response = await fetch(`${API_BASE_URL}/api/scenario/create`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ scenario, fight_units })
  })
  return response.json()
}
