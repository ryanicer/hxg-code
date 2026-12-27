from django.contrib import admin
from .models import Device, DeviceConfig, DeviceBinding, DeviceBindingToken, DeviceLog

# Register your models here.

@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ('id', 'mac_address', 'device_name', 'status', 'network_mode', 'last_online_time', 'created_at')
    list_filter = ('status', 'network_mode', 'is_deleted')
    search_fields = ('mac_address', 'device_name')
    date_hierarchy = 'created_at'


@admin.register(DeviceConfig)
class DeviceConfigAdmin(admin.ModelAdmin):
    list_display = ('id', 'device', 'resolution', 'capture_interval', 'sleep_time', 'log_enabled', 'auto_upgrade')
    list_filter = ('log_enabled', 'auto_upgrade', 'is_deleted')
    search_fields = ('device__mac_address', 'device__device_name')


@admin.register(DeviceBinding)
class DeviceBindingAdmin(admin.ModelAdmin):
    list_display = ('id', 'device', 'user', 'bind_time', 'unbind_time', 'status', 'binding_method')
    list_filter = ('status', 'binding_method', 'is_deleted')
    search_fields = ('device__mac_address', 'user__phone')
    date_hierarchy = 'bind_time'


@admin.register(DeviceBindingToken)
class DeviceBindingTokenAdmin(admin.ModelAdmin):
    list_display = ('id', 'token', 'user', 'expires_at', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('token', 'user__phone')
    date_hierarchy = 'created_at'
    readonly_fields = ('token',)


@admin.register(DeviceLog)
class DeviceLogAdmin(admin.ModelAdmin):
    # 在列表中显示设备、操作类型、操作结果、创建时间以及日志详情，方便快速定位问题
    list_display = ('id', 'device', 'operation_type', 'operation_result', 'created_at', 'detail')
    list_filter = ('operation_type', 'operation_result', 'is_deleted')
    search_fields = ('device__mac_address', 'detail')
    date_hierarchy = 'created_at'
