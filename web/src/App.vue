<template>
  <div class="h-screen flex flex-col bg-gradient-to-br from-slate-100 to-slate-200">
    <!-- 顶部标题 -->
    <header class="bg-white shadow-sm border-b border-slate-200">
      <div class="px-6 py-4">
        <h1 class="text-xl font-semibold text-slate-800">作战想定信息提取</h1>
      </div>
    </header>

    <!-- 主内容区 -->
    <main class="flex-1 flex gap-6 p-6 overflow-hidden">
      <!-- 左侧：输入区域 -->
      <div class="w-1/3 flex flex-col bg-white rounded-xl shadow-lg border border-slate-200 overflow-hidden">
        <div class="px-5 py-4 border-b border-slate-100 bg-gradient-to-r from-slate-50 to-white">
          <h2 class="text-lg font-medium text-slate-700">想定内容输入</h2>
        </div>
        <div class="flex-1 p-4">
          <el-input
            v-model="scenarioContent"
            type="textarea"
            placeholder="请输入作战想定内容..."
            :disabled="loading"
            class="h-full"
          />
        </div>
        <div class="px-5 py-4 border-t border-slate-100 bg-slate-50">
          <el-button
            type="primary"
            :loading="loading"
            class="w-full"
            @click="extractElements"
          >
            {{ loading ? '提取中...' : '提取' }}
          </el-button>
        </div>
      </div>

      <!-- 右侧：结果展示 -->
      <div class="flex-1 flex flex-col gap-6 overflow-hidden">
        <!-- 场景信息 -->
        <div class="flex-none bg-white rounded-xl shadow-lg border border-slate-200 overflow-hidden">
          <div class="px-5 py-4 border-b border-slate-100 bg-gradient-to-r from-slate-50 to-white">
            <h2 class="text-lg font-medium text-slate-700 flex items-center gap-2">
              <svg class="w-5 h-5 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
              </svg>
              场景信息
            </h2>
          </div>
          <div class="p-5">
            <div v-if="!sceneName && !sceneTimeRange" class="h-24 flex items-center justify-center text-slate-400">
              <div class="text-center">
                <svg class="w-12 h-12 mx-auto mb-2 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
                </svg>
                <p class="text-sm">请在左侧输入想定内容后点击提取</p>
              </div>
            </div>
            <div v-else class="space-y-3">
              <div v-if="sceneName" class="p-3 bg-slate-50 rounded-lg border border-slate-200">
                <span class="text-sm font-medium text-slate-600">场景名称：</span>
                <span class="text-slate-700">{{ sceneName }}</span>
              </div>
              <div v-if="sceneTimeRange" class="p-3 bg-slate-50 rounded-lg border border-slate-200">
                <span class="text-sm font-medium text-slate-600">时间范围：</span>
                <span class="text-slate-700">{{ sceneTimeRange }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 作战单元 -->
        <div class="flex-1 flex flex-col bg-white rounded-xl shadow-lg border border-slate-200 overflow-hidden">
          <div class="px-5 py-4 border-b border-slate-100 bg-gradient-to-r from-slate-50 to-white">
            <h2 class="text-lg font-medium text-slate-700 flex items-center gap-2">
              <svg class="w-5 h-5 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
              </svg>
              作战单元
            </h2>
          </div>
          <div class="flex-1 p-5 overflow-auto">
            <div v-if="fightUnits.length === 0" class="h-full flex items-center justify-center text-slate-400">
              <div class="text-center">
                <svg class="w-16 h-16 mx-auto mb-4 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                </svg>
                <p class="text-base">暂无作战单元</p>
              </div>
            </div>
            <div v-else class="grid grid-cols-2 gap-4">
              <div
                v-for="(item, index) in fightUnits"
                :key="index"
                class="border border-slate-200 rounded-lg p-4 hover:border-blue-300 hover:shadow-md transition-all duration-200"
              >
                <div class="flex items-center gap-2 mb-2">
                  <span class="w-6 h-6 flex items-center justify-center bg-blue-50 text-blue-600 rounded-full text-xs font-medium">
                    {{ index + 1 }}
                  </span>
                  <span class="font-medium text-slate-700">{{ item.name }}</span>
                </div>
                <div class="space-y-1">
                  <div class="flex items-center gap-4 text-sm">
                    <div class="flex items-center gap-1">
                      <span class="text-slate-500">阵营:</span>
                      <el-tag :type="getSideTagType(item.side)" size="small">{{ item.side }}</el-tag>
                    </div>
                    <div class="flex items-center gap-1">
                      <span class="text-slate-500">类型:</span>
                      <span class="text-slate-700">{{ item.type }}</span>
                    </div>
                    <div class="flex items-center gap-1">
                      <span class="text-slate-500">速度:</span>
                      <span class="text-slate-700">{{ item.speed }}</span>
                    </div>
                  </div>
                  <div class="flex text-sm">
                    <span class="w-16 text-slate-500 flex-shrink-0">位置:</span>
                    <span class="text-slate-700 text-xs">{{ item.location }}</span>
                  </div>
                  <div class="flex text-sm">
                    <span class="w-16 text-slate-500 flex-shrink-0">时间:</span>
                    <span class="text-slate-700 text-xs">{{ item.startTime }}</span>
                  </div>
                  <div class="flex text-sm">
                    <span class="w-16 text-slate-500 flex-shrink-0">起点:</span>
                    <span class="text-slate-700 text-xs">{{ item.startLocation }}</span>
                  </div>
                  <div class="flex text-sm">
                    <span class="w-16 text-slate-500 flex-shrink-0">终点:</span>
                    <span class="text-slate-700 text-xs">{{ item.targetLocation }}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div class="px-5 py-4 border-t border-slate-100 bg-slate-50">
            <div class="flex items-center justify-between text-sm text-slate-500">
              <span v-if="fightUnits.length > 0">共 <span class="font-medium text-blue-600">{{ fightUnits.length }}</span> 个作战单元</span>
              <span v-else>暂无作战单元</span>
              <el-button type="primary" size="small" @click="createScenario">上图</el-button>
            </div>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { extractFromText, createScenario as createScenarioApi } from './api'
import { formatTimestamp, getSideTagType, getTypeLabel } from './utils'

const scenarioContent = ref('在南海地区中部，作战场景时间，2026年3月17日8点30分0秒到2026年3月18日8点30分0秒\n红方指挥大厅位于（110.401030，30.227083）经纬度\n在2026-03-17 08:30:00 时刻，红方预警机以时速 80KM/h 从 （113.398714，35.171984）经纬度往（113.957613，30.879314）经纬度巡逻\n在2026-03-17 08:30:00 时刻，蓝方运输车以时速 120KM/h 从 （120.623128， 29.492897）经纬度往（114.016596，30.796162）经纬度逼近\n在2026-03-17 14:00:00 时刻，红方预警机发现蓝方运输车，并把蓝方运输车信息上报指挥大厅')
const sceneInfo = ref({})
const fightUnits = ref([])
const rawEntities = ref([])
const loading = ref(false)

// 场景名称
const sceneName = computed(() => sceneInfo.value.name || '')

// 场景时间范围
const sceneTimeRange = computed(() => {
  // start_time 和 end_time 是字符串格式，不需要格式化
  const start = sceneInfo.value.startTime || ''
  const end = sceneInfo.value.endTime || ''
  if (start && end) {
    return `${start} ~ ${end}`
  }
  return start || end || ''
})

// 提取要素
const extractElements = async () => {
  if (!scenarioContent.value.trim()) {
    ElMessage.warning('请输入想定内容')
    return
  }

  loading.value = true
  sceneInfo.value = {}
  fightUnits.value = []

  try {
    const data = await extractFromText(scenarioContent.value)

    if (data.scenario) {
      // 解析场景信息
      sceneInfo.value = {
        name: data.scenario?.name || '未知场景',
        startTime: data.scenario?.start_time,
        endTime: data.scenario?.end_time
      }

      // 解析作战单元信息
      const fightUnitsData = data.fight_units || []

      // 保存原始实体数据（用于上图）
      rawEntities.value = fightUnitsData

      // 统一作战单元列表
      fightUnits.value = fightUnitsData.map(unit => {
        const routePoints = unit.route_points || []
        const firstPoint = routePoints[0]
        const lastPoint = routePoints[routePoints.length - 1]

        return {
          name: unit.name || '未知单元',
          side: unit.side || 'unknown',
          type: getTypeLabel(unit.type),
          speed: firstPoint?.speed ? `${firstPoint.speed} ${firstPoint.unit || 'km/h'}` : '未知',
          location: firstPoint?.lon && firstPoint?.lat ? `(${firstPoint.lon}, ${firstPoint.lat})` : '',
          startTime: firstPoint?.time || '',
          startLocation: firstPoint?.lon && firstPoint?.lat ? `(${firstPoint.lon}, ${firstPoint.lat})` : '未知',
          targetLocation: lastPoint?.lon && lastPoint?.lat ? `(${lastPoint.lon}, ${lastPoint.lat})` : '未知'
        }
      })

      ElMessage.success(`成功提取场景信息和 ${fightUnits.value.length} 个作战单元`)
    } else {
      ElMessage.error('提取失败')
    }
  } catch (error) {
    ElMessage.error('提取失败，请稍后重试')
    console.error('提取失败:', error)
  } finally {
    loading.value = false
  }
}

// 创建场景并上图
const createScenario = async () => {
  if (!sceneInfo.value.name && fightUnits.value.length === 0) {
    ElMessage.warning('请先提取场景和作战单元信息')
    return
  }

  try {
    const scenario = {
      name: sceneInfo.value.name || '作战场景',
      start_time: sceneInfo.value.startTime,
      end_time: sceneInfo.value.endTime
    }

    const data = await createScenarioApi(scenario, rawEntities.value)

    if (data.success) {
      ElMessage.success('上图成功！')
    } else {
      ElMessage.error(data.message || '上图失败')
    }
  } catch (error) {
    ElMessage.error('上图失败：' + error.message)
  }
}
</script>

<style scoped>
:deep(.el-textarea__inner) {
  height: 100% !important;
  resize: none;
  border: none;
  font-size: 15px;
  line-height: 1.8;
}

:deep(.el-textarea) {
  height: 100%;
}
</style>
