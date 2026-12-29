<template>
  <view class="container">
    <view class="header">
      <text class="title">设备配网引导</text>
      <text class="subtitle">请按照以下步骤连接设备热点</text>
    </view>
    
    <view class="steps">
      <view class="step">
        <view class="step-number">1</view>
        <view class="step-content">
          <text class="step-title">开启设备电源</text>
          <text class="step-desc">确保设备已通电，并等待设备指示灯闪烁</text>
        </view>
      </view>
      
      <view class="step">
        <view class="step-number">2</view>
        <view class="step-content">
          <text class="step-title">连接设备热点</text>
          <text class="step-desc">打开手机WiFi设置，连接名为"HXG-CAM-XXX"的热点</text>
          <text class="step-desc">默认密码: 12345678</text>
          <!-- <button class="wifi-btn" @tap="goToWifiSettings">打开WiFi设置</button> -->
        </view>
      </view>
      
      <view class="step">
        <view class="step-number">3</view>
        <view class="step-content">
          <text class="step-title">配置设备WiFi</text>
          <text class="step-desc">连接热点后，进入配置页面设置设备WiFi</text>
          <button class="next-btn" @tap="goToConfig">下一步</button>
        </view>
      </view>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref } from 'vue';
import { onLoad } from '@dcloudio/uni-app';
import { generateBindingToken } from '@/api/device';

const bindingToken = ref('');
const isGenerating = ref(false);
const deviceId = ref<string>('');

// 页面加载获取设备ID并自动获取绑定令牌
onLoad((options?: any) => {
  if (options) {
    deviceId.value = options.deviceId || options.id || '';
  }
  generateToken();
});

// 生成绑定令牌
const generateToken = async () => {
  isGenerating.value = true;
  try {
    const res = await generateBindingToken();
    if (res && res.data) {
      bindingToken.value = res.data.token;
      // 保存令牌到本地存储，以便在配置页面使用
      uni.setStorageSync('binding_token', bindingToken.value);
    }
  } catch (error) {
    console.error('获取绑定令牌失败', error);
    uni.showToast({
      title: '获取绑定令牌失败',
      icon: 'none'
    });
  } finally {
    isGenerating.value = false;
  }
};

// 复制令牌到剪贴板
const copyToken = () => {
  uni.setClipboardData({
    data: bindingToken.value,
    success: () => {
      uni.showToast({
        title: '已复制到剪贴板',
        icon: 'success'
      });
    }
  });
};

// 跳转到配置页面，携带设备ID
const goToConfig = () => {
  const query = deviceId.value ? `?deviceId=${deviceId.value}` : '';
  uni.navigateTo({ url: `/device-config/config${query}` });
};
</script>

<style lang="scss">
.container {
  padding: 30rpx;
}

.header {
  margin-bottom: 40rpx;
  
  .title {
    font-size: 36rpx;
    font-weight: bold;
    color: #333;
    display: block;
    margin-bottom: 10rpx;
  }
  
  .subtitle {
    font-size: 28rpx;
    color: #666;
    display: block;
  }
}

.steps {
  .step {
    display: flex;
    margin-bottom: 40rpx;
    
    .step-number {
      width: 60rpx;
      height: 60rpx;
      background-color: #4fc08d;
      color: #fff;
      border-radius: 30rpx;
      display: flex;
      justify-content: center;
      align-items: center;
      font-size: 32rpx;
      font-weight: bold;
      margin-right: 20rpx;
      flex-shrink: 0;
    }
    
    .step-content {
      flex: 1;
      
      .step-title {
        font-size: 32rpx;
        font-weight: bold;
        color: #333;
        display: block;
        margin-bottom: 10rpx;
      }
      
      .step-desc {
        font-size: 28rpx;
        color: #666;
        display: block;
        margin-bottom: 10rpx;
      }
      
      .wifi-btn, .token-btn, .next-btn {
        margin-top: 20rpx;
        background-color: #4fc08d;
        color: #fff;
        border-radius: 40rpx;
        height: 80rpx;
        line-height: 80rpx;
        font-size: 28rpx;
        width: 100%;
      }
    }
  }
}
</style>
