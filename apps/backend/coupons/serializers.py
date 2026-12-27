from rest_framework import serializers
from .models import CouponType, CouponInstance
from django.utils import timezone
from datetime import timedelta
import json
import logging

# 获取日志记录器
logger = logging.getLogger('coupons')


class CouponTypeSerializer(serializers.ModelSerializer):
    """卡券类型序列化器"""
    is_deleted = serializers.SerializerMethodField()  # 添加前端需要的字段
    child_id = serializers.SerializerMethodField()
    redeem_time = serializers.SerializerMethodField()
    is_redeem_instance = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()  # 处理描述中的积分信息
    
    class Meta:
        model = CouponType
        fields = ['id', 'name', 'description', 'type', 'points_required',
                 'effect_rule', 'validity_days', 'status', 'created_at', 'icon',
                 'is_deleted', 'child_id', 'redeem_time', 'is_redeem_instance']
        read_only_fields = ['id', 'created_at']

    def validate(self, data):
        """验证数据"""
        # 验证必填字段
        if 'points_required' not in data:
            raise serializers.ValidationError('points_required 字段必须存在')
            
        # 只有在创建或更新操作时才分析规则
        request = self.context.get('request')
        if not request or request.method == 'GET':
            return data
            
        # 使用 AI 服务分析卡券描述
        from ai.services import get_llm_service
        
        try:
            # 如果 description 不在 data 中，尝试从 initial_data 获取
            description = data.get('description') or self.initial_data.get('description')
            if not description:
                raise serializers.ValidationError('description 字段必须存在')
                
            # 如果是更新操作，检查描述是否变化
            if self.instance and hasattr(self.instance, 'description'):
                old_description = self.instance.description
                if description == old_description:
                    logger.info(f"序列化器中检测到描述未变更，跳过LLM解析")
                    # 如果描述没有变化，保留原有的type和effect_rule
                    if hasattr(self.instance, 'type') and 'type' not in data:
                        data['type'] = self.instance.type
                    if hasattr(self.instance, 'effect_rule') and 'effect_rule' not in data:
                        data['effect_rule'] = self.instance.effect_rule
                    return data
            
            service = get_llm_service()
            logger.info(f"序列化器中开始分析规则，description: {description}")
            rule_data = service.analyze_rule(description)  # 使用新的analyze_rule方法
            logger.info(f"规则分析结果: {rule_data}")
            
            # 验证规则数据
            if not isinstance(rule_data, dict):
                raise serializers.ValidationError('规则解析失败：返回数据格式错误')
                
            # 根据规则类型设置卡券类型
            if rule_data['category'] == 'points':
                data['type'] = 'point_effect'  # 积分类规则
            else:
                data['type'] = 'reward'  # 奖励类规则
                
            # 将规则数据保存到 effect_rule 字段
            data['effect_rule'] = json.dumps(rule_data, ensure_ascii=False)
            # 保存description字段
            data['description'] = description
            
            return data
            
        except Exception as e:
            logger.error(f"AI 分析卡券规则失败: {str(e)}")
            logger.error(f"错误详情: {type(e).__name__}")
            raise serializers.ValidationError(f'规则解析失败：{str(e)}')

    def validate_effect_rule(self, value):
        """验证效果规则"""
        if not value:
            return value
            
        if isinstance(value, str):
            import json
            try:
                value = json.loads(value)
            except:
                pass
                
        return value

    def get_description(self, obj):
        """处理描述，移除重复的积分信息"""
        description = obj.description
        # 移除描述中的积分数字和单位
        import re
        description = re.sub(r'\d+\s*积分', '', description)
        description = re.sub(r'\d+\s*分钟', '', description)
        description = re.sub(r'\s+', ' ', description).strip()  # 清理多余空格
        return description
        
    def get_is_deleted(self, obj):
        return obj.status == 3
        
    def get_child_id(self, obj):
        return None  # 卡券类型不属于特定儿童
        
    def get_redeem_time(self, obj):
        return None  # 卡券类型没有兑换时间
        
    def get_is_redeem_instance(self, obj):
        return False  # 卡券类型不是兑换实例


class CouponInstanceSerializer(serializers.ModelSerializer):
    """卡券实例序列化器"""
    id = serializers.SerializerMethodField()  # 使用原始卡券ID
    type_name = serializers.CharField(source='type.name', read_only=True)
    type_description = serializers.CharField(source='type.description', read_only=True)
    type_icon = serializers.CharField(source='type.icon', read_only=True)
    effect_rule = serializers.JSONField(source='type.effect_rule', read_only=True)
    is_deleted = serializers.SerializerMethodField()
    child_id = serializers.PrimaryKeyRelatedField(source='child', read_only=True)
    redeem_time = serializers.DateTimeField(source='created_at', read_only=True)
    is_redeem_instance = serializers.SerializerMethodField()
    
    class Meta:
        model = CouponInstance
        fields = ['id', 'type_name', 'type_description', 'type_icon', 'effect_rule',
                 'status', 'start_time', 'end_time', 'proof_url', 'created_at',
                 'is_deleted', 'child_id', 'redeem_time', 'is_redeem_instance',
                 'child', 'type']
        read_only_fields = ['id', 'status', 'start_time', 'end_time', 'created_at']

    def get_id(self, obj):
        """返回卡券实例的ID"""
        return str(obj.id)
        
    def get_is_deleted(self, obj):
        return obj.type.status == 3
        
    def get_is_redeem_instance(self, obj):
        return True

    def validate(self, data):
        """验证数据"""
        # 确保卡券类型状态正常
        coupon_type = data['type']
        if coupon_type.status != 1:
            raise serializers.ValidationError('该卡券类型不可用')

        # 确保儿童状态正常
        child = data['child']
        if child.status != 1:
            raise serializers.ValidationError('该儿童账号不可用')

        return data

    def create(self, validated_data):
        """创建卡券实例时检查积分是否足够"""
        child = validated_data['child']
        coupon_type = validated_data['type']
        
        # 检查积分是否足够
        from points.models import PointAccount
        try:
            account = PointAccount.objects.get(child=child)
        except PointAccount.DoesNotExist:
            raise serializers.ValidationError('积分账户不存在')

        if account.available_points < coupon_type.points_required:
            raise serializers.ValidationError('积分不足')
            
        try:
            # 创建卡券实例
            instance = super().create(validated_data)
            
            # 设置有效期
            instance.end_time = timezone.now() + timedelta(days=coupon_type.validity_days)
            instance.save()

            # 扣除积分
            account.deduct_points(
                points_amount=coupon_type.points_required,
                transaction_type='coupon_redeem',
                description=f'兑换卡券：{coupon_type.name}',
                source_id=instance.id
            )
            
            return instance
        except Exception as e:
            if instance:
                instance.delete()  # 如果扣除积分失败，删除已创建的卡券实例
            raise serializers.ValidationError(f'兑换失败：{str(e)}')
