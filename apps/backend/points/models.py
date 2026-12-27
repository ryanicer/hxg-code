from django.db import models
from django.core.exceptions import ValidationError
from users.models import Child

class PointAccount(models.Model):
    """积分账户表"""
    child = models.OneToOneField(Child, on_delete=models.CASCADE, related_name='point_account')
    total_points = models.IntegerField('总积分', default=0)
    available_points = models.IntegerField('可用积分', default=0)
    frozen_points = models.IntegerField('冻结积分', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '积分账户'
        verbose_name_plural = verbose_name
        db_table = 'point_accounts'

    def __str__(self):
        return f'{self.child.nickname}的积分账户'

    def clean(self):
        """验证积分账户数据"""
        if self.available_points < 0:
            raise ValidationError('可用积分不能为负数')
        if self.frozen_points > self.total_points:
            raise ValidationError('冻结积分不能超过总积分')
        if self.available_points + self.frozen_points != self.total_points:
            raise ValidationError('总积分必须等于可用积分和冻结积分之和')

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def deduct_points(self, points_amount, transaction_type, description, source_id=None):
        """扣除积分
        
        Args:
            points_amount (int): 要扣除的积分数量（正数）
            transaction_type (str): 交易类型
            description (str): 交易描述
            source_id (int, optional): 关联ID
            
        Returns:
            PointTransaction: 创建的积分流水记录
            
        Raises:
            ValidationError: 当积分不足或参数无效时抛出
        """
        if points_amount <= 0:
            raise ValidationError('扣除的积分数量必须为正数')
            
        if self.available_points < points_amount:
            raise ValidationError('可用积分不足')
            
        # 创建负数的积分流水记录，表示支出
        transaction = PointTransaction.objects.create(
            account=self,
            points=-points_amount,  # 负数表示支出
            type=transaction_type,
            description=description,
            source_id=source_id
        )
        
        return transaction


class PointTransaction(models.Model):
    """积分流水表"""
    TRANSACTION_TYPES = (
        ('habit_complete', '习惯完成奖励'),
        ('coupon_effect', '卡券加成效果'),
        ('coupon_redeem', '卡券兑换消耗'),
        ('system_adjust', '系统调整'),
    )

    account = models.ForeignKey(PointAccount, on_delete=models.CASCADE, related_name='transactions')
    points = models.IntegerField('积分变动值')  # 正数表示收入，负数表示支出
    type = models.CharField('变动类型', max_length=50, choices=TRANSACTION_TYPES)
    source_id = models.IntegerField('关联ID', null=True)  # 根据type关联到不同的表
    description = models.TextField('变动描述')
    balance = models.IntegerField('交易后余额', default=0)  # 记录每笔交易后的账户余额
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '积分流水'
        verbose_name_plural = verbose_name
        db_table = 'point_transactions'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.account.child.nickname} - {self.points}分 - {self.description}'

    def save(self, *args, **kwargs):
        """保存时自动更新账户余额和交易后余额"""
        if not self.pk:  # 只在创建新记录时更新账户余额
            account = self.account
            account.total_points += self.points
            account.available_points += self.points
            account.save()
            self.balance = account.total_points
        super().save(*args, **kwargs)
