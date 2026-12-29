<template>
  <view class="uni-empty">
    <view class="uni-empty__image">
      <image :src="src" mode="aspectFit" />
    </view>
    <view class="uni-empty__text">{{ text }}</view>
  </view>
</template>

<script>
export default {
  name: 'UniEmpty',
  props: {
    text: {
      type: String,
      default: '暂无数据'
    },
    src: {
      type: String,
      default: '/static/images/empty.png'
    }
  }
}
</script>

<style lang="scss">
.uni-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 30px 0;
  
  &__image {
    width: 100px;
    height: 100px;
    margin-bottom: 10px;
    
    image {
      width: 100%;
      height: 100%;
    }
  }
  
  &__text {
    font-size: 14px;
    color: #999;
  }
}
</style>
