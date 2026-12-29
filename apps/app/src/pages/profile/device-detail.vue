<template>
  <view class="detail-container">
    <view class="param-section">
      <view class="video-section">
        <text class="section-title">视频预览</text>
        <view class="video-container" @tap="previewVideo" style="overflow: hidden;">
          <image v-if="streamUrl" :src="streamUrl" mode="aspectFit" style="width: 100%; height: 100%;" />
          <text v-else class="placeholder-text">{{ isConnecting ? '视频加载中...' : '点击开始预览' }}</text>
        </view>
      </view>
      <text class="section-title">设备参数配置</text>
      <view class="param-item">
        <text class="item-label">分辨率：</text>
        <input class="item-input" v-model="resolution" placeholder="如 640x480" />
      </view>
      <view class="param-item">
        <text class="item-label">拍摄间隔（秒）：</text>
        <input class="item-input" v-model="captureInterval" placeholder="如 300" />
      </view>
      <!-- 休眠时间拆分为开始和结束 -->
      <view class="param-item">
        <text class="item-label">休眠开始时间：</text>
        <picker :value="sleepStartTime" mode="time" @change="handleSleepStartChange">
          <view class="item-input">{{ sleepStartTime }}</view>
        </picker>
      </view>
      <view class="param-item">
        <text class="item-label">休眠结束时间：</text>
        <picker :value="sleepEndTime" mode="time" @change="handleSleepEndChange">
          <view class="item-input">{{ sleepEndTime }}</view>
        </picker>
      </view>
      <view class="param-item">
        <text class="item-label">日志开关：</text>
        <switch :checked="logEnabled" @change="handleLogEnabledChange"></switch>
      </view>
      <view class="param-item">
        <text class="item-label">自动升级：</text>
        <switch :checked="autoUpgrade" @change="handleAutoUpgradeChange"></switch>
      </view>
      <button class="btn-save" @tap="saveConfig">保存配置</button>
    </view>
  </view>
</template>

<script lang="ts">
import { defineComponent } from 'vue'
import { getDeviceDetail, getDeviceConfig, updateDeviceConfig } from '@/api/device'

