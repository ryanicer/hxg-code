<template>
  <view class="coupons-container">
    <!-- 卡券列表 -->
    <view class="coupon-list">
      <view 
        v-for="coupon in couponTypes" 
        :key="coupon.id" 
        class="coupon-item"
        @tap="handleEdit(coupon)"
      >
        <coupon-card
          :title="coupon.name"
          :description="coupon.description"
          :icon="getFullMediaUrl(coupon.icon) || '/media/image/coupon/default.png'"
          :points="coupon.points_required"
          :is-paused="coupon.status === 2"
          :status-text="coupon.status === 1 ? '正常' : coupon.status === 2 ? '已暂停' : '已删除'"
          :status="coupon.status"
        />
      </view>

      <!-- 加载状态 -->
      <uni-load-more v-if="loading" status="loading" />
      <uni-empty v-else-if="couponTypes.length === 0" text="暂无卡券类型" src="" />
    </view>
    
    <!-- 悬浮新增按钮 -->
    <view class="floating-button" @tap="handleCreate">
      <text class="icon">+</text>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref, onMounted } from 'vue'
import { getCouponTypes } from '@/api/coupons'
import { getFullMediaUrl } from '@/utils/request'
import CouponCard from '@/components/coupon-card/index.vue'

// 状态
const loading = ref(false)
const couponTypes = ref<any[]>([])

// 加载卡券类型列表
const loadCouponTypes = async () => {
  if (loading.value) return
  
  try {
    loading.value = true
    console.log('开始加载卡券列表')
    // 添加 manage 参数标记来源
    const response = await getCouponTypes({ manage: true })
    console.log('加载卡券列表响应:', response)
    
    // 获取数据，兼容不同的响应格式
    const data = response?.data || response
    const results = Array.isArray(data) ? data : data?.results || []
    
    console.log('解析的结果列表:', results)
    // 按创建时间倒序排序
    couponTypes.value = results.sort((a, b) => 
      new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
    )
    console.log('更新后的卡券列表:', couponTypes.value)
  } catch (err) {
    console.error('加载卡券列表失败:', err)
    uni.showToast({
      title: '加载失败',
      icon: 'error'
    })
  } finally {
    loading.value = false
  }
}

// 返回
const handleBack = () => {
  uni.navigateBack()
}

// 创建新卡券
const handleCreate = () => {
  console.log('创建新卡券')
  uni.navigateTo({ 
    url: '/pages/coupons/manage/create'
  })
}

// 编辑卡券
const handleEdit = (coupon: any) => {
  console.log('编辑卡券:', coupon)
  uni.navigateTo({
    url: `/pages/coupons/manage/edit?id=${coupon.id}`
  })
}

// 在index.vue中添加
const reload = async () => {
  console.log('调用reload方法，刷新卡券列表')
  await loadCouponTypes()
}

// 暴露方法
defineExpose({
  reload,
  loadCouponTypes
})

onMounted(() => {
  loadCouponTypes()
})
</script>

<style lang="scss">
.coupons-container {
  min-height: 100vh;
  background-color: #f0f0f0;
  padding-top: 20px; 
  position: relative; 
}

.coupon-list {
  padding: 16px;
}

.coupon-item {
  margin-bottom: 12px;
}

/* 悬浮按钮样式 */
.floating-button {
  position: fixed;
  left: 50%;
  transform: translateX(-50%);
  bottom: 50rpx;
  width: 100rpx;
  height: 100rpx;
  background-color: #4fc08d;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4rpx 16rpx rgba(0, 0, 0, 0.2);
  z-index: 100;
  
  .icon {
    font-size: 60rpx;
    color: #fff;
    line-height: 1;
    margin-top: -6rpx; 
  }
}
</style>
