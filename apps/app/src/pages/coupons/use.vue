<template>
  <view class="coupon-use">
    <!-- 页面标题 -->
    <!-- <uni-nav-bar
      title="卡券使用"
      left-text="返回"
      @clickLeft="uni.navigateBack()"
    /> -->
    
    <view class="coupon-detail">
      <!-- 卡券信息 -->
      <view class="coupon-info" v-if="coupon">
        <image 
          :src="getFullMediaUrl(coupon.type_icon)"
          :alt="coupon.type_name" 
          class="coupon-image"
          mode="aspectFit"
        />
        <text class="title">{{ coupon.type_name }}</text>
        <text class="description">{{ coupon.type_description || '暂无描述' }}</text>
        <text class="condition">{{ coupon.condition || '无使用条件' }}</text>
      </view>

      <!-- 凭证上传（仅奖励类卡券） -->
      <view class="proof-section" v-if="showProofUpload">
          <text class="section-title">使用凭证</text>
          <view class="proof-upload">
            <view class="upload-preview" v-if="proofUrl">
              <image :src="proofUrl" mode="aspectFit" />
              <button class="remove-btn" @tap="removeProof">删除</button>
            </view>
            <button v-else class="upload-btn" @tap="chooseImage">
              上传凭证
            </button>
          </view>
          <text class="upload-tip">请上传购物小票或商品照片作为使用凭证</text>
        </view>

      <!-- 状态信息 -->
      <view class="status-section">
        <view class="status-info">
          <text class="status">状态：<text :class="statusClass">{{ statusText }}</text></text>
          <text class="redeem-time">兑换时间：{{ formatDate(coupon?.redeem_time) }}</text>
          
          <!-- 积分类卡券显示规则信息 -->
          <template v-if="isPointEffectCoupon">
            <view class="rule-info">
              <uni-icons type="info" />
              <text>积分规则：{{ formatEffectRule }}</text>
            </view>
            <text class="validity" v-if="coupon?.status === 'active'">
              剩余有效期：{{ remainingTime }}
            </text>
          </template>
          
          <!-- 奖励类卡券显示有效期 -->
          <template v-else>
            <text class="validity" v-if="coupon?.status === 'active'">
              剩余有效期：{{ remainingTime }}
            </text>
          </template>
        </view>
        

        <!-- 操作按钮 -->
        <button 
          v-if="showActivateButton"
          class="activate-btn action-btn"
          @tap="handleCouponAction"
          :disabled="isActionDisabled"
        >
          {{ buttonText }}
        </button>
        <button 
          v-if="showCompleteButton"
          class="complete-btn action-btn"
          @tap="handleCouponAction"
          :disabled="isActionDisabled"
        >
          {{ buttonText }}
        </button>
      </view>


      <!-- 使用说明（移到底部） -->
      <view class="usage-info">
        <view class="section-title">使用说明</view>
        <view class="usage-steps">
          <view class="step">1. 向家长出示此页面</view>
          <view class="step">2. 由家长确认使用</view>
          <view class="step">3. 点击上方按钮完成使用</view>
        </view>
      </view>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useCouponStore } from '@/stores/coupon'
import { useUserStore } from '@/stores/user'
import { formatDate } from '@/utils/date'
import { getFullMediaUrl } from '@/utils/request'
import type { CouponInstance } from '@/types/coupon'

const couponStore = useCouponStore()
const userStore = useUserStore()

const coupon = ref<CouponInstance | null>(null)
const proofUrl = ref<string | null>(null)
const remainingInterval = ref<number | null>(null)
const remainingTime = ref('')

// 计算属性
const statusClass = computed(() => {
  if (!coupon.value) return ''
  switch (coupon.value.status) {
    case 'unused': return 'status-text waiting'
    case 'active': return 'status-text active'
    case 'completed': return 'status-text completed'
    default: return 'status-text'
  }
})

const statusText = computed(() => {
  if (!coupon.value) return ''
  switch (coupon.value.status) {
    case 'unused': return '待使用'
    case 'active': return '使用中'  // 积分卡的激活状态
    case 'completed': return '已完成'
    case 'expired': return '已过期'
    default: return '未知状态'
  }
})

const isPointEffectCoupon = computed(() => {
  return coupon.value?.effect_rule?.category === 'points'
})

const formatEffectRule = computed(() => {
  if (!coupon.value?.effect_rule) return '无规则'
  const rule = coupon.value.effect_rule
  
  if (rule.rule_type === 'multiply') {
    return `${rule.operation}（${rule.value}倍），持续${rule.duration}小时`
  }
  
  return rule.operation || '无规则描述'
})

const showActivateButton = computed(() => {
  if (!coupon.value) return false
  
  // 积分类卡券只显示激活按钮
  if (isPointEffectCoupon.value) {
    return coupon.value.status === 'unused'
  }
  
  // 奖励类卡券在未使用状态显示激活按钮
  return coupon.value.status === 'unused'
})

