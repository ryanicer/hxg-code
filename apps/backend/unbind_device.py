"""
解绑设备脚本 - 用于解绑指定用户的设备
"""
import os
import sys
import django
from django.utils import timezone

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hxg_backend.settings')
django.setup()

# 导入必要的模型
from devices.models import Device, DeviceBinding, DeviceLog
from users.models.user import UserParent

def unbind_device(user_id=None, device_id=None, mac_address=None):
    """
    解绑设备
    
    Args:
        user_id: 用户ID，如果为None则不按用户筛选
        device_id: 设备ID，如果为None则不按设备ID筛选
        mac_address: 设备MAC地址，如果为None则不按MAC地址筛选
        
    Returns:
        int: 解绑的设备数量
    """
    # 构建查询条件
    binding_filters = {}
    if user_id:
        try:
            user = UserParent.objects.get(id=user_id)
            binding_filters['user'] = user
        except UserParent.DoesNotExist:
            print(f"用户不存在: ID={user_id}")
            return 0
    
    device_filters = {}
    if device_id:
        device_filters['id'] = device_id
    if mac_address:
        device_filters['mac_address'] = mac_address
    
    # 获取设备对象
    if device_filters:
        try:
            device = Device.objects.get(**device_filters)
            binding_filters['device'] = device
        except Device.DoesNotExist:
            print(f"设备不存在: {device_filters}")
            return 0
    
    # 获取需要解绑的绑定关系
    bindings = DeviceBinding.objects.filter(
        **binding_filters,
        status__in=[1, 2]  # 只处理状态为1（绑定中）或2（已解绑）的记录
    )
    
    if not bindings.exists():
        print("未找到符合条件的绑定关系")
        return 0
    
    # 打印找到的绑定关系
    print(f"找到 {bindings.count()} 个绑定关系:")
    for binding in bindings:
        print(f"  绑定ID: {binding.id}, 设备ID: {binding.device.id}, MAC: {binding.device.mac_address}, 用户ID: {binding.user.id}, 状态: {binding.status}")
    
    # 确认是否解绑
    confirm = input("是否确认解绑这些设备? (y/n): ")
    if confirm.lower() != 'y':
        print("操作已取消")
        return 0
    
    # 执行解绑操作
    unbind_count = 0
    for binding in bindings:
        try:
            if binding.status == 1:  # 只更新状态为1（绑定中）的记录
                # 记录设备解绑日志
                DeviceLog.objects.create(
                    device=binding.device,
                    operation_type=5,  # 解绑操作
                    operation_result=1,  # 成功
                    detail=f"设备解绑: 用户ID={binding.user.id}, 绑定ID={binding.id}"
                )
                
                binding.status = 2  # 设置为已解绑
                binding.unbind_time = timezone.now()
                binding.save()
                print(f"设备解绑成功: 绑定ID={binding.id}, 设备ID={binding.device.id}, MAC={binding.device.mac_address}, 用户ID={binding.user.id}")
                unbind_count += 1
            else:
                print(f"跳过已解绑的记录: 绑定ID={binding.id}")
        except Exception as e:
            print(f"解绑失败: 绑定ID={binding.id}, 错误={str(e)}")
            continue
    
    return unbind_count

if __name__ == "__main__":
    # 解析命令行参数
    user_id = None
    device_id = None
    mac_address = None
    
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            if arg.startswith("--user="):
                user_id = int(arg.split("=")[1])
            elif arg.startswith("--device="):
                device_id = int(arg.split("=")[1])
            elif arg.startswith("--mac="):
                mac_address = arg.split("=")[1]
    
    # 如果没有提供任何参数，提示用户输入
    if not any([user_id, device_id, mac_address]):
        print("请提供至少一个筛选条件:")
        user_input = input("用户ID (留空跳过): ")
        if user_input:
            user_id = int(user_input)
        
        device_input = input("设备ID (留空跳过): ")
        if device_input:
            device_id = int(device_input)
        
        mac_input = input("设备MAC地址 (留空跳过): ")
        if mac_input:
            mac_address = mac_input
    
    # 执行解绑操作
    unbind_count = unbind_device(user_id, device_id, mac_address)
    
    if unbind_count > 0:
        print(f"成功解绑 {unbind_count} 个设备")
    else:
        print("未解绑任何设备")
