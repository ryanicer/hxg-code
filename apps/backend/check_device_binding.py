"""
检查设备绑定情况
"""
import os
import sys
import django

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hxg_backend.settings')
django.setup()

# 导入必要的模型
from devices.models import Device, DeviceBinding
from users.models import UserParent

def check_device_binding(mac_address=None, user_phone=None, device_id=None, user_id=None, delete_binding=False):
    """检查设备绑定情况
    
    Args:
        mac_address: 设备MAC地址
        user_phone: 用户手机号
        device_id: 设备ID
        user_id: 用户ID
        delete_binding: 是否删除绑定关系
    """
    # 查询条件
    device_filter = {}
    if mac_address:
        device_filter['mac_address'] = mac_address
    if device_id:
        device_filter['id'] = device_id
        
    user_filter = {}
    if user_phone:
        user_filter['phone'] = user_phone
    if user_id:
        user_filter['id'] = user_id
    
    # 查询设备
    if device_filter:
        try:
            devices = Device.objects.filter(**device_filter)
            print(f"找到 {devices.count()} 个设备:")
            for device in devices:
                print(f"  ID: {device.id}")
                print(f"  MAC地址: {device.mac_address}")
                try:
                    print(f"  名称: {device.device_name}")
                except:
                    print(f"  名称: <未设置>")
                print(f"  固件版本: {device.firmware_version}")
                print(f"  创建时间: {device.created_at}")
                print(f"  更新时间: {device.updated_at}")
                print(f"  状态: {device.status}")
                
                # 查询设备绑定
                bindings = DeviceBinding.objects.filter(device=device)
                print(f"  绑定关系: {bindings.count()} 个")
                for binding in bindings:
                    print(f"    绑定ID: {binding.id}")
                    print(f"    用户ID: {binding.user.id}")
                    print(f"    用户手机: {binding.user.phone}")
                    print(f"    绑定时间: {binding.bind_time}")
                    print(f"    创建时间: {binding.created_at}")
                    print(f"    状态: {binding.status} (0=已解绑, 1=绑定中)")
                    
                    # 删除绑定关系
                    if delete_binding:
                        binding.delete()
                        print(f"    已删除绑定关系 ID: {binding.id}")
                print()
        except Exception as e:
            print(f"查询设备时出错: {str(e)}")
    
    # 查询用户
    if user_filter:
        try:
            users = UserParent.objects.filter(**user_filter)
            print(f"找到 {users.count()} 个用户:")
            for user in users:
                print(f"  ID: {user.id}")
                print(f"  手机: {user.phone}")
                print(f"  昵称: {user.nickname}")
                
                # 查询用户绑定的设备
                bindings = DeviceBinding.objects.filter(user=user)
                print(f"  绑定设备: {bindings.count()} 个")
                for binding in bindings:
                    print(f"    绑定ID: {binding.id}")
                    print(f"    设备ID: {binding.device.id}")
                    print(f"    设备MAC: {binding.device.mac_address}")
                    print(f"    绑定时间: {binding.bind_time}")
                    print(f"    创建时间: {binding.created_at}")
                    print(f"    状态: {binding.status} (0=已解绑, 1=绑定中)")
                    
                    # 删除绑定关系
                    if delete_binding:
                        binding.delete()
                        print(f"    已删除绑定关系 ID: {binding.id}")
                print()
        except Exception as e:
            print(f"查询用户时出错: {str(e)}")
    
    # 如果没有指定查询条件，则查询所有设备和绑定关系
    if not device_filter and not user_filter:
        print("查询所有设备和绑定关系:")
        devices = Device.objects.all()
        print(f"共有 {devices.count()} 个设备")
        for device in devices:
            print(f"设备 ID: {device.id}, MAC: {device.mac_address}")
            bindings = DeviceBinding.objects.filter(device=device)
            print(f"  绑定关系: {bindings.count()} 个")
            for binding in bindings:
                print(f"    绑定ID: {binding.id}, 用户ID: {binding.user.id}, 状态: {binding.status}")
        
        bindings = DeviceBinding.objects.all()
        print(f"\n共有 {bindings.count()} 个绑定关系")
        for binding in bindings:
            print(f"绑定 ID: {binding.id}, 设备ID: {binding.device.id}, 用户ID: {binding.user.id}, 状态: {binding.status}")

def remove_device(mac_address=None, device_id=None):
    """删除设备
    
    Args:
        mac_address: 设备MAC地址
        device_id: 设备ID
    """
    device_filter = {}
    if mac_address:
        device_filter['mac_address'] = mac_address
    if device_id:
        device_filter['id'] = device_id
        
    if not device_filter:
        print("错误: 必须指定MAC地址或设备ID")
        return
        
    try:
        devices = Device.objects.filter(**device_filter)
        count = devices.count()
        if count == 0:
            print("未找到设备")
            return
            
        for device in devices:
            print(f"删除设备: ID={device.id}, MAC={device.mac_address}")
            # 先删除绑定关系
            bindings = DeviceBinding.objects.filter(device=device)
            for binding in bindings:
                print(f"  删除绑定关系: ID={binding.id}, 用户ID={binding.user.id}")
                binding.delete()
            # 再删除设备
            device.delete()
            print(f"设备已删除")
        
        print(f"共删除 {count} 个设备")
    except Exception as e:
        print(f"删除设备时出错: {str(e)}")

if __name__ == "__main__":
    if len(sys.argv) == 1:
        # 没有参数，查询所有设备和绑定关系
        check_device_binding()
        sys.exit(0)
    
    if len(sys.argv) < 2:
        print("用法: python check_device_binding.py [--mac MAC地址] [--phone 手机号] [--device-id 设备ID] [--user-id 用户ID] [--delete-binding] [--delete-device]")
        sys.exit(1)
    
    mac_address = None
    user_phone = None
    device_id = None
    user_id = None
    delete_binding = False
    should_delete_device = False
    
    i = 1
    while i < len(sys.argv):
        if sys.argv[i] == "--mac" and i + 1 < len(sys.argv):
            mac_address = sys.argv[i + 1]
            i += 2
        elif sys.argv[i] == "--phone" and i + 1 < len(sys.argv):
            user_phone = sys.argv[i + 1]
            i += 2
        elif sys.argv[i] == "--device-id" and i + 1 < len(sys.argv):
            device_id = int(sys.argv[i + 1])
            i += 2
        elif sys.argv[i] == "--user-id" and i + 1 < len(sys.argv):
            user_id = int(sys.argv[i + 1])
            i += 2
        elif sys.argv[i] == "--delete-binding":
            delete_binding = True
            i += 1
        elif sys.argv[i] == "--delete-device":
            should_delete_device = True
            i += 1
        else:
            # 如果是单个参数，假设是MAC地址
            mac_address = sys.argv[i]
            i += 1
    
    if should_delete_device:
        remove_device(mac_address, device_id)
    else:
        check_device_binding(mac_address, user_phone, device_id, user_id, delete_binding)
