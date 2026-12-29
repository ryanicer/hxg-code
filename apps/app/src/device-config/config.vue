<template>
  <view class="back-btn" @tap="goBack">返回</view>
  <view class="container">
    <view class="header">
      <text class="title">设备WiFi配置</text>
      <text class="subtitle">请输入WiFi信息以配置设备</text>
    </view>
    
    <view class="device-info">
      <view class="info-item">
        <text class="label">设备名称:</text>
        <text class="value">{{ deviceInfo.name || '未知设备' }}</text>
      </view>
      <view class="info-item">
        <text class="label">设备MAC:</text>
        <text class="value">{{ deviceInfo.mac || '未知' }}</text>
      </view>
      <view class="info-item">
        <text class="label">设备状态:</text>
        <text class="value"
          :class="{ 'online': deviceInfo.status === 1, 'connecting': isConnecting, 'offline': deviceInfo.status === 0 && !isConnecting }">
          {{ displayedStatus }}</text>
      </view>
      <view v-if="isConnecting" class="progress-container">
        <view class="progress-bar" :style="{ width: progress + '%' }"></view>
      </view>
    </view>
    
    <view class="form-container">
      <view class="form-item">
        <text class="form-label">WiFi名称 (SSID)</text>
        <input class="form-input" v-model="wifiConfig.ssid" placeholder="请输入WiFi名称" />
      </view>
      
      <view class="form-item">
        <text class="form-label">WiFi密码</text>
        <input class="form-input" v-model="wifiConfig.password" type="password" placeholder="请输入WiFi密码" />
      </view>
      
      <button class="submit-btn" @tap="submitConfig" :disabled="isSubmitting">
        {{ isSubmitting ? '配置中...' : '提交配置' }}
      </button>
    </view>
    
    <view class="tips">
      <text class="tip-title">温馨提示:</text>
      <text class="tip-content">1. 请确保输入的WiFi信息正确</text>
      <text class="tip-content">2. 设备只支持2.4GHz WiFi网络</text>
      <text class="tip-content">3. 配置成功后，设备将自动连接到指定WiFi</text>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref, computed, onBeforeUnmount } from 'vue';
import { onLoad } from '@dcloudio/uni-app';
import { getDeviceDetail, configureDeviceWifi } from '@/api/device';

const deviceInfo = ref({ name: '', mac: '', status: 0 }); // status: 1在线, 0离线
const isConnecting = ref(false);
const progress = ref(0); // 进度条从0开始，逐步增长
const displayedStatus = computed(() => {
  if (deviceInfo.value.status === 1) return '在线';
  if (isConnecting.value) return '连线中';
  return '离线';
});

const wifiConfig = ref({
  ssid: '',
  password: '',
  bindingToken: ''
});

const isSubmitting = ref(false);
const pollTimer = ref<number|null>(null);
let pollCount = 0;
const maxPollCount = 30; // 5s * 30 = 150s
const deviceId = ref<string>('');

// 返回
const goBack = () => uni.navigateBack();

// 获取设备信息
const fetchDeviceInfo = async () => {
  if (!deviceId.value) return; // 无设备ID则跳过
  try {
    const res: any = await getDeviceDetail(deviceId.value);
    console.log('fetchDeviceInfo raw status:', res.data.status);
    if (res && res.data) {
      deviceInfo.value = {
        name: res.data.device_name,
        mac: res.data.mac_address,
        status: res.data.status === 'online' || res.data.status === 1 ? 1 : 0
      };
    }
  } catch (error) {
    console.error('获取设备信息失败', error);
  }
};

// 开始轮询设备状态
function startPolling() {
  progress.value = 0;
  isConnecting.value = true;
  if (pollTimer.value !== null) return;
  pollCount = 0;
  pollTimer.value = setInterval(async () => {
    pollCount++;
    await fetchDeviceInfo();
    // 更新进度为已用百分比
    progress.value = (pollCount / maxPollCount) * 100;
    if (deviceInfo.value.status === 1) {
      clearInterval(pollTimer.value!);
      pollTimer.value = null;
      isConnecting.value = false;
      uni.showToast({ title: '网络连接成功，设备已恢复正常', icon: 'success', duration: 2000 });
      setTimeout(() => uni.navigateTo({ url: '/pages/profile/devices' }), 2000);
    } else if (pollCount >= maxPollCount) {
      clearInterval(pollTimer.value!);
      pollTimer.value = null;
      isConnecting.value = false;
    }
  }, 5000);
}