const showCompleteButton = computed(() => {
  if (!coupon.value) return false
  
  // 积分类卡券不显示完成按钮
  if (isPointEffectCoupon.value) {
    return false
  }
  
  // 奖励类卡券在使用中状态显示完成按钮
  return coupon.value.status === 'active'
})

const buttonText = computed(() => {
  if (!coupon.value) return ''
  
  switch (coupon.value.status) {
    case 'unused': return '开始使用'
    case 'active': return '完成使用'
    default: return ''
  }
})

const isActionDisabled = computed(() => {
  if (!coupon.value) return true
  
  // 积分类卡券不需要检查凭证
  if (isPointEffectCoupon.value) return false
  
  // 奖励类卡券在使用中状态时不再强制要求上传凭证
  return false
})

const showProofUpload = computed(() => {
  // 只有奖励类卡券且状态为使用中时显示凭证上传
  return !isPointEffectCoupon.value && coupon.value?.status === 'active'
})

// 方法
async function handleCouponAction() {
  if (!coupon.value) return
  
  try {
    if (coupon.value.status === 'unused') {
      await activateCoupon()
    } else if (coupon.value.status === 'active' && !isPointEffectCoupon.value) {
      await completeCoupon()
    }
  } catch (error: any) {
    uni.showToast({
      title: error.message || '操作失败',
      icon: 'error'
    })
  }
}

async function activateCoupon() {
  if (!coupon.value?.id || !userStore.selectedChild?.id) return
  
  try {
    // 不论是积分卡还是奖励卡，都使用 activateCoupon 接口
    await couponStore.activateCoupon(coupon.value.id, userStore.selectedChild.id)
    
    uni.showToast({
      title: '激活成功',
      icon: 'success'
    })
    
    if (!isPointEffectCoupon.value) {
      // 奖励类卡券激活后返回列表页并刷新
      const pages = getCurrentPages()
      const prevPage = pages[pages.length - 2]
      if (prevPage) {
        // @ts-ignore
        prevPage.$vm.refreshData && prevPage.$vm.refreshData(true)
      }
      uni.navigateBack()
    } else {
      // 积分类卡券留在当前页面
      await loadCoupon(coupon.value.id)
    }
  } catch (error) {
    throw error
  }
}

async function completeCoupon() {
  if (!coupon.value?.id || !userStore.selectedChild?.id) return
  
  try {
    // 传递 childId 和可选的凭证URL
    await couponStore.completeCoupon(coupon.value.id, userStore.selectedChild.id, proofUrl.value)
    uni.showToast({
      title: '使用完成',
      icon: 'success'
    })
    
    // 返回上一页并通知需要刷新
    const pages = getCurrentPages()
    const prevPage = pages[pages.length - 2]
    if (prevPage) {
      // @ts-ignore
      prevPage.$vm.refreshData && prevPage.$vm.refreshData(true)
    }
    uni.navigateBack()
  } catch (error) {
    throw error
  }
}

function chooseImage() {
  uni.chooseImage({
    count: 1,
    success: (res) => {
      const tempFilePath = res.tempFilePaths[0]
      // 上传图片到服务器
      uni.uploadFile({
        url: '/api/upload/',
        filePath: tempFilePath,
        name: 'file',
        success: (uploadRes) => {
          const data = JSON.parse(uploadRes.data)
          proofUrl.value = data.url
        },
        fail: () => {
          uni.showToast({
            title: '上传失败',
            icon: 'error'
          })
        }
      })
    }
  })
}

function removeProof() {
  proofUrl.value = null
}

function updateRemainingTime() {
  if (!coupon.value || !coupon.value.end_time) {
    remainingTime.value = '无有效期限制'
    return
  }

  const endTime = new Date(coupon.value.end_time).getTime()
  const now = Date.now()
  const diff = endTime - now

  if (diff <= 0) {
    remainingTime.value = '已过期'
    return
  }

  // 计算剩余天数、小时和分钟
  const days = Math.floor(diff / (1000 * 60 * 60 * 24))
  const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60))
  const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60))

  if (days > 0) {
    remainingTime.value = `${days}天${hours}小时`
  } else {
    remainingTime.value = `${hours}小时${minutes}分钟`
  }
}

async function loadCoupon(id: string) {
  console.log('开始加载卡券，ID:', id)
  
  if (!id) {
    uni.showToast({
      title: '卡券ID不能为空',
      icon: 'error'
    })
    uni.navigateBack()
    return
  }

  try {
    // 确保有选中的孩子
    if (!userStore.selectedChild?.id) {
      console.log('未选择孩子，尝试加载孩子列表')
      await userStore.refreshChildren()
    }

    if (!userStore.selectedChild?.id) {
      uni.showToast({
        title: '请先选择儿童',
        icon: 'error'
      })
      uni.navigateBack()
      return
    }

    console.log('开始加载卡券数据，当前选中孩子:', userStore.selectedChild)
    // 分步加载数据，避免同时发起太多请求
    await couponStore.fetchCouponTypes()
    await couponStore.fetchCouponInstances(userStore.selectedChild.id)
    
    console.log('查找卡券:', id)
    const instance = couponStore.getInstanceById(id)
    console.log('获取到的卡券实例:', {
      id: instance?.id,
      type_name: instance?.type_name,
      status: instance?.status,  // 重点关注状态
      effect_rule: instance?.effect_rule
    })
    
    if (!instance) {
      console.error('未找到卡券:', id, '，儿童ID:', userStore.selectedChild.id)
      uni.showToast({
        title: '未找到卡券',
        icon: 'error'
      })
      uni.navigateBack()
      return
    }

    coupon.value = instance
    console.log('卡券状态:', instance.status)
    console.log('状态文本:', statusText.value)
    updateRemainingTime()
  } catch (error: any) {
    console.error('加载卡券数据失败:', error)
    uni.showToast({
      title: error.message || '加载失败',
      icon: 'error'
    })
    uni.navigateBack()
  }
}

