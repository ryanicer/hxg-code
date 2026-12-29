<template>
  <view class="container">
    <view class="content">
      <view class="coupon-card" v-if="couponType">
        <image 
          :src="getFullMediaUrl(couponType.icon)" 
          class="coupon-icon"
          mode="aspectFit"
        />
        <text class="coupon-name">{{ couponType.name }}</text>
        <text class="coupon-desc">{{ couponType.description || '暂无描述' }}</text>
        <text class="coupon-condition" v-if="couponType.condition">使用条件：{{ couponType.condition }}</text>
        <text class="points-required">{{ couponType.points_required }} 积分/张</text>
      </view>

      <uni-card>
        <view class="form-item">
          <text class="label">兑换数量</text>
          <uni-number-box 
            v-model="quantity"
            :min="1"
            :max="maxQuantity"
          />
        </view>

        <view class="form-item">
          <text class="label">有效期</text>
          <text class="validity-text">{{ couponType?.validity_days || 0 }}天</text>
        </view>

        <view class="points-info">
          <view class="points-row">
            <text>所需积分</text>
            <text class="value highlight">{{ requiredPoints }}</text>
          </view>
          <view class="points-row">
            <text>当前积分</text>
            <text class="value">{{ availablePoints }}</text>
          </view>
        </view>
      </uni-card>

      <button 
        class="btn btn-primary"
        :disabled="!canRedeem"
        :loading="loading"
        @tap="handleRedeem"
      >
        兑换
      </button>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useUserStore } from '@/stores/user'
import { useCouponStore } from '@/stores/coupon'
import { usePointsStore } from '@/stores/points'
import { getFullMediaUrl } from '@/utils/request'
import type { CouponType } from '@/types/coupon'

const userStore = useUserStore()
const couponStore = useCouponStore()
const pointsStore = usePointsStore()

const loading = ref(false)
const quantity = ref(1)
const couponType = ref<CouponType | null>(null)

// 计算属性
const requiredPoints = computed(() => {
  if (!couponType.value) return 0
  return couponType.value.points_required * quantity.value
})

const availablePoints = computed(() => {
  return userStore.currentChild?.points || 0
})

const maxQuantity = computed(() => {
  if (!couponType.value || !availablePoints.value) return 1
  return Math.floor(availablePoints.value / couponType.value.points_required)
})

const canRedeem = computed(() => {
  return !loading.value && 
         couponType.value && 
         quantity.value > 0 && 
         availablePoints.value >= requiredPoints.value
})

// 方法
const handleBack = () => {
  uni.navigateBack()
}

const loadCouponType = async (id: string) => {
  try {
    loading.value = true
    const { data } = await uni.request({
      url: `${import.meta.env.VITE_API_URL}/api/coupons/types/${id}/`,
      method: 'GET',
      header: {
        'Authorization': `Bearer ${userStore.token}`
      }
    })
    
    if (data.error) {
      throw new Error(data.error)
    }
    
    couponType.value = data
    console.log('加载卡券类型成功:', data)
  } catch (error: any) {
    console.error('加载卡券类型失败:', error)
    uni.showToast({
      title: error.message || '加载失败',
      icon: 'error'
    })
    setTimeout(() => uni.navigateBack(), 1500)
  } finally {
    loading.value = false
  }
}

const handleRedeem = async () => {
  if (!couponType.value || !canRedeem.value) return
  
  loading.value = true
  try {
    await couponStore.redeemCoupon(couponType.value.id, {
      quantity: quantity.value
    })
    
    uni.showToast({
      title: '兑换成功',
      icon: 'success'
    })
    setTimeout(() => uni.navigateBack(), 1500)
  } catch (error: any) {
    uni.showToast({
      title: error.message || '兑换失败',
      icon: 'error'
    })
  } finally {
    loading.value = false
  }
}

// 加载积分数据
const loadPoints = async () => {
  try {
    // 强制刷新积分数据
    await pointsStore.fetchPointsAccount(true)
    console.log('当前积分:', userStore.currentChild?.points)
  } catch (error) {
    console.error('加载积分失败:', error)
  }
}

onLoad(async (options) => {
  console.log('兑换页面参数:', options)
  if (options.id) {
    await loadPoints() // 先加载积分
    await loadCouponType(options.id)
  } else {
    uni.showToast({
      title: '参数错误',
      icon: 'error'
    })
    setTimeout(() => uni.navigateBack(), 1500)
  }
})
</script>

<style lang="scss">
.container {
  min-height: 100vh;
  background-color: #f5f7fa;
}

.content {
  padding: 30rpx;
}

.coupon-card {
  background: linear-gradient(135deg, #ff6b81 0%, #ff8e72 100%);
  border-radius: 20rpx;
  padding: 40rpx;
  margin-bottom: 30rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  color: #fff;
  
  .coupon-icon {
    width: 120rpx;
    height: 120rpx;
    margin-bottom: 20rpx;
  }
  
  .coupon-name {
    font-size: 36rpx;
    font-weight: bold;
    margin-bottom: 16rpx;
  }
  
  .coupon-desc {
    font-size: 28rpx;
    opacity: 0.9;
    margin-bottom: 16rpx;
    text-align: center;
  }
  
  .coupon-condition {
    font-size: 24rpx;
    opacity: 0.8;
    margin-bottom: 20rpx;
  }
  
  .points-required {
    font-size: 32rpx;
    font-weight: bold;
  }
}

.form-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 30rpx;
  
  .label {
    font-size: 28rpx;
    color: #666;
  }

  .validity-text {
    font-size: 28rpx;
    color: #333;
    font-weight: bold;
  }
}

.points-info {
  margin-top: 30rpx;
  padding-top: 30rpx;
  border-top: 2rpx solid #f5f7fa;
  
  .points-row {
    display: flex;
    justify-content: space-between;
    margin-bottom: 20rpx;
    font-size: 28rpx;
    color: #666;
    
    .value {
      font-weight: bold;
      color: #333;
      
      &.highlight {
        color: #ff6b81;
      }
    }
  }
}

.btn {
  width: 100%;
  height: 88rpx;
  line-height: 88rpx;
  border-radius: 44rpx;
  font-size: 32rpx;
  margin-top: 60rpx;
  text-align: center;
  
  &.btn-primary {
    background-color: #07c160;
    color: #fff;
    
    &[disabled] {
      background-color: #ccc;
      opacity: 0.8;
    }
  }
}
</style>