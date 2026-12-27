from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import viewsets, serializers
from django.contrib.auth.hashers import make_password
from rest_framework_simplejwt.tokens import RefreshToken
from django.conf import settings
from django.db import transaction
from core.views import BaseViewSet
from core.logging_utils import mask_phone
from .models import UserParent, Child, VerificationCode
from .serializers import (
    UserRegisterSerializer,
    UserLoginSerializer,
    UserProfileSerializer,
    ChildSerializer,
    ChildCreateSerializer,
    VerificationCodeSerializer
)
import logging
import os

# 配置日志（统一使用 settings.LOG_DIR，目录由 settings 启动时自动创建）
log_dir = settings.LOG_DIR
os.makedirs(log_dir, exist_ok=True)

logger = logging.getLogger('verification_codes')
logger.setLevel(logging.INFO)
handler = logging.FileHandler(os.path.join(str(log_dir), 'verification_codes.log'), encoding='utf-8')
handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
logger.addHandler(handler)


def get_tokens_for_user(user):
    """
    获取用户的JWT token
    """
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


class AuthViewSet(BaseViewSet):
    """
    认证相关视图集
    """
    permission_classes = [AllowAny]
    serializer_class = UserRegisterSerializer
    queryset = UserParent.objects.all()

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def change_password(self, request):
        """
        修改密码
        """
        user = request.user
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')

        # 验证参数
        if not old_password or not new_password:
            return Response(
                {'error': '原密码和新密码不能为空'}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # 验证原密码（使用哈希校验）
        if not user.check_password(old_password):
            return Response(
                {'error': '原密码错误'}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # 验证新密码
        if len(new_password) < 6:
            return Response(
                {'error': '新密码长度不能小于6位'}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # 更新密码（哈希存储）
        user.set_password(new_password)
        user.save()

        return Response({'message': '密码修改成功'})

    @action(detail=False, methods=['post'])
    def send_code(self, request):
        """
        发送验证码
        """
        serializer = VerificationCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data['phone']
        
        try:
            verification = VerificationCode.generate_code(phone)
            # 仅记录脱敏手机号与验证码长度，不写入验证码明文
            logger.info("验证码已发送到 %s（验证码内容已脱敏，长度=%s）", mask_phone(phone), len(str(verification.code)))
            return Response({'message': '验证码已发送'})
        except Exception as e:
            return Response({'error': str(e)}, status=400)

    @action(detail=False, methods=['post'])
    def register(self, request):
        """
        用户注册
        """
        if 'code' not in request.data:
            return Response({'error': '验证码不能为空'}, status=status.HTTP_400_BAD_REQUEST)
            
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except serializers.ValidationError as e:
            return Response({'error': e.detail}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            with transaction.atomic():
                user = serializer.save()
                # 生成token
                tokens = get_tokens_for_user(user)
                response_data = {
                    'user': UserProfileSerializer(user).data,
                    **tokens
                }
                return Response(response_data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def login(self, request):
        """
        用户登录
        """
        serializer = UserLoginSerializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except Exception as e:
            err = getattr(e, 'detail', str(e))
            return Response({'error': err}, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取用户
        user = UserParent.objects.filter(
            phone=serializer.validated_data['phone'],
            status=1  # 只允许状态正常的用户登录
        ).first()
        
        if not user or not user.check_password(serializer.validated_data['password']):
            return Response(
                {'error': '手机号或密码错误'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # 生成JWT token
        tokens = get_tokens_for_user(user)
        
        response_data = {
            'user': UserProfileSerializer(user).data,
            **tokens
        }
        return Response(response_data)


class UserProfileViewSet(BaseViewSet):
    """
    用户信息视图集
    """
    permission_classes = [IsAuthenticated]
    serializer_class = UserProfileSerializer
    queryset = UserParent.objects.all()

    def get_object(self):
        return self.request.user

    @action(detail=False, methods=['get'])
    def me(self, request):
        """
        获取当前用户信息
        """
        return Response(self.get_serializer(request.user).data)

    @action(detail=False, methods=['post'])
    def update_profile(self, request):
        """
        更新当前用户信息
        """
        try:
            serializer = self.get_serializer(request.user, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response({
                'success': True,
                'data': serializer.data,
                'message': '更新成功'
            })
        except serializers.ValidationError as e:
            return Response({
                'success': False,
                'error': e.detail
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def avatar(self, request):
        """
        上传用户头像
        """
        if 'avatar' not in request.FILES:
            return Response({'error': '未找到头像文件'}, status=400)
        
        file = request.FILES['avatar']
        # 验证文件类型
        if not file.content_type.startswith('image/'):
            return Response({'error': '文件类型必须是图片'}, status=400)
            
        # 应用层上传大小上限
        if file.size > settings.UPLOAD_MAX_BYTES:
            return Response(
                {'error': f'文件大小超过上传上限（{settings.UPLOAD_MAX_BYTES} 字节）'},
                status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
            )
            
        # 验证文件大小（限制为2MB）
        if file.size > 2 * 1024 * 1024:
            return Response({'error': '图片大小不能超过2MB'}, status=400)
            
        # TODO: 处理文件上传到云存储
        # 这里暂时保存到本地 media 目录
        import os
        
        # 确保 media/avatars 目录存在
        avatar_dir = os.path.join(settings.MEDIA_ROOT, 'avatars')
        os.makedirs(avatar_dir, exist_ok=True)
        
        # 生成文件名
        file_ext = os.path.splitext(file.name)[1]
        filename = f'avatar_{self.request.user.id}{file_ext}'
        filepath = os.path.join(avatar_dir, filename)
        
        # 保存文件
        with open(filepath, 'wb+') as destination:
            for chunk in file.chunks():
                destination.write(chunk)
                
        # 更新用户头像URL
        relative_url = f'avatars/{filename}'
        user = self.get_object()
        user.avatar_url = relative_url
        user.save()
        
        return Response({
            'data': {
                'url': relative_url
            },
            'message': '头像上传成功'
        })


class ChildViewSet(BaseViewSet):
    """
    儿童信息视图集
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ChildSerializer
    queryset = Child.objects.all()

    def get_queryset(self):
        """
        只返回当前用户的有效孩子（未删除且状态正常）
        """
        return self.queryset.filter(
            parent=self.request.user,
            status=1
        )

    def get_serializer_class(self):
        """
        根据不同的操作返回不同的序列化器
        """
        if self.action == 'create':
            return ChildCreateSerializer
        return self.serializer_class

    def create(self, request, *args, **kwargs):
        """
        创建孩子
        """
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
            child = serializer.save(parent=request.user)
            return Response(
                self.get_serializer(child).data,
                status=status.HTTP_201_CREATED
            )
        except serializers.ValidationError as e:
            # 获取第一个错误信息
            if isinstance(e.detail, dict):
                for field, errors in e.detail.items():
                    if errors:
                        return Response(
                            {'error': f'{field}: {errors[0]}'}, 
                            status=status.HTTP_400_BAD_REQUEST
                        )
            return Response(
                {'error': '数据验证失败'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'])
    def upload_avatar(self, request):
        """
        上传孩子头像
        """
        if 'avatar' not in request.FILES:
            return Response(
                {'error': '请上传头像文件'}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        avatar_file = request.FILES['avatar']
        
        # 验证文件类型
        allowed_types = ['image/jpeg', 'image/png', 'image/gif']
        if avatar_file.content_type not in allowed_types:
            return Response(
                {'error': '只支持 JPG、PNG、GIF 格式的图片'}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # 应用层上传大小上限
        if avatar_file.size > settings.UPLOAD_MAX_BYTES:
            return Response(
                {'error': f'文件大小超过上传上限（{settings.UPLOAD_MAX_BYTES} 字节）'},
                status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
            )

        # 验证文件大小（限制为 5MB）
        if avatar_file.size > 5 * 1024 * 1024:
            return Response(
                {'error': '图片大小不能超过 5MB'}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # 生成文件名
        import uuid
        import os
        file_extension = os.path.splitext(avatar_file.name)[1]
        filename = f'avatars/child_{uuid.uuid4().hex[:8]}{file_extension}'

        # 保存文件
        
        media_root = settings.MEDIA_ROOT
        if not os.path.exists(os.path.join(media_root, 'avatars')):
            os.makedirs(os.path.join(media_root, 'avatars'))

        filepath = os.path.join(media_root, filename)
        with open(filepath, 'wb+') as destination:
            for chunk in avatar_file.chunks():
                destination.write(chunk)

        return Response({
            'url': filename
        })
