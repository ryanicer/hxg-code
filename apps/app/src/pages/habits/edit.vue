<template>
  <view class="habit-edit-container">
    <form @submit="handleSubmit">
      <!-- 习惯名称 -->
      <view class="form-item">
        <text class="form-label">习惯名称</text>
        <input 
          type="text" 
          v-model="formData.name" 
          class="form-input"
          placeholder="请输入习惯名称"
        />
      </view>

      <!-- 描述 -->
      <view class="form-item">
        <text class="form-label">描述</text>
        <textarea 
          v-model="formData.description" 
          class="form-textarea"
          placeholder="请输入习惯描述"
        />
      </view>

      <!-- 时间段 -->
      <view class="form-item">
        <text class="form-label">执行时间</text>
        <view class="time-selector">
          <TimePicker
            v-model="formData.start_time"
            class="time-input"
          />
          <text class="time-separator">至</text>
          <TimePicker
            v-model="formData.end_time"
            class="time-input"
          />
        </view>
      </view>

      <!-- 重复类型 -->
      <view class="form-item">
        <text class="form-label">重复类型</text>
        <radio-group @change="handleRepeatTypeChange" class="repeat-type">
          <label v-for="type in repeatTypes" :key="type.value" class="radio-label">
            <radio 
              :value="type.value" 
              :checked="formData.repeat_type === type.value"
            />
            {{ type.label }}
          </label>
        </radio-group>
      </view>

      <!-- 重复值 -->
      <view class="form-item" v-if="formData.repeat_type === 'custom'">
        <text class="form-label">重复日期</text>
        <view class="week-selector">
          <view
            v-for="(day, index) in weekDayLabels"
            :key="index"
            class="week-day"
            :class="{ selected: formData.repeat_detail.includes(weekDayValues[index]) }"
            @tap="toggleWeekDay(weekDayValues[index])"
          >
            周{{ day }}
          </view>
        </view>
      </view>

      <!-- 积分 -->
      <view class="form-item">
        <text class="form-label">完成积分</text>
        <input 
          type="number" 
          v-model="formData.points" 
          class="form-input"
          placeholder="请输入完成可获得的积分"
        />
      </view>

      <!-- 按钮 -->
      <view class="form-actions">
        <button 
          class="submit-button"
          @tap="handleSubmit"
        >
          保存修改
        </button>
      </view>
    </form>
  </view>
</template>

<script lang="ts" setup>
import { ref, computed } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useHabitStore } from '@/stores/habit'
import { useUserStore } from '@/stores/user'
import TimePicker from '@/components/time-picker/index.vue'
import { formatTime } from '@/utils/date'

const habitStore = useHabitStore()
const userStore = useUserStore()
const habitId = ref<number | null>(null)

// 后端定义：1-7 表示周一到周日
const weekDayLabels = ['一', '二', '三', '四', '五', '六', '日']
const weekDayValues = [1, 2, 3, 4, 5, 6, 7]  // 对应后端的日期值

const repeatTypes = [
  { value: 'daily', label: '每天' },
  { value: 'weekday', label: '工作日' },
  { value: 'custom', label: '自定义' }
]

const formData = ref({
  name: '',
  description: '',
  start_time: '',
  end_time: '',
  repeat_type: 'daily',
  repeat_detail: [] as number[],
  points: 1,
  child: null as number | null
})

const isFormValid = computed(() => {
  return formData.value.name &&
    formData.value.start_time &&
    formData.value.end_time &&
    formData.value.points > 0 &&
    formData.value.child !== null &&
    (formData.value.repeat_type === 'daily' || formData.value.repeat_type === 'weekday' || 
    (formData.value.repeat_type === 'custom' && formData.value.repeat_detail.length > 0))
})

const handleRepeatTypeChange = (e: any) => {
  formData.value.repeat_type = e.detail.value
  formData.value.repeat_detail = []
  // 如果选择工作日，自动设置周一到周五
  if (formData.value.repeat_type === 'weekday') {
    formData.value.repeat_detail = [1, 2, 3, 4, 5]  // 1-5 表示周一到周五
  }
}

const toggleWeekDay = (day: number) => {
  if (formData.value.repeat_type !== 'custom') return
  const index = formData.value.repeat_detail.indexOf(day)
  if (index === -1) {
    formData.value.repeat_detail.push(day)
  } else {
    formData.value.repeat_detail.splice(index, 1)
  }
  formData.value.repeat_detail.sort((a, b) => a - b)
}

