<template>
  <view class="coupons-container">
    <!-- 用户信息区域 -->
    <view class="user-section">
      <view class="user-avatar-large">
        <image 
          v-if="selectedChild?.avatar_url" 
          :src="getFullMediaUrl(selectedChild.avatar_url)" 
          class="avatar-image"
          mode="aspectFill"
        />
        <text v-else class="avatar-placeholder-large">{{ selectedChild?.nickname?.substr(0, 1) || '未' }}</text>
      </view>
      <view class="user-info">
        <text class="user-name">{{ selectedChild ? `${selectedChild.nickname}的卡券` : '未选择孩子' }}</text>
        <view class="points-info">
          <text class="total-points">总积分: {{ pointsStore.account?.available_points || 0 }}</text>
          <view class="switch-button" @tap="showChildSelector">切换 ></view>
        </view>
      </view>
    </view>

    <!-- 卡券列表 -->
    <view class="tabs-section">
      <uni-segmented-control
        :current="activeTab"
        :values="['已兑换', '未兑换']"
        @clickItem="onTabChange"
        class="custom-segmented-control"
      />
      
      <scroll-view 
        scroll-y 
        class="content" 
        refresher-enabled
        :refresher-triggered="refreshing"
        @refresherrefresh="onRefresh"
        @scrolltolower="onLoadMore"
      >
        <!-- 已兑换卡券列表 -->
        <view v-if="activeTab === 0" class="coupon-list">
          <template v-if="redeemedCoupons.length > 0">
            <view 
              v-for="coupon in redeemedCoupons" 
              :key="coupon.id" 
              class="coupon-item"
              @tap="viewCouponUse(coupon)"
            >
              <coupon-card
                :title="coupon.type_name"
                :description="coupon.type_description"
                :icon="getFullMediaUrl(coupon.type_icon)"
                :quantity="coupon.quantity"
                :status="coupon.status"
                :status-text="getStatusText(coupon.status)"
                :bottom-left-text="`兑换时间：${formatDate(coupon.redeem_time)}`"
                :bottom-right-text="getValidityText(coupon)"
              />
            </view>
          </template>
          <uni-empty v-if="!redeemedCoupons.length" 
                    text="暂无已兑换的卡券"
                    src=""
          />
        </view>

        <!-- 未兑换卡券列表 -->
        <view v-else class="coupon-list">
          <template v-if="availableCoupons.length > 0">
            <view 
              v-for="coupon in availableCoupons" 
              :key="coupon.id" 
              class="coupon-item"
              :class="{ 'paused': coupon.status === 2 }"
              @tap="viewCouponRedeem(coupon)"
            >
              <coupon-card
                :title="coupon.name"
                :description="coupon.description"
                :icon="getFullMediaUrl(coupon.icon)"
                :points="coupon.points_required"
                :is-paused="coupon.status === 2"
                :bottom-left-text="`使用条件：${coupon.condition || '无使用条件'}`"
                :bottom-right-text="getValidityText(coupon)"
                :status-text="coupon.status === 2 ? '已暂停' : ''"
              />
            </view>
          </template>
          <uni-empty v-if="!availableCoupons.length" 
                    text="暂无可兑换的卡券"
                    src=""
          />
        </view>
      </scroll-view>
    </view>
  </view>
</template>

<script lang="ts" setup>
import { ref, computed, watch } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { useUserStore } from '@/stores/user'
import { useCouponStore } from '@/stores/coupon'
import { usePointsStore } from '@/stores/points'
import { formatDate } from '@/utils/date'
import { getFullMediaUrl } from '@/utils/media'
import type { CouponType, CouponInstance } from '@/types/coupon'
import CouponCard from '@/components/coupon-card/index.vue'

// Store
const userStore = useUserStore()
const pointsStore = usePointsStore()
const couponStore = useCouponStore()

// 状态
const refreshing = ref(false)
const activeTab = ref(0)
const loading = ref(false)
const lastLoadTime = ref(0)

// 状态优先级（数字越小优先级越高）
const statusPriority: Record<string, number> = {
  'active': 1,    // 使用中
  'ready': 2,     // 待使用
  'paused': 3,    // 已暂停
  'completed': 4, // 已完成
  'expired': 5    // 已过期
}

// 计算属性
const selectedChild = computed(() => userStore.selectedChild)

