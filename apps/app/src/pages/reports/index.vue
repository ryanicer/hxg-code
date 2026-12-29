<template>
  <!-- 周期选择 -->
  <view class="period-selector">
    <view 
      class="period-item" 
      :class="{ active: currentPeriodType === 'weekly' }"
      @click="changePeriodType('weekly')"
    >
      本周
    </view>
    <view 
      class="period-item" 
      :class="{ active: currentPeriodType === 'monthly' }"
      @click="changePeriodType('monthly')"
    >
      本月
    </view>
  </view>

  <!-- 孩子选择 -->
  <view class="child-selector">
    <view 
      v-for="child in children" 
      :key="child.id"
      class="child-item"
      :class="{ active: selectedChild?.id === child.id }"
      @click="selectChild(child)"
    >
      <view class="child-avatar">
        <image 
          v-if="child.avatar_url"
          :src="getFullMediaUrl(child.avatar_url)"
          mode="aspectFill"
          class="avatar-image"
        />
        <text v-else class="avatar-placeholder">{{ child.nickname?.substr(0, 1) || '未' }}</text>
      </view>
      <view class="child-name">{{ child.nickname }}</view>
    </view>
  </view>

  <!-- 总体完成率和星级 -->
  <view class="overall-stats">
    <view class="completion-rate">
      <view class="rate-value">{{ completionRate }}%</view>
      <view class="rate-change" :class="completionTrend >= 0 ? 'up' : 'down'">
        {{ completionTrend >= 0 ? '↑' : '↓' }}{{ Math.abs(completionTrend) }}%
      </view>
    </view>
    <view class="star-rating">
      <view 
        v-for="i in 5" 
        :key="i" 
        class="star"
        :class="{ active: i <= starRating }"
      >★</view>
    </view>
  </view>

  <!-- 趋势图表 -->
  <view class="trend-section">
    <view class="section-title">
      {{ currentPeriodType === 'weekly' ? '近7天' : '近4周' }}习惯完成率趋势
    </view>
    <view class="trend-chart">
      <view class="trend-data">
        <view 
          v-for="(rate, index) in trendData.completion_rates" 
          :key="index"
          class="trend-bar"
          :style="{ height: `${Math.min(parseFloat(rate) || 0, 100)}%` }"
        >
          <text class="trend-value">{{ Math.round(parseFloat(rate) || 0) }}%</text>
        </view>
      </view>
      <view class="trend-dates">
        <text 
          v-for="(date, index) in trendData.dates" 
          :key="index"
          class="trend-date"
        >
          {{ formatDate(date) || '-' }}
        </text>
      </view>
    </view>
  </view>

  <!-- 习惯对比图 -->
  <view class="habits-comparison">
    <view class="section-title">各习惯完成率对比</view>
    <view class="habits-list">
      <view 
        v-for="habit in habitsComparisonData" 
        :key="habit.habit_id"
        class="habit-row"
      >
        <view class="habit-info">
          <text class="habit-name">{{ habit.habit_name }}</text>
          <text class="habit-rate">{{ habit.completion_rate }}%</text>
        </view>
        <view class="habit-progress">
          <view 
            class="progress-bar"
            :style="{ width: habit.completion_rate + '%' }"
          ></view>
        </view>
      </view>
    </view>
  </view>

  <!-- 关键习惯 -->
  <view class="key-habits card">
    <view class="card-title">关键习惯</view>
    <view class="habits-list">
      <!-- 最佳习惯 -->
      <view v-if="bestHabit" class="habit-item best">
        <view class="habit-icon">✓</view>
        <view class="habit-label">最佳习惯:</view>
        <view class="habit-name">{{ bestHabit }}</view>
      </view>
      
      <!-- 需要关注的习惯 -->
      <view v-if="concernHabit" class="habit-item concern">
        <view class="habit-icon">⚠</view>
        <view class="habit-label">需关注:</view>
        <view class="habit-name">{{ concernHabit }}</view>
      </view>
    </view>
  </view>

  <!-- AI建议 -->
  <view class="suggestions-section">
    <view class="section-title">AI建议</view>
    <view class="suggestions-list">
      <view 
        v-for="(suggestion, index) in parsedSuggestions" 
        :key="index"
        class="suggestion-item"
      >
        <view class="suggestion-content">
          <text v-if="suggestion.type !== 'text'" class="suggestion-type">{{ suggestion.type === 'overall' ? '总体评价' : suggestion.type === 'best_habit' ? '最佳习惯' : suggestion.type === 'concern_habit' ? '需要关注' : '建议' }}</text>
          <text class="suggestion-text">{{ suggestion.content }}</text>
        </view>
      </view>
    </view>
  </view>

  <!-- 底部按钮 -->
  <view class="bottom-actions">
    <button class="action-button" @click="viewDetailReport">查看详情报告</button>
    <button class="action-button" @click="shareAchievements">分享成果</button>
  </view>
