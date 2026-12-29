<template>
  <picker
    mode="multiSelector"
    :range="[hours, minutes]"
    :value="[selectedHourIndex, selectedMinuteIndex]"
    @change="handleChange"
    @columnchange="handleColumnChange"
  >
    <view class="time-picker">
      <text>{{ formatTime }}</text>
    </view>
  </picker>
</template>

<script lang="ts" setup>
import { ref, computed, watch } from 'vue'

const props = defineProps<{
  modelValue: string // HH:mm 格式
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void
}>()

// 生成小时选项（5-23）
const hours = Array.from({ length: 19 }, (_, i) => `${i + 5}`.padStart(2, '0'))

// 生成分钟选项（0, 15, 30, 45）
const minutes = ['00', '15', '30', '45']

// 当前选中的索引
const selectedHourIndex = ref(0)
const selectedMinuteIndex = ref(0)

// 格式化显示的时间
const formatTime = computed(() => {
  const hour = hours[selectedHourIndex.value]
  const minute = minutes[selectedMinuteIndex.value]
  return `${hour}:${minute}`
})

// 初始化选中的索引
const initIndexes = () => {
  if (!props.modelValue) return
  
  const [hour, minute] = props.modelValue.split(':')
  const hourNum = parseInt(hour)
  const minuteNum = parseInt(minute)
  
  // 确保小时在有效范围内
  if (hourNum >= 5 && hourNum <= 23) {
    selectedHourIndex.value = hourNum - 5 // 因为从5点开始
  }
  
  // 找到最接近的15分钟间隔
  const minuteIntervals = [0, 15, 30, 45]
  const closestMinute = minuteIntervals.reduce((prev, curr) => {
    return Math.abs(curr - minuteNum) < Math.abs(prev - minuteNum) ? curr : prev
  })
  selectedMinuteIndex.value = minuteIntervals.indexOf(closestMinute)
}

// 监听 modelValue 的变化
watch(() => props.modelValue, () => {
  initIndexes()
}, { immediate: true })

// 处理选择器变化
const handleChange = (e: any) => {
  const [hourIndex, minuteIndex] = e.detail.value
  const hour = hours[hourIndex]
  const minute = minutes[minuteIndex]
  emit('update:modelValue', `${hour}:${minute}`)
}

// 处理单列变化
const handleColumnChange = (e: any) => {
  const { column, value } = e.detail
  if (column === 0) {
    selectedHourIndex.value = value
  } else {
    selectedMinuteIndex.value = value
  }
}
</script>

<style>
.time-picker {
  display: inline-block;
  padding: 8rpx 16rpx;
  border: 1px solid #ddd;
  border-radius: 4rpx;
  min-width: 120rpx;
  text-align: center;
}
</style>
