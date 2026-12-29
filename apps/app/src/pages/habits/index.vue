<template>
  <view class="habits-container">

    
    <!-- 用户信息区域 -->
    <view class="user-section">
      <view class="user-avatar-large">
        <image 
          v-if="selectedChild?.avatar_url" 
          :src="getFullMediaUrl(selectedChild.avatar_url)" 
          class="avatar-image"
          mode="aspectFill"
        />
        <text v-else class="avatar-placeholder-large">{{ selectedChild?.nickname?.substr(0, 1) || '未' }}</text>
      </view>
      <view class="user-info">
        <text class="user-name">{{ selectedChild ? `${selectedChild.nickname}的习惯` : '未选择孩子' }}</text>
        <view class="points-info">
          <text class="total-points">总积分: {{ pointsStore.account?.total_points || 0 }}</text>
          <view class="switch-button" @tap="showChildSelector">切换 ></view>
        </view>
      </view>
    </view>

    <!-- 功能区域 -->
    <view class="function-section">
      <view class="function-item">
        <text class="function-title">今日积分</text>
        <view class="points-container">
          <text class="gain-points" v-if="dailySummary.gain_points > 0">+{{ dailySummary.gain_points }}</text>
          <text class="loss-points" v-if="dailySummary.loss_points > 0">-{{ dailySummary.loss_points }}</text>
        </view>
      </view>
      <view class="function-item">
        <text class="function-title">生效卡券</text>
        <view class="coupon-container">
          <text v-if="activeCoupon" class="coupon-link">{{ activeCoupon.type_name }}</text>
          <text v-else class="no-coupon">暂无</text>
        </view>
      </view>
      <view class="function-item balance-item" @tap="showCalendarPicker">
        <text class="function-title" @tap="showCalendarPicker">{{ formatDate(selectedDate) }}</text>
        <text class="calendar-icon" @tap="showCalendarPicker">📅</text>
      </view>
    </view>
    
    <!-- 习惯列表 -->
    <scroll-view 
      scroll-y 
      class="content" 
      refresher-enabled
      :refresher-triggered="refreshing"
      @refresherrefresh="onRefresh"
      @scrolltolower="onLoadMore"
      :scroll-top="scrollTop"
      v-if="habits.length > 0"
    >
      <view class="habit-list">
        <view
          v-for="habit in habits"
          :key="habit.id"
          class="habit-item"
          :class="{ 'is-completed': isHabitCompleted(habit.id) }"
        >
          <view class="habit-info" @tap="viewHabitDetail(habit.id)">
            <view class="habit-name">{{ habit.name }}</view>
            <view class="habit-time">{{ habit.start_time }} - {{ habit.end_time }}</view>
            <view class="habit-points" :class="{ 'positive': habit.points > 0, 'negative': habit.points < 0 }">
              {{ habit.points > 0 ? '+' : '' }}{{ habit.points }} 积分
            </view>
            <view 
              v-if="habit.ai_confidence !== null" 
              class="ai-confidence"
              :class="{ 
                'high': habit.ai_confidence >= 0.8, 
                'low': habit.ai_confidence < 0.8 
              }"
            >
              AI置信度: {{ (habit.ai_confidence * 100).toFixed(1) }}%
            </view>
          </view>
          <view class="habit-actions">
            <template v-if="canComplete(habit)">
              <!-- 如果是今天的记录且状态是pending或executing，显示确认按钮 -->
              <template v-if="['pending', 'executing'].includes(habit.record_status)">
                <view class="status-icon-container">
                  <image 
                    src="../../static/icons/wrong-icon.png" 
                    class="status-icon" 
                    mode="aspectFit"
                    @tap.stop="completeHabit(habit.id, false)"
                  />
                </view>
                <view class="status-icon-container">
                  <image 
                    src="../../static/icons/checked-icon.png" 
                    class="status-icon" 
                    mode="aspectFit"
                    @tap.stop="completeHabit(habit.id, true)"
                  />
                </view>
              </template>
              <!-- 如果已经有最终状态，显示状态图标 -->
              <template v-else>
                <template v-if="habit.record_status === 'completed'">
                  <image 
                    src="../../static/icons/smile-icon.png" 
                    class="status-icon" 
                    mode="aspectFit"
                  />
                </template>
                <template v-else-if="habit.record_status === 'failed'">
                  <image 
                    src="../../static/icons/cry-icon.png" 
                    class="status-icon" 
                    mode="aspectFit"
                  />
                </template>
              </template>
            </template>
            <template v-else>
              <template v-if="habit.record_status === 'completed'">
                <image 
                  src="../../static/icons/smile-icon.png" 
                  class="status-icon" 
                  mode="aspectFit"
                />
              </template>
              <template v-else-if="habit.record_status === 'failed'">
                <image 
                  src="../../static/icons/cry-icon.png" 
                  class="status-icon" 
                  mode="aspectFit"
                />
              </template>
            </template>
          </view>
        </view>
      </view>
    </scroll-view>

    <!-- 空状态 -->
    <view v-else class="empty-state">
      <view class="empty-icon">📝</view>
      <view class="empty-text">暂无习惯</view>
      <view class="empty-action" @tap="handleAddHabit">添加习惯</view>
    </view>

    <!-- 悬浮按钮 -->
    <view class="fab-button" @tap="handleAddHabit">
      <text class="fab-icon">+</text>
    </view>
    <!-- 日历选择弹窗 -->
    <uni-calendar 
      ref="calendar"
      :insert="false"
      :lunar="false"
      :date="formatDateForApi(selectedDate)"
      :start-date="'2020-01-01'"
      :end-date="formatDateForApi(new Date())"
      @confirm="onDateSelect"
    />
  </view>
