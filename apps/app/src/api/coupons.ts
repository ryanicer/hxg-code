import { request } from '@/utils/request'
import type { BaseResponse } from './types'

// 获取卡券类型列表
export const getCouponTypes = (params?: { manage?: boolean }) => {
  return request.get('/api/coupons/types/', { params })
}

// 创建卡券类型
export const createCouponType = (data: {
  name: string
  description: string
  points_required: number
  icon?: string
  type?: string
  effect_rule?: string
  validity_days?: number
  status?: number
}) => {
  return request.post('/api/coupons/types/', data)
}

// 更新卡券类型
export const updateCouponType = (id: number | string, data: {
  name?: string
  description?: string
  points_required?: number
  icon?: string
  type?: string
  effect_rule?: string
  validity_days?: number
  status?: number
}) => {
  return request.put(`/api/coupons/types/${id}/`, data)
}

// 获取卡券类型详情
export const getCouponTypeDetail = (id: number | string) => {
  console.log('调用getCouponTypeDetail API，ID:', id)
  return request.get(`/api/coupons/types/${id}/`)
}

// 获取用户的卡券列表
export const getUserCoupons = (params?: any) => {
  return request.get('/api/coupons/instances/', { params })
}

// 获取当前生效的积分类卡券
export const getActivePointEffectCoupon = (childId: number | string) => {
  return request.get('/api/coupons/instances/', { 
    params: {
      child_id: childId,
      status: 'active',
      type: 'point_effect'
    }
  })
}

// 使用卡券
export const useCoupon = (id: number | string) => {
  return request.post(`/api/coupons/user/${id}/use/`)
}

// 兑换卡券
export const exchangeCoupon = (couponTypeId: number | string) => {
  return request.post('/api/coupons/exchange/', { 
    coupon_type_id: couponTypeId 
  })
}
