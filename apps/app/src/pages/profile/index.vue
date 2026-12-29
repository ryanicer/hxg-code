<template>
  <view class="profile-container">
    <view class="settings-content">
      <!-- 用户信息展示区 -->
      <view class="user-info-section">
        <view class="user-profile">
          <image 
            class="user-avatar" 
            :src="getUserAvatar" 
            mode="aspectFill" 
          />
          <view class="user-details">
            <text class="nickname">{{ userStore.user?.nickname || '未设置昵称' }}</text>
            <text class="phone">{{ formatPhone(userStore.user?.phone) }}</text>
          </view>
        </view>
      </view>

      <!-- 设置选项 -->
      <view class="settings-option" @tap="handleAccount">
        <view class="left-content">
          <image src="/static/icons/setting-my.png" mode="aspectFit" />
          <text>账户详情</text>
        </view>
        <uni-icons type="right" size="16" color="#999" />
      </view>

      <view class="settings-option" @tap="handleFamily">
        <view class="left-content">
          <image src="/static/icons/setting-child.png" mode="aspectFit" />
          <text>我的家</text>
        </view>
        <uni-icons type="right" size="16" color="#999" />
      </view>

      <view class="settings-option" @tap="handleCoupons">
        <view class="left-content">
          <image src="/static/icons/setting-coupon.png" mode="aspectFit" />
          <text>卡券管理</text>
        </view>
        <uni-icons type="right" size="16" color="#999" />
      </view>

      <view class="settings-option" @tap="handleDevices">
        <view class="left-content">
          <image src="/static/icons/setting-device.png" mode="aspectFit" />
          <text>设备管理</text>
        </view>
        <uni-icons type="right" size="16" color="#999" />
      </view>

      <view class="settings-option" @tap="handlePasswordClick">
        <view class="left-content">
          <image src="/static/icons/setting-password.png" mode="aspectFit" />
          <text>修改密码</text>
        </view>
        <uni-icons type="right" size="16" color="#999" />
      </view>

      <view class="settings-option" @tap="handleFeedback">
        <view class="left-content">
          <image src="/static/icons/setting-feedback.png" mode="aspectFit" />
          <text>问题反馈</text>
        </view>
        <uni-icons type="right" size="16" color="#999" />
      </view>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { computed } from 'vue'
import { useUserStore } from '@/stores/user'
import { getFullMediaUrl } from '@/utils/request'

const userStore = useUserStore()

// 获取用户头像
const getUserAvatar = computed(() => {
  return userStore.user?.avatar_url ? getFullMediaUrl(userStore.user.avatar_url) : '/static/images/default-avatar.png'
})

// 格式化手机号
const formatPhone = (phone?: string) => {
  if (!phone) return ''
  return phone.replace(/(d{3})d{4}(d{4})/, '$1****$2')
}

// 账户详情
const handleAccount = () => {
  uni.navigateTo({ url: '/pages/profile/account' })
}

// 我的家
const handleFamily = () => {
  uni.navigateTo({ url: '/pages/profile/family' })
}

// 卡券管理
const handleCoupons = () => {
  uni.navigateTo({ url: '/pages/coupons/manage/index' })
}

// 设备管理
const handleDevices = () => {
  uni.navigateTo({ url: '/pages/profile/devices' })
}

// 问题反馈
const handleFeedback = () => {
  uni.navigateTo({ url: '/pages/profile/feedback' })
}

// 处理修改密码点击事件
const handlePasswordClick = () => {
  uni.navigateTo({ url: '/pages/profile/password' })
}
</script>

<style lang="scss">
.profile-container {
  min-height: 100vh;
  background-color: #f0f0f0;
  
  .settings-content {
    padding: 30rpx;
    
    .user-info-section {
      background: linear-gradient(135deg, #0066ff, #3399ff);
      color: white;
      padding: 40rpx;
      border-radius: 20rpx;
      margin-bottom: 30rpx;
      
      .user-profile {
        display: flex;
        align-items: center;
        gap: 30rpx;
        
        .user-avatar {
          width: 120rpx;
          height: 120rpx;
          border-radius: 60rpx;
          border: 4rpx solid white;
        }
        
        .user-details {
          display: flex;
          flex-direction: column;
          gap: 10rpx;
          
          .nickname {
            font-size: 36rpx;
            font-weight: bold;
          }
          
          .phone {
            font-size: 28rpx;
            opacity: 0.8;
          }
        }
      }
    }
    
    .settings-option {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 30rpx;
      background-color: #fff;
      border-bottom: 1px solid #eee;
      
      &:first-child {
        border-radius: 20rpx 20rpx 0 0;
      }
      
      &:last-child {
        border-bottom: none;
        border-radius: 0 0 20rpx 20rpx;
      }
      
      .left-content {
        display: flex;
        align-items: center;
        gap: 20rpx;
        
        image {
          width: 48rpx;
          height: 48rpx;
        }
        
        text {
          font-size: 30rpx;
          color: #333;
        }
      }
    }
  }
}
</style>