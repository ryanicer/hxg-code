<template>
  <view class="register-container">
    <view class="register-form">
      <view class="form-item">
        <input
          v-model="formData.phone"
          type="number"
          placeholder="请输入手机号"
          class="input"
        />
      </view>
      
      <view class="form-item verification-code-item">
        <input
          v-model="formData.verificationCode"
          type="number"
          placeholder="请输入验证码"
          class="input"
        />
        <button 
          class="send-code-button" 
          :disabled="countdown > 0"
          @click="handleSendCode"
        >
          {{ countdown > 0 ? `${countdown}秒后重发` : '发送验证码' }}
        </button>
      </view>
      
      <view class="form-item">
        <input
          v-model="formData.password"
          type="safe-password"
          placeholder="请输入密码"
          password
          class="input"
        />
      </view>
      
      <view class="form-item">
        <input
          v-model="formData.nickname"
          type="text"
          placeholder="请输入昵称"
          class="input"
        />
      </view>
      
      <button class="submit-button" @click="handleSubmit">注册</button>
      <button class="login-button" @click="handleLogin">已有账号，去登录</button>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref } from 'vue'
import { useUserStore } from '@/stores/user'
import { sendVerificationCode } from '@/api/user'

const userStore = useUserStore()
const countdown = ref(0)

const formData = ref({
  phone: '',
  verificationCode: '',
  password: '',
  nickname: ''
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

const validateVerificationCode = (code: string) => {
  if (!code) {
    uni.showToast({
      title: '请输入验证码',
      icon: 'none'
    })
    return false
  }
  if (!/^\d{4}$/.test(code)) {
    uni.showToast({
      title: '验证码格式不正确',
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

const validateNickname = (nickname: string) => {
  if (!nickname) {
    uni.showToast({
      title: '请输入昵称',
      icon: 'none'
    })
    return false
  }
  if (nickname.length < 2 || nickname.length > 20) {
    uni.showToast({
      title: '昵称长度应在2-20位之间',
      icon: 'none'
    })
    return false
  }
  return true
}

const startCountdown = () => {
  countdown.value = 60
  const timer = setInterval(() => {
    countdown.value--
    if (countdown.value <= 0) {
      clearInterval(timer)
    }
  }, 1000)
}

const handleSendCode = async () => {
  try {
    if (!validatePhone(formData.value.phone)) return
    
    await sendVerificationCode(formData.value.phone)
    uni.showToast({
      title: '验证码已发送',
      icon: 'success'
    })
    startCountdown()
  } catch (error: any) {
    uni.showToast({
      title: error.message || '发送失败',
      icon: 'error'
    })
  }
}

const handleSubmit = async () => {
  try {
    if (!validatePhone(formData.value.phone)) return
    if (!validateVerificationCode(formData.value.verificationCode)) return
    if (!validatePassword(formData.value.password)) return
    if (!validateNickname(formData.value.nickname)) return
    
    await userStore.register({
      phone: formData.value.phone,
      password: formData.value.password,
      confirm_password: formData.value.password,
      nickname: formData.value.nickname,
      code: formData.value.verificationCode
    })
    
    uni.showToast({
      title: '注册成功',
      icon: 'success'
    })
    
    // 跳转到首页
    uni.switchTab({
      url: '/pages/habits/index'
    })
  } catch (error: any) {
    uni.showToast({
      title: error.message || '注册失败',
      icon: 'error'
    })
  }
}

const handleLogin = () => {
  uni.navigateBack()
}
</script>

<style lang="scss">
.register-container {
  min-height: 100vh;
  background-color: #f8f8f8;
  padding: 40rpx;
  
  .register-form {
    margin-top: 60rpx;
    
    .form-item {
      margin-bottom: 30rpx;
      padding: 0;
      
      &.verification-code-item {
        display: flex;
        align-items: center;
        gap: 20rpx;
        
        .input {
          flex: 1;
        }
        
        .send-code-button {
          width: 200rpx;
          height: 88rpx;
          line-height: 88rpx;
          font-size: 24rpx;
          padding: 0;
          margin: 0;
          background-color: #409eff;
          color: #fff;
          border-radius: 8rpx;
          
          &[disabled] {
            background-color: #a0cfff;
          }
          
          &:active {
            opacity: 0.8;
          }
        }
      }
      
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
      background-color: #409eff;
      color: #fff;
      border-radius: 44rpx;
      font-size: 32rpx;
      margin-top: 60rpx;
      
      &:active {
        opacity: 0.8;
      }
    }
    
    .login-button {
      width: 100%;
      height: 88rpx;
      line-height: 88rpx;
      background-color: #fff;
      color: #409eff;
      border: 2rpx solid #409eff;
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
