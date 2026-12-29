<template>
  <view class="family-container">
    <!-- 主要内容 -->
    <view class="main-content">
      <view v-if="loading" class="loading-wrapper">
        <text>加载中...</text>
      </view>

      <template v-else>
        <view v-if="children.length === 0" class="empty-tip">
          <text>还没有添加孩子</text>
        </view>

        <view v-else class="children-list">
          <view 
            v-for="child in children" 
            :key="child.id" 
            class="child-item"
            @tap="handleEditChild(child)"
          >
            <view class="left-content">
              <image 
                :src="child.avatar_url ? getFullMediaUrl(child.avatar_url) : '/static/images/child-default-icon.png'" 
                :alt="child.nickname"
                class="child-avatar"
                mode="aspectFill"
              />
              <view class="child-info">
                <text class="nickname">{{ child.nickname }}</text>
                <text class="gender-age">
                  {{ child.gender === 1 ? '男' : '女' }} · {{ calculateAge(child.birthday) }}岁
                </text>
              </view>
            </view>
            <view class="right-content">
              <text class="iconfont icon-arrow-right arrow-icon"></text>
              <text class="delete-btn" @tap.stop="handleDeleteChild(child)">删除</text>
            </view>
          </view>
        </view>
      </template>
    </view>
    
    <!-- 悬浮按钮 -->
    <view class="fab-button" @tap="handleAddChild">
      <text class="fab-icon">+</text>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useUserStore } from '@/stores/user'
import { getFullMediaUrl } from '@/utils/request'
import { storeToRefs } from 'pinia'

const userStore = useUserStore()
const { children } = storeToRefs(userStore)
const loading = ref(false)

// 刷新孩子列表
const refreshChildren = async () => {
  loading.value = true
  try {
    await userStore.refreshChildren()
    console.log('家庭页面刷新孩子列表成功:', children.value)
  } catch (error) {
    console.error('家庭页面刷新孩子列表失败:', error)
    uni.showToast({
      title: '加载失败，请重试',
      icon: 'none'
    })
  } finally {
    loading.value = false
  }
}

// 计算年龄
const calculateAge = (birthday: string) => {
  if (!birthday) return '未知'
  const birthDate = new Date(birthday)
  const today = new Date()
  let age = today.getFullYear() - birthDate.getFullYear()
  const m = today.getMonth() - birthDate.getMonth()
  if (m < 0 || (m === 0 && today.getDate() < birthDate.getDate())) {
    age--
  }
  return age
}

// 处理添加孩子
const handleAddChild = () => {
  uni.navigateTo({
    url: '/pages/profile/child-form'
  })
}

// 处理编辑孩子
const handleEditChild = (child: any) => {
  console.log('编辑孩子，传递的ID:', child.id)
  const url = `/pages/profile/child-form?id=${child.id}`
  uni.navigateTo({
    url,
    success: (res) => console.log('页面跳转成功', res),
    fail: (err) => console.error('页面跳转失败', err)
  })
}

// 处理删除孩子
const handleDeleteChild = (child: any) => {
  console.log('准备删除孩子，ID:', child.id)
  uni.showModal({
    title: '确认删除',
    content: `确定要删除 ${child.nickname} 吗？`,
    success: async (res) => {
      if (res.confirm) {
        loading.value = true
        try {
          console.log('开始删除孩子，ID:', child.id)
          await userStore.deleteChild(child.id)
          console.log('删除孩子成功')
          uni.showToast({
            title: '删除成功',
            icon: 'success'
          })
        } catch (error) {
          console.error('删除孩子失败:', error)
          uni.showToast({
            title: '删除失败',
            icon: 'none'
          })
        } finally {
          loading.value = false
        }
      }
    }
  })
}

onMounted(() => {
  refreshChildren()
})
</script>

<style scoped>
.family-container {
  min-height: 100vh;
  background-color: #f5f5f5;
  position: relative;
}

.main-content {
  padding: 16px;
}

.loading-wrapper {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 200px;
}

.empty-tip {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 200px;
  color: #999;
}

.children-list {
  background-color: #fff;
  border-radius: 8px;
  overflow: hidden;
}

.child-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  border-bottom: 1px solid #eee;
}

.child-item:last-child {
  border-bottom: none;
}

.left-content {
  display: flex;
  align-items: center;
}

.child-avatar {
  width: 48px;
  height: 48px;
  border-radius: 24px;
  margin-right: 12px;
}

.child-info {
  display: flex;
  flex-direction: column;
}

.nickname {
  font-size: 16px;
  color: #333;
  margin-bottom: 4px;
}

.gender-age {
  font-size: 14px;
  color: #666;
}

.right-content {
  display: flex;
  align-items: center;
}

.arrow-icon {
  font-size: 20px;
  color: #999;
  margin-right: 12px;
}

.delete-btn {
  font-size: 14px;
  color: #ff4d4f;
  padding: 4px 8px;
}

.fab-button {
  position: fixed;
  right: 24px;
  bottom: 24px;
  width: 56px;
  height: 56px;
  border-radius: 28px;
  background-color: #007AFF;
  display: flex;
  justify-content: center;
  align-items: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

.fab-icon {
  color: #fff;
  font-size: 24px;
}
</style>
