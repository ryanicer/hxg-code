<template>
  <view class="container">
    <view v-if="instance" class="coupon-detail">
      <view class="header">
        <image :src="instance.type_icon" mode="aspectFit" class="icon" />
        <view class="title">{{ instance.type_name }}</view>
      </view>
      
      <view class="content">
        <view class="info-item">
          <text class="label">状态</text>
          <text class="value">{{ instance.status }}</text>
        </view>
        
        <view class="info-item">
          <text class="label">兑换时间</text>
          <text class="value">{{ formatDate(instance.redeem_time) }}</text>
        </view>
        
        <view v-if="instance.start_time" class="info-item">
          <text class="label">开始时间</text>
          <text class="value">{{ formatDate(instance.start_time) }}</text>
        </view>
        
        <view v-if="instance.end_time" class="info-item">
          <text class="label">结束时间</text>
          <text class="value">{{ formatDate(instance.end_time) }}</text>
        </view>
        
        <view class="info-item">
          <text class="label">描述</text>
          <text class="value">{{ instance.type_description }}</text>
        </view>
      </view>
    </view>
    
    <view v-else class="empty">
      <text>未找到卡券信息</text>
    </view>
  </view>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useCouponStore } from '@/stores/coupon'
import type { CouponInstance } from '@/types/coupon'

const couponStore = useCouponStore()
const instance = ref<CouponInstance | null>(null)

onMounted(async () => {
  const pages = getCurrentPages()
  const currentPage = pages[pages.length - 1]
  const instanceId = currentPage.$page?.options?.id as string
  
  if (instanceId) {
    instance.value = couponStore.getInstanceById(instanceId)
  }
})

const formatDate = (dateStr?: string) => {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}
</script>

<style lang="scss">
.container {
  padding: 20rpx;
}

.coupon-detail {
  background: #fff;
  border-radius: 12rpx;
  padding: 30rpx;
  box-shadow: 0 2rpx 12rpx rgba(0, 0, 0, 0.1);
  
  .header {
    display: flex;
    align-items: center;
    margin-bottom: 30rpx;
    
    .icon {
      width: 80rpx;
      height: 80rpx;
      margin-right: 20rpx;
    }
    
    .title {
      font-size: 32rpx;
      font-weight: bold;
    }
  }
  
  .content {
    .info-item {
      margin-bottom: 20rpx;
      
      .label {
        color: #666;
        margin-right: 20rpx;
      }
      
      .value {
        color: #333;
      }
    }
  }
}

.empty {
  text-align: center;
  padding: 40rpx;
  color: #999;
}
</style>
