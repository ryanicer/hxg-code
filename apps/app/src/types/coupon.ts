// 卡券类型定义
export interface CouponType {
  id: number
  name: string
  description: string
  icon: string
  points_required: number
  condition?: string
  status: number  // 1: 正常, 2: 暂停
  created_at: string
  updated_at: string
  effect_rule?: EffectRule  // 效果规则
  type: 'reward' | 'point_effect'  // 添加类型字段
  validity_days: number  // 有效期天数，单位：天
  is_deleted: boolean
  is_redeem_instance: boolean
  child_id?: number
}

// 卡券实例定义
export interface CouponInstance {
  id: string  // ID 应该是字符串类型
  type: number
  type_name: string
  type_description: string
  type_icon: string
  quantity: number
  status: 'unused' | 'active' | 'completed' | 'expired'  // 与后端保持一致的状态
  redeem_time: string
  start_time?: string
  end_time?: string
  created_at: string
  updated_at: string
  effect_rule?: EffectRule
  proof_url?: string
  child: number  // 使用统一的 child 字段
  is_deleted: boolean
  is_redeem_instance: boolean
  name?: string  // 兼容旧代码
  description?: string  // 兼容旧代码
  is_used?: boolean  // 兼容旧代码
  used_at?: string  // 兼容旧代码
  condition?: string  // 兼容旧代码
}

// API响应类型
export interface ApiResponse<T> {
  code: number
  message?: string
  data: T
}

// 分页响应类型
export interface PaginatedResponse<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

// 效果规则类型
export interface EffectRule {
  category: 'points' | 'reward'  // 积分类或奖励类
  rule_type?: 'multiply' | 'fixed' | 'game_time'  // 倍数、固定值或游戏时间
  operation: string  // 操作描述
  value?: number  // 倍数、固定值或时长
  unit?: string  // 单位（如：分钟、小时等）
  duration?: number  // 持续时间（小时）
}
