<template>
  <view class="coupon-edit">
    <!-- 删除顶部导航栏 -->

    <view class="form-container">
      <uni-forms ref="form" :modelValue="formData" :rules="rules">
        <!-- 图标选择 -->
        <view class="icon-section" @tap="showIconSelector = true">
          <image
            :src="getFullMediaUrl(formData.icon) || '/media/image/coupon/default.png'"
            mode="aspectFill"
            class="icon-preview"
          />
          <text class="icon-hint">点击选择图标</text>
        </view>

        <!-- 表单内容 -->
        <uni-forms-item label="卡券名称" name="name" required>
          <uni-easyinput
            v-model="formData.name"
            placeholder="请输入卡券名称"
            style="white-space: nowrap;"
          />
        </uni-forms-item>

        <uni-forms-item label="所需积分" name="points_required" required>
          <uni-easyinput
            v-model="formData.points_required"
            type="number"
            placeholder="请输入兑换所需积分"
          />
        </uni-forms-item>

        <uni-forms-item label="有效期" name="validity_days" required>
          <uni-easyinput
            v-model="formData.validity_days"
            type="number"
            placeholder="请输入有效期天数"
            suffix="天"
            suffix-style="color: #999;"
          />
        </uni-forms-item>

        <uni-forms-item label="卡券描述" name="description" required>
          <uni-easyinput
            v-model="formData.description"
            type="textarea"
            placeholder="请输入详细的卡券描述，例如：创建一张加速卡，可以让孩子在使用后的24小时内获得双倍积分"
            :maxlength="200"
          />
        </uni-forms-item>

        <!-- 状态开关（仅编辑时显示） -->
        <view v-if="isEdit" class="status-section">
          <view class="status-row">
            <text>暂停使用</text>
            <uni-tag :type="formData.status === 2 ? 'warning' : 'success'" :text="formData.status === 2 ? '已暂停' : '使用中'" />
            <switch
              :checked="formData.status === 1"
              @change="handleStatusChange"
              style="transform: scale(0.8);"
            />
          </view>
        </view>

        <!-- 底部按钮组 -->
        <view class="button-group">
          <!-- 编辑模式下显示删除按钮 -->
          <button v-if="isEdit" class="delete-button" type="warn" @tap="showDeleteConfirm = true">
            删除
          </button>
          <button class="submit-button" type="primary" @tap="handleSubmit">
            {{ isEdit ? '保存' : '创建卡券' }}
          </button>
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

    <!-- 删除确认弹窗 -->
    <uni-popup ref="deletePopup" type="dialog">
      <uni-popup-dialog
        type="error"
        title="删除确认"
        content="确定要删除该卡券类型吗？删除后将无法继续兑换该类型的卡券，但不会影响已兑换卡券的使用。"
        :before-close="true"
        @confirm="handleDelete"
        @close="closeDeletePopup"
      />
    </uni-popup>
    
    
  </view>
</template>

<script lang="ts" setup>
import { ref, computed, onMounted, watch } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { createCouponType, updateCouponType, getCouponTypeDetail } from '@/api/coupons'
import { getFullMediaUrl } from '@/utils/request'

// 路由参数
const id = ref<string | null>(null)
const isEdit = computed(() => id.value !== null)

// 状态
const form = ref<any>(null)
const iconPopup = ref<any>(null)
const deletePopup = ref<any>(null)
const showIconSelector = ref(false)
const showDeleteConfirm = ref(false)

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
  validity_days: '',
  description: '',
  icon: '/media/image/coupon/default.png',
  type: '',
  effect_rule: '',
  status: 1,  // 1: 正常, 2: 暂停
  _originalDescription: ''
})

// 表单校验规则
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
  },
  description: {
    rules: [
      { required: true, errorMessage: '请输入卡券描述' }
    ]
  }
}

// 加载卡券类型详情
const loadCouponType = async () => {
  try {
    if (!id.value) {
      console.error('未找到卡券ID')
      return
    }

    console.log('开始请求卡券详情，ID:', id.value)
    const response = await getCouponTypeDetail(id.value)
    console.log('卡券详情响应:', response)
    
    const data = response?.data || response
    console.log('解析的卡券数据:', data)

    Object.assign(formData.value, {
      name: data.name,
      points_required: data.points_required,
      validity_days: data.validity_days,
      description: data.description,
      icon: data.icon || '/media/image/coupon/default.png',
      type: data.type,
      effect_rule: data.effect_rule,
      status: data.status,
      _originalDescription: data.description
    })
    console.log('更新后的表单数据:', formData.value)
  } catch (error) {
    console.error('加载卡券类型失败:', error)
    uni.showToast({
      title: '加载失败',
      icon: 'error'
    })
  }
}

// 返回
const handleBack = () => {
  uni.navigateBack()
}

// 选择图标
const selectIcon = (icon: string) => {
  formData.value.icon = icon
  showIconSelector.value = false
  console.log('选择图标:', icon)
}

