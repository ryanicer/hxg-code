<script setup lang="ts">
import { onLaunch, onShow, onHide } from "@dcloudio/uni-app";
import { useUserStore } from '@/stores/user';

// 标记是否是首次启动
let isInitialLaunch = true;

onLaunch(() => {
  console.log("App Launch");
  isInitialLaunch = true;
  
  // 清除可能存在的过期token
  const token = uni.getStorageSync('token');
  if (token) {
    console.log("发现本地存储的token，检查是否有效");
    
    // 这里可以添加token有效性检查的逻辑
    // 如果确定token无效，可以清除它
    // 现在我们假设如果有token，就是有效的
  } else {
    console.log("本地没有存储token，用户未登录");
  }
});

onShow(() => {
  console.log("App Show");
  
  // 如果是首次启动，不执行获取孩子的逻辑
  if (isInitialLaunch) {
    console.log("首次启动，跳过获取孩子列表");
    isInitialLaunch = false;
    return;
  }
  
  // 在页面显示时检查登录状态，而不是在应用启动时
  // 这样可以确保在登录页面不会发送获取孩子的请求
  const userStore = useUserStore();
  const currentRoute = getCurrentPages();
  const currentPage = currentRoute[currentRoute.length - 1]?.route || '';
  
  console.log("当前页面:", currentPage);
  
  // 只有在非登录页面且用户已登录的情况下，才获取孩子列表
  if (userStore.isLoggedIn && currentPage && !currentPage.includes('login')) {
    console.log("用户已登录且不在登录页面，获取孩子列表");
    
    // 检查是否已经有孩子列表
    if (userStore.children.length === 0) {
      userStore.getChildren().then(() => {
        userStore.restoreSelectedChild();
        console.log("已恢复选中的孩子:", userStore.currentChild);
      }).catch(error => {
        console.error("恢复选中孩子失败:", error);
        
        // 如果获取孩子列表失败，可能是token过期，清除登录状态
        if (error.statusCode === 401) {
          console.log("token可能已过期，清除登录状态");
          userStore.logout();
        }
      });
    } else {
      console.log("已有孩子列表，不重复获取");
    }
  } else {
    console.log("用户未登录或在登录页面，不获取孩子列表");
  }
});

onHide(() => {
  console.log("App Hide");
});
</script>
<style></style>
