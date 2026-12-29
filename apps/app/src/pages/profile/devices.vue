<template>
  <view class="devices-container">
    <view class="device-list">
      <view v-if="loading" class="loading-container">
        <uni-load-more status="loading" :content-text="loadingText"></uni-load-more>
      </view>
      
      <view v-else-if="devices.length === 0" class="empty-tip">
        <text>暂无绑定设备</text>
        <text class="sub-text">点击下方按钮添加设备</text>
      </view>
      
      <view v-else v-for="device in devices" :key="device.id" class="device-item" @tap="goToDeviceDetail(device.id)">
        <view class="device-info">
          <text class="device-icon" :class="{ 'offline-icon': device.status !== 1 }">📱</text>
          <view class="device-details">
            <text class="device-name">{{ device.name || '智能设备' }}</text>
            <text class="device-status">{{ device.status === 1 ? '在线' : '离线' }}</text>
          </view>
        </view>
        <view class="action-btns">
          <button v-if="device.status === 1" class="action-btn" @tap.stop="goToDeviceDetail(device.id)">查看详情</button>
          <button v-if="device.status === 1" class="action-btn delete-btn" @tap.stop="confirmUnbind(device.id)">解绑设备</button>
          <button v-else class="action-btn config-btn" @tap.stop="goToConfig(device.id)">重新配网</button>
        </view>
      </view>
      
      <view class="add-device" @tap="goToAddDevice">
        <text class="add-icon">+</text>
        <text class="add-text">添加设备</text>
      </view>
    </view>

    <!-- <view class="add-options">
      <button class="add-button" @tap="handleAddByQRCode">二维码配网</button>
      <button class="add-button secondary" @tap="handleAddByBluetooth">蓝牙配网</button>
    </view> -->
  </view>
</template>

<script lang="ts" setup>
import { ref } from 'vue'
import { onLoad, onShow, onPullDownRefresh } from '@dcloudio/uni-app'
import { getDeviceList, unbindDevice } from '@/api/device'

const devices = ref<any[]>([])
const loading = ref(true)
const loadingText = {
  contentdown: '正在加载...',
  contentrefresh: '正在加载...',
  contentnomore: '没有更多数据了'
}

// 获取设备列表
async function fetchDevices() {
  loading.value = true
  try {
    const res: any = await getDeviceList()
    devices.value = res.data || []
  } catch (e) {
    console.error('获取设备列表失败:', e)
    uni.showToast({ title: '获取设备列表失败', icon: 'none' })
  } finally {
    loading.value = false
  }
}

function goToDeviceDetail(id: string|number) {
  uni.navigateTo({ url: `/pages/profile/device-detail?id=${id}` })
}

function confirmUnbind(id: string|number) {
  uni.showModal({
    title: '解绑设备', content: '确认解绑？', success: res => { res.confirm && doUnbind(id) }
  })
}

async function doUnbind(id: string|number) {
  uni.showLoading({ title: '解绑中...' })
  try { await unbindDevice(id); uni.showToast({ title: '解绑成功', icon: 'success' }); await fetchDevices() }
  catch (e) { console.error(e); uni.showToast({ title: '解绑失败', icon: 'none' }) }
  finally { uni.hideLoading() }
}

function goToAddDevice() {
  uni.navigateTo({ url: '/device-config/guide' })
}

function goToConfig(id: string|number) {
  uni.navigateTo({ url: `/device-config/guide?deviceId=${id}` })
}

onLoad(fetchDevices)
onShow(fetchDevices)
onPullDownRefresh(async () => { await fetchDevices(); uni.stopPullDownRefresh() })
</script>

<style lang="scss">
.devices-container {
  min-height: 100vh;
  background-color: #f8f8f8;
  padding: 30rpx;
  
  .loading-container {
    padding: 60rpx 0;
    display: flex;
    justify-content: center;
  }
  
  .device-list {
    background-color: #fff;
    border-radius: 20rpx;
    padding: 20rpx;
    margin-bottom: 40rpx;
    
    .empty-tip {
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 60rpx 0;
      
      text {
        font-size: 32rpx;
        color: #333;
        margin-bottom: 10rpx;
      }
      
      .sub-text {
        font-size: 28rpx;
        color: #999;
      }
    }
    
    .device-item {
      display: flex;
      flex-direction: column;
      padding: 30rpx;
      border-bottom: 1px solid #eee;
      
      &:last-child {
        border-bottom: none;
      }
      
      .device-info {
        display: flex;
        align-items: center;
        gap: 20rpx;
        
        .device-icon {
          font-size: 60rpx;
          width: 80rpx;
          height: 80rpx;
          display: flex;
          justify-content: center;
          align-items: center;
        }
        
        .offline-icon {
          color: #cccccc;
        }
        
        .device-details {
          display: flex;
          flex-direction: column;
          gap: 10rpx;
          
          .device-name {
            font-size: 32rpx;
            font-weight: bold;
            color: #333;
          }
          
          .device-status {
            font-size: 28rpx;
            color: #666;
          }
        }
      }
      
      .action-btns {
        display: flex;
        gap: 20rpx;
        margin-top: 20rpx;
        
        .action-btn {
          background-color: #4fc08d;
          color: #fff;
          border-radius: 40rpx;
          height: 60rpx;
          line-height: 60rpx;
          font-size: 28rpx;
          padding: 0 30rpx;
          border: none;
        }
        
        .delete-btn {
          background-color: #ff5a5f;
          color: #fff;
        }
        
        .config-btn {
          background-color: #cccccc;
          color: #ffffff;
        }
      }
    }
    
    .add-device {
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 30rpx;
      
      .add-icon {
        font-size: 40rpx;
        color: #4fc08d;
        margin-right: 10rpx;
      }
      
      .add-text {
        font-size: 32rpx;
        color: #4fc08d;
      }
    }
  }
  
  .add-options {
    display: flex;
    flex-direction: column;
    gap: 20rpx;
    
    .add-button {
      background-color: #4fc08d;
      color: #fff;
      border-radius: 40rpx;
      height: 90rpx;
      line-height: 90rpx;
      font-size: 32rpx;
      
      &.secondary {
        background-color: #fff;
        color: #4fc08d;
        border: 1px solid #4fc08d;
      }
    }
  }
}
</style>
