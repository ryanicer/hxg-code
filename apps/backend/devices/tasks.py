from celery import shared_task
from .services import DeviceHeartbeatService


@shared_task
def check_device_status():
    """定期检查设备状态，将超时未收到心跳的设备标记为离线"""
    DeviceHeartbeatService.check_device_status()
