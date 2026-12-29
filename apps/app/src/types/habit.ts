export interface Habit {
  id?: number
  child: number
  child_nickname?: string
  name: string
  description?: string
  category: string
  points: number
  start_time: string
  end_time: string
  repeat_type: 'daily' | 'weekly' | 'monthly'
  repeat_detail?: number[]
  status?: string
  created_at?: string
  updated_at?: string
  record_id?: number
  record_status?: string
  ai_confidence?: number
}

export interface HabitCompletion {
  habit_id: number
  completed: boolean
  date: string
}
