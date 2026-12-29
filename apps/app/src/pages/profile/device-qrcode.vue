<template>
  <view class="qrcode-container">
    <view class="header">
      <text class="title">二维码配网</text>
      <text class="subtitle">请输入WiFi信息，生成配网二维码</text>
    </view>
    
    <view class="form-container">
      <view class="form-item">
        <text class="label">WiFi名称</text>
        <input 
          class="input" 
          v-model="wifiInfo.ssid" 
          placeholder="请输入WiFi名称" 
          :disabled="qrCodeGenerated"
        />
      </view>
      
      <view class="form-item">
        <text class="label">WiFi密码</text>
        <input 
          class="input" 
          v-model="wifiInfo.password" 
          placeholder="请输入WiFi密码" 
          :password="!showPassword" 
          :disabled="qrCodeGenerated"
        />
        <text class="password-toggle" @tap="togglePasswordVisibility">
          {{ showPassword ? '隐藏' : '显示' }}
        </text>
      </view>
      
      <button 
        class="generate-button" 
        :disabled="!wifiInfo.ssid || qrCodeGenerated" 
        :class="{ 'disabled': !wifiInfo.ssid || qrCodeGenerated }"
        @tap="generateQRCode"
      >
        {{ qrCodeGenerated ? '已生成二维码' : '生成二维码' }}
      </button>
    </view>
    
    <view v-if="qrCodeGenerated" class="qrcode-section">
      <view class="qrcode-wrapper">
        <image :src="qrCodeData.qr_code" mode="aspectFit" class="qrcode-image" />
      </view>
      
      <view class="binding-status">
        <text class="status-title">{{ bindingStatusText }}</text>
        <text class="status-desc">{{ bindingStatusDesc }}</text>
        
        <view v-if="bindingStatus === 'waiting'" class="timer">
          <text>二维码有效期：{{ remainingTime }}</text>
        </view>
        
        <view v-if="bindingStatus === 'success'" class="success-info">
          <text class="device-name">设备名称：{{ boundDevice.name || '智能设备' }}</text>
          <text class="device-id">设备ID：{{ boundDevice.id }}</text>
        </view>
      </view>
      
      <!-- 添加取消按钮 -->
      <button 
        v-if="bindingStatus === 'waiting'" 
        class="cancel-button"
        @tap="cancelBinding"
      >
        取消配网
      </button>
      
      <button 
        v-if="bindingStatus === 'expired' || bindingStatus === 'invalid'" 
        class="regenerate-button"
        @tap="resetForm"
      >
        重新生成
      </button>
      
      <button 
        v-if="bindingStatus === 'success'" 
        class="done-button"
        @tap="goToDeviceList"
      >
        完成
      </button>
    </view>
    
    <view class="instruction">
      <text class="instruction-title">配网说明</text>
      <view class="instruction-steps">
        <text>1. 输入您的WiFi名称和密码</text>
        <text>2. 点击"生成二维码"按钮</text>
        <text>3. 将设备通电并进入配网模式</text>
        <text>4. 使用设备扫描二维码</text>
        <text>5. 等待设备连接成功</text>
      </view>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue';
import { generateQRNetworkCode, checkBindingStatus } from '@/api/device';

// WiFi信息
const wifiInfo = reactive({
  ssid: '',
  password: ''
});

// 尝试获取当前连接的WiFi名称
const getCurrentWifi = () => {
  // 判断是否在微信小程序环境
  // #ifdef MP-WEIXIN
  uni.getConnectedWifi({
    success: function(res) {
      console.log("获取到当前WiFi:", res.wifi);
      wifiInfo.ssid = res.wifi.SSID;
    },
    fail: function(err) {
      console.error("获取WiFi信息失败:", err);
      // 获取失败时不做处理，用户可以手动输入
    }
  });
  // #endif
};

// 页面加载时获取WiFi信息
onMounted(() => {
  getCurrentWifi();
});

// 密码显示控制
const showPassword = ref(false);
const togglePasswordVisibility = () => {
  showPassword.value = !showPassword.value;
};

// 二维码数据
const qrCodeData = reactive({
  qr_code: '',
  token: '',
  expires_at: ''
});

// 二维码生成状态
const qrCodeGenerated = ref(false);