// 可兑换的卡券列表
const availableCoupons = computed(() => {
  if (!couponStore || !couponStore.couponTypes) return []
  
  const types = couponStore.couponTypes
  console.log('获取可兑换卡券列表，原始数据:', types.length)
  const available = types.filter(c => Number(c.status) === 1)
  console.log('过滤后的可兑换卡券列表:', available.length)
  return available
})

// 已兑换的卡券列表
const redeemedCoupons = computed(() => {
  if (!couponStore || !selectedChild.value?.id) return []
  
  // 从 store 中获取当前儿童的卡券实例列表
  const instances = couponStore.getInstancesByChildId(selectedChild.value.id) || []
  if (!instances.length) return []

  console.log('处理已兑换卡券列表，原始数据:', instances)

  // 过滤掉已完成和已过期的卡券
  const validInstances = instances.filter(instance => 
    !['completed', 'expired'].includes(instance.status)
  )
  console.log('过滤掉已完成和过期卡券后:', validInstances)

  // 按状态优先级排序
  const sortedInstances = [...validInstances].sort((a, b) => {
    const priorityA = statusPriority[a.status] || 999
    const priorityB = statusPriority[b.status] || 999
    return priorityA - priorityB
  })
  console.log('排序后的卡券实例:', sortedInstances)

  // 按卡券类型ID分组并合并数量
  const groupedCoupons = new Map()
  console.log('开始分组处理，实例数量:', sortedInstances.length)

  // 先记录所有卡券类型
  const uniqueTypes = new Set(sortedInstances.map(instance => instance.type))
  console.log('所有卡券类型:', Array.from(uniqueTypes))

  sortedInstances.forEach(instance => {
    const key = instance.type
    const type = couponStore.getTypeById(instance.type)
    
    console.log('处理卡券实例:', {
      id: instance.id,
      type: instance.type,
      type_name: instance.type_name,
      status: instance.status,
      typeInfo: type ? {
        id: type.id,
        name: type.name,
        type: type.type,
        effect_rule: type.effect_rule
      } : '未找到类型信息'
    })
    
    // 即使找不到卡券类型信息，也要显示卡券
    const couponInfo = {
      type_name: type?.name || instance.type_name || `未知卡券(ID:${instance.type})`,
      type_description: type?.description || instance.type_description || '暂无描述',
      type_icon: getFullMediaUrl(type?.icon || instance.type_icon || 'image/coupon/default.png'),
      is_point_effect: type?.effect_rule?.category === 'points'
    }

    if (!groupedCoupons.has(key)) {
      console.log('创建新分组:', {
        type: key,
        info: couponInfo,
        status: instance.status
      })
      
      // 新建一个分组
      groupedCoupons.set(key, {
        ...instance,
        ...couponInfo,
        quantity: 1
      })
    } else {
      const existingCoupon = groupedCoupons.get(key)
      const willIncreaseQuantity = !(instance.status === 'active' && !couponInfo.is_point_effect)
      
      console.log('更新已有分组:', {
        type: key,
        oldQuantity: existingCoupon.quantity,
        oldStatus: existingCoupon.status,
        newStatus: instance.status,
        isPointEffect: couponInfo.is_point_effect,
        willIncreaseQuantity,
        statusPriority: {
          current: statusPriority[instance.status] || 999,
          existing: statusPriority[existingCoupon.status] || 999
        }
      })
      
      // 如果是奖励类卡券且当前卡处于使用中，不增加数量
      if (willIncreaseQuantity) {
        existingCoupon.quantity++
      }
      // 如果当前实例状态优先级更高，更新状态
      if ((statusPriority[instance.status] || 999) < (statusPriority[existingCoupon.status] || 999)) {
        existingCoupon.status = instance.status
        existingCoupon.start_time = instance.start_time
        existingCoupon.end_time = instance.end_time
      }
    }
  })

  const result = Array.from(groupedCoupons.values())
  console.log('分组结果详情:', result.map(item => ({
    type: item.type,
    type_name: item.type_name,
    quantity: item.quantity,
    status: item.status,
    is_point_effect: item.is_point_effect
  })))
  return result
})

