import { request } from '@/utils/request';

/**
 * 获取设备列表
 */
export function getDeviceList() {
  return request.get('/api/devices/');
}

/**
 * 获取设备详情
 * @param deviceId 设备ID
 */
export function getDeviceDetail(deviceId: string | number) {
  return request.get(`/api/devices/${deviceId}/`);
}

/**
 * 获取设备配置
 * @param deviceId 设备ID
 */
export function getDeviceConfig(deviceId: string | number) {
  return request.get(`/api/devices/${deviceId}/config/`);
}

/**
 * 更新设备配置
 * @param deviceId 设备ID
 * @param data 配置数据
 */
export function updateDeviceConfig(deviceId: string | number, data: any) {
  return request.post(`/api/devices/${deviceId}/update_config/`, data);
}

/**
 * 解绑设备
 * @param deviceId 设备ID
 */
export function unbindDevice(deviceId: string | number) {
  return request.post(`/api/devices/${deviceId}/unbind/`);
}

/**
 * 生成二维码配网码
 * @param data WiFi信息
 */
export function generateQRNetworkCode(data: { wifi_ssid: string; wifi_password: string }) {
  // 不需要添加expires_at字段，后端会自动生成
  return request.post('/api/devices/generate_qr_network_code/', data);
}

/**
 * 获取设备热点状态
 * 用于Web配网时获取设备状态
 */
export function getDeviceHotspotStatus(): Promise<any> {
  // 直接使用fetch而不是request，因为这是直接访问设备的本地接口
  return new Promise((resolve, reject) => {
    uni.request({
      url: 'http://192.168.4.1/api/status',
      method: 'GET',
      success: (res) => {
        resolve(res);
      },
      fail: (err) => {
        reject(err);
      }
    });
  });
}

/**
 * 配置设备WiFi
 * 用于Web配网时发送WiFi配置信息
 * @param data WiFi配置信息
 */
export function configureDeviceWifi(data: { ssid: string; password: string; bindingToken?: string }): Promise<any> {
  // 直接使用uni.request访问设备本地 /wifi 接口
  return new Promise((resolve, reject) => {
    uni.request({
      url: 'http://192.168.4.1/wifi',
      method: 'POST',
      header: { 'Content-Type': 'application/json' },
      data,
      success: (res) => {
        resolve(res);
      },
      fail: (err) => {
        reject(err);
      }
    });
  });
}

/**
 * 生成设备绑定令牌
 */
export function generateBindingToken() {
  return request.post('/api/devices/binding-token/generate');
}

/**
 * 检查设备绑定状态
 * @param token 绑定令牌
 */
export function checkBindingStatus(token: string) {
  return request.get('/api/devices/check_binding_status/', { params: { token } });
}
