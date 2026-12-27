from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.decorators import action
from django.conf import settings
from django.utils import timezone
import os
import uuid

from .models import Feedback, FeedbackImage
from .serializers import FeedbackSerializer, FeedbackImageSerializer

class FeedbackViewSet(viewsets.ModelViewSet):
    queryset = Feedback.objects.filter(deleted_at__isnull=True)
    serializer_class = FeedbackSerializer
    parser_classes = (MultiPartParser, FormParser, JSONParser)

    def create(self, request, *args, **kwargs):
        # 添加日志记录请求信息
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Feedback create request headers: {request.headers}")
        logger.info(f"Feedback create request content type: {request.content_type}")
        logger.info(f"Feedback create request data: {request.data}")
        logger.info(f"Feedback create request FILES: {request.FILES}")
        
        # 处理图片上传
        images = request.FILES.getlist('images')
        for image in images:
            if image.size > settings.UPLOAD_MAX_BYTES:
                return Response(
                    {'error': f'文件大小超过上传上限（{settings.UPLOAD_MAX_BYTES} 字节）'},
                    status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
                )

        # 创建反馈
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        feedback = serializer.save()

        for image in images:
            # 生成唯一文件名
            ext = os.path.splitext(image.name)[1]
            filename = f'feedback_{uuid.uuid4().hex}{ext}'
            
            # 确保目录存在
            upload_dir = os.path.join(settings.MEDIA_ROOT, 'feedback')
            os.makedirs(upload_dir, exist_ok=True)
            
            # 保存文件
            file_path = os.path.join(upload_dir, filename)
            with open(file_path, 'wb+') as f:
                for chunk in image.chunks():
                    f.write(chunk)
            
            # 创建图片记录
            image_url = f'media/feedback/{filename}'
            FeedbackImage.objects.create(
                feedback=feedback,
                image_url=image_url
            )

        # 返回完整的反馈信息
        serializer = self.get_serializer(feedback)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_destroy(self, instance):
        instance.deleted_at = timezone.now()
        instance.save()