// 绑定状态
const bindingStatus = ref(''); // waiting, success, expired, invalid, pending
const boundDevice = reactive({
  id: '',
  name: '',
  status: ''
});

// 定时器
let statusCheckTimer: number | null = null;
let countdownTimer: number | null = null;
const remainingTime = ref('');

// 生成二维码
const generateQRCode = async () => {
  try {
    uni.showLoading({ title: '生成中...' });
    
    const response = await generateQRNetworkCode({
      wifi_ssid: wifiInfo.ssid,
      wifi_password: wifiInfo.password
    });
    
    qrCodeData.qr_code = response.data.qr_code;
    qrCodeData.token = response.data.token;
    qrCodeData.expires_at = response.data.expires_at;
    
    qrCodeGenerated.value = true;
    bindingStatus.value = 'waiting';
    
    // 开始检查绑定状态
    startStatusCheck();
    // 开始倒计时
    startCountdown();
  } catch (error) {
    uni.showToast({
      title: '生成二维码失败，请重试',
      icon: 'none'
    });
    console.error('生成二维码失败:', error);
  } finally {
    // 确保无论成功还是失败都隐藏加载提示
    uni.hideLoading();
  }
};

// 开始状态检查
const startStatusCheck = () => {
  // 清除之前的定时器
  if (statusCheckTimer) {
    clearInterval(statusCheckTimer);
  }
  
  // 每3秒检查一次绑定状态
  statusCheckTimer = setInterval(async () => {
    try {
      const response = await checkBindingStatus(qrCodeData.token);
      const data = response.data;
      
      bindingStatus.value = data.status;
      
      // 如果绑定成功或者过期，停止检查
      if (data.status === 'success') {
        if (data.device) {
          boundDevice.id = data.device.id;
          boundDevice.name = data.device.name || '智能设备';
          boundDevice.status = data.device.status === 1 ? '在线' : '离线';
        }
        stopStatusCheck();
        stopCountdown();
      } else if (data.status === 'expired' || data.status === 'invalid') {
        stopStatusCheck();
        stopCountdown();
      }
    } catch (error) {
      console.error('检查绑定状态失败:', error);
    }
  }, 3000);
};

// 停止状态检查
const stopStatusCheck = () => {
  if (statusCheckTimer) {
    clearInterval(statusCheckTimer);
    statusCheckTimer = null;
  }
};

// 开始倒计时
const startCountdown = () => {
  // 清除之前的定时器
  if (countdownTimer) {
    clearInterval(countdownTimer);
  }
  
  const expiresAt = new Date(qrCodeData.expires_at).getTime();
  
  // 每秒更新倒计时
  countdownTimer = setInterval(() => {
    const now = new Date().getTime();
    const diff = expiresAt - now;
    
    if (diff <= 0) {
      remainingTime.value = '已过期';
      bindingStatus.value = 'expired';
      stopCountdown();
      stopStatusCheck();
      return;
    }
    
    const minutes = Math.floor(diff / (1000 * 60));
    const seconds = Math.floor((diff % (1000 * 60)) / 1000);
    
    remainingTime.value = `${minutes}分${seconds}秒`;
  }, 1000);
};

// 停止倒计时
const stopCountdown = () => {
  if (countdownTimer) {
    clearInterval(countdownTimer);
    countdownTimer = null;
  }
};

// 取消绑定
const cancelBinding = () => {
  qrCodeGenerated.value = false;
  bindingStatus.value = '';
  wifiInfo.password = '';
  qrCodeData.qr_code = '';
  qrCodeData.token = '';
  qrCodeData.expires_at = '';
  remainingTime.value = '';
  stopStatusCheck();
  stopCountdown();
};

// 重置表单
const resetForm = () => {
  qrCodeGenerated.value = false;
  bindingStatus.value = '';
  wifiInfo.password = '';
  qrCodeData.qr_code = '';
  qrCodeData.token = '';
  qrCodeData.expires_at = '';
  remainingTime.value = '';
};

// 跳转到设备列表
const goToDeviceList = () => {
  uni.navigateBack();
};

// 绑定状态文本
const bindingStatusText = computed(() => {
  switch (bindingStatus.value) {
    case 'waiting':
      return '等待设备扫描';
    case 'pending':
      return '设备正在连接';
    case 'success':
      return '设备绑定成功';
    case 'expired':
      return '二维码已过期';
    case 'invalid':
      return '二维码无效';
    default:
      return '准备中';
  }
});

