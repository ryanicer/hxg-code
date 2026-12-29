// 定义统计数据相关的类型

// 周期类型
export type PeriodType = 'daily' | 'weekly' | 'monthly' | 'yearly'

// 报告类型
export type ReportType = 'weekly' | 'monthly' | 'quarterly' | 'yearly' | 'custom'

// 习惯比较数据
export interface HabitComparisonData {
  habit_id: number
  habit_name: string
  total_records: number
  completion_rate: number
  completed_records: number
}

// 趋势数据
export interface TrendData {
  completion_rates: number[]
  dates: string[]
}

// 儿童统计数据
export interface ChildStatistics {
  id: number
  child: number
  period_type: PeriodType
  start_date: string
  end_date: string
  overall_completion_rate: string
  previous_completion_rate: string
  change_rate: string
  star_rating: number
  best_habit: number | null
  best_habit_data: HabitComparisonData | null
  concern_habit: number | null
  concern_habit_data: HabitComparisonData | null
  breakthrough_habit: number | null
  breakthrough_habit_data: HabitComparisonData | null
  trend_data: TrendData
  habits_comparison_data: HabitComparisonData[]
  recommendations: string
  created_at: string
  updated_at: string
  is_deleted: boolean
}

// 习惯统计数据
export interface HabitStatistics {
  id: number
  habit_id: number
  child_id: number
  period_type: PeriodType
  start_date: string
  end_date: string
  required_count: number
  completed_count: number
  completion_rate: number
  previous_completion_rate: number
  change_rate: number
  max_streak: number
  current_streak: number
  created_at: string
  updated_at: string
}

// 统计报告
export interface StatisticsReport {
  id: number
  child_id: number
  report_type: ReportType
  period_start: string
  period_end: string
  summary: string
  key_improvements: string
  attention_areas: string
  behavior_patterns: string
  recommendations: string
  report_image?: string
  report_pdf?: string
  is_read: boolean
  created_at: string
  updated_at: string
}

// API响应类型
export interface StatisticsResponse {
  data: ChildStatistics[]
}
