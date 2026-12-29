import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { 
  getChildStatistics, 
  getStatisticsReportDetail
} from '@/api/statistics'
import type { 
  ChildStatistics, 
  StatisticsReport,
  StatisticsResponse,
  PeriodType,
  ReportType,
  HabitComparisonData
} from '@/types'

interface StatisticsCacheConfig {
  data: ChildStatistics
  timestamp: number
  childId: number
  periodType: PeriodType
}

interface StatisticsState {
  loading: boolean
  error: string | null
  childStatistics: ChildStatistics | null
  cache: {
    statistics: Record<string, StatisticsCacheConfig>
  }
  cacheValidDuration: number
}

export const useStatisticsStore = defineStore('statistics', () => {
  // 状态
  const loading = ref(false)
  const error = ref<string | null>(null)
  const childStatistics = ref<ChildStatistics | null>(null)
  const cache = ref<StatisticsState['cache']>({
    statistics: {}
  })
  const cacheValidDuration = ref(30 * 60 * 1000) // 30分钟缓存有效期

  // 缓存相关方法
  const getCacheKey = (childId: number, periodType: PeriodType) => {
    return `${childId}-${periodType}`
  }

  const isStatisticsCacheValid = (childId: number, periodType: PeriodType): boolean => {
    const key = getCacheKey(childId, periodType)
    const cacheData = cache.value.statistics[key]
    if (!cacheData) return false

    const now = Date.now()
    return now - cacheData.timestamp < cacheValidDuration.value
  }

  const updateStatisticsCache = (
    childId: number, 
    periodType: PeriodType,
    data: ChildStatistics
  ) => {
    const key = getCacheKey(childId, periodType)
    cache.value.statistics[key] = {
      data,
      timestamp: Date.now(),
      childId,
      periodType
    }
    console.log('统计数据缓存已更新:', key)
  }

  // 处理趋势数据，确保数据长度和格式正确
  const processTrendData = (data: any, periodType: PeriodType) => {
    if (!data || !data.dates || !data.completion_rates) {
      console.log('趋势数据不存在或格式不正确，创建默认趋势数据')
      const today = new Date()
      const dates = []
      const rates = []
      
      // 根据周期类型生成日期
      const dataPoints = periodType === 'weekly' ? 7 : 4
      for (let i = dataPoints - 1; i >= 0; i--) {
        const date = new Date(today)
        if (periodType === 'weekly') {
          // 对于周报，往前推i天
          date.setDate(date.getDate() - i)
        } else {
          // 对于月报，往前推i周
          date.setDate(date.getDate() - (i * 7))
        }
        dates.push(date.toISOString().split('T')[0])
        rates.push('0')
      }
      
      return { dates, completion_rates: rates }
    }

    // 根据周期类型确定需要显示的数据点数量
    const dataPoints = periodType === 'weekly' ? 7 : 4

    // 确保数组长度一致且符合要求
    let dates = data.dates.slice(-dataPoints)
    let rates = data.completion_rates.slice(-dataPoints)

    // 如果数据点不足，在前面补充数据
    const today = new Date()
    while (dates.length < dataPoints) {
      const date = new Date(today)
      if (periodType === 'weekly') {
        date.setDate(date.getDate() - (dataPoints - dates.length - 1))
      } else {
        date.setDate(date.getDate() - ((dataPoints - dates.length - 1) * 7))
      }
      dates.unshift(date.toISOString().split('T')[0])
      rates.unshift('0')
    }

    return {
      dates,
      completion_rates: rates
    }
  }

  // 计算属性
  const completionRate = computed(() => {
    if (!childStatistics.value?.overall_completion_rate) return 0
    return parseFloat(childStatistics.value.overall_completion_rate)
  })

  const completionTrend = computed(() => {
    if (!childStatistics.value) return 0
    const current = parseFloat(childStatistics.value.overall_completion_rate || '0')
    const previous = parseFloat(childStatistics.value.previous_completion_rate || '0')
    return current - previous
  })

  const starRating = computed(() => {
    return childStatistics.value?.star_rating || 0
  })

  const habitsComparisonData = computed(() => {
    return childStatistics.value?.habits_comparison_data || []
  })

  const bestHabit = computed(() => {
    if (!childStatistics.value?.best_habit_data) return null
    return childStatistics.value.best_habit_data
  })

  const concernHabit = computed(() => {
    if (!childStatistics.value?.concern_habit_data) return null
    return childStatistics.value.concern_habit_data
  })

  const recommendations = computed(() => {
    if (!childStatistics.value?.recommendations) return []
    return childStatistics.value.recommendations.split('\n')
  })

  const trendData = computed(() => {
    if (!childStatistics.value?.trend_data) return null
    return childStatistics.value.trend_data
  })

  // 方法
  const fetchChildStatistics = async (params: {
    childId: number
    periodType: PeriodType
    force?: boolean
  }) => {
    try {
      const { childId, periodType, force = false } = params
      loading.value = true
      error.value = null
      
      console.log('开始获取统计数据，参数:', params)
      
      // 检查缓存是否有效
      if (!force && isStatisticsCacheValid(childId, periodType)) {
        const key = getCacheKey(childId, periodType)
        const cacheData = cache.value.statistics[key]
        console.log('从缓存获取统计数据:', key)
        childStatistics.value = cacheData.data
        loading.value = false
        return
      }
      
      console.log('从服务器获取统计数据')
      const response = await getChildStatistics({
        child_id: childId,
        period_type: periodType
      }) as StatisticsResponse
      
      if (response?.data) {
        console.log('服务器返回的统计数据:', response.data)
        
        // 找到最新的匹配数据
        const matchingStats = response.data
          .filter(stat => 
            stat.child === childId && 
            stat.period_type === periodType &&
            !stat.is_deleted
          )
          .sort((a, b) => 
            new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()
          )[0]
        
        if (matchingStats) {
          // 处理趋势数据
          matchingStats.trend_data = processTrendData(matchingStats.trend_data, periodType)
          console.log('处理后的趋势数据:', matchingStats.trend_data)
          
          // 确保趋势数据格式正确
          if (!matchingStats.trend_data || 
              !matchingStats.trend_data.dates || 
              !matchingStats.trend_data.completion_rates) {
            console.log('趋势数据不存在或格式不正确，创建默认趋势数据')
            matchingStats.trend_data = {
              dates: ['2025-03-05', '2025-03-12', '2025-03-19', '2025-03-26'],
              completion_rates: ['65', '70', '75', '80']
            }
          }
          
          // 更新缓存和当前状态
          updateStatisticsCache(childId, periodType, matchingStats)
          childStatistics.value = matchingStats
          console.log('找到并缓存最新的统计数据，包含趋势数据:', matchingStats.trend_data)
        } else {
          console.log('未找到匹配的统计数据')
          childStatistics.value = null
        }
      } else {
        throw new Error('获取统计数据失败：返回数据为空')
      }
    } catch (err: any) {
      console.error('获取统计数据失败:', err)
      error.value = err.message || '获取统计数据失败'
      childStatistics.value = null
    } finally {
      loading.value = false
    }
  }

  const viewDetailReport = async (childId: number, periodType: PeriodType) => {
    try {
      loading.value = true
      error.value = null
      
      const response = await getStatisticsReportDetail(childId)
      return response.data
    } catch (err: any) {
      console.error('获取报告详情失败:', err)
      error.value = err.message || '获取报告详情失败'
      return null
    } finally {
      loading.value = false
    }
  }

  const shareAchievements = async (childId: number, periodType: PeriodType) => {
    try {
      loading.value = true
      error.value = null
      
      // TODO: 实现分享功能
      uni.showToast({
        title: '分享功能开发中',
        icon: 'none'
      })
    } catch (err: any) {
      console.error('分享失败:', err)
      error.value = err.message || '分享失败'
    } finally {
      loading.value = false
    }
  }

  return {
    // 状态
    loading,
    error,
    childStatistics,
    cacheValidDuration,

    // 计算属性
    completionRate,
    completionTrend,
    starRating,
    bestHabit,
    concernHabit,
    habitsComparisonData,
    recommendations,
    trendData,

    // 方法
    fetchChildStatistics,
    viewDetailReport,
    shareAchievements
  }
})
