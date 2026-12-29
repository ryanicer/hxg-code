<template>
  <view class="coupon-card" :class="{ 'paused': isPaused }">
    <!-- 虚线边框 -->
    <view class="dashed-border"></view>
    
    <view class="top-bar">
      <view class="coupon-title">
        {{ title }}
        <text class="quantity-badge" v-if="quantity > 1">x{{ quantity }}</text>
      </view>
      <view class="points-display" v-if="points">
        <image class="point-icon" :src="getFullMediaUrl('/static/icons/point-icon.png')" mode="aspectFit"></image>
        {{ points }}
      </view>
    </view>
    
    <view class="card-container">
      <view class="left-section">
        <image 
          class="coupon-image" 
          :src="getFullMediaUrl(icon)" 
          mode="aspectFit"
        ></image>
      </view>
      <view class="right-section">
        <view class="text">{{ description }}</view>
      </view>
    </view>
    
    <view class="bottom-bar">
      <view class="left-info">
        <slot name="bottom-left">{{ bottomLeftText }}</slot>
      </view>
      <view 
        class="status-tag" 
        :class="statusClass"
      >
        <slot name="status">{{ statusText }}</slot>
      </view>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { computed } from 'vue'
import { getFullMediaUrl } from '@/utils/media'

const props = defineProps({
  title: {
    type: String,
    default: ''
  },
  description: {
    type: String,
    default: ''
  },
  icon: {
    type: String,
    default: ''
  },
  points: {
    type: [Number, String],
    default: 0
  },
  quantity: {
    type: Number,
    default: 1
  },
  status: {
    type: [String, Number],
    default: ''
  },
  isPaused: {
    type: Boolean,
    default: false
  },
  statusText: {
    type: String,
    default: ''
  },
  bottomLeftText: {
    type: String,
    default: ''
  }
})

const statusClass = computed(() => {
  if (typeof props.status === 'string') {
    return props.status
  }
  
  // 数字状态映射
  const statusMap: Record<number, string> = {
    1: 'active',
    2: 'paused',
    3: 'completed',
    4: 'expired'
  }
  
  return statusMap[props.status as number] || ''
})
</script>

<style lang="scss">
.coupon-card {
  position: relative;
  background-color: #ffffff;
  border-radius: 12rpx;
  margin-bottom: 30rpx;
  overflow: visible;
  box-shadow: 0 4rpx 12rpx rgba(0, 0, 0, 0.12);
  border: 1rpx solid #e8e8e8;
  
  /* 左侧缺口 */
  &::before {
    content: '';
    position: absolute;
    width: 30rpx;
    height: 30rpx;
    background-color: #f0f0f0;
    border-radius: 50%;
    top: 50%;
    left: -15rpx;
    transform: translateY(-50%);
    z-index: 2;
    box-shadow: inset 2rpx 0 5rpx rgba(0, 0, 0, 0.1);
  }
  
  /* 右侧缺口 */
  &::after {
    content: '';
    position: absolute;
    width: 30rpx;
    height: 30rpx;
    background-color: #f0f0f0;
    border-radius: 50%;
    top: 50%;
    right: -15rpx;
    transform: translateY(-50%);
    z-index: 2;
    box-shadow: inset -2rpx 0 5rpx rgba(0, 0, 0, 0.1);
  }

  /* 虚线边框 */
  .dashed-border {
    position: absolute;
    left: 0;
    right: 0;
    top: 50%;
    height: 2rpx;
    border-top: 2rpx dashed #d0d0d0;
    margin-top: -1rpx;
    z-index: 1;
  }

  &.paused {
    opacity: 0.6;
  }

  .top-bar {
    padding: 16rpx 20rpx;
    border-bottom: none;
    display: flex;
    justify-content: space-between;
    align-items: center;

    .coupon-title {
      font-size: 34rpx;
      font-weight: bold;
      color: #333333;

      .quantity-badge {
        font-size: 26rpx;
        color: #4fc08d;
        margin-left: 10rpx;
      }
    }

    .points-display {
      display: flex;
      align-items: center;
      font-size: 30rpx;
      color: #ff6b6b;

      .point-icon {
        width: 32rpx;
        height: 32rpx;
        margin-right: 8rpx;
      }
    }
  }

  .card-container {
    padding: 16rpx 20rpx;
    display: flex;
    align-items: center;

    .left-section {
      width: 120rpx;
      height: 120rpx;
      margin-right: 20rpx;

      .coupon-image {
        width: 100%;
        height: 100%;
        border-radius: 8rpx;
        object-fit: contain;
        border: 1rpx solid #f0f0f0;
      }
    }

    .right-section {
      flex: 1;

      .text {
        font-size: 30rpx;
        color: #666;
        line-height: 1.4;
      }
    }
  }

  .bottom-bar {
    padding: 14rpx 20rpx;
    border-top: none;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 26rpx;
    color: #999;

    .status-tag {
      padding: 4rpx 16rpx;
      border-radius: 20rpx;
      background-color: rgba(79, 192, 141, 0.1);
      color: #4fc08d;
      font-weight: 500;

      &.active {
        background-color: rgba(79, 192, 141, 0.1);
        color: #4fc08d;
      }

      &.unused {
        background-color: rgba(64, 158, 255, 0.1);
        color: #409eff;
      }

      &.completed {
        background-color: rgba(144, 147, 153, 0.1);
        color: #909399;
      }

      &.expired {
        background-color: rgba(245, 108, 108, 0.1);
        color: #f56c6c;
      }

      &.paused {
        background-color: rgba(144, 147, 153, 0.1);
        color: #909399;
      }
    }
  }
}
</style>
