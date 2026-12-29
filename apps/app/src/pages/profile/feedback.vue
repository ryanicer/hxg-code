<template>
  <view class="feedback-container">
    <uni-forms ref="form" :model="formData" :rules="rules">
      <uni-forms-item label="反馈类型" name="type">
        <uni-data-checkbox
          v-model="formData.type"
          :localdata="typeOptions"
          mode="tag"
        />
      </uni-forms-item>

      <uni-forms-item label="问题描述" name="content">
        <uni-easyinput
          v-model="formData.content"
          type="textarea"
          placeholder="请详细描述您遇到的问题"
          :maxlength="500"
        />
      </uni-forms-item>

      <uni-forms-item label="联系方式" name="contact">
        <uni-easyinput
          v-model="formData.contact"
          placeholder="请留下您的联系方式，方便我们及时回复"
        />
      </uni-forms-item>

      <uni-forms-item label="图片" name="images">
        <uni-file-picker
          v-model="formData.images"
          :auto-upload="false"
          limit="3"
          title="最多选择3张图片"
          file-mediatype="image"
          mode="grid"
        />
      </uni-forms-item>
    </uni-forms>

    <button class="submit-button" @tap="handleSubmit">提交反馈</button>
  </view>
</template>

<script lang="ts" setup>
import { ref, onMounted } from 'vue'
import { submitFeedback } from '@/api/feedback'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()
const form = ref<any>(null)

const typeOptions = [
  { text: '功能异常', value: 'bug' },
  { text: '体验问题', value: 'experience' },
  { text: '功能建议', value: 'suggestion' },
  { text: '其他', value: 'other' }
]

const formData = ref({
  type: '',
  content: '',
  contact: '',
  images: []
})

// 初始化联系方式为用户手机号
onMounted(() => {
  formData.value.contact = userStore.userInfo?.phone || ''
})

const rules = {
  content: {
    rules: [{
      required: true,
      errorMessage: '请描述您遇到的问题'
    }, {
      minLength: 10,
      errorMessage: '问题描述至少10个字'
    }]
  }
}

// 提交反馈
const handleSubmit = async () => {
  try {
    await form.value?.validate()
    
    // 显示加载提示
    uni.showLoading({
      title: '提交中...'
    })
    
    // 准备提交数据
    const contact = formData.value.contact || userStore.userInfo?.phone || ''
    console.log('用户联系方式:', {
      input: formData.value.contact,
      userPhone: userStore.userInfo?.phone,
      final: contact
    })
    
    // 准备基本数据
    const feedbackData = {
      type: formData.value.type,
      content: formData.value.content,
      contact: contact
    }
    
    console.log('表单数据基本信息:', {
      ...feedbackData,
      imagesCount: formData.value.images.length
    })
    
    // 如果没有图片，直接提交文本数据
    if (formData.value.images.length === 0) {
      const result = await submitFeedback(feedbackData)
      handleSubmitSuccess(result)
      return
    }
    
    // 如果有图片，先上传图片
    console.log('开始处理图片:', formData.value.images)
    const imageUrls = []
    
    // 逐个上传图片
    for (const image of formData.value.images) {
      try {
        console.log('准备上传图片:', image.file.path)
        
        // 使用uni.uploadFile上传单个图片
        const uploadResult = await new Promise((resolve, reject) => {
          uni.uploadFile({
            url: `${import.meta.env.VITE_API_URL}/api/feedback/upload-image/`,
            filePath: image.file.path,
            name: 'image',
            header: {
              'Authorization': `Bearer ${uni.getStorageSync('token')}`
            },
            success: (res) => {
              if (res.statusCode === 200) {
                try {
                  const data = JSON.parse(res.data)
                  resolve(data)
                } catch (e) {
                  console.error('解析图片上传响应失败:', e)
                  reject(new Error('图片上传失败'))
                }
              } else {
                console.error('图片上传失败, 状态码:', res.statusCode)
                reject(new Error(`图片上传失败: ${res.statusCode}`))
              }
            },
            fail: (err) => {
              console.error('图片上传请求失败:', err)
              reject(new Error('图片上传请求失败'))
            }
          })
        })
        
        // 收集上传成功的图片URL
        if (uploadResult && uploadResult.image_url) {
          imageUrls.push(uploadResult.image_url)
        }
      } catch (error) {
        console.error('处理图片失败:', error)
        throw new Error('图片上传失败')
      }
    }
    
    // 将图片URL添加到反馈数据中
    feedbackData.images = imageUrls
    
    // 提交包含图片URL的反馈数据
    console.log('准备提交反馈数据(含图片URL):', feedbackData)
    const result = await submitFeedback(feedbackData)
    handleSubmitSuccess(result)
  } catch (error: any) {
    uni.hideLoading()
    uni.showToast({
      title: error.message || '提交失败',
      icon: 'none'
    })
  }
}

// 处理提交成功的逻辑
const handleSubmitSuccess = (result: any) => {
  uni.hideLoading()
  uni.showToast({
    title: '提交成功',
    icon: 'success'
  })
  
  // 重置表单
  formData.value = {
    type: '',
    content: '',
    contact: userStore.userInfo?.phone || '',
    images: []
  }
  
  // 返回上一页
  setTimeout(() => {
    uni.navigateBack()
  }, 1500)
}
</script>

<style lang="scss">
.feedback-container {
  min-height: 100vh;
  background-color: #f0f0f0;
  padding: 30rpx;
  
  :deep(.uni-forms) {
    background-color: #fff;
    border-radius: 20rpx;
    overflow: hidden;
  }
  
  :deep(.uni-forms-item) {
    padding: 30rpx;
    border-bottom: 1px solid #eee;
    
    &:last-child {
      border-bottom: none;
    }
    
    .uni-forms-item__label {
      font-size: 30rpx;
      color: #333;
      white-space: nowrap;
      width: 160rpx;
    }
    
    .uni-forms-item__content {
      flex: 1;
      font-size: 30rpx;
      color: #333;
    }
  }
  
  :deep(.uni-easyinput__content-textarea) {
    height: 300rpx;
  }
  
  :deep(.uni-data-checkbox) {
    .uni-data-checkbox-item {
      margin-right: 20rpx;
      margin-bottom: 16rpx;
      
      .uni-checkbox-input {
        border-radius: 6rpx;
      }
    }
  }
  
  :deep(.uni-file-picker__container) {
    padding: 12rpx;
  }
  
  .submit-button {
    width: 100%;
    height: 88rpx;
    line-height: 88rpx;
    margin-top: 60rpx;
    background: linear-gradient(135deg, #0066ff, #3399ff);
    color: white;
    border-radius: 44rpx;
    font-size: 32rpx;
    text-align: center;
    
    &:active {
      opacity: 0.8;
    }
  }
}
</style>
