<template>
  <view class="reports-history-container">
    <!-- 导航栏 -->
    <view class="nav-bar">
      <view class="back-button" @tap="goBack">
        <text class="back-icon">←</text>
      </view>
      <view class="nav-title">历史报告</view>
    </view>

    <!-- 报告列表 -->
    <scroll-view 
      scroll-y 
      class="reports-list-container" 
      refresher-enabled
      :refresher-triggered="refreshing"
      @refresherrefresh="onRefresh"
    >
      <!-- 加载中提示 -->
      <view v-if="loading && !refreshing" class="loading-container">
        <view class="loading-spinner"></view>
        <view class="loading-text">加载中...</view>
      </view>

      <!-- 报告列表 -->
      <view v-else-if="reports.length > 0" class="reports-list">
        <view 
          v-for="report in reports" 
          :key="report.id" 
          class="report-item"
          @tap="viewReportDetail(report.id)"
        >
          <view class="report-info">
            <view class="report-title">{{ formatReportType(report.report_type) }}报告</view>
            <view class="report-date">{{ formatReportDate(report.created_at) }}</view>
          </view>
          <view class="report-status">
            <text class="status-icon" :class="{ 'read': report.is_read }">
              {{ report.is_read ? '已读' : '未读' }}
            </text>
            <text class="view-icon">></text>
          </view>
        </view>
      </view>

      <!-- 无数据提示 -->
      <view v-else class="no-data">
        <view class="no-data-icon">📊</view>
        <view class="no-data-text">暂无历史报告</view>
        <button class="generate-button" @tap="generateReport">生成报告</button>
      </view>
    </scroll-view>

    <!-- 错误提示 -->
    <view v-if="error" class="error-message">
      <view class="error-icon">!</view>
      <view class="error-text">{{ error }}</view>
      <button class="retry-button" @tap="fetchReports">重试</button>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref, computed, onMounted } from 'vue'
import { useStatisticsStore } from '@/stores/statistics'
import { useUserStore } from '@/stores/user'
import type { StatisticsReport, ReportType } from '@/types'

// 获取页面参数
const childId = ref<number>(0)
onMounted(() => {
  const pages = getCurrentPages()
  const currentPage = pages[pages.length - 1]
  // @ts-ignore
  const options = currentPage.$page?.options
  if (options && options.child_id) {
    childId.value = parseInt(options.child_id)
    fetchReports()
  } else {
    error.value = '未找到孩子ID'
  }
})

// Store
const statisticsStore = useStatisticsStore()
const userStore = useUserStore()

// 状态
const loading = ref(false)
const refreshing = ref(false)
const error = ref('')
const reports = computed(() => statisticsStore.statisticsReports)
const selectedChild = computed(() => userStore.selectedChild)

// 方法
const fetchReports = async () => {
  if (!childId.value) {
    if (selectedChild.value?.id) {
      childId.value = selectedChild.value.id
    } else {
      error.value = '未找到孩子ID'
      return
    }
  }
  
  try {
    loading.value = true
    error.value = ''
    await statisticsStore.fetchStatisticsReports({
      child_id: childId.value
    })
    loading.value = false
  } catch (err: any) {
    loading.value = false
    error.value = err.message || '获取报告列表失败'
    console.error('获取报告列表失败:', err)
  }
}

const onRefresh = async () => {
  refreshing.value = true
  try {
    await fetchReports()
  } finally {
    refreshing.value = false
  }
}

const viewReportDetail = (id: number) => {
  uni.navigateTo({
    url: `/pages/reports/detail?id=${id}`
  })
}

const generateReport = async () => {
  if (!childId.value) {
    uni.showToast({
      title: '请先选择孩子',
      icon: 'none'
    })
    return
  }
  
  uni.showLoading({
    title: '正在生成报告...',
    mask: true
  })
  
  try {
    const reportType: ReportType = 'weekly'
    const report = await statisticsStore.createStatisticsReport({
      child_id: childId.value,
      report_type: reportType
    })
    
    uni.hideLoading()
    
    uni.showToast({
      title: '报告生成成功',
      icon: 'success',
      duration: 1500,
      success: () => {
        setTimeout(() => {
          uni.navigateTo({
            url: `/pages/reports/detail?id=${report.id}`
          })
        }, 1500)
      }
    })
  } catch (err) {
    uni.hideLoading()
    console.error('生成报告失败:', err)
    uni.showToast({
      title: '生成报告失败',
      icon: 'none'
    })
  }
}

