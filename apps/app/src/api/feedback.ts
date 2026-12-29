import type { ApiResponse } from '@/types'
import { request } from '@/utils/request'

// 反馈相关类型定义
export interface FeedbackImage {
  id: number
  image_url: string
  created_at: string
}

export interface Feedback {
  id: number
  content: string
  contact: string
  status: number
  images: FeedbackImage[]
  created_at: string
}

// 提交反馈
export async function submitFeedback(data: any): Promise<ApiResponse<Feedback>> {
  return request.post<Feedback>('/api/feedback/', data)
}