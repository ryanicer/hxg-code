<template>
  <view class="child-form-container">
    <!-- 主要内容 -->
    <view class="main-content">
      <form @submit="handleSubmit">
        <!-- 头像 -->
        <view class="avatar-section">
          <image 
            class="avatar" 
            :src="formData.avatar_url ? getFullMediaUrl(formData.avatar_url) : '/static/icons/child-default-icon-1.png'" 
            mode="aspectFill" 
            @tap="handleChooseAvatar"
          />
          <text class="avatar-tip">点击更换头像</text>
        </view>

        <!-- 基本信息 -->
        <view class="form-group">
          <view class="form-item">
            <text class="label">昵称</text>
            <input 
              class="input"
              type="text"
              v-model="formData.nickname"
              placeholder="请输入昵称"
              @blur="validateNickname"
            />
          </view>
          <text v-if="errors.nickname" class="error-tip">{{ errors.nickname }}</text>

          <view class="form-item">
            <text class="label">性别</text>
            <radio-group class="radio-group" @change="handleGenderChange">
              <label class="radio" v-for="option in genderOptions" :key="option.value">
                <radio 
                  :value="option.value.toString()" 
                  :checked="formData.gender === option.value"
                />
                <text>{{ option.text }}</text>
              </label>
            </radio-group>
          </view>

          <view class="form-item">
            <text class="label">生日</text>
            <picker 
              mode="date" 
              :value="formData.birthday" 
              :end="today"
              @change="handleBirthdayChange"
            >
              <view class="picker">
                {{ formData.birthday || '请选择生日' }}
              </view>
            </picker>
          </view>
          <text v-if="errors.birthday" class="error-tip">{{ errors.birthday }}</text>
        </view>
      </form>

      <!-- 提交按钮 -->
      <button class="submit-btn" type="primary" @tap="handleSubmit">保存</button>
    </view>
    
    <!-- 页面标题 -->
    <!-- <view class="page-title">{{ childId ? '编辑孩子' : '添加孩子' }}</view> -->
  </view>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useUserStore } from '@/stores/user'
import { getFullMediaUrl } from '@/utils/request'

const userStore = useUserStore()

// 获取路由参数中的 id
let childId = null

// 页面标题
const pageTitle = computed(() => {
  return childId ? '编辑孩子' : '添加孩子'
})

onLoad((options) => {
  console.log('onLoad 触发，获取到的参数:', options)
  if (options && options.id) {
    childId = options.id
    console.log('onLoad: 获取到 childId:', childId)
    getChildInfo(childId)
  } else {
    console.log('onLoad: 未获取到 id，进入新增模式')
  }
})

// 表单数据
const formData = ref({
  nickname: '',
  gender: 1,
  birthday: '',
  avatar_url: ''
})

// 错误信息
const errors = ref({
  nickname: '',
  birthday: ''
})

// 性别选项
const genderOptions = [
  { text: '男', value: 1 },
  { text: '女', value: 2 }
]

// 今天的日期
const today = new Date().toISOString().split('T')[0]

// 处理返回
const handleBack = () => {
  uni.navigateBack()
}

// 处理选择头像
const handleChooseAvatar = () => {
  uni.chooseImage({
    count: 1,
    sizeType: ['compressed'],
    sourceType: ['album', 'camera'],
    success: async (res) => {
      const tempFilePath = res.tempFilePaths[0]

      // 显示加载提示
      uni.showLoading({
        title: '上传中...'
      })

      try {
        // 上传头像
        const uploadRes = await new Promise((resolve, reject) => {
          uni.uploadFile({
            url: `${import.meta.env.VITE_API_URL}/api/users/profile/avatar/`,
            filePath: tempFilePath,
            name: 'avatar',
            formData: {
              type: 'child'
            },
            header: {
              'Authorization': `Bearer ${uni.getStorageSync('token')}`
            },
            success: (uploadRes) => {
              if (uploadRes.statusCode === 200) {
                try {
                  const data = JSON.parse(uploadRes.data)
                  resolve(data)
                } catch (e) {
                  reject(new Error('解析响应数据失败'))
                }
              } else {
                reject(new Error(`上传失败: ${uploadRes.statusCode}`))
              }
            },
            fail: reject
          })
        })

        // 更新表单数据
        formData.value.avatar_url = uploadRes.data.url

        uni.showToast({
          title: '上传成功',
          icon: 'success'
        })
      } catch (error) {
        console.error('上传头像失败:', error)
        uni.showToast({
          title: '上传失败',
          icon: 'none'
        })
      } finally {
        uni.hideLoading()
      }
    }
  })
}

