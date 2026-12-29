<template>
  <view class="report-detail-container">
    <!-- 导航栏 -->
    <view class="nav-bar">
      <view class="back-button" @tap="goBack">
        <text class="back-icon">←</text>
      </view>
      <view class="nav-title">{{ reportType }}报告</view>
      <view class="share-button" @tap="shareReport">
        <text class="share-icon">分享</text>
      </view>
    </view>

    <!-- 报告标题 -->
    <view class="report-header">
      <view class="report-title">{{ childName }}的习惯养成报告</view>
      <view class="report-period">{{ formatReportPeriod }}</view>
    </view>

    <!-- 加载中提示 -->
    <view v-if="loading" class="loading-overlay">
      <view class="loading-spinner"></view>
      <view class="loading-text">加载中...</view>
    </view>

    <!-- 报告内容 -->
    <scroll-view v-else-if="report" scroll-y class="report-content">
      <!-- 总体评价 -->
      <view class="report-section">
        <view class="section-title">总体评价</view>
        <view class="section-content">
          <template v-if="reportContent && reportContent.recommendations">
            <view v-if="typeof reportContent.recommendations === 'string'">
              {{ reportContent.recommendations }}
            </view>
            <view v-else-if="Array.isArray(reportContent.recommendations)">
              <view v-for="(item, index) in reportContent.recommendations" :key="index" class="recommendation-item">
                <view v-if="item.type === 'overall'" class="recommendation-content">{{ item.content }}</view>
              </view>
            </view>
          </template>
          <view v-else>{{ report.summary || '暂无总体评价' }}</view>
        </view>
      </view>

      <!-- 习惯变化图表 -->
      <view class="report-section">
        <view class="section-title">习惯变化</view>
        <view class="chart-container">
          <view v-if="reportContent && reportContent.trend_data" class="simple-chart">
            <view 
              v-for="(rate, index) in reportContent.trend_data.completion_rates" 
              :key="index" 
              class="chart-bar" 
              :style="{ height: rate + '%' }"
            >
              <text class="chart-value">{{ rate }}%</text>
            </view>
          </view>
          <view v-else-if="report.trend_data && report.trend_data.dates && report.trend_data.rates" class="simple-chart">
            <view 
              v-for="(rate, index) in report.trend_data.rates" 
              :key="index" 
              class="chart-bar" 
              :style="{ height: rate + '%' }"
            >
              <text class="chart-value">{{ rate }}%</text>
            </view>
          </view>
          <view v-else class="chart-placeholder">暂无图表数据</view>
        </view>
      </view>

      <!-- 进步最大 -->
      <view class="report-section">
        <view class="section-title">进步最大</view>
        <view class="section-content">
          <template v-if="reportContent && reportContent.recommendations">
            <view v-if="typeof reportContent.recommendations === 'string'">
              {{ reportContent.recommendations }}
            </view>
            <view v-else-if="Array.isArray(reportContent.recommendations)">
              <view v-for="(item, index) in reportContent.recommendations" :key="index" class="recommendation-item">
                <view v-if="item.type === 'breakthrough_habit'" class="recommendation-content">{{ item.content }}</view>
              </view>
            </view>
          </template>
          <view v-else>{{ report.key_improvements || '暂无进步数据' }}</view>
        </view>
      </view>

      <!-- 需要关注 -->
      <view class="report-section">
        <view class="section-title">需要关注</view>
        <view class="section-content">
          <template v-if="reportContent && reportContent.recommendations">
            <view v-if="typeof reportContent.recommendations === 'string'">
              {{ reportContent.recommendations }}
            </view>
            <view v-else-if="Array.isArray(reportContent.recommendations)">
              <view v-for="(item, index) in reportContent.recommendations" :key="index" class="recommendation-item">
                <view v-if="item.type === 'concern_habit'" class="recommendation-content">{{ item.content }}</view>
              </view>
            </view>
          </template>
          <view v-else>{{ report.attention_areas || '暂无需关注内容' }}</view>
        </view>
      </view>

      <!-- 行为模式发现 -->
      <view class="report-section">
        <view class="section-title">行为模式发现</view>
        <view class="section-content">
          <template v-if="reportContent && reportContent.recommendations">
            <view v-if="typeof reportContent.recommendations === 'string'">
              {{ reportContent.recommendations }}
            </view>
            <view v-else-if="Array.isArray(reportContent.recommendations)">
              <view v-for="(item, index) in reportContent.recommendations" :key="index" class="recommendation-item">
                <view v-if="item.type === 'behavior_pattern'" class="recommendation-content">{{ item.content }}</view>
              </view>
            </view>
          </template>
          <view v-else>{{ report.behavior_patterns || '暂无行为模式发现' }}</view>
        </view>
      </view>

      <!-- 下周建议 -->
      <view class="report-section">
        <view class="section-title">{{ nextPeriodText }}建议</view>
        <view class="section-content">
          <template v-if="reportContent && reportContent.recommendations">
            <view v-if="typeof reportContent.recommendations === 'string'">
              {{ reportContent.recommendations }}
            </view>
            <view v-else-if="Array.isArray(reportContent.recommendations)">
              <view v-for="(item, index) in reportContent.recommendations" :key="index" class="recommendation-item">
                <view v-if="item.type === 'change'" class="recommendation-content">{{ item.content }}</view>
              </view>
            </view>
          </template>
          <view v-else>{{ report.recommendations || '暂无建议内容' }}</view>
        </view>
      </view>
    </scroll-view>

    <!-- 错误提示 -->
    <view v-else-if="error" class="error-message">
      <view class="error-icon">!</view>
      <view class="error-text">{{ error }}</view>
      <button class="retry-button" @tap="fetchReportDetail">重试</button>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref, computed, onMounted } from 'vue'
