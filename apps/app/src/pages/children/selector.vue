<template>
  <view class="child-selector">
    <view class="child-list">
      <view 
        v-for="child in children" 
        :key="child.id"
        class="child-item"
        :class="{ active: child.id === currentChild.id }"
        @tap="selectChild(child)"
      >
        <view class="avatar">
          <image 
            v-if="child.avatar_url" 
            :src="getFullMediaUrl(child.avatar_url)" 
            class="avatar-image"
          />
          <text v-else class="avatar-placeholder">{{ child.nickname?.substr(0, 1) || '未' }}</text>
        </view>
        <text class="child-name">{{ child.nickname }}</text>
        <text class="check-icon" v-if="child.id === currentChild.id">✓</text>
      </view>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { onLoad } from '@dcloudio/uni-app'
import { useUserStore } from '@/stores/user'
import { getFullMediaUrl } from '@/utils/request'
import { storeToRefs } from 'pinia'

const userStore = useUserStore()
const { children, currentChild } = storeToRefs(userStore)

const selectChild = async (child: any) => {
  console.log('选择孩子:', child)
  try {
    await userStore.selectChild(child)
    console.log('切换孩子成功')
    uni.navigateBack()
  } catch (error) {
    console.error('切换孩子失败:', error)
    uni.showToast({
      title: '切换失败，请重试',
      icon: 'none'
    })
  }
}

onLoad(async () => {
  console.log('选择器页面 onLoad')
  try {
    await userStore.refreshChildren()
    console.log('孩子列表加载完成:', {
      children: children.value,
      currentChild: currentChild.value
    })
  } catch (error) {
    console.error('加载孩子列表失败:', error)
    uni.showToast({
      title: '加载失败，请重试',
      icon: 'none'
    })
  }
})
</script>

<style scoped>
.child-selector {
  padding: 20rpx;
}

.child-list {
  background-color: #ffffff;
  border-radius: 12rpx;
  overflow: hidden;
}

.child-item {
  padding: 30rpx;
  border-bottom: 2rpx solid #f5f5f5;
  display: flex;
  align-items: center;
}

.child-item:last-child {
  border-bottom: none;
}

.avatar {
  width: 80rpx;
  height: 80rpx;
  border-radius: 50%;
  margin-right: 20rpx;
  background-color: #f5f5f5;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.avatar-image {
  width: 100%;
  height: 100%;
}

.avatar-placeholder {
  font-size: 32rpx;
  color: #999999;
}

.child-name {
  flex: 1;
  font-size: 28rpx;
  color: #333333;
}

.check-icon {
  font-size: 32rpx;
  color: #4fc08d;
  margin-left: 20rpx;
}

.active {
  background-color: #f0f9f4;
}

.active .child-name {
  color: #4fc08d;
}
</style>