const formatReportType = (reportType: ReportType) => {
  switch (reportType) {
    case 'weekly':
      return '周'
    case 'monthly':
      return '月'
    case 'quarterly':
      return '季度'
    case 'yearly':
      return '年度'
    default:
      return '自定义'
  }
}

const formatReportDate = (dateStr: string) => {
  const date = new Date(dateStr)
  return `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日`
}

const goBack = () => {
  uni.navigateBack()
}
</script>

<style scoped>
.reports-history-container {
  min-height: 100vh;
  background-color: #f5f5f5;
  padding: 20rpx;
}

.nav-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20rpx;
  background-color: #ffffff;
  border-radius: 12rpx;
  margin-bottom: 20rpx;
}

.back-button {
  width: 60rpx;
  height: 60rpx;
  display: flex;
  justify-content: center;
  align-items: center;
}

.back-icon {
  font-size: 36rpx;
  color: #333333;
}

.nav-title {
  font-size: 32rpx;
  font-weight: bold;
  color: #333333;
  flex: 1;
  text-align: center;
}

.reports-list-container {
  height: calc(100vh - 120rpx);
  background-color: #ffffff;
  border-radius: 12rpx;
  padding: 20rpx;
}

.reports-list {
  padding: 10rpx;
}

.report-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 30rpx 20rpx;
  border-bottom: 1rpx solid #eeeeee;
}

.report-item:last-child {
  border-bottom: none;
}

.report-info {
  flex: 1;
}

.report-title {
  font-size: 30rpx;
  font-weight: bold;
  color: #333333;
  margin-bottom: 10rpx;
}

.report-date {
  font-size: 24rpx;
  color: #999999;
}

.report-status {
  display: flex;
  align-items: center;
}

.status-icon {
  font-size: 24rpx;
  color: #ff6b6b;
  margin-right: 10rpx;
  padding: 4rpx 10rpx;
  background-color: #ffeeee;
  border-radius: 20rpx;
}

.status-icon.read {
  color: #4fc08d;
  background-color: #eeffee;
}

.view-icon {
  font-size: 28rpx;
  color: #cccccc;
}

.loading-container {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  height: 200rpx;
}

.loading-spinner {
  width: 60rpx;
  height: 60rpx;
  border: 6rpx solid #f3f3f3;
  border-top: 6rpx solid #4fc08d;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 20rpx;
}

.loading-text {
  font-size: 28rpx;
  color: #999999;
}

.no-data {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 100rpx 0;
}

.no-data-icon {
  font-size: 80rpx;
  color: #cccccc;
  margin-bottom: 20rpx;
}

.no-data-text {
  font-size: 28rpx;
  color: #999999;
  margin-bottom: 30rpx;
}

.generate-button {
  background-color: #4caf50;
  color: #ffffff;
  font-size: 28rpx;
  padding: 10rpx 30rpx;
  border-radius: 30rpx;
}

.error-message {
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  background-color: #ffffff;
  border-radius: 12rpx;
  padding: 40rpx;
  width: 80%;
  display: flex;
  flex-direction: column;
  align-items: center;
  box-shadow: 0 4rpx 20rpx rgba(0, 0, 0, 0.1);
}

.error-icon {
  width: 80rpx;
  height: 80rpx;
  border-radius: 50%;
  background-color: #ff6b6b;
  color: #ffffff;
  font-size: 60rpx;
  font-weight: bold;
  display: flex;
  justify-content: center;
  align-items: center;
  margin-bottom: 20rpx;
}

.error-text {
  font-size: 28rpx;
  color: #333333;
  text-align: center;
  margin-bottom: 30rpx;
}

.retry-button {
  background-color: #4fc08d;
  color: #ffffff;
  font-size: 28rpx;
  padding: 10rpx 40rpx;
  border-radius: 30rpx;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
</style>
