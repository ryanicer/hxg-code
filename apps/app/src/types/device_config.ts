/**
 * 设备配网相关类型定义
 */

// 设备状态响应DTO
export interface DeviceStatusResponseDTO {
  macAddress: string;        // 设备MAC地址
  firmwareVersion: string;   // 固件版本号
  status: string;            // 设备状态
  wifiConnected: boolean;    // WiFi连接状态
  videoEnabled: boolean;     // 视频功能是否启用
}

// 设备配置请求DTO
export interface DeviceConfigRequestDTO {
  ssid: string;              // WiFi SSID
  password: string;          // WiFi密码
  bindingToken?: string;     // 绑定令牌（可选）
}

// 设备配置响应DTO
export interface DeviceConfigResponseDTO {
  success: boolean;          // 是否成功
  message: string;           // 消息
  bindingToken?: string;     // 绑定令牌（成功时返回）
}

// 设备注册请求DTO
export interface DeviceRegisterRequestDTO {
  macAddress: string;        // 设备MAC地址
  firmwareVersion: string;   // 固件版本号
  deviceName?: string;       // 设备名称（可选）
  bindingToken: string;      // 绑定令牌
}

// 设备注册响应DTO
export interface DeviceRegisterResponseDTO {
  apiKey: string;            // API密钥
  deviceId: number;          // 设备ID
  config: any;               // 设备初始配置
}
