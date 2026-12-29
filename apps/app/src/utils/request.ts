import type { ApiResponse } from '@/types'
import { useUserStore } from '@/stores/user'

interface ApiErrorResponse {
  detail?: string
  non_field_errors?: string[]
  [key: string]: any
}

interface RequestError extends Error {
  response?: {
    data: ApiErrorResponse
    statusCode: number
    header: Record<string, string>
    cookies: string[]
  }
  statusCode?: number
}

interface RequestOptions extends UniApp.RequestOptions {
  baseURL?: string
  custom?: Record<string, any>
  params?: Record<string, any>
}

interface RequestConfig {
  url: string
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
  data?: Record<string, any>
  params?: Record<string, any>
  header?: Record<string, string>
  timeout?: number
}

class Request {
  private baseURL: string
  private timeout: number

  constructor() {
    this.baseURL = import.meta.env.VITE_API_URL || ''
    this.timeout = 60000
  }

  private async request<T>(options: RequestOptions): Promise<{ data: T }> {
    const token = uni.getStorageSync('token')
    const headers = {
      'Content-Type': 'application/json',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      ...options.header
    }

    try {
      // 确保options.url是字符串
      if (typeof options.url !== 'string') {
        throw new Error('URL必须是字符串')
      }

      // 构建完整的URL
      let fullUrl = this.baseURL + options.url

      // 处理查询参数
      const queryParams = options.method === 'GET' ? 
        { ...(options.data as Record<string, any> || {}), ...(options.params || {}) } : 
        options.params
      if (queryParams && Object.keys(queryParams).length > 0) {
        const queryString = Object.entries(queryParams)
          .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
          .join('&')
        fullUrl += (fullUrl.includes('?') ? '&' : '?') + queryString
      }

      console.log('Request:', {
        url: fullUrl,
        method: options.method,
        data: options.data,
        hasToken: !!token
      })

      // 如果是需要认证的API但没有token，直接返回错误
      if (options.url.includes('/api/users/children/') && !token) {
        console.log('尝试访问需要认证的API但没有token，跳过请求')
        throw new Error('未登录状态')
      }

      const response = await uni.request({
        ...options,
        url: fullUrl,
        header: headers,
        timeout: this.timeout,
        // GET 请求不传 data
        data: options.method !== 'GET' ? options.data : undefined
      }) as unknown as { 
        data: ApiResponse<T>
        statusCode: number
        header: Record<string, string>
        cookies: string[]
      }

      console.log('Response:', response)

      // 处理 HTTP 错误
      if (response.statusCode >= 400) {
        const error = new Error() as RequestError
        // 直接使用response.data作为错误信息
        if (Array.isArray(response.data)) {
          error.message = response.data[0]
        } else if (typeof response.data === 'object') {
          error.message = (response.data as ApiErrorResponse).detail || 
            (response.data as ApiErrorResponse).non_field_errors?.[0] || 
            '请求失败'
        } else {
          error.message = '请求失败'
        }
        error.response = response
        error.statusCode = response.statusCode
        throw error
      }

      // 确保返回正确的类型
      return { 
        data: ('data' in response.data ? response.data.data : response.data) as T 
      }
    } catch (error: any) {
      console.error('Request error:', error)

      // 只有在没有statusCode和response的情况下才认为是网络错误
      if (!error.statusCode && !error.response) {
        throw new Error('网络连接失败，请检查网络设置')
      }

      // 处理 token 失效
      if (error.statusCode === 401) {
        const refreshToken = uni.getStorageSync('refresh_token')
        if (refreshToken) {
          try {
            const response = await uni.request({
              url: this.baseURL + '/api/users/auth/refresh/',
              method: 'POST',
              data: { refresh: refreshToken },
              header: { 'Content-Type': 'application/json' }
            }) as unknown as { 
              data: { access: string }
              statusCode: number
              header: Record<string, string>
              cookies: string[]
            }

            if (response.statusCode === 200 && response.data.access) {
              uni.setStorageSync('token', response.data.access)
              return this.request<T>(options)
            }
          } catch (refreshError) {
            console.error('Refresh token error:', refreshError)
          }
        }

        // 如果刷新token失败或没有刷新token，清除登录状态并跳转到登录页
        uni.removeStorageSync('token')
        uni.removeStorageSync('refresh_token')
        uni.removeStorageSync('userInfo')
        
        uni.showToast({
          title: '登录已过期，请重新登录',
          icon: 'none'
        })
        
        setTimeout(() => {
          uni.navigateTo({ url: '/pages/login/index' })
        }, 1500)
      }

      throw error
    }
  }

  // GET 请求
  public get<T>(url: string, options: Omit<RequestOptions, 'url' | 'method'> = {}): Promise<{ data: T }> {
    return this.request<T>({
      ...options,
      url,
      method: 'GET',
      // GET 请求不使用 data，统一使用 params
      params: options.params
    })
  }

  // POST 请求
  public post<T>(url: string, data?: any, options: Omit<RequestOptions, 'url' | 'method' | 'data'> = {}): Promise<{ data: T }> {
    return this.request<T>({
      ...options,
      url,
      method: 'POST',
      data
    })
  }

  // PUT 请求
  public put<T>(url: string, data?: any, options: Omit<RequestOptions, 'url' | 'method' | 'data'> = {}): Promise<{ data: T }> {
    return this.request<T>({
      ...options,
      url,
      method: 'PUT',
      data
    })
  }

  // DELETE 请求
  public delete<T>(url: string, options: Omit<RequestOptions, 'url' | 'method'> = {}): Promise<{ data: T }> {
    return this.request<T>({
      ...options,
      url,
      method: 'DELETE'
    })
  }
}

// 导入媒体文件处理工具
import { getFullMediaUrl } from './media'

export const request = new Request()

export { getFullMediaUrl }
export default request