</template>

<script lang="ts" setup>
import { ref, computed, watch } from 'vue'
import { onShow, onLoad } from '@dcloudio/uni-app'
import type { Habit, Child } from '@/types'
import { useUserStore } from '@/stores/user'
import { useHabitStore } from '@/stores/habit'
import { useCouponStore } from '@/stores/coupon'
import { usePointsStore } from '@/stores/points'
import { formatDate, formatDateForApi } from '@/utils/date'
import { getFullMediaUrl } from '@/utils/request'
import { storeToRefs } from 'pinia'

// 状态
const userStore = useUserStore()
const habitStore = useHabitStore()
const couponStore = useCouponStore()
const pointsStore = usePointsStore()
const { children, currentChild: selectedChild } = storeToRefs(userStore)
const { dailySummary } = storeToRefs(pointsStore)
const calendar = ref(null)
const activeCoupon = ref(null)

// 数据
const selectedDate = ref(new Date())
const habits = ref<Habit[]>([])
const refreshing = ref(false)
const scrollTop = ref(0)
const loading = ref(false)
const finished = ref(false)

// 加载习惯列表和积分数据
const loadHabits = async () => {
  try {
    loading.value = true
    console.log('准备加载习惯列表，参数:', {
      child: userStore.currentChild?.id,
      date: formatDateForApi(selectedDate.value)
    })
    
    await Promise.all([
      habitStore.fetchHabits(selectedDate.value),
      pointsStore.fetchDailySummary(selectedDate.value)
    ])
    habits.value = habitStore.habits
    
    console.log('处理后的习惯列表:', habits.value)
    finished.value = true
  } catch (error) {
    console.error('加载习惯列表失败:', error)
    uni.showToast({
      title: '加载失败',
      icon: 'none'
    })
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

// 监听选中的孩子变化
watch(selectedChild, async (newChild, oldChild) => {
  console.log('选中的孩子变化:', newChild)
  // 只有当真正切换了不同的孩子时才重新加载
  if (newChild && (!oldChild || newChild.id !== oldChild.id)) {
    // 重置列表状态
    habits.value = []
    finished.value = false
    // 重新加载习惯列表、生效卡券和积分账户
    await Promise.all([
      loadHabits(),
      loadActiveCoupon(),
      pointsStore.fetchPointsAccount()
    ])
  }
}, { flush: 'post' })

// 方法
const showChildSelector = () => {
  uni.navigateTo({
    url: '/pages/children/selector'
  })
}

const showCalendarPicker = () => {
  calendar.value?.open()
}

const onDateSelect = (e: { fulldate: string }) => {
  selectedDate.value = new Date(e.fulldate)
  loadHabits()
}

const onRefresh = async () => {
  refreshing.value = true
  await loadHabits()
}

const onLoadMore = () => {
  // TODO: 实现加载更多
}

const viewHabitDetail = (habitId: number) => {
  uni.navigateTo({
    url: `/pages/habits/detail?id=${habitId}`
  })
}

const handleAddHabit = () => {
  uni.navigateTo({
    url: '/pages/habits/create'
  })
}

const handleBack = () => {
  uni.navigateBack()
}

const scrollToTop = () => {
  scrollTop.value = 0
}

const formatPeriod = (habit: Habit) => {
  if (habit.repeat_type === 'daily') return '每天'
  if (habit.repeat_type === 'weekly') {
    const days = habit.repeat_detail || []
    return `每周${days.map(d => ['日', '一', '二', '三', '四', '五', '六'][d]).join('、')}`
  }
  if (habit.repeat_type === 'monthly') {
    const days = habit.repeat_detail || []
    return `每月${days.join('、')}日`
  }
  return ''
}

const isHabitCompleted = (habitId: number) => {
  return habitStore.isHabitCompleted(habitId)
}

const isHabitFailed = (habitId: number) => {
  return habitStore.isHabitFailed(habitId)
}

const canComplete = (habit: Habit) => {
  return habitStore.canComplete(habit)
}

const completeHabit = async (habitId: number, completed: boolean) => {
  try {
    await habitStore.completeHabit(habitId, completed)
    uni.showToast({
      title: completed ? '完成习惯' : '未完成习惯',
      icon: 'success'
    })
  } catch (error: any) {
    uni.showToast({
      title: error.message || '操作失败',
      icon: 'error'
    })
  }
}

// 生命周期
onLoad(async () => {
  // 加载孩子列表，但不自动加载习惯
  await userStore.getChildren()
})

// 加载当前生效的卡券
const loadActiveCoupon = async () => {
  if (selectedChild.value) {
    const result = await couponStore.fetchActiveCoupon(selectedChild.value.id)
    activeCoupon.value = result
  }
}

onShow(async () => {
  // 只在页面显示且没有正在加载时更新
  // 且不是从选择器页面返回时才加载
  const pages = getCurrentPages()
  const prevPage = pages[pages.length - 2]
  if (selectedChild.value && !loading.value && (!prevPage || !prevPage.route?.includes('children/selector'))) {
    await Promise.all([
      loadHabits(),
      loadActiveCoupon(),
      pointsStore.fetchPointsAccount()
    ])
  }
})
</script>

<style scoped>
.habits-container {
  min-height: 100vh;
  background-color: #f5f5f5;
}

.user-section {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 100;
  background-color: #ffffff;
  padding: 40rpx;
  display: flex;
  align-items: center;
}

.function-section {
  position: fixed;
  top: 240rpx;
  left: 0;
  right: 0;
  z-index: 100;
  background-color: #ffffff;
  padding: 20rpx;
  display: flex;
  justify-content: space-around;
}

.content {
  margin-top: 340rpx;
  height: calc(100vh - 340rpx);
}

.user-avatar-large {
  width: 160rpx;
  height: 160rpx;
  border-radius: 80rpx;
  overflow: hidden;
  background-color: #4fc08d;
  display: flex;
  justify-content: center;
  align-items: center;
}

.avatar-placeholder-large {
  color: #ffffff;
  font-size: 64rpx;
}

.user-info {
  margin-left: 30rpx;
  flex: 1;
}

.user-name {
  font-size: 40rpx;
  font-weight: bold;
  color: #333333;
  margin-bottom: 20rpx;
  display: block;
}

.points-info {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.total-points {
  font-size: 28rpx;
  color: #4fc08d;
  font-weight: bold;
}

.switch-button {
  display: inline-block;
  background-color: #f0f0f0;
  padding: 10rpx 20rpx;
  border-radius: 10rpx;
  font-size: 28rpx;
  color: #333333;
}

.date-selector {
  padding: 20rpx;
  background-color: #ffffff;
  margin-bottom: 20rpx;
}

.function-section {
  background-color: #ffffff;
  padding: 20rpx;
  display: flex;
  justify-content: space-around;
  margin-bottom: 20rpx;
}

.function-item {
  text-align: center;
}

.function-title {
  font-size: 28rpx;
  color: #333;
  margin-bottom: 10rpx;
}

.points-container {
  display: flex;
  gap: 10rpx;
  justify-content: center;
}

.gain-points {
  font-size: 32rpx;
  color: #43d45c;
}

.loss-points {
  font-size: 32rpx;
  color: #e86648;
}

.coupon-link {
  display: inline-block;
  background-color: #d75f5f;
  padding: 8rpx 20rpx;
  border-radius: 10rpx;
  font-size: 28rpx;
  color: #ffffff;
}

.balance-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10rpx;
}

.date-cell {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20rpx;
  background-color: #f8f8f8;
  border-radius: 12rpx;
}

.date-title {
  display: flex;
  align-items: center;
  gap: 10rpx;
}

.calendar-icon {
  font-size: 32rpx;
}

.arrow-icon {
  font-size: 24rpx;
  color: #999999;
}

.content {
  height: calc(100vh - 88rpx - 100rpx);
}

.habit-list {
  padding: 20rpx;
  padding-bottom: 160rpx;
}

.habit-item {
  background-color: #ffffff;
  border-radius: 12rpx;
  padding: 20rpx;
  margin-bottom: 20rpx;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.habit-info {
  flex: 1;
  margin-right: 20rpx;
}

.habit-name {
  font-size: 32rpx;
  font-weight: bold;
  color: #333333;
  margin-bottom: 8rpx;
}

.habit-time {
  font-size: 28rpx;
  color: #666666;
  margin-bottom: 8rpx;
}

.ai-confidence {
  font-size: 24rpx;
  padding: 4rpx 12rpx;
  border-radius: 20rpx;
  display: inline-block;
  margin-bottom: 8rpx;
}

.habit-points.positive {
  color: #4caf50;
}

.habit-points.negative {
  color: #f44336;
}

.habit-actions {
  display: flex;
  gap: 20rpx;
}

.status-icon-container {
  width: 60rpx;
  height: 60rpx;
  display: flex;
  justify-content: center;
  align-items: center;
}

.status-icon {
  width: 48rpx;
  height: 48rpx;
}

.empty-state {
  height: calc(100vh - 88rpx);
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 40rpx;
}

.empty-icon {
  font-size: 80rpx;
  margin-bottom: 20rpx;
}

.empty-text {
  font-size: 32rpx;
  color: #999999;
  margin-bottom: 40rpx;
}

.empty-action {
  font-size: 32rpx;
  color: #4fc08d;
}

.fab-button {
  position: fixed;
  left: 50%;
  transform: translateX(-50%);
  bottom: 40rpx;
  width: 100rpx;
  height: 100rpx;
  background-color: #4fc08d;
  border-radius: 50%;
  display: flex;
  justify-content: center;
  align-items: center;
  box-shadow: 0 4rpx 8rpx rgba(0, 0, 0, 0.1);
  z-index: 100;
}

.fab-icon {
  font-size: 48rpx;
  color: #ffffff;
}

.child-avatar {
  width: 60rpx;
  height: 60rpx;
  border-radius: 30rpx;
  overflow: hidden;
  background-color: #4fc08d;
  display: flex;
  justify-content: center;
  align-items: center;
}

.avatar-image {
  width: 100%;
  height: 100%;
}

.avatar-placeholder {
  color: #ffffff;
  font-size: 32rpx;
}
</style>