// 加载数据
async function loadData(force = false) {
  if (!selectedChild.value?.id) {
    console.log('未选择孩子，跳过加载')
    return
  }

  loading.value = true
  try {
    console.log('开始加载数据，孩子ID:', selectedChild.value.id, '强制刷新:', force)
    
    // 加载积分账户数据
    const accountData = await pointsStore.fetchPointsAccount(force)
    console.log('积分账户数据:', accountData)

    console.log('加载卡券数据')
    // 检查缓存状态
    const { needTypes, typesCount } = couponStore.isTypesCacheValid()
    const { needInstances } = couponStore.isInstancesCacheValid(selectedChild.value.id)
    console.log('缓存状态检查 - 卡券类型:', { needTypes, typesCount }, '卡券实例:', { needInstances })

    // 先加载卡券类型列表
    if (needTypes) {
      console.log('开始加载卡券类型列表')
      try {
        await couponStore.fetchCouponTypes(force)
        console.log('卡券类型列表加载成功')
      } catch (error) {
        console.error('加载卡券类型列表失败:', error)
        uni.showToast({
          title: '加载卡券类型失败',
          icon: 'error'
        })
        return
      }
    } else {
      console.log('使用缓存的卡券类型数据')
    }

    // 再加载卡券实例列表
    if (needInstances) {
      console.log('开始加载卡券实例列表')
      let nextUrl = null
      let totalInstances = 0
      let pageNum = 1
      
      do {
        try {
          const response = await couponStore.fetchCouponInstances(selectedChild.value.id, force, nextUrl)
          console.log('获取卡券实例列表页面:', {
            pageNum,
            count: response.count,
            currentPage: response.results.length,
            totalSoFar: totalInstances + response.results.length,
            hasNext: !!response.next
          })
          
          totalInstances += response.results.length
          nextUrl = response.next
          pageNum++
          
          // 避免无限循环
          if (pageNum > 10) {
            console.error('页数超过10页，可能存在无限循环')
            break
          }
        } catch (error) {
          console.error('加载卡券实例列表失败:', error)
          uni.showToast({
            title: '加载卡券实例失败',
            icon: 'error'
          })
          return
        }
      } while (nextUrl)
      
      console.log('卡券实例加载完成，总数:', totalInstances)
    } else {
      console.log('使用缓存的卡券实例数据')
    }

    // 更新加载时间
    lastLoadTime.value = Date.now()
  } catch (error) {
    console.error('加载数据失败:', error)
    uni.showToast({
      title: '加载失败',
      icon: 'error'
    })
  } finally {
    loading.value = false
  }
}

// 监听选中的孩子变化
watch(selectedChild, async (newChild, oldChild) => {
  if (!newChild || (oldChild && newChild.id === oldChild.id)) {
    console.log('孩子未变化或无效，跳过加载')
    return
  }
  console.log('选中的孩子发生变化，重新加载数据')
  await loadData(true)
})

// 页面显示时加载数据
onShow(async () => {
  console.log('页面显示，检查是否需要刷新数据')
  const now = Date.now()
  const timeSinceLastLoad = now - lastLoadTime.value
  
  // 如果距离上次加载超过1分钟，则刷新数据
  if (timeSinceLastLoad > 60 * 1000) {
    console.log('距离上次加载超过1分钟，刷新数据')
    await loadData(true)
  } else {
    console.log('距离上次加载时间较短，跳过刷新')
  }
})

// 刷新
async function onRefresh() {
  console.log('用户下拉刷新')
  refreshing.value = true
  try {
    await loadData(true)
  } finally {
    refreshing.value = false
  }
}

// 切换标签
function onTabChange(e: any) {
  console.log('切换标签:', e)
  activeTab.value = e.currentIndex
}

// 查看卡券使用页面
function viewCouponUse(coupon: CouponInstance) {
  console.log('查看卡券使用页面:', coupon)
  uni.navigateTo({
    url: `/pages/coupons/use?id=${coupon.id}`
  })
}

// 查看卡券兑换页面
function viewCouponRedeem(coupon: CouponType) {
  console.log('准备兑换卡券:', coupon)
  
  // 检查是否可以兑换
  const { canRedeem, message } = checkCanRedeem(coupon)
  if (!canRedeem) {
    console.log('卡券不可兑换:', message)
    uni.showToast({
      title: message || '无法兑换',
      icon: 'none'
    })
    return
  }

  // 跳转到兑换页面
  console.log('跳转到兑换页面')
  uni.navigateTo({
    url: `/pages/coupons/redeem?id=${coupon.id}`,
    fail: (err) => {
      console.error('跳转到兑换页面失败:', err)
      uni.showToast({
        title: '页面跳转失败',
        icon: 'error'
      })
    }
  })
}

