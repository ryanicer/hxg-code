<template>
  <view class="page-container">
    <!-- 顶部返回按钮 -->
    <view class="floating-back">
      <uni-icons type="left" size="20" @click="goBack" />
    </view>

    <view class="form-container">
      <uni-forms ref="form" :model="formData" :rules="rules">
        <!-- 图标选择区域 -->
        <view class="icon-preview" @tap="openIconSelector">
          <image
            :src="getFullMediaUrl(formData.icon) || '/media/image/coupon/default.png'"
            mode="aspectFill"
            class="preview-image"
          />
          <view class="icon-hint">点击选择图标</view>
        </view>

        <!-- 表单内容 -->
        <uni-forms-item label="卡券名称" name="name" required>
          <uni-easyinput
            v-model="formData.name"
            placeholder="请输入卡券名称"
            maxlength="20"
          />
        </uni-forms-item>

        <uni-forms-item label="所需积分" name="points_required" required>
          <uni-easyinput
            v-model="formData.points_required"
            placeholder="请输入兑换所需积分"
            type="number"
          />
        </uni-forms-item>

        <uni-forms-item label="有效期(天)" name="validity_days" required>
          <uni-easyinput
            v-model="formData.validity_days"
            placeholder="请输入有效期天数"
            type="number"
          />
        </uni-forms-item>

        <uni-forms-item label="卡券描述" name="description">
          <uni-easyinput
            v-model="formData.description"
            placeholder="请输入卡券描述"
            type="textarea"
            maxlength="100"
          />
        </uni-forms-item>

        <!-- 保存按钮 -->
        <view class="button-group">
          <button class="save-button" @tap="handleSubmit">创建卡券</button>
        </view>
      </uni-forms>
    </view>

    <!-- 图标选择弹窗 -->
    <uni-popup ref="iconPopup" type="bottom" @change="val => showIconSelector = val">
      <view class="icon-selector">
        <view class="icon-selector-title">选择图标</view>
        <view class="icon-grid">
          <view
            v-for="(icon, index) in iconList"
            :key="index"
            class="icon-item"
            :class="{ active: formData.icon === icon }"
            @tap="selectIcon(icon)"
          >
            <image
              :src="getFullMediaUrl(icon)"
              mode="aspectFill"
              class="icon-image"
            />
          </view>
        </view>
      </view>
    </uni-popup>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { createCouponType } from '@/api/coupons'
import { getFullMediaUrl } from '@/utils/request'

// 状态
const form = ref(null)
const iconPopup = ref(null)
const showIconSelector = ref(false)

// 图标列表
const iconList = [
  '/media/image/coupon/default.png',
  '/media/image/coupon/book-icon.png',
  '/media/image/coupon/cake-icon.png',
  '/media/image/coupon/coin-icon.png',
  '/media/image/coupon/game-stick-icon.png',
  '/media/image/coupon/glod-toy-icon.png',
  '/media/image/coupon/glod-travel-box-icon.png',
  '/media/image/coupon/gloden-book-icon.png',
  '/media/image/coupon/gloden-car-icon.png',
  '/media/image/coupon/homework-icon.png',
  '/media/image/coupon/movie-icon.png',
  '/media/image/coupon/red-car-icon.png',
  '/media/image/coupon/superman-icon.png',
  '/media/image/coupon/toy-icon.png',
  '/media/image/coupon/travel-box-icon.png'
]

// 表单数据
const formData = ref({
  name: '',
  points_required: '',
  validity_days: '180', // 默认180天
  description: '',
  icon: '/media/image/coupon/default.png',
  type: 'reward', // 默认为奖励类卡券
  effect_rule: '{}', // 默认为空JSON对象
  status: 1 // 默认启用
})

// 表单验证规则
const rules = {
  name: {
    rules: [
      { required: true, errorMessage: '请输入卡券名称' }
    ]
  },
  points_required: {
    rules: [
      { required: true, errorMessage: '请输入所需积分' }
    ]
  },
  validity_days: {
    rules: [
      { required: true, errorMessage: '请输入有效期天数' }
    ]
  }
}