// 绑定状态描述
const bindingStatusDesc = computed(() => {
  switch (bindingStatus.value) {
    case 'waiting':
      return '请将设备对准二维码进行扫描';
    case 'pending':
      return '设备正在连接网络，请稍候...';
    case 'success':
      return '设备已成功连接并绑定到您的账号';
    case 'expired':
      return '二维码已过期，请重新生成';
    case 'invalid':
      return '二维码无效，请重新生成';
    default:
      return '';
  }
});

// 组件卸载时清除定时器
onUnmounted(() => {
  stopStatusCheck();
  stopCountdown();
});
</script>

<style lang="scss">
.qrcode-container {
  min-height: 100vh;
  background-color: #f8f8f8;
  padding: 30rpx;
  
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
    }
  }
  
  .form-container {
    background-color: #fff;
    border-radius: 20rpx;
    padding: 30rpx;
    margin-bottom: 40rpx;
    
    .form-item {
      position: relative;
      margin-bottom: 30rpx;
      
      .label {
        font-size: 28rpx;
        color: #333;
        margin-bottom: 15rpx;
        display: block;
      }
      
      .input {
        width: 100%;
        height: 80rpx;
        border: 2rpx solid #e0e0e0;
        border-radius: 10rpx;
        padding: 0 20rpx;
        font-size: 28rpx;
        box-sizing: border-box;
      }
      
      .password-toggle {
        position: absolute;
        right: 20rpx;
        bottom: 25rpx;
        font-size: 26rpx;
        color: #409eff;
      }
    }
    
    .generate-button {
      width: 100%;
      height: 88rpx;
      line-height: 88rpx;
      background-color: #409eff;
      color: #fff;
      border-radius: 44rpx;
      font-size: 32rpx;
      margin-top: 20rpx;
      
      &.disabled {
        background-color: #cccccc;
        color: #ffffff;
      }
      
      &:active {
        opacity: 0.8;
      }
    }
  }
  
  .qrcode-section {
    background-color: #fff;
    border-radius: 20rpx;
    padding: 30rpx;
    margin-bottom: 40rpx;
    display: flex;
    flex-direction: column;
    align-items: center;
    
    .qrcode-wrapper {
      width: 400rpx;
      height: 400rpx;
      margin: 20rpx 0;
      display: flex;
      justify-content: center;
      align-items: center;
      background-color: #fff;
      
      .qrcode-image {
        width: 100%;
        height: 100%;
      }
    }
    
    .binding-status {
      width: 100%;
      text-align: center;
      margin: 30rpx 0;
      
      .status-title {
        font-size: 32rpx;
        font-weight: bold;
        color: #333;
        margin-bottom: 10rpx;
        display: block;
      }
      
      .status-desc {
        font-size: 28rpx;
        color: #666;
        margin-bottom: 20rpx;
        display: block;
      }
      
      .timer {
        margin-top: 20rpx;
        font-size: 28rpx;
        color: #ff9900;
      }
      
      .success-info {
        margin-top: 20rpx;
        
        .device-name, .device-id {
          font-size: 28rpx;
          color: #333;
          margin-bottom: 10rpx;
          display: block;
        }
      }
    }
    
    .cancel-button {
      width: 80%;
      height: 88rpx;
      line-height: 88rpx;
      border-radius: 44rpx;
      font-size: 32rpx;
      margin-top: 20rpx;
      background-color: #ff9900;
      color: #fff;
    }
    
    .regenerate-button, .done-button {
      width: 80%;
      height: 88rpx;
      line-height: 88rpx;
      border-radius: 44rpx;
      font-size: 32rpx;
      margin-top: 20rpx;
    }
    
    .regenerate-button {
      background-color: #ff9900;
      color: #fff;
    }
    
    .done-button {
      background-color: #52c41a;
      color: #fff;
    }
  }
  
  .instruction {
    background-color: #fff;
    border-radius: 20rpx;
    padding: 30rpx;
    
    .instruction-title {
      font-size: 32rpx;
      font-weight: bold;
      color: #333;
      margin-bottom: 20rpx;
      display: block;
    }
    
    .instruction-steps {
      text {
        font-size: 28rpx;
        color: #666;
        margin-bottom: 15rpx;
        display: block;
      }
    }
  }
}
</style>
