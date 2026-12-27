from django.db import models
from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone
from users.models import Child
import json
from datetime import datetime, timedelta


class CouponType(models.Model):
    """卡券类型"""
    COUPON_TYPES = (
        ('point_effect', '积分类'),
        ('reward', '奖励类'),
    )
    
    STATUS_CHOICES = (
        (1, '正常'),
        (2, '暂停'),
        (3, '删除'),
    )
    
    name = models.CharField('卡券名称', max_length=100)
    description = models.TextField('卡券描述')
    type = models.CharField('卡券类型', max_length=20, choices=COUPON_TYPES)
    points_required = models.IntegerField('所需积分')
    effect_rule = models.JSONField('效果规则', null=True, blank=True)  # 修改为JSONField
    validity_days = models.IntegerField('有效期天数')
    icon = models.CharField('图标', max_length=200, default='/image/coupon/default.png')
    status = models.SmallIntegerField('状态', choices=STATUS_CHOICES, default=1)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'coupon_types'
        verbose_name = '卡券类型'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name

    def calculate_points(self, base_points, habit_date=None):
        """根据规则计算积分
        
        Args:
            base_points (int): 基础积分
            habit_date (datetime): 习惯完成时间，用于判断是否在有效期内
            
        Returns:
            int: 计算后的积分
        """
        if not self.effect_rule or self.type != 'point_effect':
            return base_points
            
        # 确保effect_rule是字典类型
        try:
            rule = self.effect_rule if isinstance(self.effect_rule, dict) else json.loads(self.effect_rule)
        except (json.JSONDecodeError, TypeError) as e:
            print(f"解析effect_rule失败: {str(e)}, 原始数据: {self.effect_rule}")
            return base_points
            
        # 检查时间条件
        if habit_date and isinstance(rule, dict) and rule.get('time_condition'):
            try:
                time_condition = rule['time_condition']
                if isinstance(time_condition, dict) and time_condition.get('type') == 'period':
                    # 时间段条件
                    start_time = datetime.strptime(time_condition['start'], '%H:%M')
                    end_time = datetime.strptime(time_condition['end'], '%H:%M')
                    habit_time = habit_date.time()
                    if not (start_time.time() <= habit_time <= end_time.time()):
                        return base_points
            except (KeyError, ValueError) as e:
                print(f"处理时间条件失败: {str(e)}")
                return base_points
        
        # 检查规则类型和值
        if isinstance(rule, dict) and rule.get('rule_type') == 'multiply' and 'value' in rule:
            try:
                multiplier = float(rule['value'])
                return int(base_points * multiplier)
            except (ValueError, TypeError) as e:
                print(f"计算积分失败: {str(e)}")
                return base_points
                
        return base_points


class CouponInstance(models.Model):
    """卡券实例"""
    STATUS_CHOICES = (
        ('unused', '未使用'),
        ('active', '使用中'),
        ('completed', '已完成'),
        ('expired', '已过期'),
    )
    
    type = models.ForeignKey(CouponType, on_delete=models.CASCADE, verbose_name='卡券类型')
    child = models.ForeignKey(Child, on_delete=models.CASCADE, verbose_name='所属儿童')
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='unused')
    start_time = models.DateTimeField('开始使用时间', null=True, blank=True)
    end_time = models.DateTimeField('结束时间', null=True, blank=True)
    proof_url = models.CharField('兑换凭证', max_length=200, null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'coupon_instances'
        verbose_name = '卡券实例'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f"{self.child.nickname}的{self.type.name}"

    def activate(self):
        """激活卡券"""
        if self.status != 'unused':
            raise ValueError('只有未使用的卡券可以激活')
            
        # 检查是否有其他正在使用的同类型卡券
        if self.type.type == 'point_effect':
            active_coupons = CouponInstance.objects.filter(
                child=self.child,
                type__type='point_effect',
                status='active'
            )
            if active_coupons.exists():
                raise ValueError('同一时间只能使用一张积分类卡券')
        
        self.status = 'active'
        self.start_time = timezone.now()
        
        # 根据卡券类型和规则设置结束时间
        if self.type.type == 'point_effect' and self.type.effect_rule:
            try:
                rule = json.loads(self.type.effect_rule) if isinstance(self.type.effect_rule, str) else self.type.effect_rule
                duration = rule.get('duration', 0)
                if duration > 0:
                    # duration是小时，转换为timedelta
                    self.end_time = self.start_time + timezone.timedelta(hours=duration)
                else:
                    # 如果规则中没有duration，使用validity_days
                    self.end_time = self.start_time + timezone.timedelta(days=self.type.validity_days)
            except (json.JSONDecodeError, AttributeError):
                # 如果解析规则失败，使用默认的validity_days
                self.end_time = self.start_time + timezone.timedelta(days=self.type.validity_days)
        else:
            # 非积分类卡券或没有规则，使用validity_days
            self.end_time = self.start_time + timezone.timedelta(days=self.type.validity_days)
            
        self.save()

    def complete(self, proof_url=None):
        """完成卡券使用"""
        if self.status != 'active':
            raise ValueError('只有使用中的卡券可以完成')
            
        self.status = 'completed'
        self.end_time = timezone.now()
        if proof_url:
            self.proof_url = proof_url
        self.save()

    def expire(self):
        """设置卡券过期"""
        if self.status not in ['unused', 'active']:
            return
        
        # 积分类卡券过期后状态变为"已完成"，而不是"已过期"
        if self.type.type == 'point_effect' and self.status == 'active':
            self.status = 'completed'
        else:
            self.status = 'expired'
            
        self.end_time = timezone.now()
        self.save()

    def is_expired(self):
        """检查卡券是否过期"""
        if not self.end_time:
            return False
        return timezone.now() > self.end_time

    def get_remaining_time(self):
        """获取剩余有效期
        
        Returns:
            timedelta: 剩余时间，如果已过期返回0
        """
        if not self.end_time or self.status in ['completed', 'expired']:
            return timezone.timedelta(0)
            
        remaining = self.end_time - timezone.now()
        return max(remaining, timezone.timedelta(0))

    @classmethod
    def get_active_point_effect_coupon(cls, child):
        """获取儿童当前生效的积分类卡券
        
        Args:
            child (Child): 儿童对象
            
        Returns:
            CouponInstance: 生效中的积分类卡券，如果没有返回None
        """
        return cls.objects.filter(
            child=child,
            type__type='point_effect',
            status='active'
        ).first()