// 打开图标选择器
const openIconSelector = () => {
  showIconSelector.value = true
  iconPopup.value?.open()
}

// 选择图标
const selectIcon = (icon) => {
  console.log('选择图标:', icon)
  formData.value.icon = icon
  iconPopup.value?.close()
}

// 返回上一页
const goBack = () => {
  uni.navigateBack()
}

// 提交表单
const handleSubmit = async () => {
  try {
    // 表单校验
    const valid = await form.value?.validate()
    if (!valid) return
    
    console.log('开始创建卡券，描述:', formData.value.description)
    
    // 显示加载提示
    uni.showLoading({
      title: '正在分析卡券描述...'
    })
    
    // 准备提交数据
    const submitData = {
      name: formData.value.name,
      points_required: parseInt(formData.value.points_required),
      validity_days: parseInt(formData.value.validity_days),
      description: formData.value.description,
      icon: formData.value.icon,
      type: formData.value.type,
      effect_rule: formData.value.effect_rule,
      status: formData.value.status
    }
    
    // 提交数据，后端会通过LLM提取卡券类型和效果规则
    console.log('提交卡券数据:', submitData)
    await createCouponType(submitData)
    
    // 隐藏加载提示
    uni.hideLoading()

    // 显示成功提示
    uni.showToast({
      title: '创建成功',
      icon: 'success'
    })

    // 返回上一页并刷新数据
    const pages = getCurrentPages()
    const prevPage = pages[pages.length - 2]
    console.log('上一页实例:', prevPage?.$vm)
    
    // 尝试调用上一页的刷新方法
    if (prevPage && prevPage.$vm) {
      if (typeof prevPage.$vm.reload === 'function') {
        console.log('调用上一页的reload方法')
        await prevPage.$vm.reload()
      } else if (typeof prevPage.$vm.loadCouponTypes === 'function') {
        console.log('调用上一页的loadCouponTypes方法')
        await prevPage.$vm.loadCouponTypes()
      } else {
        console.warn('上一页没有可用的刷新方法')
      }
    }

    setTimeout(() => {
      uni.navigateBack()
    }, 1500)
  } catch (error) {
    // 隐藏加载提示
    uni.hideLoading()
    
    console.error('提交失败:', error)
    uni.showToast({
      title: '创建失败，请重试',
      icon: 'none'
    })
  }
}
</script>

<style lang="scss">
.page-container {
  padding: 20px;
  padding-top: 60px;
}

.floating-back {
  position: fixed;
  top: 15px;
  left: 15px;
  z-index: 100;
  background-color: rgba(255, 255, 255, 0.8);
  border-radius: 50%;
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.form-container {
  background-color: #fff;
  border-radius: 10px;
  padding: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.icon-preview {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-bottom: 20px;
  cursor: pointer;
}

.preview-image {
  width: 80px;
  height: 80px;
  border-radius: 10px;
  margin-bottom: 10px;
  border: 1px solid #eee;
}

.icon-hint {
  font-size: 14px;
  color: #666;
}

.button-group {
  display: flex;
  justify-content: center;
  margin-top: 30px;
}

.save-button {
  width: 100%;
  height: 45px;
  line-height: 45px;
  background-color: #07c160;
  color: #fff;
  border-radius: 5px;
  font-size: 16px;
  font-weight: 500;
}

/* 图标选择器样式 */
.icon-selector {
  background-color: #fff;
  border-radius: 10px 10px 0 0;
  padding: 20px;
}

.icon-selector-title {
  font-size: 16px;
  font-weight: 500;
  margin-bottom: 20px;
  text-align: center;
}

.icon-grid {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
}

.icon-item {
  width: 60px;
  height: 60px;
  margin-bottom: 15px;
  border-radius: 8px;
  overflow: hidden;
  border: 2px solid transparent;
}

.icon-item.active {
  border-color: #07c160;
}

.icon-image {
  width: 100%;
  height: 100%;
}
</style>
