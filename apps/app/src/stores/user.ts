import { defineStore } from 'pinia'
import type { User, Child } from '@/types'
import * as api from '@/api/user'
import { request } from '@/utils/request'

// 缓存配置接口
interface CacheConfig<T> {
  data: T;
  timestamp: number;
  childId: number | null;
  expireTime: number;
}

// 缓存过期时间（毫秒）
const CACHE_EXPIRE_TIME = 5 * 60 * 1000; // 5分钟

interface UserState {
  user: User | null;
  children: Child[];
  selectedChildId: number | null;
  token: string | null;
  cache: {
    userInfo: CacheConfig<User> | null;
    children: CacheConfig<Child[]> | null;
  };
}

// 全局事件枚举
export enum DataUpdateEvent {
  CHILD_SWITCHED = 'child_switched',
  USER_UPDATED = 'user_updated',
  CHILDREN_UPDATED = 'children_updated'
}

export const useUserStore = defineStore('user', {
  state: (): UserState => ({
    user: null,
    children: [],
    selectedChildId: uni.getStorageSync('selectedChildId') ? Number(uni.getStorageSync('selectedChildId')) : null,
    token: uni.getStorageSync('token') || null,
    cache: {
      userInfo: null,
      children: null
    }
  }),

  getters: {
    isLoggedIn: (state) => {
      const hasToken = !!state.token;
      console.log('检查登录状态:', { hasToken, token: state.token });
      return hasToken;
    },
    selectedChild: (state) => state.children.find(child => child.id === state.selectedChildId),
    currentChild: (state) => state.children.find(child => child.id === state.selectedChildId)
  },

  actions: {
    // 缓存验证方法
    isUserInfoCacheValid(): boolean {
      if (!this.cache.userInfo) return false;
      return (Date.now() - this.cache.userInfo.timestamp) < CACHE_EXPIRE_TIME;
    },

    isChildrenCacheValid(): boolean {
      if (!this.cache.children) return false;
      return (Date.now() - this.cache.children.timestamp) < CACHE_EXPIRE_TIME;
    },

    // 缓存更新方法
    updateUserInfoCache(data: User) {
      this.cache.userInfo = {
        data,
        timestamp: Date.now(),
        childId: this.selectedChildId,
        expireTime: CACHE_EXPIRE_TIME
      };
    },

    updateChildrenCache(data: Child[]) {
      this.cache.children = {
        data,
        timestamp: Date.now(),
        childId: this.selectedChildId,
        expireTime: CACHE_EXPIRE_TIME
      };
    },

    // 缓存刷新方法
    async refreshUserInfo(force = false) {
      console.log('刷新用户信息, force:', force);
      if (!force && this.isUserInfoCacheValid()) {
        console.log('使用缓存的用户信息数据');
        return this.user;
      }

      try {
        const { data } = await request.get('/api/users/profile/me/');
        this.user = data;
        this.updateUserInfoCache(data);
        uni.$emit(DataUpdateEvent.USER_UPDATED, data);
        return data;
      } catch (error) {
        console.error('获取用户信息失败:', error);
        throw error;
      }
    },

    async refreshChildren(force = false) {
      console.log('刷新儿童列表, force:', force);
      if (!force && this.isChildrenCacheValid()) {
        console.log('使用缓存的儿童列表数据');
        return this.children;
      }

      try {
        const { data } = await request.get('/api/users/children/');
        console.log('获取到的孩子列表原始数据:', data);
        
        // 过滤有效的儿童数据
        const validChildren = data.filter((child: any) => child.status === 1 && !child.deleted_at);
        console.log('过滤后的孩子列表:', validChildren);
        
        this.children = validChildren;
        this.updateChildrenCache(validChildren);
        
        // 如果没有选中的孩子但有孩子列表，选择第一个
        if (!this.selectedChildId && validChildren.length > 0) {
          await this.selectChild(validChildren[0]);
        }
        
        uni.$emit(DataUpdateEvent.CHILDREN_UPDATED, validChildren);
        return validChildren;
      } catch (error) {
        console.error('获取儿童列表失败:', error);
        this.children = [];
        throw error;
      }
    },

    async getChildren(force = false) {
      return this.refreshChildren(force)
    },

    // 统一的孩子切换方法
    async selectChild(child: Child) {
      console.log('切换选中的孩子:', child);
      
      // 更新选中的孩子
      this.selectedChildId = child.id;
      uni.setStorageSync('selectedChildId', child.id);
      
      // 触发全局事件
      uni.$emit(DataUpdateEvent.CHILD_SWITCHED, child.id);
    },

    // 登录相关方法
    async login(phone: string, password: string) {
      try {
        const { data } = await request.post('/api/users/auth/login/', {
          phone,
          password
        });
        
        // 保存token
        uni.setStorageSync('token', data.access);
        uni.setStorageSync('refresh_token', data.refresh);
        this.token = data.access;
        
        // 保存用户信息
        this.user = data.user
        uni.setStorageSync('userInfo', JSON.stringify(data.user))
        
        // 过滤有效的儿童数据
        const validChildren = (data.user.children || []).filter((child: any) => child.status === 1 && !child.deleted_at);
        console.log('登录后过滤的有效孩子列表:', validChildren);
        this.children = validChildren;
        
        // 如果没有选中的孩子，默认选择第一个
        if (!this.selectedChildId && validChildren.length > 0) {
          await this.selectChild(validChildren[0]);
        }
        
        return data;
      } catch (error) {
        console.error('登录失败:', error);
        throw error;
      }
    },
    
    logout() {
      // 清除所有状态和存储
      this.user = null;
      this.children = [];
      this.selectedChildId = null;
      this.token = null;
      this.cache = {
        userInfo: null,
        children: null
      };
      
      uni.removeStorageSync('token');
      uni.removeStorageSync('refresh_token');
      uni.removeStorageSync('userInfo');
      uni.removeStorageSync('selectedChildId');
      
      console.log('已清除所有登录状态和存储');
      
      // 跳转到登录页
      uni.reLaunch({
        url: '/pages/login/index'
      });
    },

    async register(params: {
      phone: string;
      password: string;
      nickname: string;
      verification_code: string;
    }) {
      const { data } = await api.register(params);
      this.token = data.access;
      this.user = data.user;
      this.updateUserInfoCache(data.user);
      uni.setStorageSync('token', data.access);
      uni.setStorageSync('refresh_token', data.refresh);
    },

    // 用户信息更新方法
    async updateUserInfo(data: Partial<User>) {
      try {
        await request.post('/api/users/profile/update_profile/', data);
        // 强制刷新用户信息
        await this.refreshUserInfo(true);
        return true;
      } catch (error) {
        console.error('更新用户信息失败:', error);
        throw error;
      }
    },

    async updateChildInfo(childId: number, childInfo: Partial<Child>) {
      const { data } = await api.updateChild(childId, childInfo);
      const index = this.children.findIndex(child => child.id === childId);
      if (index !== -1) {
        this.children[index] = data;
        this.updateChildrenCache(this.children);
        uni.$emit(DataUpdateEvent.CHILDREN_UPDATED, this.children);
      }
    },

    async updatePassword(oldPassword: string, newPassword: string) {
      await api.updatePassword(oldPassword, newPassword);
    },

    async deleteChild(childId: number) {
      try {
        console.log('Store: 开始删除孩子，ID:', childId);
        
        const response = await request.delete(`/api/users/children/${childId}/`);
        console.log('Store: 服务器响应:', response);
        
        if (response.statusCode === 200 || response.statusCode === 204) {
          console.log('Store: 服务器删除请求成功');
          
          // 从列表中移除该孩子
          this.children = this.children.filter(child => child.id !== childId);
          this.updateChildrenCache(this.children);
          
          // 如果删除的是当前选中的孩子
          if (this.selectedChildId === childId) {
            console.log('Store: 删除的是当前选中的孩子');
            
            // 如果还有其他孩子，选择第一个
            if (this.children.length > 0) {
              await this.selectChild(this.children[0]);
            } else {
              this.selectedChildId = null;
              uni.removeStorageSync('selectedChildId');
            }
          }
          
          uni.$emit(DataUpdateEvent.CHILDREN_UPDATED, this.children);
          return true;
        }
        throw new Error('删除失败');
      } catch (error) {
        console.error('Store: 删除孩子失败:', error);
        throw error;
      }
    },

    async createChild(childInfo: Partial<Child>) {
      const { data } = await api.addChild(childInfo);
      this.children.push(data);
      this.updateChildrenCache(this.children);
      
      // 如果是第一个孩子，自动选中
      if (this.children.length === 1) {
        await this.selectChild(data);
      }
      
      uni.$emit(DataUpdateEvent.CHILDREN_UPDATED, this.children);
      return data;
    },

    async updateChild(childId: number, childInfo: Partial<Child>) {
      const { data } = await api.updateChild(childId, childInfo);
      const index = this.children.findIndex(child => child.id === childId);
      if (index !== -1) {
        this.children[index] = data;
        this.updateChildrenCache(this.children);
        uni.$emit(DataUpdateEvent.CHILDREN_UPDATED, this.children);
      }
      return data;
    }
  }
});
