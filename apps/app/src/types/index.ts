// 用户相关类型
export interface User {
  id: number
  username: string
  nickname: string
  avatar_url?: string
  phone?: string
  email?: string
  created_at: string
  updated_at: string
}

export interface Child {
  id: number
  user_id: number
  nickname: string
  avatar_url?: string
  birth_date?: string
  gender?: 'male' | 'female' | 'other'
  created_at: string
  updated_at: string
}

// 习惯相关类型
export interface Habit {
  id: number
  name: string
  description?: string
  start_time: string
  end_time: string
  repeat_type: 'daily' | 'weekly' | 'monthly'
  repeat_value: number[]
  points: number
  child_id: number
  ai_confidence?: number
  created_at: string
  updated_at: string
}

export interface HabitCompletion {
  id: number
  habit_id: number
  completed: boolean
  completed_at: string
  points_earned: number
  created_at: string
  updated_at: string
}

// 卡券相关类型
export interface Coupon {
  id: number
  name: string
  description: string
  points_required: number
  valid_from: string
  valid_until: string
  is_used: boolean
  used_at?: string
  child_id: number
  created_at: string
  updated_at: string
}

// API 响应类型
export interface ApiResponse<T> {
  code?: number
  message?: string
  detail?: string
  non_field_errors?: string[]
  data?: T
}

export interface PaginatedResponse<T> {
  total: number
  current_page: number
  per_page: number
  data: T[]
}

// 统计数据相关类型
export * from './statistics'
