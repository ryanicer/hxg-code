from rest_framework import serializers
from django.contrib.auth.hashers import make_password
from core.serializers import BaseModelSerializer
from .models import UserParent, Child, VerificationCode
from .utils.validators import validate_password, validate_phone

class VerificationCodeSerializer(serializers.Serializer):
    """
    验证码序列化器
    """
    phone = serializers.CharField(validators=[validate_phone])


class UserRegisterSerializer(BaseModelSerializer):
    """
    用户注册序列化器
    """
    code = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = UserParent
        fields = ['phone', 'password', 'confirm_password', 'code', 'nickname']
        extra_kwargs = {
            'phone': {'validators': [validate_phone]},
        }

    def validate(self, attrs):
        # 验证两次密码是否一致
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError('两次输入的密码不一致')

        # 验证验证码
        attrs.pop('confirm_password')  # 移除确认密码字段
        verification = VerificationCode.objects.filter(
            phone=attrs['phone'],
            code=attrs['code'],
            is_used=False
        ).first()

        if not verification or not verification.is_valid():
            raise serializers.ValidationError('验证码无效或已过期')

        verification.is_used = True
        verification.save()

        return attrs

    def create(self, validated_data):
        validated_data.pop('code')  # 移除验证码字段
        # 使用 set_password 哈希存储密码
        raw_password = validated_data.pop('password')
        user = UserParent(**validated_data)
        user.set_password(raw_password)
        user.save()
        return user


class UserLoginSerializer(serializers.Serializer):
    """
    用户登录序列化器
    """
    phone = serializers.CharField(validators=[validate_phone])
    password = serializers.CharField()


class ChildSerializer(BaseModelSerializer):
    """
    儿童信息序列化器
    """
    avatar_url = serializers.CharField(required=False, allow_blank=True)
    birthday = serializers.DateField(required=False, allow_null=True)

    class Meta:
        model = Child
        fields = ['id', 'nickname', 'avatar_url', 'gender', 'birthday', 'status']
        read_only_fields = ['id']


class UserProfileSerializer(BaseModelSerializer):
    """
    用户信息序列化器
    """
    avatar_url = serializers.CharField(required=False, allow_blank=True)
    children = serializers.SerializerMethodField()

    class Meta:
        model = UserParent
        fields = ['id', 'phone', 'status', 'nickname', 'avatar_url', 'gender', 'birthday', 'children']
        read_only_fields = ['id', 'phone']

    def get_children(self, obj):
        """获取有效的孩子列表"""
        children = obj.children.filter(status=1)
        return ChildSerializer(children, many=True).data


class ChildCreateSerializer(BaseModelSerializer):
    """
    儿童创建序列化器
    """
    avatar_url = serializers.CharField(required=False, allow_blank=True)
    birthday = serializers.DateField(required=False, allow_null=True)

    class Meta:
        model = Child
        fields = ['id', 'nickname', 'avatar_url', 'gender', 'birthday']
        read_only_fields = ['id']

    def validate_nickname(self, value):
        """
        验证昵称
        """
        if not value:
            raise serializers.ValidationError('昵称不能为空')
        if len(value) > 32:
            raise serializers.ValidationError('昵称长度不能超过32个字符')
        return value

    def validate_gender(self, value):
        """
        验证性别
        """
        if value not in [1, 2]:
            raise serializers.ValidationError('性别只能是男(1)或女(2)')
        return value

    def create(self, validated_data):
        validated_data['parent'] = self.context['request'].user
        return super().create(validated_data)