</template>

<script lang="ts" setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useStatisticsStore } from '@/stores/statistics'
import { useUserStore } from '@/stores/user'
import { getFullMediaUrl } from '@/utils/request'

// 状态变量
const statisticsStore = useStatisticsStore()
const userStore = useUserStore()

const currentPeriodType = ref<'weekly' | 'monthly'>('weekly')
const loading = ref(false)
const error = ref<string | null>(null)
const refreshing = ref(false)

// 从store获取数据
const children = computed(() => userStore.children)
const selectedChild = computed(() => userStore.selectedChild)
const completionRate = computed(() => statisticsStore.completionRate || 0)
const completionTrend = computed(() => statisticsStore.completionTrend || 0)
const starRating = computed(() => statisticsStore.starRating || 0)

// 关键习惯数据
const bestHabit = computed(() => {
  const data = statisticsStore.childStatistics?.best_habit_data
  return data ? `最佳习惯: ${data.habit_name} ${data.completion_rate}%` : ''
})

const concernHabit = computed(() => {
  const data = statisticsStore.childStatistics?.concern_habit_data
  return data ? `需关注: ${data.habit_name} ${data.completion_rate}%` : ''
})

const habitsComparisonData = computed(() => statisticsStore.habitsComparisonData || [])

// AI建议解析
const parsedSuggestions = computed(() => {
  const recommendations = statisticsStore.childStatistics?.recommendations
  if (!recommendations) return []
  
  try {
    // 尝试解析JSON格式
    if (recommendations.trim().startsWith('{')) {
      // 按换行符分割多个建议
      return recommendations
        .split('\n')
        .map(item => {
          try {
            const trimmed = item.trim()
            if (!trimmed) return null
            
            const jsonStr = trimmed
              .replace(/'/g, '"')
              .replace(/\\"/g, '\\"')
            
            const parsed = JSON.parse(jsonStr)
            return {
              type: parsed.type,
              content: parsed.content
            }
          } catch (e) {
            console.error('解析JSON建议时出错:', e, '\n原始数据:', item)
            return null
          }
        })
        .filter(Boolean)
    } else {
      // 处理纯文本格式
      const textContent = recommendations.trim()
      if (!textContent) return []
      
      // 将纯文本作为一条建议返回
      return [{
        type: 'text',
        content: textContent
      }]
    }
  } catch (e) {
    console.error('解析建议时出错:', e)
    return []
  }
})

// 趋势数据
const trendData = computed(() => {
  if (!statisticsStore.childStatistics?.trend_data) {
    console.log('趋势数据不存在')
    return { dates: [], completion_rates: [] }
  }
  
  const data = statisticsStore.childStatistics.trend_data
  console.log('原始趋势数据:', data)
  
  // 确保数据存在且格式正确
  if (!data.dates || !data.completion_rates || 
      !Array.isArray(data.dates) || !Array.isArray(data.completion_rates) ||
      data.dates.length === 0 || data.completion_rates.length === 0) {
    console.log('趋势数据格式不正确或为空')
    return { dates: [], completion_rates: [] }
  }
  
  return {
    dates: data.dates,
    completion_rates: data.completion_rates
  }
})

// 格式化日期
const formatDate = (dateStr: string) => {
  try {
    if (!dateStr) return '-'
    const date = new Date(dateStr)
    if (isNaN(date.getTime())) return '-'
    
    // 对于月报，只显示月份
    if (currentPeriodType.value === 'monthly') {
      return `${date.getMonth() + 1}月`
    }
    
    // 对于周报，显示"月/日"格式
    return `${date.getMonth() + 1}/${date.getDate()}`
  } catch (e) {
    console.error('日期格式化失败:', e)
    return '-'
  }
}

// 方法
const changePeriodType = async (type: 'weekly' | 'monthly') => {
  currentPeriodType.value = type
  await fetchStatistics()
}

const selectChild = async (child: any) => {
  console.log('统计页面选择孩子:', child)
  try {
    await userStore.selectChild(child)
  } catch (error) {
    console.error('切换孩子失败:', error)
    uni.showToast({
      title: '切换失败，请重试',
      icon: 'none'
    })
  }
}

const fetchStatistics = async () => {
  if (!selectedChild.value?.id) {
    console.log('没有选中的孩子，无法获取统计数据')
    return
  }

  try {
    loading.value = true
    error.value = null
    console.log('开始获取统计数据')
    await statisticsStore.fetchChildStatistics({
      childId: selectedChild.value.id,
      periodType: currentPeriodType.value
    })
  } catch (err: any) {
    console.error('获取统计数据失败:', err)
    error.value = err.message || '获取统计数据失败'
  } finally {
    loading.value = false
  }
}

// 监听选中的孩子变化
watch(() => selectedChild.value?.id, async (newId, oldId) => {
  if (newId && newId !== oldId) {
    console.log('选中的孩子发生变化:', newId)
    await fetchStatistics()
  }
})

const onRefresh = async () => {
  refreshing.value = true
  await fetchStatistics()
  refreshing.value = false
}

const viewDetailReport = () => {
  // TODO: 实现查看详情报告功能
  uni.showToast({
    title: '即将上线，敬请期待',
    icon: 'none'
  })
}

const shareAchievements = () => {
  // TODO: 实现分享成果功能
  uni.showToast({
    title: '即将上线，敬请期待',
    icon: 'none'
  })
}

// 生命周期
onMounted(async () => {
  console.log('页面加载，当前选中的孩子:', selectedChild.value)
  console.log('所有孩子列表:', children.value)
  
  // 如果没有选中的孩子但有孩子列表，选择第一个
  if (!selectedChild.value && children.value?.length > 0) {
    console.log('自动选择第一个孩子:', children.value[0])
    await selectChild(children.value[0])
  } else if (selectedChild.value) {
    // 如果已有选中的孩子，直接获取统计数据
    await fetchStatistics()
  }
})
</script>

<style lang="scss">
.period-selector {
  display: flex;
  justify-content: center;
  padding: 20rpx;
  background-color: #fff;
  margin-bottom: 20rpx;
  
  .period-item {
    padding: 10rpx 30rpx;
    margin: 0 20rpx;
    border-radius: 30rpx;
    font-size: 28rpx;
    color: #666;
    background-color: #f5f5f5;
    
    &.active {
      color: #fff;
      background-color: #07c160;
    }
  }
}

.child-selector {
  display: flex;
  padding: 20rpx;
  background-color: #fff;
  margin-bottom: 20rpx;
  overflow-x: auto;
  white-space: nowrap;
  
  .child-item {
    display: inline-flex;
    flex-direction: column;
    align-items: center;
    margin: 0 20rpx;
    
    &.active {
      .child-name {
        color: #07c160;
      }
    }
    
    .child-avatar {
      width: 80rpx;
      height: 80rpx;
      border-radius: 50%;
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
      background-color: #f0f0f0;
      
      .avatar-image {
        width: 100%;
        height: 100%;
      }
      
      .avatar-placeholder {
        font-size: 32rpx;
        color: #999;
      }
    }
    
    .child-name {
      font-size: 24rpx;
      color: #333;
    }
  }
}

.overall-stats {
  padding: 40rpx;
  background-color: #fff;
  margin-bottom: 20rpx;
  text-align: center;
  
  .completion-rate {
    margin-bottom: 20rpx;
    
    .rate-value {
      font-size: 60rpx;
      font-weight: bold;
      color: #07c160;
    }
    
    .rate-change {
      font-size: 24rpx;
      margin-left: 10rpx;
      
      &.up {
        color: #07c160;
      }
      
      &.down {
        color: #ff4d4f;
      }
    }
  }
  
  .star-rating {
    display: flex;
    justify-content: center;
    align-items: center;
    
    .star {
      font-size: 40rpx;
      color: #ddd;
      margin: 0 5rpx;
      
      &.active {
        color: #ffd700;
      }
    }
  }
}

.card {
  background-color: #fff;
  margin-bottom: 20rpx;
  padding: 30rpx;
  border-radius: 20rpx;
  
  .card-title {
    font-size: 32rpx;
    font-weight: bold;
    color: #333;
    margin-bottom: 20rpx;
  }
}

.trend-section {
  padding: 20rpx;
  background-color: #fff;
  border-radius: 12rpx;
  margin: 20rpx;
  
  .section-title {
    font-size: 32rpx;
    font-weight: bold;
    margin-bottom: 20rpx;
    color: #333;
  }
  
  .trend-chart {
    height: 400rpx;
    position: relative;
    padding: 20rpx 0;
    
    .trend-data {
      height: 320rpx;
      display: flex;
      justify-content: space-around;
      align-items: flex-end;
      margin-bottom: 40rpx;
      
      .trend-bar {
        width: 40rpx;
        background-color: #07c160;
        border-radius: 4rpx;
        position: relative;
        transition: height 0.3s ease;
        min-height: 4rpx;
        
        .trend-value {
          position: absolute;
          top: -40rpx;
          left: 50%;
          transform: translateX(-50%);
          font-size: 24rpx;
          color: #666;
        }
      }
    }
    
    .trend-dates {
      display: flex;
      justify-content: space-around;
      position: absolute;
      bottom: 0;
      left: 0;
      right: 0;
      
      .trend-date {
        font-size: 24rpx;
        color: #999;
        text-align: center;
        width: 60rpx;
      }
    }
  }
}

.habits-comparison {
  margin: 20rpx;
  padding: 20rpx;
  background: #fff;
  border-radius: 12rpx;
  
  .habits-list {
    margin-top: 20rpx;
  }
  
  .habit-row {
    margin-bottom: 20rpx;
    
    .habit-info {
      display: flex;
      justify-content: space-between;
      margin-bottom: 10rpx;
      
      .habit-name {
        font-size: 28rpx;
        color: #333;
      }
      
      .habit-rate {
        font-size: 28rpx;
        color: #00C853;
      }
    }
    
    .habit-progress {
      height: 16rpx;
      background: #f5f5f5;
      border-radius: 8rpx;
      overflow: hidden;
      
      .progress-bar {
        height: 100%;
        background: #00C853;
        border-radius: 8rpx;
        transition: width 0.3s;
      }
    }
  }
}

.key-habits {
  .habits-list {
    .habit-item {
      display: flex;
      align-items: center;
      margin-bottom: 20rpx;
      padding: 20rpx;
      border-radius: 10rpx;
      background-color: #f8f8f8;
      
      &.best {
        background-color: #e8f7e9;
        .habit-icon {
          color: #07c160;
        }
      }
      
      &.concern {
        background-color: #fff2f0;
        .habit-icon {
          color: #ff4d4f;
        }
      }
      
      .habit-icon {
        font-size: 40rpx;
        margin-right: 10rpx;
      }
      
      .habit-label {
        font-size: 28rpx;
        color: #666;
        margin-right: 10rpx;
      }
      
      .habit-name {
        font-size: 28rpx;
        color: #333;
        margin-right: 10rpx;
      }
    }
  }
}

.suggestions-section {
  padding: 20rpx;
  background-color: #fff;
  border-radius: 12rpx;
  margin: 20rpx;
  
  .section-title {
    font-size: 32rpx;
    font-weight: bold;
    margin-bottom: 20rpx;
    color: #333;
  }
  
  .suggestions-list {
    .suggestion-item {
      margin-bottom: 20rpx;
      
      .suggestion-content {
        display: flex;
        flex-direction: column;
        
        .suggestion-type {
          font-size: 24rpx;
          color: #07c160;
          margin-bottom: 8rpx;
        }
        
        .suggestion-text {
          font-size: 28rpx;
          color: #666;
          line-height: 1.5;
        }
      }
    }
  }
}

.ai-suggestions {
  .suggestions-list {
    .suggestion-item {
      font-size: 28rpx;
      color: #666;
      margin-bottom: 15rpx;
      padding-left: 30rpx;
      position: relative;
      
      &::before {
        content: "•";
        position: absolute;
        left: 10rpx;
        color: #07c160;
      }
    }
  }
}

.bottom-actions {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  padding: 20rpx;
  background-color: #fff;
  box-shadow: 0 -2rpx 10rpx rgba(0, 0, 0, 0.05);
  display: flex;
  justify-content: space-around;
  
  .action-button {
    flex: 1;
    margin: 0 10rpx;
    height: 80rpx;
    line-height: 80rpx;
    text-align: center;
    border-radius: 40rpx;
    font-size: 28rpx;
    color: #fff;
    background-color: #07c160;
    border: none;
    
    &:active {
      opacity: 0.8;
    }
  }
}

page {
  background-color: #f5f5f5;
  padding-bottom: 120rpx;
}
</style>
