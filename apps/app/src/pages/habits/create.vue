<template>
  <view class="create-habit-container">
    <form @submit="handleSubmit">
      <!-- 习惯名称 -->
      <view class="form-item">
        <text class="form-label">习惯名称</text>
        <input 
          type="text"
          v-model="formData.name"
          placeholder="请输入习惯名称"
          class="form-input"
        />
      </view>

      <!-- 习惯描述 -->
      <view class="form-item">
        <text class="form-label">习惯描述</text>
        <textarea
          v-model="formData.description"
          placeholder="请输入习惯描述"
          class="form-textarea"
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

      <!-- 积分奖励 -->
      <view class="form-item">
        <text class="form-label">积分奖励</text>
        <input 
          type="number"
          v-model="formData.points"
          placeholder="请输入完成习惯可获得的积分"
          class="form-input"
        />
      </view>

      <!-- 提交按钮 -->
      <button 
        class="submit-button" 
        :disabled="!isFormValid"
        @tap="handleSubmit"
      >
        创建习惯
      </button>
    </form>
  </view>
</template>

<script lang="ts" setup>
import { ref, computed } from 'vue'
import { useHabitStore } from '@/stores/habit'
import { useUserStore } from '@/stores/user'
import TimePicker from '@/components/time-picker/index.vue'
import { formatTime } from '@/utils/date'
import type { Habit } from '@/types/habit'

const habitStore = useHabitStore()
const userStore = useUserStore()

// 后端定义：1-7 表示周一到周日
const weekDayLabels = ['一', '二', '三', '四', '五', '六', '日']
const weekDayValues = [1, 2, 3, 4, 5, 6, 7]  // 对应后端的日期值

const repeatTypes = [
  { value: 'daily', label: '每天' },
  { value: 'weekday', label: '工作日' },
  { value: 'custom', label: '自定义' }
]

const formData = ref<Partial<Habit>>({
  name: '',
  description: '',
  start_time: '08:00',
  end_time: '09:00',
  repeat_type: 'daily',
  repeat_detail: [] as number[],
  points: 1,
  child: userStore.selectedChild?.id,
  category: 'other'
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
  if (!isFormValid.value) {
    uni.showToast({
      title: '请填写完整信息',
      icon: 'none'
    })
    return
  }

  try {
    const submitData = {
      ...formData.value,
      // 如果是自定义重复类型，使用 custom_days 字段
      ...(formData.value.repeat_type === 'custom' ? {
        custom_days: Array.from(formData.value.repeat_detail),
        repeat_detail: []
      } : {
        repeat_detail: Array.from(formData.value.repeat_detail)
      }),
      child: userStore.selectedChild?.id
    }

    await habitStore.createHabit(submitData)
    uni.showToast({
      title: '创建成功',
      icon: 'success'
    })
    uni.navigateBack()
  } catch (error: any) {
    uni.showToast({
      title: error.message || '创建失败',
      icon: 'error'
    })
  }
}
</script>

<style scoped>
.create-habit-container {
  padding: 30rpx;
  background-color: #f8f8f8;
  min-height: 100vh;
}

.form-item {
  margin-bottom: 30rpx;
  background-color: #ffffff;
  border-radius: 12rpx;
  padding: 24rpx;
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
  border: 2rpx solid #eeeeee;
  border-radius: 8rpx;
  padding: 0 20rpx;
  font-size: 28rpx;
  background-color: #f8f8f8;
}

.form-textarea {
  width: 100%;
  height: 160rpx;
  border: 2rpx solid #eeeeee;
  border-radius: 8rpx;
  padding: 20rpx;
  font-size: 28rpx;
  background-color: #f8f8f8;
}

.time-selector {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 20rpx;
}

.time-input {
  flex: 1;
}

.time-separator {
  margin: 0 20rpx;
  color: #666666;
}

.repeat-type {
  display: flex;
  gap: 40rpx;
}

.radio-label {
  font-size: 28rpx;
  color: #333333;
}

.week-selector {
  display: flex;
  flex-wrap: wrap;
  gap: 20rpx;
  margin-top: 20rpx;
}

.week-day {
  width: 80rpx;
  height: 80rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background-color: #f8f8f8;
  color: #333333;
  font-size: 28rpx;
}

.week-day.selected {
  background-color: #4fc08d;
  color: #ffffff;
}

.submit-button {
  width: 100%;
  height: 88rpx;
  background-color: #4fc08d;
  color: #ffffff;
  border-radius: 44rpx;
  font-size: 32rpx;
  margin-top: 60rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}

.submit-button[disabled] {
  opacity: 0.6;
}
</style>
