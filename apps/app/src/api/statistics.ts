import { request } from '@/utils/request'

// 定义类型
interface ChildStatistics {
  overall_completion_rate: number // 总体完成率
  change_rate: number // 变化率
  star_rating: number // 星级评定
  best_habit: {
    id: number
    name: string
    completion_rate: number
    streak_days: number
  } | null
  concern_habit: {
    id: number
    name: string
    completed_count: number
    total_count: number
  } | null
  breakthrough_habit: {
    id: number
    name: string
    achievement: string
  } | null
  habits_comparison: Array<{
    id: number
    name: string
    completion_rate: number
  }>
  recommendations: string[]
}

interface StatisticsReport {
  id: number
  child_id: number
  period_type: 'weekly' | 'monthly'
  period_start: string
  period_end: string
  content: {
    overall_evaluation: string
    progress_analysis: string
    behavior_patterns: string[]
    suggestions: string[]
  }
  created_at: string
}

// 获取儿童统计概览数据
export const getChildStatistics = (params: {
  child_id: number
  period_type: 'weekly' | 'monthly'
}) => {
  return request.get<ChildStatistics>('/api/statistics/child-statistics/', { params })
}

// 获取统计报告详情
export const getStatisticsReportDetail = (childId: number) => {
  return request.get<StatisticsReport>(`/api/statistics/reports/${childId}/`)
}

// 分享统计成果
export const shareStatisticsAchievements = (params: {
  child_id: number
  period_type: 'weekly' | 'monthly'
}) => {
  return request.post<{ share_url: string }>('/api/statistics/share/', params)
}