export default defineComponent({
  data() {
    return {
      deviceId: '' as string,
      device: {} as any,
      resolution: '' as string,
      captureInterval: '' as string,
      sleepStartTime: '00:00' as string,
      sleepEndTime: '00:00' as string,
      logEnabled: false as boolean,
      autoUpgrade: false as boolean,
      streamUrl: '' as string,
      socketTask: null as any,
      isPreviewing: false as boolean,
      isConnecting: false as boolean,
      videoLoading: false as boolean
    }
  },
  onLoad(options: any) {
    this.deviceId = options.id
    this.fetchDetail()
  },
  methods: {
    async fetchDetail() {
      try {
        const detailRes = await getDeviceDetail(this.deviceId)
        this.device = detailRes.data
        // 获取设备配置并打印调试
        const configRes: any = await getDeviceConfig(this.deviceId)
        const cfg: any = configRes.data
        console.log('获取配置:', cfg)
        this.resolution = cfg.resolution || ''
        this.captureInterval = String(cfg.capture_interval ?? '')
        const sleep = cfg.sleep_time || ''
        if (sleep.includes('-')) {
          [this.sleepStartTime, this.sleepEndTime] = sleep.split('-')
        }
        this.logEnabled = cfg.log_enabled
        this.autoUpgrade = cfg.auto_upgrade
      } catch (e) {
        uni.showToast({ title: '获取设备详情或配置失败', icon: 'none' })
      }
    },
    handleLogEnabledChange(e: any) {
      this.logEnabled = e.detail.value;
    },
    handleAutoUpgradeChange(e: any) {
      this.autoUpgrade = e.detail.value;
    },
    handleSleepStartChange(e: any) {
      this.sleepStartTime = e.detail.value;
    },
    handleSleepEndChange(e: any) {
      this.sleepEndTime = e.detail.value;
    },
    async saveConfig() {
      uni.showLoading({ title: '保存中...' })
      try {
        await updateDeviceConfig(this.deviceId, {
          resolution: this.resolution,
          capture_interval: Number(this.captureInterval),
          sleep_time: `${this.sleepStartTime}-${this.sleepEndTime}`,
          log_enabled: this.logEnabled,
          auto_upgrade: this.autoUpgrade
        })
        uni.hideLoading()
        uni.showToast({ title: '配置保存成功', icon: 'success' })
      } catch (e) {
        uni.hideLoading()
        uni.showToast({ title: '保存失败', icon: 'none' })
      }
    },
    async previewVideo() {
      console.log('previewVideo called, isPreviewing=', this.isPreviewing, 'isConnecting=', this.isConnecting)
      if (this.isPreviewing) {
        this.socketTask && this.socketTask.close()
        this.isPreviewing = false
        return
      }
      if (this.isConnecting) {
        console.warn('Already connecting')
        return
      }
      // 视频加载提示
      uni.showLoading({ title: '视频加载中...', mask: true })
      this.videoLoading = true
      const wsUrl = 'ws://' + this.device.ip_address + ':10001'
      this.isConnecting = true
      this.socketTask = uni.connectSocket({
        url: wsUrl,
        success: () => { console.log('connectSocket success') },
        fail: (err: any) => { console.error('connectSocket fail', err); uni.showToast({ title: '连接失败', icon: 'none' }); uni.hideLoading(); }
      })
      this.socketTask.onOpen(() => {
        if (this.videoLoading) { uni.hideLoading(); this.videoLoading = false }
        this.isConnecting = false
        this.isPreviewing = true
        console.log('WebSocket connected')
      })
      this.socketTask.onError((err: any) => {
        console.error('WebSocket error', err)
        uni.showToast({ title: '连接失败', icon: 'none' })
        this.isConnecting = false
        this.isPreviewing = false
        this.socketTask && this.socketTask.close()
        this.socketTask = null
        if (this.videoLoading) { uni.hideLoading(); this.videoLoading = false }
      })
      this.socketTask.onMessage((res: any) => {
        try {
          const base64 = uni.arrayBufferToBase64(res.data as ArrayBuffer)
          this.streamUrl = 'data:image/jpeg;base64,' + base64
          if (this.videoLoading) { uni.hideLoading(); this.videoLoading = false }
        } catch (err: any) {
          console.error('Base64 转码失败', err)
        }
      })
      this.socketTask.onClose(() => {
        if (this.videoLoading) { uni.hideLoading(); this.videoLoading = false }
        this.isConnecting = false
        this.isPreviewing = false
        this.socketTask = null
        console.log('WebSocket closed')
      })
    }
  }
})
</script>

<style lang="scss" scoped>
.detail-container {
  padding: 30rpx;
  background-color: #f8f8f8;
  .section-title {
    font-size: 32rpx;
    font-weight: bold;
    margin-bottom: 20rpx;
    color: #333;
  }
  .param-section {
    background-color: #fff;
    padding: 20rpx;
    border-radius: 20rpx;
    margin-bottom: 30rpx;
    .param-item {
      display: flex;
      align-items: center;
      margin-bottom: 20rpx;
      .item-label {
        width: 120rpx;
        font-size: 28rpx;
        color: #666;
      }
      .item-input {
        flex: 1;
        height: 60rpx;
        line-height: 60rpx;
        font-size: 28rpx;
        border: 1rpx solid #ddd;
        border-radius: 10rpx;
        padding: 0 20rpx;
      }
    }
    .btn-save {
      width: 100%;
      background-color: #4fc08d;
      color: #fff;
      height: 70rpx;
      line-height: 70rpx;
      text-align: center;
      border-radius: 35rpx;
      font-size: 32rpx;
    }
  }
  .video-section {
    .video-container {
      width: 100%;
      height: 300rpx;
      background-color: #000;
      display: flex;
      justify-content: center;
      align-items: center;
      overflow: hidden;
      /* image 填满容器 */
      image {
        width: 100%;
        height: 100%;
      }
    }
    .placeholder-text {
      color: #fff;
      font-size: 28rpx;
    }
    background-color: #fff;
    padding: 20rpx;
    border-radius: 20rpx;
  }
}
</style>
