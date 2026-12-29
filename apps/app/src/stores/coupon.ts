import { defineStore } from 'pinia'
import type { CouponType, CouponInstance, PaginatedResponse } from '@/types/coupon'
import { request } from '@/utils/request'
import { usePointsStore } from './points'
import { useUserStore } from './user'

interface CouponState {
  couponTypes: CouponType[]
  couponInstances: CouponInstance[]
  couponTypesLastFetch: number
  couponInstancesLastFetch: Record<number, number>
  cacheValidDuration: number
}

export const useCouponStore = defineStore('coupon', {
  state: (): CouponState => ({
    couponTypes: [] as CouponType[],
    couponInstances: [] as CouponInstance[],
    couponTypesLastFetch: 0,
    couponInstancesLastFetch: {} as Record<number, number>,
    cacheValidDuration: 5 * 60 * 1000, // 5分钟
  }),

  getters: {
    getTypeById: (state) => {
      return (typeId: number) => state.couponTypes.find(type => type.id === typeId)
    },

    getInstanceById: (state) => {
      return (id: string) => state.couponInstances.find(instance => instance.id === id)
    },

    getInstancesByChildId: (state) => {
      return (childId: number) => state.couponInstances.filter(instance => 
        instance.child === childId
      )
    },

    isTypesCacheValid: (state) => {
      return () => {
        const now = Date.now()
        const timeDiff = now - state.couponTypesLastFetch
        const isValid = timeDiff < state.cacheValidDuration
        
        return {
          needTypes: !isValid || !state.couponTypes.length,
          typesCount: state.couponTypes.length,
          lastFetch: state.couponTypesLastFetch,
          timeDiff,
          isValid
        }
      }
    },

    isInstancesCacheValid: (state) => {
      return (childId: number) => {
        const lastFetch = state.couponInstancesLastFetch[childId] || 0
        const now = Date.now()
        const timeDiff = now - lastFetch
        const isValid = timeDiff < state.cacheValidDuration
        const instances = state.couponInstances.filter(instance => instance.child === childId)
        
        return {
          needInstances: !isValid || !instances.length,
          instancesCount: instances.length,
          lastFetch,
          timeDiff,
          isValid
        }
      }
    }
  },

  actions: {
    async fetchCouponTypes(force = false) {
      const { needTypes } = this.isTypesCacheValid()
      if (!force && !needTypes) {
        console.log('使用缓存的卡券类型列表，数量:', this.couponTypes.length)
        return this.couponTypes
      }

      console.log('fetchCouponTypes 被调用，参数:', { force, hasTypes: !!this.couponTypes.length, typesCount: this.couponTypes.length, lastFetch: this.couponTypesLastFetch, isValid: !needTypes })

      try {
        console.log('开始获取卡券类型列表')
        const response = await request.get<PaginatedResponse<CouponType>>('/api/coupons/types/')
        console.log('获取卡券类型列表成功:', response.data.results.length)

        this.couponTypes = response.data.results
        this.couponTypesLastFetch = Date.now()
        return this.couponTypes
      } catch (error) {
        console.error('获取卡券类型列表失败:', error)
        throw error
      }
    },

    async fetchCouponInstances(childId: number, force = false, nextUrl: string | null = null) {
      console.log('fetchCouponInstances 被调用，参数:', { childId, force, nextUrl })

      try {
        console.log('开始获取卡券实例列表，儿童ID:', childId)
        let url = nextUrl || '/api/coupons/instances/'
        const config = nextUrl ? undefined : { params: { child_id: String(childId) } }
        
        console.log('请求参数:', { url, config })
        const response = await request.get<PaginatedResponse<CouponInstance>>(url, config)
        console.log('获取卡券实例列表成功，数量:', response.data.results.length)
        console.log('卡券实例详情:', response.data.results.map(instance => ({
          id: instance.id,
          type_name: instance.type_name,
          status: instance.status  // 重点关注状态
        })))

        // 如果是第一页，清空该儿童的现有数据
        if (!nextUrl) {
          this.couponInstances = this.couponInstances.filter(instance => instance.child !== childId)
        }
        
        // 添加新数据
        this.couponInstances.push(...response.data.results)

        // 更新缓存时间
        this.couponInstancesLastFetch[childId] = Date.now()
        
        return response.data
      } catch (error) {
        console.error('获取卡券实例列表失败:', error)
        throw error
      }
    },

    async fetchActiveCoupon(childId: number | string): Promise<CouponInstance | null> {
      try {
        const response = await request.get<PaginatedResponse<CouponInstance>>('/api/coupons/instances/', { 
          params: {
            child_id: String(childId),
            status: 'active',
            type: 'point_effect'
          }
        })
        return response.data.results[0] || null
      } catch (error) {
        console.error('获取进行中的卡券失败:', error)
        throw error
      }
    },

    async activateCoupon(instanceId: string) {
      try {
        const response = await request.post<CouponInstance>(`/api/coupons/instances/${instanceId}/activate/`)
        // 更新本地状态
        const instance = this.couponInstances.find(i => i.id === instanceId)
        if (instance) {
          instance.status = response.data.status
          instance.start_time = response.data.start_time
        }
        return response.data
      } catch (error) {
        console.error('激活卡券失败:', error)
        throw error
      }
    },

    async completeCoupon(instanceId: string) {
      try {
        const response = await request.post<CouponInstance>(`/api/coupons/instances/${instanceId}/complete/`)
        // 更新本地状态
        const instance = this.couponInstances.find(i => i.id === instanceId)
        if (instance) {
          instance.status = response.data.status
        }
        return response.data
      } catch (error) {
        console.error('完成卡券失败:', error)
        throw error
      }
    }
  }
})
