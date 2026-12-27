from django.core.management.base import BaseCommand
from devices.services import DeviceHeartbeatService


class Command(BaseCommand):
    help = '检查设备心跳，将超时未收到心跳的设备标记为离线'

    def handle(self, *args, **options):
        DeviceHeartbeatService.check_device_status()
        self.stdout.write(self.style.SUCCESS('设备状态检查完成'))
