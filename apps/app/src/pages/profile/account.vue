<template>
  <view class="account-container">
    <!-- 头部导航 -->
    <!-- <uni-nav-bar
      title="账户详情"
      left-icon="left"
      fixed
      @clickLeft="goBack"
    /> -->
    
    <!-- 主要内容区域 -->
    <view class="content">
      <!-- 头像上传区域 -->
      <view class="avatar-section">
        <image 
          class="avatar" 
          :src="userStore.user?.avatar_url ? getFullMediaUrl(userStore.user.avatar_url) : '/static/images/default-avatar.png'" 
          mode="aspectFill" 
          @tap="handleChooseAvatar"
        />
        <text class="upload-text">点击更换头像</text>
      </view>

      <!-- 表单区域 -->
      <view class="form-section">
        <view class="form-item">
          <text class="label">手机号</text>
          <text class="value">{{ formatPhone(formData.phone) }}</text>
        </view>
        <view class="form-item">
          <text class="label">昵称</text>
          <input 
            class="input" 
            v-model="formData.nickname" 
            placeholder="请输入昵称"
            placeholder-class="placeholder"
          />
        </view>
      </view>

      <!-- 保存按钮 -->
      <button class="save-button" @tap="handleSave">保存修改</button>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref, onMounted } from 'vue'
import { useUserStore } from '@/stores/user'
import { getFullMediaUrl } from '@/utils/request'

const userStore = useUserStore()
const formData = ref({
  phone: '',
  nickname: '',
  avatar_url: ''
})

// 返回上一页
const goBack = () => {
  uni.navigateBack()
}

// 初始化表单数据
onMounted(() => {
  if (userStore.user) {
    formData.value = {
      phone: userStore.user.phone || '',
      nickname: userStore.user.nickname || '',
      avatar_url: userStore.user.avatar_url || ''
    }
  }
})

// 格式化手机号
const formatPhone = (phone: string) => {
  if (!phone) return ''
  return phone.replace(/(\d{3})\d{4}(\d{4})/, '$1****$2')
}

// 选择头像
const handleChooseAvatar = () => {
  uni.chooseImage({
    count: 1,
    sizeType: ['compressed'],
    sourceType: ['album', 'camera'],
    success: async (res) => {
      const tempFilePath = res.tempFilePaths[0]
      console.log('选择的图片路径:', tempFilePath)
      
      try {
        uni.showLoading({ title: '上传中...' })
        
        // 上传头像
        const uploadRes = await new Promise((resolve, reject) => {
          const uploadTask = uni.uploadFile({
            url: `${import.meta.env.VITE_API_URL}/api/users/profile/avatar/`,
            filePath: tempFilePath,
            name: 'avatar',
            formData: {
              type: 'avatar'
            },
            header: {
              'Authorization': `Bearer ${uni.getStorageSync('token')}`
            },
            success: (uploadRes) => {
              console.log('上传响应:', uploadRes)
              if (uploadRes.statusCode === 200) {
                try {
                  const data = JSON.parse(uploadRes.data)
                  console.log('解析后的响应数据:', data)
                  resolve(data)
                } catch (e) {
                  console.error('解析响应数据失败:', e)
                  reject(new Error('解析响应数据失败'))
                }
              } else {
                console.error('上传失败, 状态码:', uploadRes.statusCode)
                reject(new Error(`上传失败: ${uploadRes.statusCode}`))
              }
            },
            fail: (error) => {
              console.error('上传请求失败:', error)
              reject(error)
            }
          })
          
          // 监听上传进度
          uploadTask.onProgressUpdate((res) => {
            console.log('上传进度:', res.progress)
            if (res.progress === 100) {
              console.log('文件上传完成')
            }
          })
        })

        console.log('准备更新用户信息:', uploadRes)
        // 更新用户信息
        await userStore.updateUserInfo({
          avatar_url: uploadRes.data.url
        })

        uni.hideLoading()
        uni.showToast({
          title: '头像更新成功',
          icon: 'success'
        })
      } catch (error: any) {
        console.error('头像上传失败:', error)
        uni.hideLoading()
        uni.showToast({
          title: error.message || '头像上传失败',
          icon: 'none',
          duration: 2000
        })
      }
    },
    fail: (error) => {
      console.error('选择图片失败:', error)
      uni.showToast({
        title: '选择图片失败',
        icon: 'none',
        duration: 2000
      })
    }
  })
}

// 保存修改
const handleSave = async () => {
  if (!formData.value.nickname.trim()) {
    uni.showToast({
      title: '请输入昵称',
      icon: 'none'
    })
    return
  }

  try {
    uni.showLoading({ title: '保存中...' })
    await userStore.updateUserInfo({
      nickname: formData.value.nickname.trim()
    })
    uni.hideLoading()
    uni.showToast({
      title: '保存成功',
      icon: 'success'
    })
  } catch (error: any) {
    uni.hideLoading()
    uni.showToast({
      title: error.message || '保存失败',
      icon: 'none'
    })
  }
}
</script>

<style lang="scss">
page {
  background-color: #f8f8f8;
}

.account-container {
  .content {
    padding-top: 88rpx;
  }
  
  .avatar-section {
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 60rpx 0;
    background-color: #fff;
    margin-bottom: 20rpx;
    
    .avatar {
      width: 160rpx;
      height: 160rpx;
      border-radius: 80rpx;
      margin-bottom: 20rpx;
    }
    
    .upload-text {
      font-size: 28rpx;
      color: #666;
    }
  }
  
  .form-section {
    background-color: #fff;
    padding: 0 30rpx;
    
    .form-item {
      display: flex;
      align-items: center;
      min-height: 100rpx;
      border-bottom: 1rpx solid #eee;
      
      &:last-child {
        border-bottom: none;
      }
      
      .label {
        width: 160rpx;
        font-size: 30rpx;
        color: #333;
      }
      
      .value {
        flex: 1;
        font-size: 30rpx;
        color: #666;
      }
      
      .input {
        flex: 1;
        height: 100rpx;
        font-size: 30rpx;
      }
      
      .placeholder {
        color: #999;
      }
    }
  }
  
  .save-button {
    width: 90%;
    height: 88rpx;
    line-height: 88rpx;
    background-color: #409eff;
    color: #fff;
    border-radius: 44rpx;
    font-size: 32rpx;
    margin: 60rpx auto;
    
    &:active {
      opacity: 0.8;
    }
  }
}
</style>