import { useStatisticsStore } from '@/stores/statistics'
import { useUserStore } from '@/stores/user'
import type { StatisticsReport } from '@/types'

// 获取页面参数
const reportId = ref<number>(0)
onMounted(() => {
  const pages = getCurrentPages()
  const currentPage = pages[pages.length - 1]
  // @ts-ignore
  const options = currentPage.$page?.options
  if (options && options.id) {
    reportId.value = parseInt(options.id)
    fetchReportDetail()
  } else {
    error.value = '未找到报告ID'
  }
})

// Store
const statisticsStore = useStatisticsStore()
const userStore = useUserStore()

// 状态
const loading = computed(() => statisticsStore.loading)
const error = ref('')
const report = computed(() => statisticsStore.currentReport)
const reportContent = computed(() => {
  if (!report.value) return null
  
  // 尝试解析content字段
  try {
    if (typeof report.value.content === 'string' && report.value.content) {
      return JSON.parse(report.value.content)
    } else if (typeof report.value.content === 'object') {
      return report.value.content
    }
  } catch (err) {
    console.error('解析报告内容失败:', err)
  }
  
  return null
})

// 计算属性
const childName = computed(() => {
  return userStore.selectedChild?.nickname || '孩子'
})

const reportType = computed(() => {
  if (!report.value) return ''
  
  switch (report.value.report_type) {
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
})

const nextPeriodText = computed(() => {
  if (!report.value) return '下一阶段'
  
  switch (report.value.report_type) {
    case 'weekly':
      return '下周'
    case 'monthly':
      return '下月'
    case 'quarterly':
      return '下季度'
    case 'yearly':
      return '明年'
    default:
      return '下一阶段'
  }
})

const formatReportPeriod = computed(() => {
  if (!report.value) return ''
  
  const startDate = new Date(report.value.period_start)
  const endDate = new Date(report.value.period_end)
  
  const startYear = startDate.getFullYear()
  const startMonth = startDate.getMonth() + 1
  const startDay = startDate.getDate()
  
  const endYear = endDate.getFullYear()
  const endMonth = endDate.getMonth() + 1
  const endDay = endDate.getDate()
  
  if (report.value.report_type === 'weekly') {
    return `${startYear}年${startMonth}月${startDay}日 - ${endYear}年${endMonth}月${endDay}日`
  } else if (report.value.report_type === 'monthly') {
    return `${startYear}年${startMonth}月`
  } else if (report.value.report_type === 'quarterly') {
    const quarter = Math.floor((startMonth - 1) / 3) + 1
    return `${startYear}年第${quarter}季度`
  } else if (report.value.report_type === 'yearly') {
    return `${startYear}年`
  } else {
    return `${startYear}年${startMonth}月${startDay}日 - ${endYear}年${endMonth}月${endDay}日`
  }
})

// 方法
const fetchReportDetail = async () => {
  if (!reportId.value) return
  
  try {
    error.value = ''
    await statisticsStore.fetchStatisticsReportDetail(reportId.value)
    
    // 标记报告为已读
    // 这里可以添加标记报告为已读的API调用
  } catch (err: any) {
    error.value = err.message || '获取报告详情失败'
    console.error('获取报告详情失败:', err)
  }
}

const goBack = () => {
  uni.navigateBack()
}

const shareReport = async () => {
  if (!report.value) return
  
  try {
    // 这里可以添加分享报告的逻辑
    uni.showToast({
      title: '分享功能开发中',
      icon: 'none'
    })
  } catch (err) {
    console.error('分享报告失败:', err)
    uni.showToast({
      title: '分享失败',
      icon: 'none'
    })
  }
}
</script>

<style scoped>
.report-detail-container {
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
}

.share-button {
  padding: 10rpx 20rpx;
  background-color: #4fc08d;
  border-radius: 30rpx;
}

.share-icon {
  font-size: 28rpx;
  color: #ffffff;
}

.report-header {
  background-color: #ffffff;
  border-radius: 12rpx;
  padding: 30rpx 20rpx;
  margin-bottom: 20rpx;
  text-align: center;
}

.report-title {
  font-size: 36rpx;
  font-weight: bold;
  color: #333333;
  margin-bottom: 10rpx;
}

.report-period {
  font-size: 28rpx;
  color: #666666;
}

.report-content {
  height: calc(100vh - 300rpx);
}

.report-section {
  background-color: #ffffff;
  border-radius: 12rpx;
  padding: 20rpx;
  margin-bottom: 20rpx;
}

.section-title {
  font-size: 32rpx;
  font-weight: bold;
  color: #333333;
  margin-bottom: 15rpx;
  padding-bottom: 15rpx;
  border-bottom: 1rpx solid #eeeeee;
}

.section-content {
  font-size: 28rpx;
  color: #666666;
  line-height: 1.6;
}

.chart-container {
  height: 300rpx;
  background-color: #f9f9f9;
  border-radius: 8rpx;
  display: flex;
  justify-content: center;
  align-items: center;
  margin: 20rpx 0;
}

.chart-placeholder {
  font-size: 28rpx;
  color: #999999;
}

.simple-chart {
  display: flex;
  flex-direction: row;
  justify-content: space-between;
  align-items: flex-end;
  height: 200rpx;
  padding: 20rpx;
  margin-top: 20rpx;
}

.chart-bar {
  width: 40rpx;
  background-color: #4fc08d;
  border-radius: 4rpx 4rpx 0 0;
  position: relative;
  margin: 0 10rpx;
  min-height: 10rpx;
}

.chart-value {
  position: absolute;
  top: -30rpx;
  left: 50%;
  transform: translateX(-50%);
  font-size: 24rpx;
  color: #333333;
  white-space: nowrap;
}

.loading-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(255, 255, 255, 0.7);
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  z-index: 999;
}

.loading-spinner {
  width: 60rpx;
  height: 60rpx;
  border: 6rpx solid #f3f3f3;
  border-top: 6rpx solid #4fc08d;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

.loading-text {
  margin-top: 20rpx;
  font-size: 28rpx;
  color: #666666;
}

.error-message {
  height: 60vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 30rpx;
}

.error-icon {
  width: 100rpx;
  height: 100rpx;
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
  color: #666666;
  text-align: center;
  margin-bottom: 30rpx;
}

.retry-button {
  background-color: #4fc08d;
  color: #ffffff;
  font-size: 28rpx;
  padding: 15rpx 40rpx;
  border-radius: 8rpx;
}

.recommendation-item {
  margin-bottom: 16rpx;
  padding: 16rpx;
  background-color: #f9f9f9;
  border-radius: 8rpx;
}

.recommendation-content {
  font-size: 28rpx;
  line-height: 1.5;
  color: #333333;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
</style>
