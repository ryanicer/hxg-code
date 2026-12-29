import { request } from '@/utils/request'
import type { User, Child, ApiResponse } from '@/types'

interface LoginResponse {
  access: string
  refresh: string
  user: User
}

export const login = (phone: string, password: string) => {
  return request.post<LoginResponse>('/api/users/auth/login/', {
    phone,
    password
  })
}

export const register = (data: {
  phone: string
  password: string
  nickname: string
  verification_code: string
}) => {
  return request.post<LoginResponse>('/api/users/auth/register/', data)
}

export const getUserInfo = () => {
  return request.get<User>('/api/users/profile/')
}

export const updateUserInfo = (data: Partial<User>) => {
  return request.put<User>('/api/users/profile/', data)
}

export const getChildren = () => {
  return request.get<Child[]>('/api/users/children/')
}

export const addChild = (data: Partial<Child>) => {
  return request.post<Child>('/api/users/children/', data)
}

export const updateChild = (childId: number, data: Partial<Child>) => {
  return request.put<Child>(`/api/users/children/${childId}/`, data)
}

export const deleteChild = (childId: number) => {
  return request.delete(`/api/users/children/${childId}/`)
}

export const sendVerificationCode = (phone: string) => {
  return request.post<{ message: string }>('/api/users/auth/send-code/', { phone })
}

export const updatePassword = (old_password: string, new_password: string) => {
  return request.post<{ message: string }>('/api/users/auth/change_password/', {
    old_password,
    new_password
  })
}