// 生命周期钩子
onLoad((options) => {
  console.log('进入使用页面，参数:', options)
  if (options.id) {
    loadCoupon(options.id)
  }
})

onMounted(() => {
  // 启动剩余时间更新定时器
  remainingInterval.value = setInterval(updateRemainingTime, 60000) as unknown as number
})

onUnmounted(() => {
  // 清理定时器
  if (remainingInterval.value) {
    clearInterval(remainingInterval.value)
  }
})
</script>

<style lang="scss">
.coupon-use {
  min-height: 100vh;
  background-color: #f5f5f5;
  
  .coupon-detail {
    padding: 30rpx;
  }
  
  .coupon-info {
    background-color: #ffffff;
    padding: 30rpx;
    border-radius: 12rpx;
    margin-bottom: 20rpx;
    display: flex;
    flex-direction: column;
    align-items: center;
    
    .coupon-image {
      width: 50%;
      height: 300rpx;
      margin-bottom: 20rpx;
    }
    
    .title {
      font-size: 36rpx;
      font-weight: bold;
      color: #333333;
      margin-bottom: 16rpx;
    }
    
    .description {
      font-size: 28rpx;
      color: #666666;
      margin-bottom: 16rpx;
      text-align: center;
    }
    
    .condition {
      font-size: 24rpx;
      color: #999999;
    }
  }
  
  .usage-info {
    background-color: #ffffff;
    padding: 30rpx;
    border-radius: 12rpx;
    margin-bottom: 20rpx;
    
    .section-title {
      font-size: 32rpx;
      font-weight: bold;
      color: #333333;
      margin-bottom: 20rpx;
    }
    
    .usage-steps {
      display: flex;
      flex-direction: column;
      gap: 16rpx;
      
      .step {
        font-size: 28rpx;
        color: #666666;
      }
    }
  }
  
  .status-section {
    background-color: #ffffff;
    padding: 30rpx;
    border-radius: 12rpx;
    margin-bottom: 20rpx;
    
    .status-info {
      margin-bottom: 30rpx;
      
      .status, .redeem-time, .rule-info, .validity {
        display: block;
        font-size: 28rpx;
        color: #666666;
        margin-bottom: 10rpx;
      }
      
      .status-text {
        &.waiting { color: #ff9900; }
        &.active { color: #4fc08d; }
        &.completed { color: #999999; }
      }
      
      .rule-info {
        display: flex;
        align-items: center;
        gap: 10rpx;
      }
    }
  }
  
  .action-btn {
    width: 100%;
    height: 88rpx;
    line-height: 88rpx;
    border-radius: 44rpx;
    font-size: 32rpx;
    color: #ffffff;
    text-align: center;
    
    &.activate-btn {
      background-color: #4fc08d;
      
      &:disabled {
        background-color: #a8e0c0;
      }
    }
    
    &.complete-btn {
      background-color: #ff9900;
      
      &:disabled {
        background-color: #ffd699;
      }
    }
  }
  
  .proof-section {
    background-color: #ffffff;
    padding: 30rpx;
    border-radius: 12rpx;
    margin-bottom: 20rpx;
    
    .section-title {
      font-size: 32rpx;
      font-weight: bold;
      color: #333333;
      margin-bottom: 20rpx;
    }
    
    .proof-upload {
      margin-bottom: 20rpx;
      
      .upload-preview {
        position: relative;
        width: 100%;
        height: 400rpx;
        
        image {
          width: 100%;
          height: 100%;
          border-radius: 8rpx;
        }
        
        .remove-btn {
          position: absolute;
          right: 20rpx;
          top: 20rpx;
          background-color: rgba(0, 0, 0, 0.5);
          color: #ffffff;
          padding: 10rpx 20rpx;
          border-radius: 30rpx;
          font-size: 24rpx;
        }
      }
      
      .upload-btn {
        width: 100%;
        height: 88rpx;
        line-height: 88rpx;
        background-color: #f5f5f5;
        border: 2rpx dashed #999999;
        border-radius: 8rpx;
        color: #666666;
        font-size: 28rpx;
        text-align: center;
      }
    }
    
    .upload-tip {
      font-size: 24rpx;
      color: #999999;
    }
  }
}
</style>
