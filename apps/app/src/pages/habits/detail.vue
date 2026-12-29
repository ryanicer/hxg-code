<template>
  <view class="habit-detail-container">
    <template v-if="habit">
      <!-- 习惯信息 -->
      <view class="habit-info">
        <view class="habit-name">{{ habit.name }}</view>
        <view class="habit-description" v-if="habit.description">
          {{ habit.description }}
        </view>
        <view class="info-row">
          <text class="info-value">{{ formatTime(habit.start_time) }} - {{ formatTime(habit.end_time) }}</text>
        </view>
        <view class="info-row">
          <text class="info-value">{{ formatPeriod(habit) }}</text>
        </view>
        <view class="info-row">
          <text class="info-value points">{{ habit.points > 0 ? '+' : '' }}{{ habit.points }} 积分</text>
        </view>
      </view>

      <!-- 完成情况 -->
      <view class="completion-records">
        <view class="section-title">今日完成情况</view>
        <view class="section-content">
          <!-- 预留完成情况展示位置 -->
          <view class="placeholder-text">即将上线，敬请期待...</view>
        </view>
      </view>

      <!-- 操作按钮 -->
      <view class="action-buttons">
        <button 
          class="edit-button"
          @tap="handleEdit"
        >
          编辑习惯
        </button>
        <button 
          class="delete-button"
          @tap="handleDelete"
        >
          删除习惯
        </button>
      </view>
    </template>

    <!-- 加载状态 -->
    <view v-else class="loading-state">
      <text>加载中...</text>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref, computed, onMounted } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import type { Habit } from '@/types'
import { useHabitStore } from '@/stores/habit'
import { formatTime, formatPeriod } from '@/utils/date'

const habitStore = useHabitStore()
const habit = ref<any>({})
const habitId = ref<number | null>(null)

onLoad(async (options) => {
  console.log('详情页面加载，参数:', options)
  if (options.id) {
    habitId.value = parseInt(options.id)
    // 如果habits中没有数据，先获取一下
    if (habitStore.habits.length === 0) {
      await habitStore.fetchHabits(new Date())
    }
    const habitData = habitStore.getHabitById(habitId.value)
    console.log('获取到的习惯数据:', habitData)
    if (habitData) {
      habit.value = habitData
      console.log('习惯数据处理后:', {
        repeat_type: habit.value.repeat_type,
        repeat_detail: habit.value.repeat_detail,
        formatted_period: formatPeriod(habit.value)
      })
    }
  }
})

const handleBack = () => {
  uni.navigateBack()
}

const handleEdit = () => {
  if (!habitId.value) return
  uni.navigateTo({
    url: `/pages/habits/edit?id=${habitId.value}`
  })
}

const handleDelete = () => {
  uni.showModal({
    title: '确认删除',
    content: '确定要删除这个习惯吗？',
    async success(res) {
      if (res.confirm && habitId.value) {
        try {
          await habitStore.deleteHabit(habitId.value)
          uni.showToast({
            title: '删除成功',
            icon: 'success'
          })
          uni.navigateBack()
        } catch (error: any) {
          uni.showToast({
            title: error.message || '删除失败',
            icon: 'error'
          })
        }
      }
    }
  })
}
</script>

<style scoped>
.habit-detail-container {
  min-height: 100vh;
  background-color: #f5f5f5;
  padding: 20rpx;
}

.habit-info {
  background-color: #ffffff;
  padding: 30rpx;
  border-radius: 12rpx;
  margin-bottom: 20rpx;
}

.habit-name {
  font-size: 36rpx;
  font-weight: bold;
  color: #333333;
  margin-bottom: 16rpx;
}

.habit-description {
  font-size: 28rpx;
  color: #666666;
  margin-bottom: 16rpx;
  line-height: 1.6;
}

.info-row {
  margin-bottom: 16rpx;
  font-size: 28rpx;
  line-height: 1.6;
  color: #666666;
}

.info-value {
  color: #333333;
}

.points {
  color: #4fc08d;
  font-weight: 500;
}

.completion-records {
  background-color: #ffffff;
  padding: 30rpx;
  border-radius: 12rpx;
  margin-bottom: 20rpx;
}

.section-title {
  font-size: 32rpx;
  font-weight: bold;
  color: #333333;
  margin-bottom: 20rpx;
}

.section-content {
  min-height: 300rpx;
  display: flex;
  justify-content: center;
  align-items: center;
}

.placeholder-text {
  color: #999999;
  font-size: 28rpx;
}

.action-buttons {
  display: flex;
  gap: 20rpx;
  margin-top: 40rpx;
  padding: 0 20rpx;
}

.edit-button {
  flex: 1;
  height: 88rpx;
  line-height: 88rpx;
  background-color: #4fc08d;
  color: #ffffff;
  border-radius: 44rpx;
  font-size: 32rpx;
}

.delete-button {
  flex: 1;
  height: 88rpx;
  line-height: 88rpx;
  background-color: #ff6b6b;
  color: #ffffff;
  border-radius: 44rpx;
  font-size: 32rpx;
}

.loading-state {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  color: #999999;
}
</style>