// 处理性别变化
const handleGenderChange = (e: any) => {
  formData.value.gender = parseInt(e.detail.value)
}

// 处理生日变化
const handleBirthdayChange = (e: any) => {
  formData.value.birthday = e.detail.value
  validateBirthday()
}

// 验证昵称
const validateNickname = () => {
  if (!formData.value.nickname) {
    errors.value.nickname = '请输入昵称'
    return false
  }
  if (formData.value.nickname.length < 2 || formData.value.nickname.length > 20) {
    errors.value.nickname = '昵称长度在2-20个字符之间'
    return false
  }
  errors.value.nickname = ''
  return true
}

// 验证生日
const validateBirthday = () => {
  if (!formData.value.birthday) {
    errors.value.birthday = '请选择生日'
    return false
  }
  errors.value.birthday = ''
  return true
}

// 验证表单
const validateForm = () => {
  const isNicknameValid = validateNickname()
  const isBirthdayValid = validateBirthday()
  return isNicknameValid && isBirthdayValid
}

// 处理提交
const handleSubmit = async () => {
  if (!validateForm()) return

  try {
    // 显示加载提示
    uni.showLoading({
      title: '保存中...'
    })

    // 提交数据
    console.log('提交数据，childId:', childId, '表单数据:', formData.value)
    if (childId) {
      await userStore.updateChild(Number(childId), formData.value)
    } else {
      await userStore.createChild(formData.value)
    }

    uni.showToast({
      title: '保存成功',
      icon: 'success'
    })

    // 返回上一页
    setTimeout(() => {
      uni.navigateBack()
    }, 1500)
  } catch (error) {
    console.error('保存失败:', error)
    uni.showToast({
      title: '保存失败',
      icon: 'none'
    })
  } finally {
    uni.hideLoading()
  }
}

// 获取孩子信息
const getChildInfo = async (id) => {
  console.log('开始获取孩子信息，childId:', id)
  
  if (!id) {
    console.log('childId为空，返回新增模式')
    return
  }
  
  try {
    // 先检查 store 中是否已有数据
    console.log('检查store中是否有数据，当前children:', userStore.children)
    const child = userStore.children.find(c => {
      console.log('比较：', c.id, Number(id), c.id === Number(id))
      return c.id === Number(id)
    })
    
    if (child) {
      console.log('在store中找到孩子数据:', child)
      formData.value = { ...child }
    } else {
      // 如果 store 中没有数据，则从服务器获取
      console.log('store中未找到数据，从服务器获取')
      uni.showLoading({ title: '加载中...' })
      await userStore.getChildren()
      
      console.log('服务器获取的children:', userStore.children)
      const fetchedChild = userStore.children.find(c => c.id === Number(id))
      
      if (fetchedChild) {
        console.log('从服务器获取到孩子数据:', fetchedChild)
        formData.value = { ...fetchedChild }
      } else {
        console.error('服务器中也未找到该孩子数据')
        uni.showToast({
          title: '获取孩子信息失败',
          icon: 'none'
        })
      }
      uni.hideLoading()
    }
  } catch (error) {
    console.error('获取孩子信息失败:', error)
    uni.showToast({
      title: '获取孩子信息失败',
      icon: 'none'
    })
  }
}
</script>

<style scoped>
.child-form-container {
  min-height: 100vh;
  background-color: #f5f5f5;
  position: relative;
}

.main-content {
  padding: 16px;
}

.avatar-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 24px 0;
}

.avatar {
  width: 80px;
  height: 80px;
  border-radius: 50%;
}

.avatar-tip {
  font-size: 14px;
  color: #999;
}

.form-group {
  background-color: #fff;
  border-radius: 8px;
  padding: 0 16px;
  margin-bottom: 24px;
}

.form-item {
  display: flex;
  align-items: center;
  min-height: 48px;
  border-bottom: 1px solid #f5f5f5;
}

.form-item:last-child {
  border-bottom: none;
}

.label {
  width: 80px;
  font-size: 15px;
  color: #333;
}

.input {
  flex: 1;
  height: 48px;
  font-size: 15px;
}

.radio-group {
  flex: 1;
  display: flex;
  gap: 32px;
}

.radio {
  display: flex;
  align-items: center;
  gap: 4px;
}

.picker {
  flex: 1;
  height: 48px;
  line-height: 48px;
  font-size: 15px;
}

.error-tip {
  font-size: 12px;
  color: #ff4d4f;
  padding: 4px 0 8px 80px;
}

.submit-btn {
  margin-top: 24px;
}

.page-title {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  text-align: center;
  padding: 10px 0;
  font-size: 16px;
  font-weight: 500;
  background-color: #fff;
  z-index: 10;
}
</style>