const handleSubmit = async () => {
  console.log('提交的表单数据:', formData.value)
  console.log('当前选中的孩子ID:', userStore.selectedChildId)

  if (!isFormValid.value) {
    uni.showToast({
      title: '请填写完整信息',
      icon: 'none'
    })
    return
  }

  if (!formData.value.child) {
    // 如果没有选中的孩子，尝试获取孩子列表并选择第一个
    await userStore.refreshChildren()
    if (userStore.children.length > 0) {
      userStore.selectChild(userStore.children[0])
      formData.value.child = userStore.selectedChildId
    }
  }

  if (!formData.value.child) {
    uni.showToast({
      title: '无法获取孩子信息',
      icon: 'none'
    })
    return
  }

  try {
    const data = {
      ...formData.value,
      // 如果是自定义重复类型，使用 custom_days 字段
      ...(formData.value.repeat_type === 'custom' ? {
        custom_days: Array.from(formData.value.repeat_detail),
        repeat_detail: []
      } : {
        repeat_detail: Array.from(formData.value.repeat_detail)
      }),
      child: formData.value.child
    }
    console.log('准备发送的数据:', data)

    if (habitId.value) {
      await habitStore.updateHabit(habitId.value, data)
      uni.showToast({
        title: '修改成功',
        icon: 'success'
      })
    } else {
      await habitStore.createHabit(data)
      uni.showToast({
        title: '创建成功',
        icon: 'success'
      })
    }
    uni.navigateBack()
  } catch (error: any) {
    console.error('保存失败:', error)
    uni.showToast({
      title: error.message || '保存失败',
      icon: 'error'
    })
  }
}

onLoad(async (options) => {
  if (options.id) {
    habitId.value = parseInt(options.id)
    // 如果habits中没有数据，先获取一下
    if (habitStore.habits.length === 0) {
      await habitStore.fetchHabits(new Date())
    }
    const habit = habitStore.habits.find(h => h.id === habitId.value)
    if (habit) {
      formData.value = { 
        name: habit.name,
        description: habit.description || '',
        start_time: formatTime(habit.start_time),
        end_time: formatTime(habit.end_time),
        repeat_type: habit.repeat_type,
        repeat_detail: Array.isArray(habit.repeat_detail) ? habit.repeat_detail : [],
        points: habit.points,
        child: habit.child_id
      }
      console.log('加载习惯数据:', formData.value)
    } else {
      console.error('未找到习惯数据:', habitId.value)
      uni.showToast({
        title: '未找到习惯数据',
        icon: 'none'
      })
    }
  } else {
    // 新建习惯时，使用当前选中的孩子
    if (!userStore.selectedChildId) {
      // 如果没有选中的孩子，尝试获取孩子列表并选择第一个
      await userStore.refreshChildren()
      if (userStore.children.length > 0) {
        userStore.selectChild(userStore.children[0])
      }
    }
    formData.value.child = userStore.selectedChildId
  }
  
  console.log('当前选中的孩子:', userStore.selectedChild)
  console.log('当前选中的孩子ID:', userStore.selectedChildId)
  console.log('表单数据:', formData.value)
})
</script>

<style scoped>
.habit-edit-container {
  min-height: 100vh;
  background-color: #f5f5f5;
  padding: 88rpx 20rpx 20rpx;
}

.form-item {
  background-color: #ffffff;
  padding: 30rpx;
  border-radius: 12rpx;
  margin-bottom: 20rpx;
}

.form-label {
  font-size: 28rpx;
  color: #333333;
  margin-bottom: 20rpx;
  display: block;
}

.form-input {
  width: 100%;
  height: 80rpx;
  border: 2rpx solid #e0e0e0;
  border-radius: 8rpx;
  padding: 0 20rpx;
  font-size: 28rpx;
  color: #333333;
}

.form-textarea {
  width: 100%;
  height: 200rpx;
  border: 2rpx solid #e0e0e0;
  border-radius: 8rpx;
  padding: 20rpx;
  font-size: 28rpx;
  color: #333333;
}

.time-selector {
  display: flex;
  gap: 20rpx;
  align-items: center;
}

.time-input {
  flex: 1;
  height: 80rpx;
  border: 2rpx solid #e0e0e0;
  border-radius: 8rpx;
  display: flex;
  align-items: center;
  padding: 0 20rpx;
  font-size: 28rpx;
  color: #333333;
}

.time-separator {
  font-size: 28rpx;
  color: #333333;
}

.repeat-type {
  display: flex;
  flex-wrap: wrap;
  gap: 40rpx;
}

.radio-label {
  display: flex;
  align-items: center;
  gap: 8rpx;
  font-size: 28rpx;
  color: #333333;
}

.week-selector {
  display: flex;
  flex-wrap: wrap;
  gap: 20rpx;
}

.week-day {
  width: 80rpx;
  height: 80rpx;
  border-radius: 50%;
  border: 2rpx solid #e0e0e0;
  display: flex;
  justify-content: center;
  align-items: center;
  font-size: 28rpx;
}

.selected {
  background-color: #4fc08d;
  color: #ffffff;
  border-color: #4fc08d;
}

.form-actions {
  margin-top: 40rpx;
  padding: 0 20rpx;
}

.submit-button {
  width: 100%;
  height: 88rpx;
  line-height: 88rpx;
  background-color: #4fc08d;
  color: #ffffff;
  border-radius: 44rpx;
  font-size: 32rpx;
}
</style>