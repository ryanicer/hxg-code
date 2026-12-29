import { request } from '@/utils/request'
import type { Habit, HabitCompletion, PaginatedResponse } from '@/types'

interface HabitsResponse {
  habits: Habit[]
  completions: HabitCompletion[]
}

export const getHabits = (params: {
  date: string
  child_id?: number
  page?: number
  per_page?: number
}) => {
  return request.get<HabitsResponse>('/api/habits', { params })
}

export const getHabitById = (id: number) => {
  return request.get<Habit>(`/api/habits/${id}`)
}

export const createHabit = (data: Partial<Habit>) => {
  return request.post<Habit>('/api/habits', data)
}

export const updateHabit = (id: number, data: Partial<Habit>) => {
  return request.put<Habit>(`/api/habits/${id}`, data)
}

export const deleteHabit = (id: number) => {
  return request.delete(`/api/habits/${id}`)
}

export const completeHabit = (id: number, completed: boolean) => {
  return request.post<HabitCompletion>(`/api/habits/${id}/complete`, { completed })
}

export const getHabitCompletions = (params: {
  habit_id: number
  start_date: string
  end_date: string
  page?: number
  per_page?: number
}) => {
  return request.get<PaginatedResponse<HabitCompletion>>('/api/habit-completions', { params })
}
