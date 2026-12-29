<template>
  <view class="password-container">
    <!-- 主要内容区域 -->
    <view class="content">
      <!-- 表单区域 -->
      <view class="form-section">
        <view class="form-item">
          <text class="label">原密码</text>
          <input 
            class="input" 
            type="text"
            password
            v-model="passwordForm.old_password" 
            placeholder="请输入原密码"
            placeholder-class="placeholder"
          />
        </view>
        <view class="form-item">
          <text class="label">新密码</text>
          <input 
            class="input" 
            type="text"
            password
            v-model="passwordForm.new_password" 
            placeholder="请输入新密码"
            placeholder-class="placeholder"
          />
        </view>
        <view class="form-item">
          <text class="label">确认密码</text>
          <input 
            class="input" 
            type="text"
            password
            v-model="passwordForm.confirm_password" 
            placeholder="请再次输入新密码"
            placeholder-class="placeholder"
          />
        </view>
      </view>

      <!-- 保存按钮 -->
      <button class="save-button" @tap="handleChangePassword">确认修改</button>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref } from 'vue'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()
const passwordForm = ref({
  old_password: '',
  new_password: '',
  confirm_password: ''
})

// 修改密码
const handleChangePassword = async () => {
  // 表单验证
  if (!passwordForm.value.old_password) {
    uni.showToast({
      title: '请输入原密码',
      icon: 'none'
    })
    return
  }
  if (!passwordForm.value.new_password) {
    uni.showToast({
      title: '请输入新密码',
      icon: 'none'
    })
    return
  }
  if (passwordForm.value.new_password.length < 6) {
    uni.showToast({
      title: '密码至少6位',
      icon: 'none'
    })
    return
  }
  if (passwordForm.value.new_password !== passwordForm.value.confirm_password) {
    uni.showToast({
      title: '两次输入的密码不一致',
      icon: 'none'
    })
    return
  }

  try {
    const { old_password, new_password } = passwordForm.value
    await userStore.updatePassword(old_password, new_password)
    uni.showToast({
      title: '密码修改成功',
      icon: 'success'
    })
    uni.navigateBack()
  } catch (error: any) {
    uni.showToast({
      title: error.message || '修改密码失败',
      icon: 'none'
    })
  }
}
</script>

<style lang="scss">
.password-container {
  min-height: 100vh;
  background-color: #f0f0f0;
  
  .content {
    padding: 30rpx;
    
    .form-section {
      background-color: #fff;
      border-radius: 20rpx;
      overflow: hidden;
      
      .form-item {
        display: flex;
        align-items: center;
        padding: 30rpx;
        border-bottom: 1px solid #eee;
        
        &:last-child {
          border-bottom: none;
        }
        
        .label {
          width: 160rpx;
          font-size: 30rpx;
          color: #333;
        }
        
        .input {
          flex: 1;
          font-size: 30rpx;
          color: #333;
        }
        
        .placeholder {
          color: #999;
        }
      }
    }
    
    .save-button {
      margin-top: 60rpx;
      width: 100%;
      height: 88rpx;
      line-height: 88rpx;
      text-align: center;
      background: linear-gradient(135deg, #0066ff, #3399ff);
      color: white;
      font-size: 32rpx;
      border-radius: 44rpx;
      
      &:active {
        opacity: 0.8;
      }
    }
  }
}
</style>