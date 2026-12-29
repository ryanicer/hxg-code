import { defineStore } from 'pinia'
import { request } from '@/utils/request'
import { formatDateForApi } from '@/utils/date'
import { useUserStore } from './user'

// 缓存过期时间（毫秒）
const DAILY_SUMMARY_CACHE_EXPIRE_TIME = 5 * 60 * 1000  // 5分钟
const ACCOUNT_CACHE_EXPIRE_TIME = 5 * 60 * 1000  // 5分钟

interface PointsSummary {
  gain_points: number
  loss_points: number
}

interface PointsAccount {
  id: number
  total_points: number
  available_points: number
  frozen_points: number
}

interface DailySummaryCacheConfig {
  childId: number
  date: string
  timestamp: number
}

interface AccountCacheConfig {
  childId: number
  timestamp: number
}

interface PointsState {
  dailySummary: PointsSummary
  account: PointsAccount | null
  loading: boolean
  dailySummaryCache: DailySummaryCacheConfig | null
  accountCache: AccountCacheConfig | null
}

export const usePointsStore = defineStore('points', {
  state: (): PointsState => ({
    dailySummary: {
      gain_points: 0,
      loss_points: 0
    },
    account: null,
    loading: false,
    dailySummaryCache: null,
    accountCache: null
  }),

  actions: {
    // 强制刷新所有积分数据
    async refreshPoints(date: Date) {
      const userStore = useUserStore()
      const childId = userStore.selectedChildId
      if (!childId) return

      console.log('强制刷新积分数据')
      await Promise.all([
        this.fetchDailySummary(date, true),
        this.fetchPointsAccount(true)
      ])
    },

    isDailySummaryCacheValid(childId: number, date: string): boolean {
      if (!this.dailySummaryCache) return false
      
      const now = Date.now()
      const { childId: cachedChildId, date: cachedDate, timestamp } = this.dailySummaryCache
      const timeDiff = now - timestamp

      console.log('积分汇总缓存状态:', {
        childId: cachedChildId,
        date: cachedDate,
        cacheTime: timestamp,
        now,
        timeDiff,
        isValid: cachedChildId === childId && 
                 cachedDate === date && 
                 timeDiff < DAILY_SUMMARY_CACHE_EXPIRE_TIME
      })

      return cachedChildId === childId && 
             cachedDate === date && 
             timeDiff < DAILY_SUMMARY_CACHE_EXPIRE_TIME
    },

    isAccountCacheValid(childId: number): boolean {
      if (!this.accountCache) return false
      
      const now = Date.now()
      const { childId: cachedChildId, timestamp } = this.accountCache
      const timeDiff = now - timestamp

      console.log('积分账户缓存状态:', {
        childId: cachedChildId,
        cacheTime: timestamp,
        now,
        timeDiff,
        isValid: cachedChildId === childId && timeDiff < ACCOUNT_CACHE_EXPIRE_TIME
      })

      return cachedChildId === childId && timeDiff < ACCOUNT_CACHE_EXPIRE_TIME
    },

    updateDailySummaryCache(childId: number, date: string) {
      this.dailySummaryCache = {
        childId,
        date,
        timestamp: Date.now()
      }
      console.log('更新积分汇总缓存:', this.dailySummaryCache)
    },

    updateAccountCache(childId: number) {
      this.accountCache = {
        childId,
        timestamp: Date.now()
      }
      console.log('更新积分账户缓存:', this.accountCache)
    },

    async fetchDailySummary(date: Date, force = false) {
      const userStore = useUserStore()
      const childId = userStore.selectedChildId
      if (!childId) return

      const dateStr = formatDateForApi(date)
      
      // 如果不是强制刷新且缓存有效，直接返回缓存数据
      if (!force && this.isDailySummaryCacheValid(childId, dateStr)) {
        console.log('使用缓存的积分汇总数据')
        return this.dailySummary
      }

      this.loading = true
      try {
        console.log('获取积分汇总，参数:', { date: dateStr, child: childId, force })
        const { data } = await request.get<PointsSummary>('/api/points/daily-summary/', {
          params: {
            date: dateStr,
            child: childId
          }
        })
        
        this.dailySummary = {
          gain_points: data.gain_points || 0,
          loss_points: data.loss_points || 0
        }

        // 更新缓存
        this.updateDailySummaryCache(childId, dateStr)
        return this.dailySummary
      } catch (error) {
        console.error('获取积分汇总失败:', error)
        this.dailySummary = {
          gain_points: 0,
          loss_points: 0
        }
        throw error
      } finally {
        this.loading = false
      }
    },

    async fetchPointsAccount(force = false) {
      const userStore = useUserStore()
      const childId = userStore.selectedChildId
      if (!childId) return null

      // 检查缓存是否有效
      if (!force && this.isAccountCacheValid(childId)) {
        console.log('使用缓存的积分账户数据')
        return this.account
      }

      this.loading = true
      try {
        console.log('开始获取积分账户数据:', { childId, force })
        const { data } = await request.get(`/api/points/child/${childId}/`)
        this.account = data
        
        // 更新用户积分
        if (userStore.currentChild) {
          userStore.currentChild.points = data.available_points
        }
        
        // 更新缓存
        this.updateAccountCache(childId)
        
        console.log('获取积分账户数据成功:', data)
        return data
      } catch (error) {
        console.error('获取积分账户数据失败:', error)
        return null
      } finally {
        this.loading = false
      }
    }
  }
})