// 获取状态文本
function getStatusText(status: CouponInstance['status']) {
  switch (status) {
    case 'unused': return '待使用'
    case 'active': return '使用中'
    case 'completed': return '已完成'
    case 'expired': return '已过期'
    default: return '未知状态'
  }
}

// 获取有效期文本
function getValidityText(coupon: CouponType | CouponInstance) {
  if ('is_redeem_instance' in coupon && coupon.is_redeem_instance) {
    // 卡券实例
    const instance = coupon as CouponInstance
    if (instance.status === 'unused') {
      return '待使用'
    } else if (instance.status === 'active') {
      return '使用中'
    } else if (instance.status === 'completed') {
      return '已完成'
    } else if (instance.status === 'expired') {
      return '已过期'
    }
  } else {
    // 卡券类型
    const type = coupon as CouponType
    return `${type.points_required}积分`
  }
  return ''
}

// 显示孩子选择器
function showChildSelector() {
  console.log('打开孩子选择器')
  uni.navigateTo({
    url: '/pages/children/selector'
  })
}

// 加载更多
async function onLoadMore() {
  // 如果是已兑换列表，不需要加载更多，因为已经在初始化时加载了所有数据
  if (activeTab.value === 0) {
    console.log('已兑换列表不需要加载更多')
    return
  }

  // 如果正在加载中，不重复加载
  if (loading.value) {
    console.log('正在加载中，跳过加载更多')
    return
  }

  // 检查是否还有更多数据可加载
  const types = couponStore.couponTypes || []
  const available = types.filter(c => Number(c.status) === 1)
  
  console.log('加载更多检查:', {
    total: types.length,
    available: available.length,
    currentPage: Math.ceil(types.length / 10)
  })

  // TODO: 实现分页加载逻辑
  console.log('暂不支持加载更多')
}

// 检查卡券是否可以兑换
function checkCanRedeem(coupon: CouponType): { canRedeem: boolean; message?: string } {
  // 检查卡券状态
  if (coupon.status === 2) {
    return {
      canRedeem: false,
      message: '该卡券已暂停兑换'
    }
  }

  // 检查积分是否足够
  if (pointsStore.account && pointsStore.account.available_points < coupon.points_required) {
    return {
      canRedeem: false,
      message: '积分不足'
    }
  }

  return {
    canRedeem: true
  }
}
</script>

<style scoped lang="scss">
.coupons-container {
  min-height: 100vh;
  background-color: #f0f0f0; // 将页面背景色调整为更适合的浅灰色
  
  .user-section {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 100;
    background-color: #ffffff;
    padding: 40rpx;
    display: flex;
    align-items: center;
  }

  .user-avatar-large {
    width: 160rpx;
    height: 160rpx;
    border-radius: 80rpx;
    overflow: hidden;
    background-color: #4fc08d;
    display: flex;
    justify-content: center;
    align-items: center;
  }

  .avatar-placeholder-large {
    color: #ffffff;
    font-size: 64rpx;
  }

  .avatar-image {
    width: 100%;
    height: 100%;
  }

  .user-info {
    margin-left: 30rpx;
    flex: 1;
  }

  .user-name {
    font-size: 40rpx;
    font-weight: bold;
    color: #333333;
    margin-bottom: 20rpx;
    display: block;
  }

  .points-info {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  .total-points {
    font-size: 28rpx;
    color: #4fc08d;
    font-weight: bold;
  }

  .switch-button {
    display: inline-block;
    background-color: #f0f0f0;
    padding: 10rpx 20rpx;
    border-radius: 10rpx;
    font-size: 28rpx;
    color: #333333;
  }

  .tabs-section {
    position: fixed;
    top: 240rpx;
    left: 0;
    right: 0;
    z-index: 99;
    background-color: #ffffff;
    padding: 20rpx 20rpx 0;
    display: flex;
    flex-direction: column;
  }

  .content {
    margin-top: 100rpx;
    height: calc(100vh - 340rpx);
  }

  .coupon-list {
    padding-bottom: 160rpx;
  }
}

/* 自定义分段器样式 */
.custom-segmented-control {
  --segmented-control-selected-color: #07c160 !important;
  --segmented-control-unselected-color: #07c160 !important;
}

/* 如果上面的方法不生效，可以直接覆盖组件的样式 */
.custom-segmented-control .uni-segmented-control__item {
  color: #07c160 !important;
  border-color: #07c160 !important;
}

.custom-segmented-control .uni-segmented-control__item--current {
  background-color: #07c160 !important;
  color: #fff !important;
}
</style>
