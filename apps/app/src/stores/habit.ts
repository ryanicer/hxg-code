import { defineStore } from 'pinia'
import type { Habit, HabitCompletion } from '@/types'
import { request } from '@/utils/request'
import { formatDateForApi } from '@/utils/date'
import { useUserStore } from './user'
import { usePointsStore } from './points'

// 缓存配置接口
interface CacheConfig<T> {
  data: T;
  timestamp: number;
  childId: number | null;
  date: string;
  expireTime: number;
}

// 缓存过期时间（毫秒）
const CACHE_EXPIRE_TIME = 60 * 1000; // 60秒，适应页面切换场景

interface HabitState {
  habits: Habit[]
  completions: Record<number, HabitCompletion>  // habitId -> completion
  loading: boolean
  cache: {
    habits: CacheConfig<Habit[]> | null;
    completions: CacheConfig<Record<number, HabitCompletion>> | null;
  }
}

export const useHabitStore = defineStore('habit', {
  state: (): HabitState => ({
    habits: [],
    completions: {},
    loading: false,
    cache: {
      habits: null,
      completions: null
    }
  }),

  getters: {
    getHabitById: (state) => {
      return (id: number) => {
        const habit = state.habits.find(habit => habit.id === id)
        console.log('getHabitById 查询结果:', {
          查询ID: id,
          找到的习惯: habit ? {
            id: habit.id,
            name: habit.name,
            repeat_type: habit.repeat_type,
            repeat_detail: habit.repeat_detail,
            repeat_value: habit.repeat_value
          } : null
        })
        return habit
      }
    }
  },

  actions: {
    // 缓存验证方法
    isHabitsCacheValid(childId: number | null, date: string): boolean {
      if (!this.cache.habits) return false;
      const isValid = (
        Date.now() - this.cache.habits.timestamp < CACHE_EXPIRE_TIME &&
        this.cache.habits.childId === childId &&
        this.cache.habits.date === date
      );
      console.log('习惯列表缓存状态:', {
        childId,
        date,
        cacheTime: this.cache.habits.timestamp,
        now: Date.now(),
        timeDiff: Date.now() - this.cache.habits.timestamp,
        expireTime: CACHE_EXPIRE_TIME,
        isValid
      });
      return isValid;
    },

    isCompletionsCacheValid(childId: number | null, date: string): boolean {
      if (!this.cache.completions) return false;
      return (
        Date.now() - this.cache.completions.timestamp < CACHE_EXPIRE_TIME &&
        this.cache.completions.childId === childId &&
        this.cache.completions.date === date
      );
    },

    // 缓存更新方法
    updateHabitsCache(data: Habit[], childId: number | null, date: string) {
      this.cache.habits = {
        data,
        timestamp: Date.now(),
        childId,
        date,
        expireTime: CACHE_EXPIRE_TIME
      };
      console.log('更新习惯列表缓存:', {
        habitCount: data.length,
        childId,
        date,
        timestamp: this.cache.habits.timestamp
      });
    },

    updateCompletionsCache(data: Record<number, HabitCompletion>, childId: number | null, date: string) {
      this.cache.completions = {
        data,
        timestamp: Date.now(),
        childId,
        date,
        expireTime: CACHE_EXPIRE_TIME
      };
    },

    // 缓存刷新方法
    async fetchHabits(date: Date, force = false) {
      const userStore = useUserStore()
      const childId = userStore.selectedChildId
      const dateStr = formatDateForApi(date)
      
      console.log('获取习惯列表，参数:', {
        date: dateStr,
        child: childId,
        force
      })

      // 检查缓存
      if (!force && this.isHabitsCacheValid(childId, dateStr)) {
        console.log('使用缓存的习惯列表数据')
        return this.habits
      }

      this.loading = true
      try {
        // 获取习惯列表
        const { data } = await request.get<Habit[]>('/api/habits/', {
          params: {
            date: dateStr,
            child: childId
          }
        })
        
        console.log('后端返回的原始数据:', data)
        
        // 处理返回的数据，确保是数组
        const processedHabits = Array.isArray(data) ? data.map(habit => {
          const processedHabit = {
            ...habit,
            completing: false,
            confirming: false,
            repeat_type: habit.repeat_type || 'daily',  // 默认每天
            repeat_detail: habit.repeat_detail || [],
            ai_confidence: habit.ai_confidence,
            status: habit.record_status || 'pending'  // 使用record_status
          }
          console.log('处理后的习惯数据:', {
            id: processedHabit.id,
            name: processedHabit.name,
            repeat_type: processedHabit.repeat_type,
            repeat_detail: processedHabit.repeat_detail,
            repeat_value: processedHabit.repeat_value
          })
          return processedHabit
        }) : []
        
        // 更新状态和缓存
        this.habits = processedHabits
        this.updateHabitsCache(processedHabits, childId, dateStr)
        
        // 获取完成状态（从习惯数据中）
        const completionsMap: Record<number, HabitCompletion> = {}
        processedHabits.forEach(habit => {
          if (habit.record_status) {
            completionsMap[habit.id] = {
              habit_id: habit.id,
              completed: habit.record_status === 'completed',
              date: dateStr
            }
          }
        })
        this.completions = completionsMap
        this.updateCompletionsCache(completionsMap, childId, dateStr)
        
        console.log('获取习惯列表成功:', {
          selectedChildId: childId,
          habits: this.habits,
          completions: this.completions
        })

        return processedHabits
      } catch (error) {
        console.error('获取习惯列表失败:', error)
        this.habits = []
        this.completions = {}
        throw error
      } finally {
        this.loading = false
      }
    },

    async completeHabit(habitId: number, completed: boolean) {
      const habit = this.habits.find(h => h.id === habitId)
      if (!habit) {
        console.error('找不到要完成的习惯:', habitId)
        return
      }

      try {
        console.log('开始更新习惯完成状态:', {
          habitId,
          completed,
          currentRecordId: habit.record_id,
          currentStatus: habit.record_status
        })

        // 如果没有记录ID，说明还没有创建记录
        if (!habit.record_id) {
          const requestData = {
            habit: habitId,
            execution_date: formatDateForApi(new Date()),
            status: completed ? 'completed' : 'failed',
            confirmed_by: 'parent'
          }
          console.log('创建新的习惯记录，请求数据:', requestData)

          const response = await request.post<any>('/api/habits/records/', requestData)
          console.log('创建习惯记录响应:', response.data)
          habit.record_id = response.data.id
        }

        // 更新记录状态
        const updateData = {
          status: completed ? 'completed' : 'failed',
          confirmed_by: 'parent',
          habit_id: habitId
        }
        console.log('更新习惯记录状态，请求数据:', {
          recordId: habit.record_id,
          ...updateData
        })

        const updateResponse = await request.post<any>(`/api/habits/records/${habit.record_id}/update_status/`, updateData)
        console.log('更新习惯记录状态响应:', updateResponse.data)

        // 更新本地状态
        habit.record_status = completed ? 'completed' : 'failed'
        this.completions[habitId] = {
          habit_id: habitId,
          completed,
          date: formatDateForApi(new Date())
        }

        // 更新缓存
        const userStore = useUserStore()
        const childId = userStore.selectedChildId
        const dateStr = formatDateForApi(new Date())
        this.updateHabitsCache(this.habits, childId, dateStr)
        this.updateCompletionsCache(this.completions, childId, dateStr)

        console.log('本地状态和缓存更新完成:', {
          habitId,
          newStatus: habit.record_status,
          completion: this.completions[habitId]
        })

        // 更新积分显示（强制刷新）
        const pointsStore = usePointsStore()
        await Promise.all([
          pointsStore.fetchDailySummary(new Date(), true),
          pointsStore.fetchPointsAccount(true)
        ])

        return updateResponse.data
      } catch (error) {
        console.error('更新习惯状态失败:', error)
        throw error
      }
    },

    isHabitCompleted(habitId: number): boolean {
      const habit = this.habits.find(h => h.id === habitId)
      return habit?.record_status === 'completed'
    },

    isHabitFailed(habitId: number): boolean {
      const habit = this.habits.find(h => h.id === habitId)
      return habit?.record_status === 'failed'
    },

    canComplete(habit: Habit): boolean {
      if (!habit) return false
      
      const now = new Date()
      const today = formatDateForApi(now)
      const selectedDate = formatDateForApi(new Date()) // 暂时只支持今天
      
      // 如果不是今天，返回false
      if (today !== selectedDate) {
        return false
      }
      
      // 如果已经在执行中，直接返回true
      if (habit.record_status === 'executing') {
        return true
      }
      
      // 如果已经完成或失败，不能再次完成
      if (habit.record_status === 'completed' || habit.record_status === 'failed') {
        return false
      }
      
      // 允许补充完成情况
      return true
    },

    async createHabit(habitData: Partial<Habit>) {
      try {
        console.log('创建新习惯，请求数据:', habitData)
        const { data } = await request.post<Habit>('/api/habits/', habitData)
        console.log('创建习惯响应:', data)
        
        // 强制刷新习惯列表
        await this.fetchHabits(new Date(), true)
        return data
      } catch (error) {
        console.error('创建习惯失败:', error)
        throw error
      }
    },

    async updateHabit(habitId: number, habitData: Partial<Habit>) {
      try {
        console.log('更新习惯，请求数据:', {
          habitId,
          ...habitData
        })
        const { data } = await request.put<Habit>(`/api/habits/${habitId}/`, habitData)
        console.log('更新习惯响应:', data)
        
        // 强制刷新习惯列表
        await this.fetchHabits(new Date(), true)
        return data
      } catch (error) {
        console.error('更新习惯失败:', error)
        throw error
      }
    },

    async deleteHabit(habitId: number) {
      try {
        console.log('删除习惯:', habitId)
        await request.delete(`/api/habits/${habitId}/`)
        
        // 强制刷新习惯列表
        await this.fetchHabits(new Date(), true)
        console.log('删除习惯成功')
      } catch (error) {
        console.error('删除习惯失败:', error)
        throw error
      }
    },

    // 强制清除所有缓存
    invalidateCache() {
      console.log('强制清除所有缓存')
      this.cache.habits = null
      this.cache.completions = null
    }
  }
})
