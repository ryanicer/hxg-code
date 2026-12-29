// 格式化日期为 YYYY-MM-DD
export function formatDateForApi(date: Date): string {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

// 格式化日期为用户友好的格式
export function formatDate(date: Date | string): string {
  if (!date) return ''
  
  // 如果传入的是字符串，转换为Date对象
  const dateObj = typeof date === 'string' ? new Date(date) : date
  
  // 检查是否是有效的日期
  if (isNaN(dateObj.getTime())) {
    console.warn('Invalid date:', date)
    return ''
  }

  const year = dateObj.getFullYear()
  const month = dateObj.getMonth() + 1
  const day = dateObj.getDate()
  const weekDay = ['日', '一', '二', '三', '四', '五', '六'][dateObj.getDay()]
  
  const today = new Date()
  const yesterday = new Date(today)
  yesterday.setDate(yesterday.getDate() - 1)
  const tomorrow = new Date(today)
  tomorrow.setDate(tomorrow.getDate() + 1)
  
  if (formatDateForApi(dateObj) === formatDateForApi(today)) {
    return `今天 (${month}月${day}日 周${weekDay})`
  } else if (formatDateForApi(dateObj) === formatDateForApi(yesterday)) {
    return `昨天 (${month}月${day}日 周${weekDay})`
  } else if (formatDateForApi(dateObj) === formatDateForApi(tomorrow)) {
    return `明天 (${month}月${day}日 周${weekDay})`
  } else {
    return `${month}月${day}日 周${weekDay}`
  }
}

// 格式化时间为 HH:mm
export function formatTime(time?: string): string {
  if (!time) return ''
  // 如果时间格式已经是 HH:mm，直接返回
  if (time.length === 5) return time
  // 如果时间格式是 HH:mm:ss，截取前5位
  return time.substring(0, 5)
}

// 格式化重复周期
export function formatPeriod(habit: { repeat_type: string; repeat_detail?: number[] | Record<string, number>; repeat_value?: number[] }): string {
  console.log('formatPeriod 输入参数:', {
    repeat_type: habit.repeat_type,
    repeat_detail: habit.repeat_detail,
    repeat_value: habit.repeat_value
  })

  // 后端返回 1-7 表示周一到周日，需要转换为正确的显示顺序
  const weekDayMap = {
    1: '周一',
    2: '周二',
    3: '周三',
    4: '周四',
    5: '周五',
    6: '周六',
    7: '周日'
  }
  
  let result = ''
  switch (habit.repeat_type) {
    case 'daily':
      result = '每天'
      break
    case 'weekday':
      // 工作日固定显示周一到周五
      result = '周一、周二、周三、周四、周五'
      break
    case 'custom': {
      // 处理 repeat_detail 可能是对象的情况
      let days: number[] = []
      if (habit.repeat_detail) {
        if (Array.isArray(habit.repeat_detail)) {
          days = [...habit.repeat_detail]  // 创建一个副本，避免修改原数组
        } else {
          days = Object.values(habit.repeat_detail)
        }
      }
      // 确保日期值在 1-7 范围内
      days = days.filter(day => day >= 1 && day <= 7)
      result = days.sort((a, b) => a - b).map(day => weekDayMap[day]).join('、')
      break
    }
    case 'weekly': {
      const values = Array.isArray(habit.repeat_value) ? [...habit.repeat_value] : []
      result = values.sort((a, b) => a - b).map(day => weekDayMap[day]).join('、')
      break
    }
    case 'monthly': {
      const days = Array.isArray(habit.repeat_value) ? [...habit.repeat_value] : []
      result = days.sort((a, b) => a - b).map(day => `${day}日`).join('、')
      break
    }
    default:
      result = ''
  }

  console.log('formatPeriod 返回结果:', result)
  return result
}