// 提交WiFi配置
const submitConfig = async () => {
  // 表单验证
  if (!wifiConfig.value.ssid) {
    uni.showToast({ title: '请输入WiFi名称', icon: 'none', duration: 3000 });
    return;
  }
  if (!wifiConfig.value.password) {
    uni.showToast({ title: '请输入WiFi密码', icon: 'none', duration: 3000 });
    return;
  }

  isSubmitting.value = true;
  try {
    const res: any = await configureDeviceWifi({
      ssid: wifiConfig.value.ssid,
      password: wifiConfig.value.password,
      bindingToken: wifiConfig.value.bindingToken
    });
    if (res.statusCode === 200) {
      if (res.data && res.data.success) {
        uni.showModal({
          title: '配置成功',
          content: res.data.message || '设备正在连接WiFi，请稍后在设备列表中查看设备状态。',
          showCancel: false,
          success: () => goBack()
        });
      } else if (res.data && res.data.message) {
        uni.showModal({
          title: '配置完成',
          content: res.data.message,
          showCancel: false,
          success: () => goBack()
        });
      } else {
        uni.showToast({ title: res.data?.error || '配置失败', icon: 'none', duration: 3000 });
      }
    }
  } catch (e) {
    console.error('配置请求失败', e);
    uni.showToast({ title: '设备热点已关闭，请稍后在设备列表中查看设备状态', icon: 'none', duration: 3000 });
    // 若设备仍为离线，开始轮询
    if (deviceInfo.value.status === 0) {
      startPolling();
    }
  } finally {
    isSubmitting.value = false;
  }
};

// 页面加载时获取参数并初始化
onLoad((options?: any) => {
  if (!options) return;
  deviceId.value = options.deviceId || options.id || '';
  if (!deviceId.value) return;
  fetchDeviceInfo();
  const token = uni.getStorageSync('binding_token');
  if (token) wifiConfig.value.bindingToken = token;
});

onBeforeUnmount(() => { 
  // 清理轮询定时器
  if (pollTimer.value) clearInterval(pollTimer.value);
});
</script>

<style lang="scss">
.back-btn {
  font-size: 30rpx;
  color: #333;
  padding: 20rpx;
}

.container {
  padding: 30rpx;
}

.header {
  margin-bottom: 30rpx;
  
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

.device-info {
  background-color: #f5f5f5;
  padding: 20rpx;
  border-radius: 10rpx;
  margin-bottom: 30rpx;
  
  .info-item {
    display: flex;
    margin-bottom: 10rpx;
    
    .label {
      font-size: 28rpx;
      color: #666;
      width: 200rpx;
    }
    
    .value {
      font-size: 28rpx;
      flex: 1;
      
      &.online {
        color: #4CD964;
      }
      
      &.connecting {
        color: #FFC107;
      }
      
      &.offline {
        color: #FF3B30;
      }
    }
  }
  
  .progress-container {
    margin: 10px 0;
    width: 100%;
    background: #f0f0f0;
    height: 4px;
    border-radius: 2px;
  }
  
  .progress-bar {
    height: 100%;
    background: #4fc08d;
    border-radius: 2px;
    transition: width 0.3s;
  }
}

.form-container {
  margin-bottom: 30rpx;
  
  .form-item {
    margin-bottom: 20rpx;
    
    .form-label {
      font-size: 28rpx;
      color: #333;
      display: block;
      margin-bottom: 10rpx;
    }
    
    .form-input {
      width: 100%;
      height: 80rpx;
      border: 1px solid #ddd;
      border-radius: 10rpx;
      padding: 0 20rpx;
      box-sizing: border-box;
      font-size: 28rpx;
    }
  }
  
  .submit-btn {
    width: 100%;
    height: 80rpx;
    background-color: #4fc08d;
    color: #fff;
    border-radius: 40rpx;
    font-size: 30rpx;
    margin-top: 30rpx;
  }
}

.tips {
  background-color: #f8f8f8;
  padding: 20rpx;
  border-radius: 10rpx;
  
  .tip-title {
    font-size: 28rpx;
    color: #333;
    font-weight: bold;
    display: block;
    margin-bottom: 10rpx;
  }
  
  .tip-content {
    font-size: 26rpx;
    color: #666;
    display: block;
    margin-bottom: 5rpx;
  }
}
</style>