// 切换状态
const handleStatusChange = (e: any) => {
  formData.value.status = e.detail.value ? 1 : 2
  console.log('状态已更新（未提交）:', formData.value.status)
}

// 提交表单
const handleSubmit = async () => {
  try {
    // 表单校验
    const valid = await form.value?.validate()
    if (!valid) return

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

    // 提交数据 - 确保只在编辑模式下调用更新接口
    if (isEdit.value && id.value) {
      await updateCouponType(id.value, submitData)
      
      // 显示成功提示
      uni.showToast({
        title: '保存成功',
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
    } else {
      // 如果不是编辑模式或id无效，提示错误
      uni.showToast({
        title: '无效的编辑操作',
        icon: 'none'
      })
    }
  } catch (error) {
    console.error('提交失败:', error)
    uni.showToast({
      title: '保存失败，请重试',
      icon: 'none'
    })
  }
}

// 删除卡券
const handleDelete = async () => {
  try {
    if (!id.value) return
    
    // 发送完整的数据，但将status设为3表示删除
    await updateCouponType(id.value, {
      name: formData.value.name,
      points_required: parseInt(formData.value.points_required),
      validity_days: parseInt(formData.value.validity_days),
      description: formData.value.description,
      icon: formData.value.icon,
      type: formData.value.type,
      effect_rule: formData.value.effect_rule,
      status: 3  // 3表示删除
    })
    
    uni.showToast({
      title: '已删除',
      icon: 'success'
    })
    
    // 返回上一页并刷新列表
    const pages = getCurrentPages()
    const prevPage = pages[pages.length - 2]
    if (prevPage) {
      prevPage.$vm.loadCouponTypes()
    }
    uni.navigateBack()
  } catch (error) {
    console.error('删除失败:', error)
    uni.showToast({
      title: '删除失败',
      icon: 'error'
    })
  }
}

// 关闭删除确认框
const closeDeletePopup = () => {
  deletePopup.value?.close()
}

// 监听图标选择器显示状态变化
watch(showIconSelector, (newVal) => {
  if (newVal) {
    iconPopup.value?.open();
  } else {
    iconPopup.value?.close();
  }
});

// 监听删除确认框显示状态变化
watch(showDeleteConfirm, (newVal) => {
  if (newVal) {
    deletePopup.value?.open();
  } else {
    deletePopup.value?.close();
  }
});

// 页面生命周期
onLoad((options: any) => {
  console.log('页面加载参数:', options)
  id.value = options.id
  if (id.value) {
    console.log('开始加载卡券类型，ID:', id.value)
    loadCouponType()
  }
})

onMounted(() => {
  console.log('页面已挂载，id:', id.value)
})
</script>

<style lang="scss">
.coupon-edit {
  min-height: 100vh;
  background-color: #f7f8fa;
  padding-top: 20px;
  position: relative;
}

.form-container {
  background-color: #fff;
  border-radius: 8px;
  margin: 20rpx;
  padding: 30rpx;
  box-shadow: 0 2rpx 10rpx rgba(0, 0, 0, 0.05);
}

.icon-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-bottom: 30rpx;
  
  .icon-preview {
    width: 120rpx;
    height: 120rpx;
    border-radius: 8rpx;
    background-color: #f5f5f5;
    margin-bottom: 10rpx;
  }
  
  .icon-hint {
    font-size: 24rpx;
    color: #999;
  }
}

.validity-input {
  display: flex;
  align-items: center;
  
  .validity-unit {
    margin-left: 10rpx;
    color: #666;
  }
}

.status-section {
  margin: 20rpx 0;
  
  .status-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 20rpx 0;
    border-top: 1px solid #f0f0f0;
    border-bottom: 1px solid #f0f0f0;
  }
}

.button-group {
  display: flex;
  margin-top: 40rpx;
  gap: 30rpx;
  
  .delete-button, .submit-button {
    flex: 1;
    height: 80rpx;
    line-height: 80rpx;
    border-radius: 40rpx;
    font-size: 30rpx;
    text-align: center;
  }
  
  .delete-button {
    background-color: #ff4d4f;
    color: #fff;
  }
  
  .submit-button {
    background-color: #07c160;
    color: #fff;
  }
}

.icon-selector {
  background-color: #fff;
  padding: 30rpx;
  
  .icon-selector-title {
    font-size: 32rpx;
    font-weight: bold;
    margin-bottom: 20rpx;
    text-align: center;
  }
  
  .icon-grid {
    display: flex;
    flex-wrap: wrap;
    
    .icon-item {
      width: 20%;
      padding: 20rpx;
      box-sizing: border-box;
      display: flex;
      justify-content: center;
      
      .icon-image {
        width: 80rpx;
        height: 80rpx;
        border-radius: 8rpx;
        border: 2rpx solid transparent;
      }
      
      &.active .icon-image {
        border-color: #007aff;
        background-color: rgba(0, 122, 255, 0.1);
      }
    }
  }
}


</style>
