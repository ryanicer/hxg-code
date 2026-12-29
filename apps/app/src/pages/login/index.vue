<template>
  <view class="login-container">
    <!-- 顶部中央Logo -->
    <view class="logo-container">
      <image class="logo-image" src="/static/logo.png" mode="aspectFit" />
    </view>
    
    <view class="login-form">
      <view class="form-item">
        <input
          v-model="formData.phone"
          type="number"
          placeholder="请输入手机号"
          class="input"
        />
      </view>
      
      <view class="form-item">
        <input
          v-model="formData.password"
          type="text"
          placeholder="请输入密码"
          password
          class="input"
        />
      </view>
      
      <button class="submit-button" @click="handleSubmit">登录</button>
      <button class="register-button" @click="handleRegister">注册新账号</button>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref } from 'vue'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()

const formData = ref({
  phone: '',
  password: ''
})

const validatePhone = (phone: string) => {
  if (!phone) {
    uni.showToast({
      title: '请输入手机号',
      icon: 'none'
    })
    return false
  }
  if (!/^1[3-9]\d{9}$/.test(phone)) {
    uni.showToast({
      title: '手机号格式不正确',
      icon: 'none'
    })
    return false
  }
  return true
}

const validatePassword = (password: string) => {
  if (!password) {
    uni.showToast({
      title: '请输入密码',
      icon: 'none'
    })
    return false
  }
  if (password.length < 6 || password.length > 20) {
    uni.showToast({
      title: '密码长度应在6-20位之间',
      icon: 'none'
    })
    return false
  }
  return true
}

const handleSubmit = async () => {
  try {
    if (!validatePhone(formData.value.phone)) return
    if (!validatePassword(formData.value.password)) return
    
    await userStore.login(formData.value.phone, formData.value.password)
    
    uni.showToast({
      title: '登录成功',
      icon: 'success'
    })
    
    // 跳转到首页
    uni.switchTab({
      url: '/pages/habits/index'
    })
  } catch (error: any) {
    uni.showToast({
      title: error.message || '登录失败',
      icon: 'error'
    })
  }
}

const handleRegister = () => {
  uni.navigateTo({
    url: '/pages/register/index'
  })
}
</script>

<style lang="scss">
@import "@/uni.scss";

.login-container {
  min-height: 100vh;
  background-color: #f8f8f8;
  padding: 40rpx;
  
  .logo-container {
    display: flex;
    justify-content: center;
    margin-bottom: 60rpx;
    
    .logo-image {
      width: 200rpx;
      height: 200rpx;
    }
  }
  
  .login-form {
    margin-top: 0;
    
    .form-item {
      margin-bottom: 30rpx;
      padding: 0;
      
      .input {
        width: 100%;
        height: 88rpx;
        background-color: #fff;
        border-radius: 8rpx;
        padding: 0 20rpx;
        font-size: 28rpx;
        box-sizing: border-box;
      }
    }
    
    .submit-button {
      width: 100%;
      height: 88rpx;
      line-height: 88rpx;
      background-color: $app-color-primary;
      color: #fff;
      border-radius: 44rpx;
      font-size: 32rpx;
      margin-top: 60rpx;
      
      &:active {
        opacity: 0.8;
      }
    }
    
    .register-button {
      width: 100%;
      height: 88rpx;
      line-height: 88rpx;
      background-color: #fff;
      color: $app-color-primary;
      border: 2rpx solid $app-color-primary;
      border-radius: 44rpx;
      font-size: 32rpx;
      margin-top: 30rpx;
      
      &:active {
        opacity: 0.8;
      }
    }
  }
}
</style>
